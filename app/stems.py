# AK Song Generator - Asli Stems + Mixer
# Demucs (Meta, MIT license) htdemucs_6s: vocals / drums / bass / guitar / piano / other.
# Sab CPU par chalta hai (3 min gaana ~2-6 minute, PC ke hisaab se). Model ek baar install mein download hota hai
# (models\torch). Remix Studio wala purana "vocal remove" sirf filter tha - ye asli AI separation hai.
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TORCH_HOME = os.path.join(HERE, "models", "torch")
OUT = os.path.join(HERE, "outputs", "stems")
MODEL_NAME = "htdemucs_6s"
NAMES_HI = {"vocals": "Awaaz (vocals)", "drums": "Drums / tabla / dhol", "bass": "Bass",
            "guitar": "Guitar", "piano": "Piano / keys", "other": "Baaki (strings, flute, synth...)"}
_model = None


def available():
    try:
        import torch, demucs  # noqa: F401
        return True
    except Exception:
        return False


def _load():
    global _model
    if _model is None:
        os.environ.setdefault("TORCH_HOME", TORCH_HOME)
        import torch
        torch.set_num_threads(max(1, (os.cpu_count() or 4) - 1))
        from demucs.pretrained import get_model
        _model = get_model(MODEL_NAME)
        _model.eval()
    return _model


def _read(path, sr):
    import librosa
    y, _ = librosa.load(path, sr=sr, mono=False)
    if y.ndim == 1:
        y = np.stack([y, y])
    return y.astype(np.float32)


def _write(path, y, sr):
    import soundfile as sf
    sf.write(path, y.T, sr, subtype="PCM_16")


def separate(path, progress=None):
    """gaana -> {stem_name: wav_path}. Pehle se bana ho to wahi lautata hai."""
    if not available():
        raise RuntimeError("Stems engine install nahi hai. 1_INSTALL.bat dobara chalao (Stems step).")
    base = os.path.splitext(os.path.basename(path))[0]
    st = os.stat(path)
    d = os.path.join(OUT, f"{base}_{int(st.st_mtime)}")
    meta = os.path.join(d, "stems.json")
    if os.path.isfile(meta):
        m = json.load(open(meta, encoding="utf-8"))
        if all(os.path.isfile(p) for p in m["files"].values()):
            return m["files"], m["sr"]
    os.makedirs(d, exist_ok=True)
    import torch
    from demucs.apply import apply_model
    if progress: progress(0.05, desc="Stems AI load ho raha hai")
    model = _load()
    sr = model.samplerate
    wav = torch.from_numpy(_read(path, sr))
    ref = wav.mean(0)
    mean, std = ref.mean(), ref.std() + 1e-8
    if progress: progress(0.15, desc="Gaana alag-alag hisson mein toot raha hai (CPU par kuch minute)")
    t0 = time.time()
    with torch.no_grad():
        out = apply_model(model, ((wav - mean) / std)[None], device="cpu", shifts=1, split=True,
                          overlap=0.25, progress=False, num_workers=0)[0]
    out = out * std + mean
    files = {}
    for i, name in enumerate(model.sources):
        p = os.path.join(d, f"{name}.wav")
        _write(p, out[i].numpy(), sr)
        files[name] = p
    json.dump({"files": files, "sr": sr, "src": path, "sec": round(time.time() - t0, 1)},
              open(meta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return files, sr


def mix(files, gains_db, mutes, pans=None, out_path=None, fmt="wav"):
    """stems ko apni marzi ke volume / mute / pan se mila do -> ek file."""
    import soundfile as sf
    acc, sr = None, 44100
    for name, p in files.items():
        if mutes.get(name) or not os.path.isfile(p):
            continue
        y, sr = sf.read(p, dtype="float32", always_2d=True)
        y = y.T * (10 ** (float(gains_db.get(name, 0)) / 20))
        pan = float((pans or {}).get(name, 0))
        if pan:
            y[0] *= min(1.0, 1 - pan); y[1] *= min(1.0, 1 + pan)
        if acc is None:
            acc = y
        else:
            n = min(acc.shape[1], y.shape[1])
            acc = acc[:, :n] + y[:, :n]
    if acc is None:
        raise ValueError("Sab stems mute hain - kam se kam ek on karo.")
    peak = float(np.abs(acc).max())
    if peak > 0.98:
        acc = acc * (0.98 / peak)          # clipping se bachao
    out_path = out_path or os.path.join(OUT, f"mix_{time.strftime('%Y%m%d_%H%M%S')}.{fmt}")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sf.write(out_path, acc.T, sr, subtype="PCM_16")
    return out_path


def zip_stems(files):
    import zipfile
    d = os.path.dirname(next(iter(files.values())))
    zp = d + ".zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for name, p in files.items():
            z.write(p, f"{name}.wav")
    return zp
