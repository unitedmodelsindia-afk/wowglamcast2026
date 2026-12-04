# AK Song Generator - VOICE OVER
# Script likho -> AI awaaz (offline, Piper voices via sherpa-onnx, MIT/Apache)  YA  apni awaaz record / upload karo.
# Phir chaho to background music (Meri Songs ka gaana ya upload) ke saath mix: music volume, auto ducking
# (awaaz aate hi music dheema), intro, tail, fade out. Output: MP3 192 kbps + sirf-awaaz WAV.
# Saari files Desktop ke "AK VOICEOVERS" folder mein.
import os, sys, re, json, wave, shutil, tarfile, datetime, subprocess, urllib.request
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VO_MODELS = os.path.join(HERE, "models", "voiceover")
SR = 48000
MAX_SEC = 900                 # 15 min tak
BASE_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/"

# Voice packs (ek baar download, phir offline). Sirf commercial-use wale models:
#   Kokoro-82M v1.0 (Apache 2.0) - Hindi + English, sabse saaf awaaz.  Piper ur_PK fasih (MIT) - Urdu.
PACKS = {
    "kokoro": {"dir": "kokoro-int8-multi-lang-v1_0", "mb": 132},
    "urdu":   {"dir": "vits-piper-ur_PK-fasih-medium-int8", "mb": 21},
}
# label -> pack, speaker id, espeak lang, Hindi script chahiye?
VOICES = {
    "Hindi - Female 1 (Alpha)":   {"pack": "kokoro", "sid": 31, "lang": "hi", "hindi": True},
    "Hindi - Female 2 (Beta)":    {"pack": "kokoro", "sid": 32, "lang": "hi", "hindi": True},
    "Hindi - Male 1 (Omega)":     {"pack": "kokoro", "sid": 33, "lang": "hi", "hindi": True},
    "Hindi - Male 2 (Psi)":       {"pack": "kokoro", "sid": 34, "lang": "hi", "hindi": True},
    "English - Female (Heart)":   {"pack": "kokoro", "sid": 3,  "lang": "en-us", "hindi": False},
    "English - Male (Michael)":   {"pack": "kokoro", "sid": 16, "lang": "en-us", "hindi": False},
    "English UK - Female (Emma)": {"pack": "kokoro", "sid": 21, "lang": "en", "hindi": False},
    "English UK - Male (George)": {"pack": "kokoro", "sid": 26, "lang": "en", "hindi": False},
    "Urdu - Male (Fasih)":        {"pack": "urdu",   "sid": 0,  "lang": "",   "hindi": False},
}
DEFAULT_VOICE = "Hindi - Male 1 (Omega)"
SPEEDS = {"Dheere (0.85x)": 0.85, "Ad calm (0.95x)": 0.95, "Normal": 1.0, "Thoda tez (1.1x)": 1.1, "Tez (1.25x)": 1.25}
NOTE = ("Sirf apni awaaz, ya jiski written permission ho, use karo. AI voice over client ko dete waqt batana ki ye AI generated hai "
        "(India IT Rules 2026 AI labelling).")


# ---------------------------------------------------------------- folders
def out_dir():
    try:
        import library as LIB
        base = os.path.dirname(LIB.SDIR) if os.path.isdir(os.path.dirname(LIB.SDIR)) else LIB.desktop_dir()
    except Exception:
        base = os.path.join(HERE, "outputs")
    d = os.path.join(base, "AK VOICEOVERS")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        d = os.path.join(HERE, "outputs", "voiceover"); os.makedirs(d, exist_ok=True)
    return d


# ---------------------------------------------------------------- models
def _pdir(pack):
    return os.path.join(VO_MODELS, PACKS[pack]["dir"])


def pack_files(pack):
    d = _pdir(pack)
    if not os.path.isdir(d):
        return None
    tok, data = os.path.join(d, "tokens.txt"), os.path.join(d, "espeak-ng-data")
    if not (os.path.isfile(tok) and os.path.isdir(data)):
        return None
    if pack == "kokoro":
        f = {"engine": "kokoro", "model": os.path.join(d, "model.int8.onnx"), "voices": os.path.join(d, "voices.bin"),
             "tokens": tok, "data_dir": data, "dict_dir": os.path.join(d, "dict"),
             "lexicon_en": os.path.join(d, "lexicon-us-en.txt"), "lexicon_gb": os.path.join(d, "lexicon-gb-en.txt")}
        return f if all(os.path.exists(f[k]) for k in ("model", "voices", "lexicon_en")) else None
    onnx = next((os.path.join(d, x) for x in sorted(os.listdir(d)) if x.endswith(".onnx")), None)
    return {"engine": "vits", "model": onnx, "tokens": tok, "data_dir": data} if onnx else None


def model_files(label):
    v = VOICES[label]
    f = pack_files(v["pack"])
    return dict(f, sid=v["sid"], lang=v["lang"]) if f else None


def is_ready(label):
    return model_files(label) is not None


def pack_mb(label):
    return PACKS[VOICES[label]["pack"]]["mb"]


def download_pack(pack, log=print):
    """Voice pack download + extract. Ek baar, phir offline."""
    if pack_files(pack):
        return True
    os.makedirs(VO_MODELS, exist_ok=True)
    name = PACKS[pack]["dir"]
    url, part = BASE_URL + name + ".tar.bz2", os.path.join(VO_MODELS, name + ".tar.bz2.part")
    log(f"Download: {name} (~{PACKS[pack]['mb']} MB)")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "AK-Music-Studio"}), timeout=60) as r, open(part, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    tmp = os.path.join(VO_MODELS, name + ".__x")
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    with tarfile.open(part, "r:bz2") as t:
        try:
            t.extractall(tmp, filter="data")
        except TypeError:
            t.extractall(tmp)
    src = os.path.join(tmp, name) if os.path.isdir(os.path.join(tmp, name)) else tmp
    shutil.rmtree(_pdir(pack), ignore_errors=True)
    shutil.move(src, _pdir(pack))
    shutil.rmtree(tmp, ignore_errors=True)
    os.remove(part)
    return bool(pack_files(pack))


def download(label, log=print):
    return download_pack(VOICES[label]["pack"], log)


# ---------------------------------------------------------------- script -> lines
PAUSE_RE = re.compile(r"\[\s*(?:pause|ruko|break)\s*([0-9]*\.?[0-9]+)?\s*(?:s|sec)?\s*\]", re.I)


_EN = None
# Hinglish shabd jo English list mein bhi hain - Hindi line mein ye Hindi maane jaate hain
AMBIG = set("""ka ki ke ko se me mein main par pe the tha thi ya na to do teen tab ab ye ho log lo de le man tan hi hai bhi
jab sab bas pal rang dil din jaan sun mat aa ja kar ban mere chal""".split())
EN_BEFORE = {"the", "to", "do", "me", "main", "man", "hi", "on", "for", "a"}


def _en_words():
    global _EN
    if _EN is None:
        try:
            with open(os.path.join(HERE, "assets", "en_words.txt"), encoding="utf-8") as f:
                _EN = {l.strip().lower() for l in f if l.strip()}
        except OSError:
            _EN = set()
    return _EN


def hinglish_to_deva(line):
    """Roman Hinglish -> Devanagari, par English shabd (offer, call, sale, brand naam) English hi rehte hain.
    Test (Nov 2026): Hindi voice Devanagari + English shabd Latin mein = sabse saaf uchchaaran."""
    import lyrics_prep as LP
    en = _en_words()
    words = re.findall(r"[A-Za-z']+", line)
    hin_known = sum(1 for w in words if w.lower() in LP.WORDS or w.lower() in AMBIG)
    english_line = len(words) >= 3 and sum(1 for w in words if w.lower() in en and w.lower() not in AMBIG) > 0.6 * len(words)

    toks = [(m.start(), m.group(0).lower()) for m in re.finditer(r"[A-Za-z']+", line)]
    nxt = {toks[i][0]: toks[i + 1][1] for i in range(len(toks) - 1)}

    def en_only(w):
        return w in en and w not in AMBIG and w not in LP.WORDS

    def conv(m):
        w = m.group(0); lw = w.lower()
        if len(w) >= 2 and w.isupper():                 # AK, BMW, SALE -> waise hi (letters bole jaate hain)
            return w
        if lw in EN_BEFORE and en_only(nxt.get(m.start(), "")):   # "the best", "to buy" -> English
            return w
        if lw in AMBIG and not english_line:
            return LP.roman_to_deva(lw)
        if lw in LP.WORDS:
            return LP.WORDS[lw]
        if lw in en:
            return w
        if english_line and hin_known == 0:
            return w
        return LP.roman_to_deva(lw)
    return re.sub(r"[A-Za-z']+", conv, line)


# ---------------------------------------------------------------- Ad / commercial script mode
# Client ka ad script jaisa aata hai waise hi paste karo: "quotes", ... , section heading (PILLOW), 'tagline'.
AD_STYLES = {
    # naam: speed, music_db, duck_db, intro, tail, fade
    "Normal (apni setting)": None,
    "Ad - Premium / Calm":   {"speed": "Ad calm (0.95x)",  "music_db": -18, "duck_db": 12, "intro": 1.5, "tail": 3.0, "fade": 2.5},
    "Ad - Energetic / Sale": {"speed": "Thoda tez (1.1x)", "music_db": -12, "duck_db": 8,  "intro": 1.0, "tail": 2.0, "fade": 1.5},
    "Ad - Emotional / Story":{"speed": "Dheere (0.85x)",   "music_db": -16, "duck_db": 10, "intro": 2.5, "tail": 4.0, "fade": 3.5},
    "Reel / Short (fast)":   {"speed": "Thoda tez (1.1x)", "music_db": -13, "duck_db": 9,  "intro": 0.5, "tail": 1.5, "fade": 1.0},
}
DEFAULT_AD_STYLE = "Ad - Premium / Calm"
AD_SAMPLE = """“Automatically maintains the optimal sleep temperature of 28 to 32 degrees...”
“Say goodbye to tossing and turning. Up to 48% less sweating, and more of the deep sleep you actually need.”

PILLOW
“You spend twenty minutes perfecting your nighttime skincare only to press your face into a pillow that ruins all that hard work...”
“...But with Spread Homes Moon Pillow you sleep sweat free giving your skin time to heal.”
“Spread Home. ‘Beauty Sleep, Perfected.’ The softest step in your skincare routine.”"""

_HEAD_RE = re.compile(r"^[\W_]*([A-Z0-9][A-Z0-9 &/\-]{0,40})[\W_]*$")


def _is_heading(line):
    """PILLOW, SCENE 2, MATTRESS, [VO], (Music up) - bolne wali line nahi."""
    t = line.strip()
    if re.fullmatch(r"[\(\[].*[\)\]]", t) and not PAUSE_RE.fullmatch(t):     # (Music up) / [SFX]
        return True
    if re.match(r"^(scene|shot|sfx|music|cut to|super|title|cta|visual)\b\s*[:\-\d]", t, re.I):
        return True
    m = _HEAD_RE.match(t)
    return bool(m) and len(m.group(1).split()) <= 3 and not re.search(r"[.!?,]", t)


def ad_clean(text):
    """Ad script ko saaf karo. Returns text jismein heading = section break, ... = chhota pause, quotes hate."""
    out = []
    for raw in (text or "").replace("\r", "").split("\n"):
        line = raw.strip()
        if not line:
            out.append(""); continue
        if _is_heading(line):
            out.append(""); out.append("[pause 0.2]"); out.append(""); continue
        line = re.sub(r"^(?:VO|V\.O\.|Voice ?over|Narrator)\s*[:\-]\s*", "", line, flags=re.I)
        line = line.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
        line = line.replace("\u2026", "...")
        line = re.sub(r'"', " ", line)
        line = re.sub(r"(^|[\s(])'+|'+(?=[\s.,!?;:)]|$)", r"\1", line)        # 'tagline' -> tagline, don't rehta hai
        cont = bool(re.match(r"^\s*\.{2,}", line))
        line = re.sub(r"^\s*\.{2,}\s*", "", line)
        line = re.sub(r"\s*\.{2,}\s*$", ".", line)
        line = re.sub(r"\s*\.{2,}\s*", " [pause 0.4] ", line)
        line = re.sub(r"\s*[\u2014\u2013]\s*", ", ", line)                   # em dash -> chhota ruk
        line = re.sub(r"\s{2,}", " ", line).strip(" ,")
        if not line:
            continue
        out.append(("~" if cont else "") + line)
    return "\n".join(out).strip()


def prepare_script(text, label, to_deva=True, pron_dict="", ad_mode=False):
    """Returns (items, spoken_text). items = [{"text", "gap"}]. Khali line = lamba pause, [pause 2] = 2 sec."""
    import lyrics_prep as LP
    hindi = VOICES.get(label, {}).get("hindi", False)
    pairs = LP.parse_dict(pron_dict or "")
    items, shown = [], []
    if ad_mode:
        text = ad_clean(text)
    paras = re.split(r"\n\s*\n", (text or "").strip())
    for pi, para in enumerate(paras):
        for line in [l.strip() for l in para.split("\n") if l.strip()]:
            if line.startswith("~"):                      # "...But with" = pichli line ka hissa -> kam pause
                line = line[1:]
                if items: items[-1]["gap"] = 0.2
            elif ad_mode and items and items[-1]["gap"] < 0.6:
                items[-1]["gap"] = 0.6                    # har ad line ke baad saans
            # line ke andar [pause N]
            pos = 0
            for m in list(PAUSE_RE.finditer(line)) + [None]:
                seg = line[pos:m.start()] if m else line[pos:]
                seg = seg.strip()
                if seg:
                    s = LP.apply_dict(seg, pairs)
                    if hindi and to_deva:
                        s = LP.apply_dict(hinglish_to_deva(s), pairs)
                    items.append({"text": s, "gap": 0.35}); shown.append(s)
                if m:
                    g = float(m.group(1) or 1.0)
                    if items: items[-1]["gap"] += min(10.0, g)
                    else: items.append({"text": "", "gap": min(10.0, g)})
                    shown.append(f"[pause {g:g}]")
                    pos = m.end()
        if items and pi < len(paras) - 1:
            items[-1]["gap"] += 0.5
            shown.append("")
    return items, "\n".join(shown)


def preview_text(text, label, to_deva, pron_dict, ad_mode=False):
    if not (text or "").strip():
        return ""
    return prepare_script(text, label, to_deva, pron_dict, ad_mode)[1]


# ---------------------------------------------------------------- TTS (alag process)
def synth(items, label, speed=1.0, out_wav=None, timeout=900):
    files = model_files(label)
    if not files:
        raise RuntimeError(f"'{label}' voice model nahi mila. App offline hai - 1_INSTALL.bat ek baar chalao, saari awaazein install ho jayengi.")
    if not any((i.get("text") or "").strip() for i in items):
        raise ValueError("Script khali hai. Kuch likho.")
    out_wav = out_wav or os.path.join(out_dir(), "_tmp_voice.wav")
    req = dict(files, items=items, speed=float(speed), out=out_wav, threads=max(1, min(4, (os.cpu_count() or 2) // 2)))
    r = subprocess.run([sys.executable, os.path.join(HERE, "vo_tts.py")], input=json.dumps(req).encode("utf-8"),
                       capture_output=True, timeout=timeout,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    line = (r.stdout.decode("utf-8", "replace").strip().splitlines() or [""])[-1]
    try:
        res = json.loads(line)
    except Exception:
        res = {"ok": False, "error": (r.stderr.decode("utf-8", "replace")[-600:] or "TTS crash")}
    if not res.get("ok"):
        raise RuntimeError("Awaaz nahi bani: " + str(res.get("error")))
    return out_wav


# ---------------------------------------------------------------- audio io
def load_audio(path, sr=SR, max_sec=MAX_SEC):
    """float32 [2, N] stereo @ sr (mp3 / wav / m4a, PyAV)."""
    import av
    chunks, n = [], 0
    with av.open(path) as c:
        st = next(s for s in c.streams if s.type == "audio")
        rs = av.AudioResampler(format="fltp", layout="stereo", rate=sr)
        for frame in c.decode(st):
            for f in rs.resample(frame):
                a = f.to_ndarray(); chunks.append(a); n += a.shape[1]
            if n >= sr * max_sec:
                break
        for f in rs.resample(None):
            chunks.append(f.to_ndarray())
    if not chunks:
        raise ValueError("Audio decode nahi hua.")
    x = np.concatenate(chunks, axis=1).astype(np.float32)[:, : sr * max_sec]
    if x.shape[0] == 1:
        x = np.repeat(x, 2, axis=0)
    return x[:2]


def write_wav(path, x, sr=SR):
    x = np.atleast_2d(x)
    pcm = (np.clip(x.T, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(pcm.shape[1]); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
    return path


def write_mp3(path, x, sr=SR, kbps=192):
    import av
    x = np.ascontiguousarray(np.clip(x, -1, 1).astype(np.float32))
    with av.open(path, "w", format="mp3") as c:
        st = c.add_stream("libmp3lame" if "libmp3lame" in av.codecs_available else "mp3", rate=sr)
        st.bit_rate = kbps * 1000
        st.layout = "stereo"
        step = 1152 * 8
        for i in range(0, x.shape[1], step):
            fr = av.AudioFrame.from_ndarray(x[:, i:i + step], format="fltp", layout="stereo")
            fr.sample_rate = sr
            for p in st.encode(fr):
                c.mux(p)
        for p in st.encode(None):
            c.mux(p)
    return path


# ---------------------------------------------------------------- DSP
def _db(v):
    return float(10 ** (v / 20.0))


def clean_voice(x, sr=SR, target_rms_db=-18.0):
    """mono-ish voice: 80 Hz high-pass, shuru/aakhir ka sannata trim, level same."""
    from scipy.signal import butter, sosfiltfilt
    m = x.mean(axis=0)
    m = sosfiltfilt(butter(2, 80, "highpass", fs=sr, output="sos"), m).astype(np.float32)
    # trim silence (keep 0.15 s)
    fr = int(sr * 0.02)
    if len(m) > fr * 4:
        c = np.concatenate([[0.0], np.cumsum(m.astype(np.float64) ** 2)])
        e = np.sqrt((c[fr:] - c[:-fr]) / fr + 1e-12)          # moving RMS (lambi file par bhi fast)
        e = np.pad(e, (fr // 2, len(m) - len(e) - fr // 2))
        thr = max(1e-4, e.max() * _db(-45))
        idx = np.where(e > thr)[0]
        if len(idx):
            a, b = max(0, idx[0] - int(0.15 * sr)), min(len(m), idx[-1] + int(0.15 * sr))
            m = m[a:b]
    rms = np.sqrt(np.mean(m ** 2) + 1e-12)
    m = m * (_db(target_rms_db) / rms)
    pk = np.abs(m).max() + 1e-9
    if pk > 0.95:                       # soft limit
        m = np.tanh(m / pk * 1.5) / np.tanh(1.5) * 0.95
    return np.stack([m, m]).astype(np.float32)


def voice_envelope(v, sr=SR, attack=0.12, release=0.6, hold=0.35):
    """0..1: kahan awaaz chal rahi hai (ducking ke liye)."""
    m = np.abs(v).mean(axis=0)
    hop = int(sr * 0.01)
    n = len(m) // hop + 1
    fr = np.array([m[i * hop:(i + 1) * hop].max() if i * hop < len(m) else 0 for i in range(n)])
    thr = max(1e-4, fr.max() * _db(-35))
    on = (fr > thr).astype(np.float32)
    h = int(hold / 0.01)
    if h > 0:
        on = np.convolve(on, np.ones(2 * h + 1), "same") > 0
    on = on.astype(np.float32)
    env, g = np.zeros_like(on), 0.0
    ca, cr = np.exp(-0.01 / attack), np.exp(-0.01 / release)
    for i, t in enumerate(on):
        c = ca if t > g else cr
        g = t + (g - t) * c
        env[i] = g
    return np.interp(np.arange(len(m)) / hop, np.arange(len(env)), env).astype(np.float32)


def mix(voice, music=None, voice_db=0.0, music_db=-14.0, duck_db=10.0, intro=2.0, tail=3.0, fade_out=2.5,
        loop_music=True, sr=SR):
    """voice, music: [2,N] float32 @ sr. Returns [2,N] final."""
    vlen = voice.shape[1]
    if music is None:
        out = np.zeros((2, int(0.2 * sr) + vlen + int(0.3 * sr)), np.float32)
        s = int(0.2 * sr)
        out[:, s:s + vlen] = voice * _db(voice_db)
    else:
        s = int(max(0.0, intro) * sr)
        total = s + vlen + int(max(0.0, tail) * sr)
        mu = music
        if mu.shape[1] < total:
            if loop_music and mu.shape[1] > sr:
                xf = int(0.5 * sr)
                reps = [mu]
                cur = mu.shape[1]
                while cur < total:
                    a = reps[-1]; b = mu.copy()
                    fade = np.linspace(0, 1, xf, dtype=np.float32)
                    a[:, -xf:] = a[:, -xf:] * (1 - fade) + b[:, :xf] * fade
                    reps[-1] = a; reps.append(b[:, xf:]); cur += b.shape[1] - xf
                mu = np.concatenate(reps, axis=1)
            else:
                mu = np.pad(mu, ((0, 0), (0, total - mu.shape[1])))
        mu = mu[:, :total].copy()
        # ducking
        env = np.zeros(total, np.float32)
        env[s:s + vlen] = voice_envelope(voice, sr)
        gain = _db(music_db) * np.power(10.0, (-float(duck_db) * env) / 20.0)
        mu *= gain[None, :]
        fi = min(int(0.3 * sr), total)
        mu[:, :fi] *= np.linspace(0, 1, fi, dtype=np.float32)[None, :]
        fo = min(int(max(0.05, fade_out) * sr), total)
        mu[:, total - fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[None, :]
        out = mu
        out[:, s:s + vlen] += voice * _db(voice_db)
    pk = float(np.abs(out).max() + 1e-9)
    if pk > 0.97:
        out = out * (0.97 / pk)
    return out.astype(np.float32)


# ---------------------------------------------------------------- poora kaam
def _safe(t, n=40):
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", (t or "").strip())
    t = re.sub(r"\s+", " ", t)[:n].strip(" .")
    return t or "Voice Over"


def make(source, script="", label=DEFAULT_VOICE, speed_key="Normal", to_deva=True, pron_dict="", ad_mode=False,
         rec_path=None, music_path=None, voice_db=0.0, music_db=-14.0, duck_db=10.0, intro=2.0, tail=3.0,
         fade_out=2.5, loop_music=True, title="", log=print):
    """source: 'ai' ya 'rec'. Returns dict(mp3, voice_wav, sec, info)."""
    d = out_dir()
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    name = _safe(title or (script.strip().split("\n")[0] if script else "") or "Voice Over")
    base = os.path.join(d, f"{stamp}_{name}")
    if source == "ai":
        if not is_ready(label):
            raise RuntimeError(f"'{label}' voice install nahi hui. App offline hai (koi download nahi karta) - 1_INSTALL.bat ek baar chalao.")
        items, spoken = prepare_script(script, label, to_deva, pron_dict, ad_mode)
        log("AI awaaz ban rahi hai...")
        raw = synth(items, label, SPEEDS.get(speed_key, 1.0), out_wav=base + "_raw.wav")
        v = load_audio(raw)
        os.remove(raw)
    else:
        if not rec_path or not os.path.isfile(rec_path):
            raise ValueError("Recording / audio file do (mic se record ya upload).")
        spoken = script or ""
        v = load_audio(rec_path)
    v = clean_voice(v)
    vw = write_wav(base + "_sirf_awaaz.wav", v)
    mu = None
    if music_path and os.path.isfile(music_path):
        log("Music ke saath mix ho raha hai...")
        mu = load_audio(music_path)
    out = mix(v, mu, voice_db, music_db, duck_db, intro, tail, fade_out, loop_music)
    mp3 = write_mp3(base + ".mp3", out)
    info = {"title": name, "created": stamp, "source": source, "voice": label if source == "ai" else "Recording",
            "speed": speed_key, "ad_mode": bool(ad_mode), "music": os.path.basename(music_path) if mu is not None else "",
            "voice_db": voice_db, "music_db": music_db, "duck_db": duck_db, "intro": intro, "tail": tail,
            "fade_out": fade_out, "sec": round(out.shape[1] / SR, 1), "ai_generated": source == "ai"}
    with open(base + "_script.txt", "w", encoding="utf-8") as f:
        f.write((script or "") + ("\n\n--- bola gaya ---\n" + spoken if spoken and spoken != script else ""))
    with open(base + "_info.json", "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    return {"mp3": mp3, "voice_wav": vw, "sec": info["sec"], "info": info}


def list_made(n=30):
    d = out_dir()
    fs = sorted((f for f in os.listdir(d) if f.lower().endswith(".mp3")), reverse=True)[:n]
    return [os.path.join(d, f) for f in fs]


if __name__ == "__main__":
    # 1_INSTALL.bat:  python voiceover.py --download-all
    if "--download-all" in sys.argv:
        ok = True
        for k in PACKS:
            try:
                download_pack(k)
            except Exception as e:
                ok = False; print("Download fail:", k, e)
        sys.exit(0 if ok else 1)
