# AK Song Generator - "Is gaane se inspire karo"
# Uploaded gaane ko OFFLINE sunke uska vibe nikalta hai: BPM, Sa/key, major/minor, energy, mood,
# genre / instrument tags (CLAP audio model, ONNX ~78 MB, Apache-2.0) aur vocal gender (andaza).
# Engine ke liye ek "vibe reference" bhi banata hai: gaane ka vocal-hataya (L-R side) 20 sec hissa,
# jo acestep.cpp ke TIMBRE encoder ko jaata hai (ye poore clip ka sirf ek overall tone-vector banata hai,
# dhun / lyrics / timing nahi). Strength = reference latent ko silence ki taraf kitna khiska ke bhejna hai.
# Uploaded file analysis ke baad disk se mita di jaati hai; sirf memory mein (session tak) rehta hai.
import os, io, wave, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CLAP_DIR = os.environ.get("AK_CLAP_DIR", os.path.join(HERE, "models", "clap"))
CLAP_ONNX = os.path.join(CLAP_DIR, "audio_model_quantized.onnx")
LABELS_NPZ = os.path.join(HERE, "assets", "inspire_labels.npz")
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAX_SEC = 360            # 6 min se lamba gaana: sirf pehle 6 min
REF_SEC = 20             # engine reference clip
STRENGTH = {"Halka": 0.35, "Medium": 0.6, "Zyada": 0.85}   # latent blend (silence -> reference)
NOTE_TEXT = ("Sirf vibe/style li jaati hai. Original gaane ki dhun, lyrics ya singer ki awaaz copy nahi hogi; "
             "commercial use se pehle check karo.")


# ---------------------------------------------------------------- audio load (mp3 / wav / m4a, PyAV = no ffmpeg needed)
def load_audio(path, sr=48000, max_sec=MAX_SEC):
    """returns float32 [2, N] stereo at sr (mono files duplicated)."""
    import av
    chunks = []
    with av.open(path) as c:
        st = next(s for s in c.streams if s.type == "audio")
        rs = av.AudioResampler(format="fltp", layout="stereo", rate=sr)
        n = 0
        for frame in c.decode(st):
            for f in rs.resample(frame):
                a = f.to_ndarray()
                chunks.append(a); n += a.shape[1]
            if n >= sr * max_sec:
                break
        for f in rs.resample(None):
            chunks.append(f.to_ndarray())
    if not chunks:
        raise ValueError("Audio decode nahi hua")
    x = np.concatenate(chunks, axis=1).astype(np.float32)[:, : sr * max_sec]
    if x.shape[0] == 1:
        x = np.repeat(x, 2, axis=0)
    return x


# ---------------------------------------------------------------- music theory bits
_KS_MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_KS_MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def detect_key(chroma_mean):
    """Krumhansl-Schmuckler. returns (root, 'major'|'minor', confidence 0-1)."""
    c = np.asarray(chroma_mean, float)
    c = (c - c.mean()) / (c.std() + 1e-9)
    scores = []
    for mode, prof in (("major", _KS_MAJ), ("minor", _KS_MIN)):
        p = (prof - prof.mean()) / prof.std()
        for r in range(12):
            scores.append((float(np.dot(c, np.roll(p, r)) / 12), NOTES[r], mode))
    scores.sort(reverse=True)
    best, second = scores[0], scores[1]
    conf = max(0.0, min(1.0, (best[0] - second[0]) * 4 + best[0] * 0.5))
    return best[1], best[2], round(conf, 2)


def fold_bpm(b):
    b = float(b)
    while b and b < 65: b *= 2
    while b > 175: b /= 2
    return int(round(b))


def analyze_core(y, sr):
    """librosa: BPM, key, energy. y = mono float32."""
    import librosa
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    bpm = fold_bpm(np.atleast_1d(tempo)[0])
    yh = librosa.effects.harmonic(y, margin=2.0)
    chroma = librosa.feature.chroma_cqt(y=yh, sr=sr)
    root, mode, kconf = detect_key(chroma.mean(axis=1))
    rms = librosa.feature.rms(y=y)[0]
    rms_db = float(20 * np.log10(np.mean(rms) + 1e-9))
    onset = librosa.onset.onset_strength(y=y, sr=sr)
    dens = float(len(librosa.onset.onset_detect(onset_envelope=onset, sr=sr)) / (len(y) / sr))
    cent = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
    # 0..1 energy score: tempo + onset density + loudness + brightness
    e = (np.clip((bpm - 70) / 70, 0, 1) * 0.3 + np.clip(dens / 5, 0, 1) * 0.3 +
         np.clip((rms_db + 30) / 20, 0, 1) * 0.2 + np.clip((cent - 1200) / 2300, 0, 1) * 0.2)
    return {"bpm": bpm, "root": root, "mode": mode, "key_conf": kconf, "energy": round(float(e), 2),
            "onsets_per_s": round(dens, 2), "loudness_db": round(rms_db, 1)}


def vocal_pitch(mid, sr):
    """Lead vocal ka median pitch (Hz) - harmonic part, 90-1000 Hz, sirf pakke voiced frames."""
    import librosa
    from scipy.signal import butter, sosfiltfilt
    y = librosa.resample(mid, orig_sr=sr, target_sr=16000)
    n = len(y); seg = 16000 * 25
    if n > seg: y = y[(n - seg) // 2:(n - seg) // 2 + seg]
    sos = butter(4, [90, 1000], btype="band", fs=16000, output="sos")
    y = sosfiltfilt(sos, librosa.effects.harmonic(y, margin=3.0)).astype(np.float32)
    f0, vflag, vprob = librosa.pyin(y, fmin=75, fmax=700, sr=16000, frame_length=1024, hop_length=320)
    good = f0[(vprob > 0.6) & np.isfinite(f0)]
    if len(good) < 40:
        return 0.0, 0.0
    return float(np.median(good)), float(len(good) / len(f0))


# ---------------------------------------------------------------- CLAP tagging
_sess = None
_labels = None


def clap_available():
    return os.path.exists(CLAP_ONNX) and os.path.exists(LABELS_NPZ)


def _clap():
    global _sess, _labels
    if _sess is None:
        import onnxruntime as ort
        so = ort.SessionOptions(); so.intra_op_num_threads = max(1, min(4, os.cpu_count() or 2))
        _sess = ort.InferenceSession(CLAP_ONNX, so, providers=["CPUExecutionProvider"])
        z = np.load(LABELS_NPZ, allow_pickle=False)
        _labels = {g: (list(z[g + "__names"]), z[g + "__emb"]) for g in json.loads(str(z["groups"]))}
    return _sess, _labels


def clap_features(x48):
    """ClapFeatureExtractor (repeatpad, 10 s) ke barabar: log-mel 64, slaney, 50-14000 Hz -> [1, 1001, 64]."""
    import librosa
    n = 480000
    if len(x48) < n:   # HF "repeatpad": poore repeat, baaki zero
        x48 = np.tile(x48, max(1, n // max(1, len(x48))))
        x48 = np.pad(x48, (0, max(0, n - len(x48))))
    x48 = x48[:n]
    m = librosa.feature.melspectrogram(y=x48, sr=48000, n_fft=1024, hop_length=480, window="hann", center=True,
                                       pad_mode="reflect", power=2.0, n_mels=64, fmin=50, fmax=14000,
                                       htk=False, norm="slaney")
    return (10 * np.log10(np.maximum(m, 1e-10))).T[None].astype(np.float32)


def clap_embed(mono48):
    """3 hisson (25/50/75%) ka average embedding (normalized)."""
    s, _ = _clap()
    L = len(mono48); n = 480000
    starts = [0] if L <= n else [int((L - n) * f) for f in (0.25, 0.5, 0.75)]
    feats = np.stack([clap_features(mono48[a:a + n]) for a in starts])
    e = s.run(None, {"input_features": feats})[0]
    e = e / np.linalg.norm(e, axis=1, keepdims=True)
    e = e.mean(0)
    return e / np.linalg.norm(e)


def clap_scores(emb):
    _, labels = _clap()
    out = {}
    for g, (names, E) in labels.items():
        sims = E @ emb
        p = np.exp((sims - sims.max()) * 30.0); p /= p.sum()
        out[g] = sorted(zip(names, sims.tolist(), p.tolist()), key=lambda t: -t[1])
    return out


def _top(rows, k, margin=0.03):
    """top-k jinki similarity top se 'margin' se zyada kam na ho."""
    if not rows: return []
    smax = rows[0][1]
    return [str(n) for n, s, p in rows[:k] if s >= smax - margin]


# ---------------------------------------------------------------- full analysis
def analyze(path, progress=None):
    def P(v, d):
        if progress: progress(v, desc=d)
    P(0.05, "Gaana khol raha hai")
    x = load_audio(path)
    dur = x.shape[1] / 48000.0
    if dur < 8:
        raise ValueError("Gaana kam se kam 8 sec ka hona chahiye.")
    mid = x.mean(0); side = (x[0] - x[1]) * 0.5
    import librosa
    P(0.15, "BPM, Sur aur Scale nikal raha hai")
    # analysis ke liye beech ka 90 sec (intro/outro chhod ke)
    y = librosa.resample(mid, orig_sr=48000, target_sr=22050)
    seg = 22050 * 90
    if len(y) > seg: y = y[(len(y) - seg) // 2:(len(y) - seg) // 2 + seg]
    r = analyze_core(y, 22050)
    r["duration"] = round(dur, 1)
    P(0.45, "Awaaz (male/female) ka andaza")
    f0, vfrac = vocal_pitch(mid, 48000)
    r["vocal_f0"] = round(f0, 1); r["voiced_frac"] = round(vfrac, 2)
    tags = {}
    if clap_available():
        P(0.6, "Genre / instruments sun raha hai (AI tagger)")
        try:
            tags = clap_scores(clap_embed(mid))
        except Exception as e:
            r["tagger_error"] = str(e)
    r["tags"] = {g: [(str(n), round(s, 3), round(p, 3)) for n, s, p in rows[:8]] for g, rows in tags.items()}
    # ---- vocal gender: pitch + CLAP
    vg = tags.get("vocals", [])
    pv = {n: p for n, s, p in vg}
    inst_p = pv.get("instrumental", 0.0)
    male_p, fem_p = pv.get("male", 0.0) + pv.get("duet", 0) / 2, pv.get("female", 0.0) + pv.get("duet", 0) / 2
    pitch_vote = "male" if 0 < f0 < 155 else ("female" if f0 > 240 else "")
    clap_vote = "male" if male_p > fem_p * 1.5 else ("female" if fem_p > male_p * 1.5 else "")
    if pv and pv.get("duet", 0) > 0.45:
        gender = "duet"
    elif inst_p > 0.6 and vfrac < 0.25:
        gender = "none"
    elif clap_vote and (clap_vote == pitch_vote or not pitch_vote):
        gender = clap_vote
    elif pitch_vote and not clap_vote:
        gender = pitch_vote
    elif clap_vote and pitch_vote and clap_vote != pitch_vote:
        gender = clap_vote if max(male_p, fem_p) > 0.7 else "unsure"
    else:
        gender = "unsure"
    r["gender"] = gender
    # ---- vibe reference (vocal-hataya side channel)
    P(0.85, "Vibe reference bana raha hai (vocals hata ke)")
    r["ref"] = make_reference(x)
    P(1.0, "Ho gaya")
    return r


def make_reference(x, sr=48000, sec=REF_SEC):
    """Vocal-reduced (L-R side) stereo clip, gaane ke beech se. None agar gaana mono hai (vocals hata nahi sakte)."""
    side = (x[0] - x[1]) * 0.5
    mid = (x[0] + x[1]) * 0.5
    rs, rm = float(np.sqrt(np.mean(side ** 2)) + 1e-9), float(np.sqrt(np.mean(mid ** 2)) + 1e-9)
    if rs / rm < 0.08:
        return None
    n = len(side); L = sr * sec
    a = max(0, (n - L) // 2); clip = side[a:a + L]
    # side signal ka thoda delay wala copy doosre channel mein: stereo jaisa, par vocals (centre) nahi
    d = int(0.012 * sr)
    right = np.concatenate([np.zeros(d, np.float32), -clip[:-d]]) if len(clip) > d else -clip
    st = np.stack([clip, right]).astype(np.float32)
    st /= max(1e-6, float(np.abs(st).max())) / 0.8
    return st


def wav_bytes(st, sr=48000):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(st.shape[0]); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(st.T, -1, 1) * 32767).astype("<i2").tobytes())
    return b.getvalue()


def blend_latents(ref, silence, strength):
    """ref [T,64], silence [64] -> silence + s*(ref - silence). s chhota = halka asar."""
    s = float(strength)
    return (silence[None, :] + s * (ref - silence[None, :])).astype("<f4")


# ---------------------------------------------------------------- results -> UI fields
def to_fields(r, ADV, MUSIC_STYLES, VOCAL_STYLES, INSTRUMENTS):
    t = r.get("tags", {})
    sa = next((k for k, v in ADV.SA.items() if v == r["root"]), "Auto (AI chune)")
    scale = "Major (khushi / bright)" if r["mode"] == "major" else "Minor (dard / emotional)"
    tempo = "Main khud likhunga (neeche number)"
    moods = [m for m in _top(t.get("mood", []), 3, 0.04) if m in ADV.MOOD_TAGS]
    prods = [m for m in _top(t.get("prod", []), 3, 0.03) if m in ADV.PROD_TAGS]
    mst = [m for m in _top(t.get("music", []), 2, 0.02) if m in MUSIC_STYLES]
    ins = [m for m in _top(t.get("instr", []), 4, 0.04) if m in INSTRUMENTS]
    g = r.get("gender")
    vrows = t.get("vstyle", [])
    if g == "male": vrows = [v for v in vrows if "Male" in v[0] and "Female" not in v[0]]
    elif g == "female": vrows = [v for v in vrows if "Female" in v[0]]
    elif g == "duet": vrows = [v for v in vrows if "Duet" in v[0]] or vrows
    vst = [v for v in [str(vrows[0][0])] if v in VOCAL_STYLES] if vrows and g in ("male", "female", "duet") else []
    e = r["energy"]
    ew = "low energy calm" if e < 0.38 else ("high energy" if e > 0.62 else "medium energy")
    custom = f"original new composition with a fresh melody, {ew}, similar overall vibe and sound palette"
    return {"sa": sa, "scale": scale, "tempo": tempo, "bpm_num": r["bpm"], "moods": moods, "prods": prods,
            "mstyles": mst, "instr": ins, "vstyles": vst, "custom": custom}


def summary_md(r, f):
    g = {"male": "Male awaaz", "female": "Female awaaz", "duet": "Male + Female (duet)", "none": "Vocals nahi (instrumental)",
         "unsure": "Pakka nahi (male/female)"}.get(r.get("gender"), "-")
    e = r["energy"]; ew = "Kam (chill)" if e < 0.38 else ("Zyada (energetic)" if e > 0.62 else "Medium")
    kc = "pakka" if r["key_conf"] >= 0.5 else "andaza"
    lines = [f"**Gaana analyse ho gaya** ({r['duration']:.0f} sec)",
             f"- **Speed:** {r['bpm']} BPM",
             f"- **Sur (Sa):** {r['root']}  |  **Scale:** {r['mode'].title()}  ({kc})",
             f"- **Energy:** {ew}",
             f"- **Awaaz:** {g}" + (f" (pitch ~{r['vocal_f0']:.0f} Hz, andaza)" if r.get("vocal_f0") else "")]
    if r.get("tags"):
        lines += [f"- **Style:** {', '.join(f['mstyles']) or '-'}",
                  f"- **Mood:** {', '.join(f['moods']) or '-'}  |  **Sound:** {', '.join(f['prods']) or '-'}",
                  f"- **Instruments (andaza):** {', '.join(f['instr']) or '-'}",
                  f"- **Vocal style:** {', '.join(f['vstyles']) or '-'}"]
    else:
        lines.append("- Genre/instrument tagger model nahi mila (models/clap) - sirf BPM/Sur/Energy bhare. Ye install mein aata hai - 1_INSTALL.bat ek baar chalao.")
    lines.append("- **Vibe reference:** " + ("bana (vocals hata ke) - engine ko 'Inspiration strength' ke hisaab se jayega"
                                             if r.get("ref") is not None else
                                             "nahi bana (gaana mono hai, vocals alag nahi ho paaye) - sirf tags se banega"))
    lines.append("\nSaare boxes bhar diye (MODE = Manual). Jo chaho badal lo, apni lyrics likho, phir **MUSIC BANAO**.")
    return "\n".join(lines)
