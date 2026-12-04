"""Asli Voice Clone (singing): gaane ki awaaz -> aapki awaaz.
Tareeka: Demucs se vocals alag -> Seed-VC (zero-shot singing voice conversion, GPL-3.0, Plachtaa/seed-vc) -> music ke saath wapas mix -> Auto Master.
Seed-VC alag venv (.venv_vc) mein chalta hai, isliye main app ki libraries se takraav nahi."""
import os, sys, glob, time, shutil, subprocess
import numpy as np
import stems as STEMS
import master as MST

HERE = os.path.dirname(os.path.abspath(__file__))
VC_DIR = os.path.join(HERE, "seedvc")
VC_PY = os.path.join(HERE, ".venv_vc", "Scripts", "python.exe") if os.name == "nt" else os.path.join(HERE, ".venv_vc", "bin", "python")
READY = os.path.join(HERE, "models", "READY_voiceclone.txt")
HF_CACHE = os.path.join(HERE, "models", "seedvc_hf")
OUT = os.path.join(HERE, "outputs", "voiceclone")
STEPS = {"Fast (10 steps)": 10, "Achha (30 steps)": 30, "Best (50 steps, slow)": 50}


def available():
    return os.path.isfile(READY) and os.path.isfile(VC_PY) and os.path.isfile(os.path.join(VC_DIR, "inference.py"))


def _convert(vocals, ref, steps, semitone, outdir, progress=None):
    os.makedirs(outdir, exist_ok=True)
    env = dict(os.environ, HF_HUB_CACHE=HF_CACHE, HF_HOME=HF_CACHE, PYTHONIOENCODING="utf-8",
               HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    cmd = [VC_PY, "inference.py", "--source", vocals, "--target", ref, "--output", outdir,
           "--diffusion-steps", str(int(steps)), "--length-adjust", "1.0", "--inference-cfg-rate", "0.7",
           "--f0-condition", "True", "--auto-f0-adjust", "False", "--semi-tone-shift", str(int(semitone)), "--fp16", "False"]
    flags = 0x08000000 if os.name == "nt" else 0      # CREATE_NO_WINDOW
    log = os.path.join(outdir, "seedvc_log.txt")
    with open(log, "w", encoding="utf-8") as lf:
        r = subprocess.run(cmd, cwd=VC_DIR, env=env, stdout=lf, stderr=subprocess.STDOUT, creationflags=flags, timeout=6 * 3600)
    outs = sorted(glob.glob(os.path.join(outdir, "vc_*.wav")), key=os.path.getmtime)
    if r.returncode != 0 or not outs:
        tail = open(log, encoding="utf-8", errors="ignore").read()[-600:]
        raise RuntimeError("Voice clone fail hua. Log ka aakhri hissa:\n" + tail)
    return outs[-1]


def _read(path, sr):
    import soundfile as sf, librosa
    y, s = sf.read(path, dtype="float32", always_2d=True)
    y = y.T
    if s != sr:
        y = np.stack([librosa.resample(c, orig_sr=s, target_sr=sr) for c in y])
    if y.shape[0] == 1:
        y = np.vstack([y, y])
    return y[:2]


def clone_song(song, ref, steps=30, semitone=0, vocal_db=0.0, progress=None):
    """song: gaane ki file, ref: 5-25 sec aapki saaf awaaz. Return: naye gaane ki WAV path."""
    import soundfile as sf
    if not available():
        raise RuntimeError("Voice Clone install nahi hai. 1_INSTALL.bat dobara chalao (Voice Clone step).")
    if progress: progress(0.03, desc="Step 1/3: gaane se awaaz alag ho rahi hai (Demucs)")
    files, sr = STEMS.separate(song, progress)
    voc = files.get("vocals")
    if not voc:
        raise RuntimeError("Gaane mein awaaz (vocals) nahi mili.")
    stamp = time.strftime("%Y%m%d_%H%M%S")
    work = os.path.join(OUT, stamp)
    if progress: progress(0.35, desc="Step 2/3: awaaz aapki awaaz mein badal rahi hai (CPU par kaafi minute lagte hain)")
    conv = _convert(voc, ref, steps, semitone, work, progress)
    if progress: progress(0.9, desc="Step 3/3: music ke saath jod rahe hain")
    music = None
    for n, p in files.items():
        if n == "vocals": continue
        y = _read(p, sr)
        music = y if music is None else music[:, :min(music.shape[1], y.shape[1])] + y[:, :min(music.shape[1], y.shape[1])]
    v = _read(conv, sr) * (10 ** (float(vocal_db) / 20))
    n = max(music.shape[1], v.shape[1])
    music = np.pad(music, ((0, 0), (0, n - music.shape[1]))); v = np.pad(v, ((0, 0), (0, n - v.shape[1])))
    out, _ = MST.master(music + v, sr)
    fn = os.path.join(OUT, f"AKClone_{stamp}.wav")
    sf.write(fn, out.T, sr, subtype="PCM_16")
    shutil.copyfile(conv, os.path.join(OUT, f"AKClone_{stamp}_sirf_awaaz.wav"))
    return fn
