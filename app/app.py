# AK SONG GENERATOR
# Offline AI song / jingle / BGM generator.
# Engine: ACE-Step 1.5 (MIT) via acestep.cpp (MIT). Runs on CPU, uses GPU (Vulkan) if available.
import offline_guard  # noqa: F401  -- 100% offline tala, sabse pehle
import os, sys, time, json, re, socket, subprocess, atexit, datetime, email, shutil
from email import policy
import urllib.request, urllib.error
for _k in ("NO_PROXY", "no_proxy"):  # localhost kabhi proxy se nahi (warna Gradio start fail)
    os.environ[_k] = ",".join(x for x in [os.environ.get(_k, ""), "127.0.0.1", "localhost"] if x)
import gradio as gr
import numpy as np
_AKD = os.path.dirname(os.path.abspath(__file__))
import base64 as _b64
_AKLOGO = _b64.b64encode(open(os.path.join(_AKD, "assets", "logo_icon.png"), "rb").read()).decode()
_AKFAV = os.path.join(_AKD, "assets", "favicon.png")
def ak_header(title, sub="by AK MEDIA"):
    return f'''<div style="display:flex;align-items:center;gap:14px;padding:6px 0"><img src="data:image/png;base64,{_AKLOGO}" style="height:64px;border-radius:10px"><div><div style="font-size:26px;font-weight:800;letter-spacing:1px">{title}</div><div style="opacity:.7">{sub}</div></div></div>'''

from styles import VOCAL_STYLES, MUSIC_STYLES, INSTRUMENTS
import advanced as ADV
import melody as MEL
import lyrics_prep as LP
import wordcheck as WC
import drafts as DR
import inspire as INS
import about as AB
import library as LIB
import variety as VAR
import master as MST
import voiceclone as VC
AUTO_MASTER = os.environ.get("AK_NO_MASTER") != "1"   # band karna ho to AK_NO_MASTER=1
import stems as STEMS


HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models")
OUT = os.path.join(HERE, "outputs")
os.makedirs(OUT, exist_ok=True)
ENGINE_PORT = int(os.environ.get("AK_ENGINE_PORT", "7865"))
UI_PORT = int(os.environ.get("AK_UI_PORT", "7864"))
BASE = f"http://127.0.0.1:{ENGINE_PORT}"
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # localhost never via proxy

if os.name == "nt":
    SERVER_EXE = os.path.join(HERE, "engine", "ace-server.exe")
else:
    SERVER_EXE = os.environ.get("ACE_SERVER", os.path.join(HERE, "engine", "ace-server"))

ADAPTERS = os.path.join(HERE, "adapters")
DESI_LORA = "RagaLoRA"            # adapters/RagaLoRA/ (adapter_config.json + adapter_model.safetensors), Apache-2.0
VARIETY = {"on": True, "strength": "Medium"}   # har gaane mein alag sur/taal/tempo/instruments (sirf Auto wale)
DESI = {"on": False, "scale": 0.8}   # "Desi Style" toggle (Create tab)
_ADAPTER_FLAG = {"ok": True}       # purana ace-server --adapters na samjhe to bina iske chalta hai

def desi_available():
    d = os.path.join(ADAPTERS, DESI_LORA)
    return os.path.isfile(os.path.join(d, "adapter_model.safetensors")) and os.path.isfile(os.path.join(d, "adapter_config.json"))

LM_FAST = "acestep-5Hz-lm-0.6B-Q8_0.gguf"
LM_BEST = "acestep-5Hz-lm-1.7B-Q8_0.gguf"
DIT_TURBO = "acestep-v15-turbo-Q8_0.gguf"
DIT_XL = "acestep-v15-xl-turbo-Q8_0.gguf"      # 4B XL: sabse acchi awaaz, graphics card (12 GB+ VRAM) chahiye. 4_XL_DOWNLOAD.bat se aata hai
Q_FAST, Q_BEST, Q_XL = "Fast (jaldi)", "Best (better awaaz, slow)", "XL (sabse best - graphics card chahiye)"

def xl_available():
    return os.path.isfile(os.path.join(MODELS, DIT_XL))

def _is_best(q):
    return str(q or "").startswith(("Best", "XL"))

PRESETS = {
    "Ad Jingle - Happy & Catchy": "upbeat catchy advertising jingle, bright pop, claps, ukulele, glockenspiel, cheerful vocals, memorable hook, positive energy",
    "Skincare / Ayurvedic Ad - Soft & Calm": "soft calm indian ambient, sitar, bansuri flute, gentle tabla, warm pads, soothing female vocals, natural fresh morning feeling",
    "Fashion / Jewellery Ad - Luxury": "luxury elegant fashion advertisement music, deep house groove, silky synths, strings, confident sensual female vocals, premium feel",
    "App / Corporate Ad - Modern": "modern corporate tech advertisement, inspiring electronic pop, clean piano, punchy drums, uplifting build, motivational",
    "Food / Restaurant Ad - Fun": "fun energetic food commercial music, funky bass, brass stabs, bouncy drums, playful vocals, mouth watering vibe",
    "Bollywood Romantic Song": "bollywood romantic ballad, soft piano, acoustic guitar, lush strings, tabla, emotional male and female duet vocals, melodious",
    "Sad Emotional Song": "sad emotional hindi ballad, slow tempo, piano, cello, soft strings, heartfelt breathy male vocals, melancholic",
    "Soft Romantic Bollywood Male (style)": "soft romantic bollywood ballad, intimate breathy tender male vocals with gentle falsetto, emotional high notes, acoustic guitar, piano, soft strings, tabla, heartfelt and melodious",
    "Pop R&B Male (style)": "modern western pop r&b, smooth airy male vocals with falsetto runs, light auto-tune polish, groovy bass, crisp finger snaps, tropical house pads, catchy radio hook",
    "Sufi / Devotional": "sufi devotional qawwali style, harmonium, dholak, handclaps, soulful powerful male vocals, spiritual",
    "Wedding / Dance Party": "high energy punjabi bhangra wedding dance song, dhol, tumbi, heavy bass, festive group vocals, party",
    "Thriller / Suspense BGM": "dark suspense thriller film score, pulsing low synths, ticking percussion, tense strings, cinematic, no vocals",
    "Action BGM": "epic action film score, big cinematic drums, aggressive brass, fast strings, intense trailer music, no vocals",
    "Horror BGM": "horror film background score, eerie drones, dissonant strings, creepy whispers texture, sudden hits, dark ambient",
    "Emotional Film BGM": "emotional cinematic film score, gentle piano, warm strings, slow build, hopeful and touching, no vocals",
    "Lo-fi Reel BGM": "lofi hip hop chill beat, dusty drums, warm rhodes piano, vinyl crackle, relaxed, instagram reel background",
    "Custom (khud likho)": "",
}
LANGS = {"Hindi": "hi", "English": "en", "Punjabi": "pa", "Marathi": "hi", "Urdu": "ur",
         "Tamil": "ta", "Telugu": "te", "Bengali": "bn", "Auto (AI khud chune)": ""}
DUR = {"Auto (lyrics ke hisaab se)": 0, "15 sec (Reel / Ad)": 15, "30 sec (Ad)": 30, "60 sec": 60, "2 min": 120, "3 min (full song)": 180}
# v11: gaana adhoora na rahe - lambi lyrics ke liye length 5 min tak badhti hai, aur aakhir mein outro ke liye jagah
MAX_SONG = 300      # sec (engine 10 min tak le leta hai; CPU time ke liye 5 min cap)
END_ROOM = 15       # sec: aakhri line ke baad outro / narm ending ki jagah

AB.PRESETS, AB.LANGS, AB.DUR = PRESETS, LANGS, DUR
_proc = None

def _port_open(p):
    try:
        with socket.create_connection(("127.0.0.1", p), timeout=0.5):
            return True
    except OSError:
        return False

def start_engine():
    global _proc
    if _port_open(ENGINE_PORT):
        return
    if not os.path.exists(SERVER_EXE):
        print("ENGINE MISSING:", SERVER_EXE); return
    env = os.environ.copy()
    if os.name == "nt":
        env["PATH"] = os.path.join(HERE, "engine") + os.pathsep + env.get("PATH", "")
    log = open(os.path.join(HERE, "engine_log.txt"), "w", encoding="utf-8", errors="ignore")
    flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
    args = [SERVER_EXE, "--models", MODELS, "--host", "127.0.0.1",
            "--port", str(ENGINE_PORT), "--max-batch", "1",
            "--vae-chunk", "256", "--vae-overlap", "32"]
    use_ad = _ADAPTER_FLAG["ok"] and os.path.isdir(ADAPTERS)
    if use_ad:
        args += ["--adapters", ADAPTERS]
    _proc = subprocess.Popen(args, stdout=log, stderr=log, cwd=HERE, env=env, creationflags=flags)
    for _ in range(120):
        if _port_open(ENGINE_PORT):
            return
        if use_ad and _proc.poll() is not None:
            # engine turant band: shayad purana ace-server --adapters nahi jaanta. Bina adapters dobara.
            print("Engine --adapters ke saath start nahi hua - bina Desi Style ke dobara start.")
            _ADAPTER_FLAG["ok"] = False
            log.close()
            return start_engine()
        time.sleep(0.5)

@atexit.register
def _stop():
    if _proc and _proc.poll() is None:
        _proc.terminate()

def _post(path, obj):
    data = json.dumps(obj).encode("utf-8")
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    with _OPENER.open(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

def _post_multipart(path, obj, ref_path):
    import uuid
    b = "----AKMedia" + uuid.uuid4().hex
    parts = []
    parts.append((f'--{b}\r\nContent-Disposition: form-data; name="request"\r\n'
                  f'Content-Type: application/json\r\n\r\n').encode() + json.dumps(obj).encode("utf-8") + b"\r\n")
    ext = os.path.splitext(ref_path)[1].lower() or ".wav"
    ct = "audio/mpeg" if ext == ".mp3" else "audio/wav"
    with open(ref_path, "rb") as f:
        data = f.read()
    parts.append((f'--{b}\r\nContent-Disposition: form-data; name="ref_audio"; filename="ref{ext}"\r\n'
                  f'Content-Type: {ct}\r\n\r\n').encode() + data + b"\r\n")
    body = b"".join(parts) + f"--{b}--\r\n".encode()
    req = urllib.request.Request(BASE + path, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    with _OPENER.open(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))

def _post_parts(path, parts, timeout=120):
    """parts: [(name, filename|None, content_type, bytes)]"""
    import uuid
    b = "----AKMedia" + uuid.uuid4().hex
    body = b""
    for name, fn, ct, data in parts:
        disp = f'form-data; name="{name}"' + (f'; filename="{fn}"' if fn else "")
        body += f"--{b}\r\nContent-Disposition: {disp}\r\nContent-Type: {ct}\r\n\r\n".encode() + data + b"\r\n"
    body += f"--{b}--\r\n".encode()
    req = urllib.request.Request(BASE + path, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    with _OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


_SIL_LAT = None


def vae_encode(wav_bytes, progress, label):
    jid = _post_parts("/vae", [("audio", "a.wav", "audio/wav", wav_bytes)])["id"]
    _wait(jid, label, progress, 0.01, 0.02)
    _, body = _get(f"/job?id={jid}&result=1")
    import numpy as np
    return np.frombuffer(body, dtype="<f4").reshape(-1, 64)


def inspire_latents(ref, strength, progress):
    """vocal-hataya reference -> VAE latents -> silence ki taraf blend (strength)."""
    global _SIL_LAT
    import numpy as np
    if _SIL_LAT is None:
        _SIL_LAT = vae_encode(INS.wav_bytes(np.zeros((2, 48000 * 2), np.float32)), progress, "Vibe reference (silence)").mean(0)
    lat = vae_encode(INS.wav_bytes(ref), progress, "Vibe reference taiyaar")
    return INS.blend_latents(lat, _SIL_LAT, INS.STRENGTH.get(strength, INS.STRENGTH["Halka"])).tobytes()


def _get(path):
    with _OPENER.open(BASE + path, timeout=600) as r:
        return r.headers.get("Content-Type", ""), r.read()

def pick_model(kind, want):
    try:
        _, b = _get("/props")
        names = [n for n in json.loads(b.decode("utf-8"))["models"].get(kind, [])]
        if want in names or not names:
            return want if want in names else ""
        if kind == "lm" and want == LM_BEST and LM_FAST in names:
            return LM_FAST
        return names[0]
    except Exception:
        return ""

class EngineDown(RuntimeError):
    pass


HANG = {"sec": 3600}   # ek engine step isse zyada chale to "hang" maana jaata hai (generate isse length ke hisaab se badhata hai)


def _wait(job_id, label, progress, p0, p1):
    """Engine job ka intezaar + watchdog: engine process mar gaya / port band / bahut der atka -> EngineDown (job retry hoti hai)."""
    t0 = time.time(); bad = 0
    while True:
        if _proc is not None and _proc.poll() is not None:
            raise EngineDown(f"{label}: engine band ho gaya (crash). engine_log.txt dekho.")
        try:
            _, body = _get(f"/job?id={job_id}")
            st = json.loads(body.decode("utf-8")).get("status"); bad = 0
        except Exception as e:
            bad += 1
            if bad >= 5:
                raise EngineDown(f"{label}: engine jawab nahi de raha ({e}).")
            time.sleep(2); continue
        if st == "done":
            return
        if st in ("failed", "cancelled"):
            raise RuntimeError(f"{label} fail ho gaya. engine_log.txt dekho.")
        el = int(time.time() - t0)
        if el > HANG["sec"]:
            try: _OPENER.open(urllib.request.Request(BASE + f"/job?id={job_id}&cancel=1", data=b"", method="POST"), timeout=10)
            except Exception: pass
            raise EngineDown(f"{label}: {el // 60} minute se atka hua (hang).")
        progress(min(p1, p0 + (p1 - p0) * (1 - 1 / (1 + el / 60))), desc=f"{label}... {el}s")
        time.sleep(1.5)


def restart_engine():
    """Watchdog: ace-server (aur koi bacha ace-lm) band karke dobara start."""
    global _proc
    if _proc is not None and _proc.poll() is None:
        _proc.terminate()
        try: _proc.wait(10)
        except Exception: _proc.kill()
    _proc = None
    if os.name == "nt":
        for exe in ("ace-server.exe", "ace-lm.exe", "ace-synth.exe"):
            subprocess.run(["taskkill", "/F", "/IM", exe], capture_output=True, creationflags=0x08000000)
    for _ in range(20):
        if not _port_open(ENGINE_PORT): break
        time.sleep(0.5)
    start_engine()

def _parse_multipart(ctype, body):
    msg = email.message_from_bytes(b"Content-Type: " + ctype.encode() + b"\r\n\r\n" + body, policy=policy.HTTP)
    audios = []
    for part in msg.iter_parts():
        ct = part.get_content_type()
        if ct.startswith("audio/"):
            audios.append((ct, part.get_payload(decode=True)))
    return audios

def _caption(preset, custom, instrumental, vstyles, mstyles, instr):
    vstyles = (vstyles or [])[:4]; mstyles = (mstyles or [])[:4]
    bits = [PRESETS.get(preset, "")]
    if mstyles:
        bits.append("fusion of " + " and ".join(MUSIC_STYLES[m] for m in mstyles))
    if instr:
        bits.append("featuring " + ", ".join(instr[:10]))
    if vstyles and not instrumental:
        if len(vstyles) == 1:
            bits.append(VOCAL_STYLES[vstyles[0]])
        else:
            bits.append("vocals blending " + "; ".join(VOCAL_STYLES[v] for v in vstyles) + "; different sections sung in different styles")
    if custom and custom.strip():
        bits.append(clean_style(custom))
    return bits


def clean_style(s):
    """v9: Style box ka lamba sentence -> chhote tags. Saal / number / anjaan shabd AI ko pop-lofi default par dhakel dete hain."""
    t = (s or "").replace("\n", ", ")
    t = re.sub(r"\b(19|20)\d\d\b", "", t)                                  # 2027
    t = re.sub(r"\b(raag|raga|rag)\s+[A-Za-z]+\b", "indian classical raga melody", t, flags=re.I)
    t = re.sub(r"\bgamak[a]?s?\b", "classical vocal ornaments", t, flags=re.I)
    t = re.sub(r"\b(immortal|legendary|masterpiece|viral|best ever|award winning|hit)\b", "", t, flags=re.I)
    t = re.sub(r"\b(i want|make|create|a song|song that|which|please|should|like)\b", ",", t, flags=re.I)
    t = re.sub(r"[.;|/]+", ",", t); t = re.sub(r"\d+", "", t)
    t = re.sub(r"\s+(with|in|having|featuring)\s+", ", ", t, flags=re.I)
    parts = [re.sub(r"\s+", " ", x).strip(" -") for x in t.split(",")]
    seen, out = set(), []
    for x in parts:
        x = " ".join(x.split()[:6])
        if x and x.lower() not in seen:
            seen.add(x.lower()); out.append(x.lower())
    return ", ".join(out[:14])


ACOUSTIC_RE = re.compile(r"orchestra|classical|ghazal|ballad|bhajan|sufi|acoustic|qawwali|thumri|devotional|unplugged|strings", re.I)
POPBEAT_NEG = "lofi, trap beat, finger snaps, 808 bass, edm, electronic drums, drum machine"


def final_lyrics(lyrics, to_deva, pron_dict, preview, preview_src):
    """Engine ko kya bhejna hai. Preview tab use hota hai jab wo isi lyrics se bana ho (user ke edit ke saath)."""
    if not (lyrics or "").strip():
        return "", ""
    key = LP.normalize(lyrics) + "|" + str(bool(to_deva)) + "|" + (pron_dict or "")
    if (preview or "").strip() and preview_src == key:
        return LP.apply_dict(LP.normalize(LP.clean_lyrics(preview)[0]), LP.parse_dict(pron_dict)), ""
    note = "Preview purana tha (lyrics badli thi), naya bana ke use kiya." if (preview or "").strip() else ""
    return LP.prepare(lyrics, to_deva, pron_dict), note


def make_preview(lyrics, to_deva, pron_dict):
    if not (lyrics or "").strip():
        return "", "", "Pehle lyrics likho."
    key = LP.normalize(lyrics) + "|" + str(bool(to_deva)) + "|" + (pron_dict or "")
    p = LP.prepare(lyrics, to_deva, pron_dict)
    return p, key, lyrics_hint(p)


def lyrics_hint(text, bpm=0):
    syl, need = LP.suggest_duration(text, bpm)
    if not syl:
        return ""
    msg = f"Lyrics: {len(LP.sung_words(text))} shabd, ~{syl} syllables -> kam se kam **{need} sec** chahiye (warna shabd chhoot sakte hain)."
    if LP.is_roman_hindi(text):
        msg += " Roman Hinglish mili - 'Hindi script mein badlo' ON rakho, uchchaaran behtar aata hai."
    return msg


def _silent_gaps(path, min_sec=4, thr_db=-45.0):
    """Gaane ke beech (pehle/aakhri 8 sec chhod ke) min_sec+ ka sannata. [(start, end)] seconds."""
    import numpy as np
    x = INS.load_audio(path)
    m = x.mean(0); sr = 48000; n = len(m) // sr
    if n < 20: return []
    db = np.array([20 * np.log10(np.sqrt(np.mean(m[i*sr:(i+1)*sr] ** 2)) + 1e-9) for i in range(n)])
    out, st = [], None
    for i in range(8, n - 8):
        if db[i] < thr_db:
            st = i if st is None else st
        else:
            if st is not None and i - st >= min_sec: out.append((st, i))
            st = None
    if st is not None and (n - 8) - st >= min_sec: out.append((st, n - 8))
    return out


def _sidk(sid):
    import hashlib
    return hashlib.md5(str(sid).encode("utf-8")).hexdigest()[:12]


def _uniq_out(name, ext):
    """outputs folder mein sirf gaane ke naam se file; naam pehle se ho to 'naam (2)'."""
    base = LIB.safe_name(name, 60) or "Mera gaana"
    p, i = os.path.join(OUT, base + ext), 2
    while os.path.exists(p) or os.path.exists(os.path.splitext(p)[0] + ".wav"):
        p = os.path.join(OUT, f"{base} ({i}){ext}"); i += 1
    return p


def generate_raw(preset, custom, lang, instrumental, lyrics, duration, quality, variations, vstyles=None, mstyles=None, instr=None, ref_voice=None, consent=False,
             mode='Auto', sa='', scale='', raag='', taal='', tempo='', bpm_num=0, moods=None, prods=None, tags_text='', negative='', seed=-1, creativity=0.85, enrich=False,
             exact=True, to_deva=True, pron_dict='', preview='', preview_src='', auto_len=True, word_check=True, best_take=False, takes=2,
             insp_strength='Halka', insp=None, control='Balanced', sur_text='', dhun_sheet='', dhun_strength='Medium', progress=gr.Progress(), _ckpt=None, _save=None):
    ckpt = {} if _ckpt is None else _ckpt          # job checkpoint (jobs.json): poore steps dobara nahi chalte
    save_ck = _save or (lambda: None)
    _l = locals()
    about_now = AB.serialize({k: _l[k] for k in AB.KEYS})   # Meri Songs ke liye: is gaane ki saari settings
    start_engine()
    if not _port_open(ENGINE_PORT):
        raise EngineDown("Engine start nahi hua (engine_log.txt dekho) - restart karke dobara koshish.")
    bits = _caption(preset, custom, instrumental, vstyles, mstyles, instr)
    manual = str(mode).startswith("Manual")
    notes = []
    import random as _rnd
    seed_ok = seed is not None and str(seed).strip() not in ("", "None") and int(seed) >= 0   # v12: Dhun number ab har mode mein
    var_seed = ckpt.setdefault("var_seed", int(seed) if seed_ok else _rnd.randint(1, 2 ** 31 - 2))
    ctl = ADV.CONTROL.get(control or ADV.CONTROL_DEFAULT, ADV.CONTROL[ADV.CONTROL_DEFAULT])
    if sur_text and str(sur_text).strip():                     # v13: Sur-Taal box (sirf Auto wale khane bharta hai)
        _c, _said = ADV.sur_text_to_controls(sur_text, sa, scale, raag, taal, tempo, bpm_num, only_auto=True)
        sa, scale, raag, taal, tempo, bpm_num = _c["sa"], _c["scale"], _c["raag"], _c["taal"], _c["tempo"], _c["bpm"]
        if _said: notes.append("Sur-Taal box se samjha: " + ", ".join(_said) + ".")
    if (not raag or raag == "Koi nahi"):                       # v12: style box mein "raag yaman" likha to raag box khud
        r_t = ADV.raag_from_text(custom)
        if r_t:
            raag = r_t; notes.append(f"Description mein raag mila - Raag: {r_t.split(' (')[0]} laga diya.")
    # Sur / Scale / Raag / Taal / Speed ab hamesha (main screen par); tags sirf Manual mein
    xb, adv = ADV.build(sa, scale, raag, taal, tempo, bpm_num,
                        moods if manual else None, prods if manual else None, tags_text if manual else "", seed=var_seed)
    notes += ADV.build.notes
    if raag and raag != "Koi nahi" and not DESI["on"] and desi_available() and not str(quality).startswith("XL"):
        notes.append("Tip: raag ke liye 'Desi Style' ON karo - asli Indian classical rang zyada aata hai.")
    bits += xb
    caption = ", ".join(b for b in bits if b).strip(", ")
    if raag and raag != "Koi nahi":       # raag ka naam aa gaya - style box wala aam 'raga melody' hatao (dohraav)
        caption = re.sub(r"(^|, )indian classical raga melody(?=,|$)", "", caption).strip(", ")
    if not caption:   # sab khali: AI khud default description leta hai
        caption = VAR.fallback_caption(lang, instrumental, var_seed) if VARIETY["on"] else fallback_caption(lang, instrumental, lyrics)
        notes.append("Description khali tha - Auto: '" + caption + "'.")
    var_on = VARIETY["on"] and ctl["variety"]
    sheet = MEL.parse_sheet(dhun_sheet) if (dhun_sheet or "").strip() else None     # v14: Dhun sheet
    mel_on = bool(sheet and MEL.has_melody(sheet))
    if sheet:
        var_on = False                   # sheet di hai: AI apni taraf se sur / speed nahi badlega
        if sheet["root"] is not None and not ADV.SA.get(sa, "") and not ADV.SCALE.get(scale, "") and (not raag or raag == "Koi nahi"):
            adv["keyscale"] = MEL.key_name(sheet)
        if sheet["bpm"] and not ADV.TEMPO.get(tempo, 0): adv["bpm"] = sheet["bpm"]
        if sheet["beats"] in (2, 3, 4, 6) and not ADV.TAAL.get(taal, ("", ""))[0]: adv["timesignature"] = str(sheet["beats"])
        if sheet["prog"]: caption += ", chord progression " + " ".join(sheet["prog"])
        notes.append("Dhun sheet se samjha: " + " | ".join(sheet["said"]) + ("." if mel_on else " (sur wali line nahi mili - sirf scale/BPM lage)."))
    if var_on:
        caption, adv, vnote = VAR.apply(caption, adv, var_seed, bool(instrumental or ref_voice), ctl.get("strength") or VARIETY["strength"])
        notes.append(vnote)
    elif VARIETY["on"]:
        notes.append("Strict: AI ne apni taraf se koi saaz / awaaz / badlaav nahi joda - sirf aapka likha.")
    if not instrumental and not (lyrics or "").strip() and not re.search(r"vocal|singer|sung|song with", caption, re.I):
        # Lyrics khali + vocals ka zikr nahi: AI kabhi sirf music bana deta tha. Ab saaf bolte hain ki gaana chahiye.
        caption += f", a full song with clear lead vocals singing {lang if lang else 'Hindi'} lyrics"
        notes.append("Lyrics khali the - AI khud lyrics likh ke gaayega.")
    sung = ""
    if not instrumental and (lyrics or "").strip():
        sung, n = final_lyrics(lyrics, to_deva, pron_dict, preview, preview_src)
        if n: notes.append(n)
        notes += LP.clean_lyrics(lyrics)[1]
    # ---- length: lyrics ke hisaab se
    syl, need = LP.suggest_duration(sung, adv.get("bpm", 0)) if sung else (0, 0)
    full = int(need + END_ROOM) if need else 0     # v11: lyrics + ending ki jagah
    if str(duration).startswith("Auto"):
        dur = float(min(MAX_SONG, max(15, full or 30)))
        if need: notes.append(f"Length auto: {int(dur)} sec ({syl} syllables + ending ke liye).")
    else:
        dur = float(DUR.get(duration, 30))
        if full and full > dur:
            if auto_len:
                notes.append(f"Length {int(dur)} -> {min(MAX_SONG, full)} sec badhayi taaki gaana poora bane (koi line na kate).")
                dur = float(min(MAX_SONG, full))
            else:
                notes.append(f"DHYAN: lyrics ke liye ~{full} sec chahiye, aapne {int(dur)} sec rakha - gaana beech mein kat sakta hai.")
    if full and full > MAX_SONG:
        notes.append(f"DHYAN: lyrics bahut lambi hai (~{full} sec chahiye, max {MAX_SONG} sec) - aakhri lines chhoot sakti hain. "
                     "Kuch line kam karo, ya baad mein Song Edit > Extend se baaki lines jodo.")
    guide_wav = None
    if mel_on:                            # v14: sheet ki dhun bajao -> engine usi par gaana banata hai
        gy, gdur, _marks = MEL.build_guide(sheet, sung or lyrics, MAX_SONG, adv.get("bpm"), int(adv.get("timesignature") or 0) or None)
        dur = float(min(MAX_SONG, max(20, gdur)))
        gd = ckpt.get("_dir") or os.path.join(OUT, "_edit_tmp")
        os.makedirs(gd, exist_ok=True)
        guide_wav = os.path.join(gd, "dhun_guide.wav")
        with open(guide_wav, "wb") as f:
            f.write(INS.wav_bytes(gy))
        notes.append(f"Dhun sheet: {int(dur)} sec ki guide dhun bani (har lyric line ~2 bar). AI usi dhun par gaayega - Dhun pakki: {dhun_strength}.")
    if sung and need and dur >= 120 and not mel_on:      # v9: lyrics chhoti to music break - end mein loop nahi
        sung, fn_ = LP.fill_structure(sung, need + END_ROOM, dur)
        if fn_: notes.append(fn_)
    n_out = max(1, min(3, int(variations or 1)))   # default 1; Suno jaisa 2 bhi chun sakte ho (CPU par time double)
    best_take = False
    if best_take and sung:
        n_out = max(n_out, int(takes))
    req = {
        "caption": caption,
        "duration": dur,
        "lm_model": pick_model("lm", LM_BEST if _is_best(quality) else LM_FAST),
        "synth_model": pick_model("dit", DIT_XL if (str(quality).startswith("XL") and xl_available()) else DIT_TURBO),
        "lm_mode": "generate",
        "output_format": "mp3",
        "mp3_bitrate": 192,
        "shift": 3.0,          # turbo ke liye recommended: saaf structure, clear timbre
    }
    if not instrumental and "upfront" not in caption:
        req["caption"] += ", polished modern studio mix, crisp clear upfront lead vocals"
    if instrumental:
        req["lyrics"] = "[Instrumental]"
    elif sung:
        req["lyrics"] = sung
    if LANGS.get(lang):
        req["vocal_language"] = LANGS[lang]
    req.update(adv)
    temp = float(creativity) if manual else (0.95 if var_on else 0.85)
    if ctl["temp"] is not None and not manual: temp = ctl["temp"]
    if manual:
        req["use_cot_caption"] = bool(enrich)
    if seed_ok: req["seed"] = int(seed)
    if ctl["temp"] is not None and ctl["temp"] < 0.7:
        req["use_cot_caption"] = False          # Strict: AI aapka description khud nahi badlega
    exact_on = bool(exact and sung)
    if exact_on:
        # Exact lyrics: AI na lyrics likhega na caption badlega, kam randomness
        req["use_cot_caption"] = False
        temp = min(temp, 0.85 if var_on else 0.7)   # lyrics to waise bhi fix hain; thodi zyada aazadi = alag dhun
    req["lm_temperature"] = temp
    neg = [clean_style(negative)] if (negative and negative.strip()) else []   # v9: Negative box ab hamesha (main screen)
    if ACOUSTIC_RE.search(req["caption"]) and not re.search(r"lofi|lo-fi|trap|edm|hip hop|club|dance|rap", req["caption"], re.I):
        neg.append(POPBEAT_NEG)      # v9: orchestral/classical maanga to pop-lofi snap beat mat aane do
    if neg: req["lm_negative_prompt"] = ", ".join(neg)
    if ref_voice:
        if not consent:
            raise gr.Error("Custom voice ke liye confirm karo ki ye aapki awaaz hai ya singer ki permission hai.")
        if os.path.splitext(ref_voice)[1].lower() not in (".wav", ".mp3"):
            raise gr.Error("Custom voice file WAV ya MP3 honi chahiye.")
    HANG["sec"] = max(3600, int(dur * 40))
    insp_lat = None
    if isinstance(insp, dict) and insp.get("ref") is None and insp.get("ref_npy") and os.path.isfile(insp["ref_npy"]):
        import numpy as np
        insp = dict(insp, ref=np.load(insp["ref_npy"]))
    if ckpt.get("insp_lat") and os.path.isfile(ckpt["insp_lat"]):
        insp_lat = open(ckpt["insp_lat"], "rb").read()
        notes.append(f"Inspire: vibe reference ON ({insp_strength}).")
    elif isinstance(insp, dict) and insp.get("ref") is not None:
        if ref_voice:
            notes.append("Inspire: Custom Voice di hai, isliye vibe reference engine ko nahi bheja (sirf analysed tags lage).")
        else:
            progress(0.01, desc="Inspire: vibe reference bana raha hai")
            try:
                insp_lat = inspire_latents(insp["ref"], insp_strength, progress)
                if ckpt.get("_dir"):
                    ckpt["insp_lat"] = os.path.join(ckpt["_dir"], "insp.vae")
                    open(ckpt["insp_lat"], "wb").write(insp_lat); save_ck()
                notes.append(f"Inspire: vibe reference ON ({insp_strength}) - sirf overall sound/tone, dhun/lyrics/awaaz copy nahi.")
            except Exception as e:
                notes.append(f"Inspire: vibe reference fail ({e}) - sirf tags se banaya.")
    elif isinstance(insp, dict):
        notes.append("Inspire: sirf analysed tags lage (vibe reference nahi bana).")
    import random
    base_seed = ckpt.setdefault("base_seed", int(req["seed"]) if "seed" in req else random.randint(1, 2 ** 31 - 2))
    req["lm_batch_size"] = 1   # engine --max-batch 1: har take alag-alag banta hai (RAM kam lagti hai)
    stamp = ckpt.setdefault("stamp", datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    ck_t = ckpt.setdefault("takes", {})
    tag = re.sub(r"[^A-Za-z0-9]+", "_", preset.split(" - ")[0]).strip("_")
    song_nm = ckpt.setdefault("song_nm", LIB.song_title(lyrics, preset, custom))
    end = 0.85 if (word_check and sung) else 0.97
    takes_l = []
    for ti in range(n_out):
        lo = 0.02 + (end - 0.02) * ti / n_out; hi = 0.02 + (end - 0.02) * (ti + 1) / n_out
        mid = lo + (hi - lo) * 0.4
        tl = f"Take {ti+1}/{n_out} - " if n_out > 1 else ""
        r1 = dict(req); r1["seed"] = base_seed + ti * 7919   # har take alag seed
        c = ck_t.get(str(ti)) or {}
        if c.get("file") and os.path.isfile(c["file"]):          # ye take pehle hi poora ban chuka (resume)
            takes_l.append({"file": c["file"], "p": c["p"], "score": None, "html": ""})
            continue
        if mel_on and not c.get("p"):                             # v14: dhun user ki - AI ka melody plan nahi chahiye
            pm = {k: v for k, v in r1.items() if not k.startswith("lm_") and k not in ("use_cot_caption",)}
            if sung: pm["lyrics"] = sung
            ck_t[str(ti)] = {"p": pm}; save_ck(); c = ck_t[str(ti)]
        if c.get("p"):                                            # Step 1 ho chuka tha: sirf Step 2 dobara
            planned = [c["p"]]
            progress(mid, desc=tl + "Step 1 pehle ho chuka - jahan ruka tha us step (Step 2) se dobara")
        else:
            progress(lo, desc=tl + "AI gaana plan kar raha hai (structure + melody)")
            jid = _post("/lm", r1)["id"]
            _wait(jid, tl + "Step 1/2: Structure aur melody", progress, lo, mid)
            _, body = _get(f"/job?id={jid}&result=1")
            planned = json.loads(body.decode("utf-8"))
            if isinstance(planned, dict):
                planned = [planned]
            if not instrumental and not sung and _no_words(planned[0].get("lyrics")):
                # AI ne lyrics nahi likhe (sirf music) - ek baar dobara, naye seed ke saath
                progress(mid, desc=tl + "AI ne lyrics nahi likhe - dobara likhwa raha hai")
                r2 = dict(r1); r2["seed"] = r1["seed"] + 101; r2["caption"] = r1["caption"] + ", lead singer sings meaningful lyrics with verse and chorus"
                jid = _post("/lm", r2)["id"]
                _wait(jid, tl + "Step 1/2: Lyrics + melody (dobara)", progress, lo, mid)
                _, body = _get(f"/job?id={jid}&result=1")
                p2 = json.loads(body.decode("utf-8")); p2 = p2[0] if isinstance(p2, list) else p2
                if not _no_words(p2.get("lyrics")): planned = [p2]
                else: notes.append("DHYAN: AI ne is baar bhi lyrics nahi likhe - Custom mode mein apne lyrics daalo.")
            ck_t[str(ti)] = {"p": planned[0]}; save_ck()
        p = planned[0]
        if AUTO_MASTER:
            p["output_format"] = "wav24"      # master se pehle lossless (mp3 do baar encode nahi)
        else:
            p["output_format"] = "mp3"; p["mp3_bitrate"] = 192
        p["shift"] = req.get("shift", 3.0)
        if req.get("synth_model"): p["synth_model"] = req["synth_model"]
        p["duration"] = req["duration"]
        if req.get("vocal_language"): p["vocal_language"] = req["vocal_language"]
        for k in ("keyscale", "timesignature", "bpm"):
            if k in req: p[k] = req[k]
        p["seed"] = r1["seed"]
        if DESI["on"] and _ADAPTER_FLAG["ok"] and desi_available() and p.get("synth_model") != DIT_XL:   # RagaLoRA sirf 2B model ke liye
            p["adapter"] = DESI_LORA; p["adapter_scale"] = float(DESI["scale"])
        if exact_on:
            p["lyrics"] = sung       # bilkul user ki lyrics, ek shabd bhi nahi badla
            p["caption"] = req.get("caption", caption)
        if mel_on and guide_wav and os.path.isfile(guide_wav):
            p.pop("audio_codes", None)
            p["task_type"] = "cover-nofsq"
            p["audio_cover_strength"] = float(MEL.STRENGTH.get(dhun_strength, MEL.STRENGTH["Medium"]))
            parts = [("request", None, "application/json", json.dumps([p]).encode("utf-8")),
                     ("audio", "guide.wav", "audio/wav", open(guide_wav, "rb").read())]
            if ref_voice:
                parts.append(("ref_audio", "ref" + os.path.splitext(ref_voice)[1], "audio/mpeg" if ref_voice.lower().endswith(".mp3") else "audio/wav",
                              open(ref_voice, "rb").read()))
            jid = _post_parts("/synth", parts)["id"]
        elif ref_voice:
            jid = _post_multipart("/synth", [p], ref_voice)["id"]
        elif insp_lat is not None:
            jid = _post_parts("/synth", [("request", None, "application/json", json.dumps([p]).encode("utf-8")),
                                         ("ref_latents", "ref.vae", "application/octet-stream", insp_lat)])["id"]
        else:
            jid = _post("/synth", [p])["id"]
        _wait(jid, tl + "Step 2/2: Music aur awaaz", progress, mid, hi)
        ctype, body = _get(f"/job?id={jid}&result=1")
        audios = _parse_multipart(ctype, body) if "multipart" in ctype else [(ctype, body)]
        ct, data = audios[0]
        ext = "mp3" if "mpeg" in ct else "wav"
        fn = _uniq_out(song_nm + (f" v{ti+1}" if n_out > 1 else ""), "." + ext)
        with open(fn, "wb") as f:
            f.write(data)
        if AUTO_MASTER:     # Suno jaisi loudness (-14 LUFS) + limiter; fail ho to original hi rahega
            try:
                raw_y = INS.load_audio(fn)
                cut_off = MST.abrupt_end(raw_y, SE.SR)   # v11: gaana aakhri second tak chal raha tha = shayad kata hua
                y, _lufs = MST.master(raw_y, SE.SR)
                y = MST.end_clean(y, SE.SR, fade=1.5 if cut_off else 4.0)   # kata ho to chhota fade - aakhri shabd na dabe
                if cut_off:
                    notes.append(tl + "DHYAN: gaana aakhir tak chal raha tha (natural ending nahi aayi). Song Edit > 'Gaana aage badhao (Extend)' "
                                 "se 20-30 sec aur jodo, ya Length badha ke dobara banao.")
                fm = os.path.splitext(fn)[0] + ".wav"
                with open(fm + ".tmp", "wb") as f:
                    f.write(INS.wav_bytes(y))
                os.replace(fm + ".tmp", fm)
                if fm != fn:
                    os.remove(fn); fn = fm
            except Exception as e:
                print("[master] skip:", e)
        try:                # beech mein lamba khaali hissa (AI kabhi chup ho jaata hai) - user ko batao
            gaps = _silent_gaps(fn)
            if gaps:
                notes.append(tl + "DHYAN: gaane mein khaali hissa " + ", ".join(f"{a//60}:{a%60:02d}-{b//60}:{b%60:02d}" for a, b in gaps)
                             + " - Song Edit mein wo hissa dobara banao, ya naya take banao.")
        except Exception as e:
            print("[gap] skip:", e)
        with open(os.path.splitext(fn)[0] + " - lyrics.txt", "w", encoding="utf-8") as f:
            f.write(p.get("lyrics", ""))
        takes_l.append({"file": fn, "p": p, "score": None, "html": ""})
        ck_t[str(ti)] = {"p": p, "file": fn}; save_ck()
    # ---- Word Check
    wc_html = ""
    if word_check and sung:
        if not WC.available():
            wc_html = "<i>Word Check model nahi mila (models/whisper-small). Ye install ke waqt aata hai - 1_INSTALL.bat ek baar chalao.</i>"
        else:
            for i, t in enumerate(takes_l):
                progress(0.86 + 0.12 * i / max(1, len(takes_l)), desc=f"Word Check: take {i+1}/{len(takes_l)} sun raha hai")
                done_wc = (ckpt.get("wc") or {}).get(t["file"])
                if done_wc:
                    t["score"], t["html"] = done_wc; continue
                try:
                    r = WC.check(t["file"], sung, LANGS.get(lang) or None)
                    t["score"], t["html"] = r["score"], r["html"]
                    ckpt.setdefault("wc", {})[t["file"]] = [r["score"], r["html"]]; save_ck()
                except Exception as e:
                    t["html"] = f"<i>Word Check fail: {e}</i>"
            if best_take:
                takes_l.sort(key=lambda t: -(t["score"] or 0))
            parts = []
            for i, t in enumerate(takes_l[:3]):
                parts.append(f"<h4 style='margin:8px 0 2px'>Version {i+1}" + (f" - {t['score']}% shabd sahi" if t["score"] is not None else "") + "</h4>" + t["html"])
            wc_html = "".join(parts)
            if best_take and len(takes_l) > 1:
                wc_html = f"<b>Auto best take: {len(takes_l)} takes mein se sabse zyada sahi shabd wala Version 1 mein hai.</b>" + wc_html
    info = []
    for i, t in enumerate(takes_l[:3]):
        p = t["p"]
        info.append(f"--- Version {i+1} ---" + (f"  (Word match {t['score']}%)" if t["score"] is not None else "") +
                    f"\nBPM: {p.get('bpm')}  Scale: {p.get('keyscale')}  Taal/Time: {p.get('timesignature')}  Seed: {p.get('seed')}  Duration: {p.get('duration')}s\n"
                    f"Style tags: {p.get('caption','')}\nLyrics (jo AI ne gaayi):\n{p.get('lyrics','')}\n")
    about_final, auto, auto_md = auto_fill(_l, takes_l[0]["p"] if takes_l else {}, caption, about_now)
    if "lib_note" not in ckpt:      # resume par dobara save na ho
        ckpt["lib_note"] = save_to_library(takes_l[:3], about_final, lyrics, preset, custom, lang, quality, bool(ref_voice), isinstance(insp, dict))
        save_ck()
    if ckpt["lib_note"]: notes.append(ckpt["lib_note"])
    head = ("EXACT LYRICS: ON - aapki lyrics bilkul waise hi bheji gayi.\n" if exact_on else "") + ("\n".join(notes) + "\n" if notes else "")
    files = [t["file"] for t in takes_l[:3]]
    while len(files) < 3:
        files.append(None)
    return {"files": files, "wc_html": wc_html, "info": head + "\n".join(info) + f"\nSaved: {OUT}\nMeri Songs: {LIB.SDIR}",
            "about": about_final, "auto_md": auto_md, "auto": auto}


def gen_outputs(r):
    """generate_raw ka result -> UI outputs [a1, a2, a3, wc, info, about, auto_md, badges...]"""
    f = r["files"]
    return [f[0], gr.update(value=f[1], visible=f[1] is not None), gr.update(value=f[2], visible=f[2] is not None), r["wc_html"], r["info"], gr.update(value=r["about"]), r["auto_md"]] + badge_updates(r["auto"])


def generate(*a, **k):
    return gen_outputs(generate_raw(*a, **k))


# ---------------------------------------------------------------- Auto: jo khali chhoda, AI ne kya bhara
BADGE_BASE = {"sa": "Sur - Sa kahan (key)", "scale": "Scale", "tempo": "Speed (BPM)", "taal": "Taal", "duration": "Length",
              "moods": "Mood tags (6 tak)", "instr": "Instruments - 10 tak chuno, 4-6 best", "vstyles": "Vocal styles"}
TS_NAME = {"2": "2/4", "3": "3/4", "4": "4/4", "6": "6/8"}


def _no_words(ly):
    t = re.sub(r"\[[^\]]*\]", " ", str(ly or ""))
    return len(re.findall(r"\w+", t)) < 8


def ai_write_lyrics(custom, preset, lang, quality, old, progress=gr.Progress()):
    """Suno jaisa 'Write lyrics': description se AI poore lyrics (verse/chorus) likhta hai - sirf lyrics, gaana nahi banta."""
    desc = (custom or "").strip() or PRESETS.get(preset, "")
    if not desc:
        raise gr.Error("Pehle 'Song description' mein likho gaana kis baare mein hai (e.g. maa ke liye emotional gaana).")
    start_engine()
    if not _port_open(ENGINE_PORT):
        raise gr.Error("Engine start nahi hua (engine_log.txt dekho).")
    import random as _r
    req = {"caption": desc, "lm_mode": "inspire", "lm_model": pick_model("lm", LM_BEST if _is_best(quality) else LM_FAST),
           "lm_temperature": 1.0, "seed": _r.randint(1, 2 ** 31 - 2), "lm_batch_size": 1}
    if LANGS.get(lang): req["vocal_language"] = LANGS[lang]
    progress(0.05, desc="AI lyrics likh raha hai")
    try:
        jid = _post("/lm", req)["id"]
        _wait(jid, "Lyrics", progress, 0.05, 0.95)
        _, body = _get(f"/job?id={jid}&result=1")
        r = json.loads(body.decode("utf-8")); r = r[0] if isinstance(r, list) else r
    except EngineDown as e:
        raise gr.Error(str(e))
    ly = (r.get("lyrics") or "").strip()
    if _no_words(ly):
        raise gr.Error("AI is baar lyrics nahi likh paaya - description thoda detail mein likho aur dobara dabao.")
    if (old or "").strip():
        gr.Info("Naye AI lyrics aa gaye - pasand na aaye to button phir dabao.")
    return ly

def fallback_caption(lang, instrumental, lyrics):
    l = (lang or "Hindi").split(" (")[0]
    l = "" if l.startswith("Auto") else l + " "
    if instrumental:
        return "melodic cinematic instrumental background music, warm piano, soft strings, light percussion"
    return f"melodious {l}song, heartfelt expressive vocals, acoustic guitar, piano, soft strings, light drums, catchy chorus"


def _in_caption(words, cap):
    c = " " + re.sub(r"[^a-z0-9&]+", " ", (cap or "").lower()) + " "
    return [w for w in words if " " + re.sub(r"[^a-z0-9&]+", " ", w.lower()).strip() + " " in c]


def auto_fill(v, p, caption, about_now):
    """v = generate ke args. p = engine ka plan (pehla take). returns (About text final values ke saath, {key: shown value}, markdown)."""
    auto = {}
    ks = str(p.get("keyscale") or "").split()
    if ks:
        if not ADV.SA.get(v.get("sa") or ""): auto["sa"] = ks[0]
        if len(ks) > 1 and not ADV.SCALE.get(v.get("scale") or ""): auto["scale"] = ks[1].lower()
    t = ADV.TEMPO.get(v.get("tempo") or "", 0)
    if not t and p.get("bpm"): auto["tempo"] = str(int(float(p["bpm"])))
    if not ADV.TAAL.get(v.get("taal") or "", ("", ""))[0] and str(v.get("taal") or "").startswith("Auto") and p.get("timesignature"):
        auto["taal"] = TS_NAME.get(str(p["timesignature"]), str(p["timesignature"]))
    if str(v.get("duration") or "").startswith("Auto") and p.get("duration"): auto["duration"] = f"{int(float(p['duration']))} sec"
    if not v.get("moods"):
        m = _in_caption(ADV.MOOD_TAGS, caption)[:4]
        if m: auto["moods"] = ", ".join(m)
    if not v.get("instr"):
        m = _in_caption(INSTRUMENTS, caption)[:8]
        if m: auto["instr"] = ", ".join(m)
    if not v.get("vstyles") and not v.get("instrumental"):
        c = (caption or "").lower()
        g = "duet" if "duet" in c else "group vocals" if ("group" in c or "chorus vocals" in c) else \
            "female vocals" if "female" in c else "male vocals" if re.search(r"\bmale\b", c) else "AI ki default awaaz"
        auto["vstyles"] = g
    line_key = {"sa": "Sur", "scale": "Scale", "tempo": "BPM", "taal": "Taal", "duration": "Length", "moods": "Mood",
                "instr": "Instruments", "vstyles": "Vocal"}
    lines = (about_now or "").split("\n")
    for k, val in auto.items():
        if k == "vstyles" and val.startswith("AI ki"):
            continue
        for i, l in enumerate(lines):
            if l.split(":")[0].strip() == line_key[k]:
                lines[i] = f"{line_key[k]}: {val} (auto)"
    md = ""
    if auto:
        md = ("<div style='font-size:14px'><b>AUTO</b> - ye aapne khali chhoda tha, AI ne bhara: " +
              " &nbsp; ".join(f"<span style='background:#ffe3c2;border-radius:8px;padding:1px 7px'>{BADGE_BASE[k].split(' - ')[0].split(' (')[0]}: <b>{val}</b></span>"
                              for k, val in auto.items()) + "<br><small>Final values 'About Song' box mein likh di hain - copy karke dobara use kar sakte ho.</small></div>")
    return "\n".join(lines), auto, md


def badge_updates(auto):
    return [gr.update(label=BADGE_BASE[k] + (f"   [AUTO: {auto[k]}]" if k in auto else "")) for k in BADGE_BASE]


def save_to_library(takes, about_now, lyrics, preset, custom, lang, quality, custom_voice=False, inspired=False):
    """Har bana version 'Meri Songs' mein (songs/<date_time>_<title>/). Fail ho to gaana phir bhi milta hai."""
    title = LIB.song_title(lyrics, preset, custom)
    saved = []
    try:
        when = datetime.datetime.now()
        for i, t in enumerate(takes):
            p = t["p"]
            sid = LIB.save_song(t["file"], title + (f" v{i+1}" if len(takes) > 1 else ""), about=about_now, lyrics=lyrics or "",
                                sung=p.get("lyrics", ""), seed=p.get("seed"), score=t.get("score"), when=when,
                                extra={"version": i + 1, "preset": preset, "language": lang, "quality": quality,
                                       "duration": p.get("duration"), "bpm": p.get("bpm"), "keyscale": p.get("keyscale"),
                                       "timesignature": p.get("timesignature"), "custom_voice": bool(custom_voice),
                                       "inspired": bool(inspired), "origin": LIB.ORIGIN, "plan": p})
            saved.append(sid)
    except Exception as e:
        return f"Meri Songs mein save nahi hua ({e}) - gaana outputs folder mein hai."
    return f"Meri Songs mein save: {len(saved)} gaana ('{title}')." if saved else ""


def preset_changed(p):
    return gr.update(visible=True, placeholder="Extra detail (English best): e.g. female vocals, rose water, morning" if p != "Custom (khud likho)" else "Poora music description English mein likho")


# ---------------------------------------------------------------- Inspire: uploaded gaane ka vibe
INS_STRENGTHS = list(INS.STRENGTH.keys())
MANUAL = "Manual - Tags, Seed, Creativity main dunga"
INSP_FILL = ["preset", "custom", "sa", "scale", "tempo", "bpm_num", "moods", "prods", "mstyles", "instr", "vstyles", "mode"]


def _forget_upload(path):
    """Uploaded gaana sirf analysis tak: temp copy turant mita do."""
    try:
        if path and os.path.exists(path):
            os.remove(path)
            d = os.path.dirname(path)
            if os.path.isdir(d) and not os.listdir(d):
                os.rmdir(d)
    except Exception:
        pass


def inspire_analyze(path, progress=gr.Progress()):
    if not path:
        raise gr.Error("Pehle gaana upload karo (MP3 / WAV / M4A).")
    if isinstance(path, dict): path = path.get("path") or path.get("name")
    if os.path.splitext(path)[1].lower() not in (".mp3", ".wav", ".m4a"):
        _forget_upload(path)
        raise gr.Error("Sirf MP3, WAV ya M4A file chalegi.")
    try:
        r = INS.analyze(path, progress)
    except Exception as e:
        raise gr.Error(f"Gaana analyse nahi hua: {e}")
    finally:
        _forget_upload(path)
    f = INS.to_fields(r, ADV, MUSIC_STYLES, VOCAL_STYLES, INSTRUMENTS)
    f["preset"] = "Custom (khud likho)"; f["mode"] = MANUAL
    md = INS.summary_md(r, f)
    state = {"ref": r.get("ref"), "bpm": r["bpm"], "key": f"{r['root']} {r['mode']}"}
    return [md, state, gr.update(value=None)] + [gr.update(value=f[k]) for k in INSP_FILL]


# ---------------------------------------------------------------- About Song: saari settings ek text mein
ABOUT_IN_TEXT = ("custom", "tags_text", "negative")


def about_text(*vals):
    return AB.serialize(dict(zip(AB.KEYS, vals)))


def about_updates(text):
    vals, notes = AB.parse(text)
    return [gr.update(value=vals[k]) if k in vals else gr.update() for k in AB.KEYS], notes


def apply_about(text):
    if not (text or "").strip():
        gr.Info("About Song box khali hai.")
        return [gr.update() for _ in AB.KEYS] + [""]
    ups, notes = about_updates(text)
    n = sum(1 for u in ups if "value" in u)
    msg = f"{n} settings fields mein bhar di." + ((" " + " ".join(notes)) if notes else "")
    gr.Info(msg)
    return ups + [msg]


# ---------------------------------------------------------------- autosave (server file + browser localStorage)
def _vals(*a):
    return dict(zip(DR.FIELDS, a))


def autosave(*a):
    vals = _vals(*a[:len(DR.FIELDS)])
    d = DR.save(vals)
    return d  # BrowserState (localStorage) mein bhi


def restore_on_load(ls):
    """Server file aur browser localStorage - jo naya ho wo wapas lao."""
    srv = DR.load()
    best = srv
    if isinstance(ls, dict) and ls.get("ts", 0) > srv.get("ts", 0) and any((ls.get(k) or "").strip() for k in DR.FIELDS):
        best = ls
    out = [best.get(k, "") or "" for k in DR.FIELDS]
    src = ""
    if (best.get("preview") or "").strip() and (best.get("lyrics") or "").strip():
        src = LP.normalize(best["lyrics"]) + "|True|" + (best.get("pron_dict") or "")
    ab = best.get("about") or ""
    ups = about_updates(ab)[0] if ab.strip() else [gr.update() for _ in AB.KEYS]
    ups = [u for k, u in zip(AB.KEYS, ups) if k not in ABOUT_IN_TEXT]   # custom/tags/negative pehle se text_boxes mein
    return out + [lyrics_hint(best.get("lyrics") or ""), src] + ups


def restore_prev(*a):
    cur = _vals(*a[:len(DR.FIELDS)])
    step = int(a[len(DR.FIELDS)] or 0)
    snap, nxt = DR.restore_previous(cur, step)
    if not snap:
        gr.Info("Koi purana text nahi mila.")
        return [gr.update() for _ in DR.FIELDS] + [step]
    when = datetime.datetime.fromtimestamp(snap.get("ts", 0)).strftime("%d %b %H:%M") if snap.get("ts") else ""
    gr.Info(f"Pichla text wapas aa gaya ({when}). Aur peeche jaane ke liye button phir dabao.")
    return [snap.get(k, "") or "" for k in DR.FIELDS] + [nxt]


# ---------------------------------------------------------------- Meri saved voices (voices_saved/)
def _fp(v):
    if isinstance(v, dict): v = v.get("path") or v.get("name")
    return v


def voice_md(name):
    if not name:
        return "Abhi koi voice nahi chuni." if LIB.list_voices() else "Abhi koi saved voice nahi. Upar recording do, permission tick karo, naam likho aur 'Voice save karo' dabao."
    i = LIB.voice_info(name)
    sec = f", {i['seconds']} sec" if i.get("seconds") else ""
    perm = "permission: haan (save karte waqt tick kiya tha)" if i.get("permission") else "permission: record nahi"
    return f"**{name}** - saved {i.get('date', '?')}{sec} - {perm}"


def _voice_dd(value=None):
    ch = [NO_VOICE] + LIB.list_voices()
    return gr.update(choices=ch, value=value if value in ch else NO_VOICE)


def voice_save(ref, name, consent):
    ref = _fp(ref)
    try:
        n, info = LIB.save_voice(ref, name, consent)
    except ValueError as e:
        raise gr.Error(str(e))
    msg = f"Voice '{n}' save ho gayi."
    if info.get("seconds") is not None and info["seconds"] < 8:
        msg += f" (Sirf {info['seconds']} sec - 20-30 sec ki recording behtar rehti hai.)"
    gr.Info(msg)
    return _voice_dd(n), "", voice_md(n)


NO_VOICE = "Koi nahi (AI ki apni awaaz)"


def voice_pick(name):
    """Saved voice chuno = turant Custom Voice mein lag jaati hai (permission save karte waqt di thi)."""
    hide = gr.update(visible=False)
    if not name or name == NO_VOICE:
        return None, False, False, None, "", voice_md(None), hide
    f = LIB.voice_file(name)
    if not f:
        return gr.update(), gr.update(), False, None, "", f"_'{name}' nahi mili._", hide
    if not LIB.voice_info(name).get("permission"):
        return f, False, False, f, name, voice_md(name) + " - permission tick khud karo", hide
    return f, True, True, f, name, voice_md(name) + " - **is gaane mein yahi awaaz lagegi**", hide


def voice_user_changed(auto):
    """User ne nayi recording di: saved voice wala auto-tick hata do (nayi awaaz = nayi permission)."""
    if auto:
        gr.Info("Nayi recording di hai - permission tick dobara karo.")
        return False, False
    return gr.update(), False


def voice_rename(old, new):
    if not old or old == NO_VOICE:
        raise gr.Error("Pehle voice chuno.")
    try:
        n = LIB.rename_voice(old, new)
    except ValueError as e:
        raise gr.Error(str(e))
    gr.Info(f"Naam badal gaya: {n}")
    return _voice_dd(n), voice_md(n)


def voice_del_ask(name):
    if not name or name == NO_VOICE:
        raise gr.Error("Pehle voice chuno.")
    return gr.update(visible=True), f"**Pakka '{name}' delete karna hai?** Ye wapas nahi aayegi."


def voice_del_yes(name):
    try:
        n = LIB.delete_voice(name)
    except ValueError as e:
        raise gr.Error(str(e))
    gr.Info(f"Voice '{n}' delete ho gayi.")
    return gr.update(visible=False), _voice_dd(None)


# ---------------------------------------------------------------- Meri Songs (songs/)
SONG_HEADERS = ["Kab", "Naam", "Word match", "Seed", "Length", "BPM / Scale"]


def songs_rows(lst=None):
    lst = LIB.list_songs() if lst is None else lst
    rows = []
    for s in lst:
        try:
            when = datetime.datetime.fromisoformat(s.get("created")).strftime("%d %b %Y %H:%M")
        except Exception:
            when = s["id"][:16]
        rows.append([when, s.get("title") or s["id"], f"{s['word_score']}%" if s.get("word_score") is not None else "-",
                     s.get("seed") if s.get("seed") is not None else "-", f"{s.get('duration')} s" if s.get("duration") else "-",
                     f"{s.get('bpm') or '-'} / {s.get('keyscale') or '-'}"])
    return rows


def songs_refresh(sel=None):
    lst = LIB.list_songs()
    ids = [s["id"] for s in lst]
    val = sel if sel in ids else (ids[0] if ids else None)
    rows = songs_rows(lst) or [["-", "Abhi koi gaana nahi - MUSIC BANAO dabao, har gaana yahan apne aap aa jayega", "", "", "", ""]]
    return (gr.update(choices=[(LIB.song_label(s), s["id"]) for s in lst], value=val), rows, ids,
            f"**{len(lst)} gaane** (naya sabse upar)" if lst else "")


def song_select(sid):
    if not sid:
        return None, gr.update(value=None, visible=False), "", "", "", gr.update(visible=False)
    try:
        s = LIB.song(sid)
    except ValueError as e:
        return None, gr.update(value=None, visible=False), "", f"_{e}_", "", gr.update(visible=False)
    md = (f"**{s.get('title')}**  \nSeed: {s.get('seed')}  |  Word match: " + (f"{s['word_score']}%" if s.get("word_score") is not None else "-") +
          f"  |  {s.get('duration') or '-'} s  |  {s.get('preset') or ''}  \nFolder: `songs/{sid}`")
    return (s["path"], gr.update(value=s["path"], visible=True, label=f"Download ({os.path.splitext(s['path'])[1][1:].upper()})"),
            s.get("title") or "", md, s.get("about") or "", gr.update(visible=False))


def song_df_select(ids, evt: gr.SelectData):
    try:
        r = evt.index[0] if isinstance(evt.index, (list, tuple)) else int(evt.index)
        return ids[r]
    except Exception:
        return gr.update()


def song_rename(sid, new):
    if not sid:
        raise gr.Error("Pehle gaana chuno.")
    try:
        nid = LIB.rename_song(sid, new)
    except ValueError as e:
        raise gr.Error(str(e))
    gr.Info("Naam badal gaya.")
    return songs_refresh(nid)


def song_del_ask(sid):
    if not sid:
        raise gr.Error("Pehle gaana chuno.")
    try:
        t = LIB.song(sid).get("title") or sid
    except ValueError:
        t = sid
    return gr.update(visible=True), f"**Pakka '{t}' delete karna hai?** Audio, lyrics aur settings sab mit jayenge."


def song_del_yes(sid):
    try:
        LIB.delete_song(sid)
    except ValueError as e:
        raise gr.Error(str(e))
    gr.Info("Gaana delete ho gaya.")
    return (gr.update(visible=False),) + songs_refresh(None)


def song_load_settings(sid, same_seed, with_lyrics):
    """Us gaane ka About Song text wapas saare controls mein (remake / tweak)."""
    if not sid:
        raise gr.Error("Pehle gaana chuno.")
    try:
        s = LIB.song(sid)
    except ValueError as e:
        raise gr.Error(str(e))
    text = (s.get("about") or "").strip()
    if not text:
        raise gr.Error("Is gaane ki settings save nahi hain.")
    if same_seed and s.get("seed") is not None:
        text = "\n".join(l for l in text.splitlines() if not re.match(r"\s*(seed|mode)\s*[:=]", l, re.I)) + f"\nSeed: {s['seed']}\nMode: Manual"
    ups, notes = about_updates(text)
    ly = gr.update(value=s.get("lyrics") or "") if (with_lyrics and (s.get("lyrics") or "").strip()) else gr.update()
    msg = f"'{s.get('title')}' ki settings upar fields mein wapas aa gayi." + \
          (f" Same seed {s['seed']} lagaya (Manual mode) - bilkul wahi gaana dobara banega." if same_seed and s.get("seed") is not None else
           " Seed naya rahega (thoda alag version). Bilkul wahi gaana chahiye to 'Same seed bhi' tick karo.") + \
          ((" " + " ".join(notes)) if notes else "")
    gr.Info(msg)
    return ups + [text, ly, msg]


# ---------------------------------------------------------------- Song Edit (sirf Meri Songs ke, isi app ke gaane)
import songedit as SE
EDIT_TMP = os.path.join(OUT, "_edit_tmp")


def _own(sid):
    if not sid or not LIB.is_own_song(sid):
        raise gr.Error("Song Edit sirf 'Meri Songs' ke gaanon par chalta hai jo isi app ne banaye hain. Upload kiye gaane edit nahi hote.")
    return LIB.song(sid)


def _ver_choices(s):
    return [(f"V{v['v']} - {v.get('note') or ''}" + (" (current)" if v["v"] == s["current"] else ""), v["v"]) for v in s["versions"]]


def _dur(path):
    try:
        return INS.load_audio(path).shape[1] / SE.SR
    except Exception:
        return 0.0


def edit_load(sid):
    """Meri Songs mein chuna gaana (ya abhi bana) Song Edit mein."""
    blank = [gr.update(choices=[], value=None), None, gr.update(choices=[], value=None), None, gr.update(maximum=480, value=0),
             gr.update(maximum=480, value=0), [], [], "", None, "", gr.update(visible=False)]
    if not sid:
        return ["_Upar 'Meri Songs' mein gaana chuno (naya bana gaana khud chun jaata hai)._"] + blank
    if not LIB.is_own_song(sid):
        return ["_Ye gaana edit nahi ho sakta (sirf isi app ke banaye gaane)._"] + blank
    s = LIB.song(sid)
    dur = _dur(s["path"]) or float(s.get("duration") or 30)
    wc = LIB.load_meta(sid, f"wc_v{s['current']}")
    ch = _ver_choices(s)
    md = (f"**Edit: {s.get('title')}** - abhi **V{s['current']}** ({dur:.1f} sec). Har edit naya version banata hai, purana kabhi nahi mitta."
          + ("" if s.get("plan") else "  \n_Is gaane ka engine plan save nahi hai - hissa dobara banana nahi chalega._"))
    prev = [v["v"] for v in s["versions"] if v["v"] != s["current"]]
    return [md, gr.update(choices=ch, value=s["current"]), s["path"], gr.update(choices=ch, value=(prev[-1] if prev else s["current"])),
            LIB.version_path(sid, prev[-1]) if prev else s["path"],
            gr.update(maximum=round(dur, 2), value=0), gr.update(maximum=round(dur, 2), value=min(dur, 5.0)),
            SE.lines_table(wc), SE.words_table(wc), (f"Word match (V{s['current']}): **{wc['score']}%**" if wc else
            "Timings ke liye 'Word check (timing ke saath)' dabao."), wc, "", gr.update(visible=False)]


def edit_ver_play(sid, v):
    if not sid or v in (None, ""):
        return None
    try:
        return LIB.version_path(sid, v)
    except ValueError:
        return None


def edit_set_current(sid, v):
    _own(sid)
    LIB.set_current(sid, v)
    gr.Info(f"V{v} ab current version hai.")
    return edit_load(sid)


def edit_undo(sid):
    s = _own(sid)
    vs = [v["v"] for v in s["versions"]]
    i = vs.index(s["current"]) if s["current"] in vs else len(vs) - 1
    if i == 0:
        raise gr.Error("Ye pehla version (original) hai - isse peeche kuch nahi.")
    LIB.set_current(sid, vs[i - 1])
    gr.Info(f"Undo: V{vs[i-1]} wapas current (V{vs[i]} bhi safe hai, kabhi bhi wapas la sakte ho).")
    return edit_load(sid)


def edit_wordcheck(sid, progress=gr.Progress()):
    s = _own(sid)
    if not WC.available():
        raise gr.Error("Word Check model nahi mila (models/whisper-small).")
    cur = next((v for v in s["versions"] if v["v"] == s["current"]), {})
    sung = cur.get("lyrics") if cur.get("lyrics") is not None else ((s.get("plan") or {}).get("lyrics") or s.get("sung") or "")
    if not LP.sung_words(sung):
        raise gr.Error("Is gaane mein lyrics nahi hain (instrumental) - start/end khud set karo.")
    progress(0.1, desc="Gaana sun ke har shabd ka time nikal raha hai")
    wc = WC.check_timed(s["path"], sung, LANGS.get(s.get("language") or "") or None, _dur(s["path"]))
    LIB.save_meta(sid, f"wc_v{s['current']}", wc)
    return SE.lines_table(wc), SE.words_table(wc), f"Word match (V{s['current']}): **{wc['score']}%** - laal/kam % wali line par click karo.", wc


def edit_pick_line(wc, sid, evt: gr.SelectData):
    try:
        r = evt.index[0] if isinstance(evt.index, (list, tuple)) else int(evt.index)
        ln = wc["lines"][r]
    except Exception:
        return gr.update(), gr.update(), gr.update(), None
    s0, e0 = SE.region_for_line(ln, _dur(LIB.song(sid)["path"]) if sid else ln["end"] + 1)
    return s0, e0, ln["text"], ln["i"]


def edit_pick_word(wc, sid, evt: gr.SelectData):
    try:
        r = evt.index[0] if isinstance(evt.index, (list, tuple)) else int(evt.index)
        rows = [(ln, w) for ln in wc["lines"] for w in ln["words"] if w["s"] < 70]
        ln, w = rows[r]
    except Exception:
        return gr.update(), gr.update(), gr.update(), None
    s0, e0 = SE.region_for_word(w, _dur(LIB.song(sid)["path"]) if sid else w["end"] + 1)
    return s0, e0, ln["text"], ln["i"]


def edit_preview(sid, start, end):
    s = _own(sid)
    x = INS.load_audio(s["path"])
    st, en = SE.check_region(start, end, x.shape[1] / SE.SR)
    os.makedirs(EDIT_TMP, exist_ok=True)
    fn = os.path.join(EDIT_TMP, f"preview_{int(time.time()*1000)}.wav")
    with open(fn, "wb") as f:
        f.write(INS.wav_bytes(SE.clip(x, st, en)))
    return fn


def _synth_edit(req, src, ref=None, label="", progress=None, p0=0.0, p1=1.0, src_lat=None):
    """src_lat = pehle se VAE-encode kiya gaana (dono takes ke liye ek hi baar encode -> har take ~2-3 min bachte hain CPU par)."""
    parts = [("request", None, "application/json", json.dumps([req]).encode("utf-8"))]
    lat = open(src_lat, "rb").read() if src_lat and os.path.isfile(src_lat) else None
    if lat:
        parts.append(("src_latents", "src.vae", "application/octet-stream", lat))
    else:
        parts.append(("audio", "src" + os.path.splitext(src)[1], "audio/mpeg" if src.lower().endswith(".mp3") else "audio/wav", open(src, "rb").read()))
    if ref:
        if lat:
            parts.append(("ref_latents", "ref.vae", "application/octet-stream", lat))
        else:
            parts.append(("ref_audio", "ref" + os.path.splitext(ref)[1], "audio/mpeg" if ref.lower().endswith(".mp3") else "audio/wav", open(ref, "rb").read()))
    try:
        jid = _post_parts("/synth", parts)["id"]
    except urllib.error.HTTPError:
        if not lat:
            raise
        return _synth_edit(req, src, ref, label, progress, p0, p1, None)     # latents nahi chale -> audio bhejo
    _wait(jid, label, progress, p0, p1)
    ctype, body = _get(f"/job?id={jid}&result=1")
    audios = _parse_multipart(ctype, body) if "multipart" in ctype else [(ctype, body)]
    return audios[0][1]


def _region_check(path, start, end, text, lang):
    """take ka sirf ye hissa sun ke word match (agar lyrics hain)."""
    if not (text or "").strip() or not WC.available():
        return None
    x = INS.load_audio(path)
    fn = path[:-4] + "_region.wav"
    with open(fn, "wb") as f:
        f.write(INS.wav_bytes(SE.clip(x, start, end, 0.3)))
    try:
        return WC.check(fn, text, lang)["score"]
    except Exception:
        return None
    finally:
        try: os.remove(fn)
        except OSError: pass


def edit_run(*a, **k):
    return edit_outputs(edit_run_raw(*a, **k))


def edit_outputs(r):
    t = r["meta"]["takes"]
    return (r["meta"], gr.update(value=t[0]["preview"], label=r["lab"][0]), gr.update(value=t[1]["preview"], label=r["lab"][1]),
            r["md"], gr.update(visible=True))


def edit_run_raw(sid, kind, start, end, line_idx, line_text, to_deva_v, pron, moods_v, instr_v, tags_v, strength, scope, progress=gr.Progress(),
                 _ckpt=None, _save=None):
    """kind: 'repaint' (ye hissa dobara) ya 'music' (music badlo). 2 takes banata hai, kuch save nahi karta jab tak user na chune."""
    s = _own(sid)
    plan = s.get("plan")
    if not plan:
        raise gr.Error("Is gaane ka engine plan save nahi hai, isliye hissa dobara nahi ban sakta.")
    cur = next((v for v in s["versions"] if v["v"] == s["current"]), {})
    plan = dict(plan, lyrics=cur.get("lyrics") if cur.get("lyrics") is not None else plan.get("lyrics", ""),
                caption=cur.get("caption") or plan.get("caption", ""))
    start_engine()
    if not _port_open(ENGINE_PORT):
        raise EngineDown("Engine start nahi hua (engine_log.txt dekho) - restart karke dobara koshish.")
    src = s["path"]
    orig = INS.load_audio(src)
    dur = orig.shape[1] / SE.SR
    whole = kind == "music" and str(scope).startswith("Poora")
    extend = kind == "extend"
    if extend:      # Suno jaisa "Extend": gaane ke aage naya hissa (outpaint), aakhri 2 sec se jodkar
        extra = float(end or 30)
        if dur + extra > 480:
            raise gr.Error("Gaana 8 minute se lamba nahi ho sakta.")
        st, en = max(0.0, dur - 2.0), dur + extra
    elif not whole:
        st, en = SE.check_region(start, end, dur)
    else:
        st, en = 0.0, dur
    sung = plan.get("lyrics") or ""
    if extend:
        add = LP.prepare(line_text, to_deva_v, pron, auto_tags=False).strip() if (line_text or "").strip() else ""
        new_sung = (sung.rstrip() + "\n\n" + (add if add.lstrip().startswith("[") else "[verse]\n" + add if add else "[outro]")).strip()
    else:
        new_sung = SE.replace_line(sung, line_idx, line_text, to_deva_v, pron) if (kind == "repaint" and line_idx is not None and (line_text or "").strip()) else sung
    cap = plan.get("caption") or ""
    if kind == "music":
        cap = SE.music_caption(cap, moods_v, instr_v, tags_v)
        if cap == plan.get("caption"):
            raise gr.Error("Naya mood / instruments / tags chuno - kya badalna hai?")
    lang = LANGS.get(s.get("language") or "") or None
    region_text = ""
    if line_idx is not None:
        ls = LP.sung_lines(new_sung)
        if 0 <= int(line_idx) < len(ls): region_text = ls[int(line_idx)]
    os.makedirs(EDIT_TMP, exist_ok=True)
    base_seed = int(plan.get("seed") or 1)
    ckpt = {} if _ckpt is None else _ckpt
    save_ck = _save or (lambda: None)
    var = ckpt.setdefault("var", int(time.time()) % 997)
    tmpd = ckpt.get("_dir") or EDIT_TMP
    HANG["sec"] = max(3600, int(dur * 40))
    takes = ckpt.setdefault("takes", [])
    takes[:] = [t for t in takes if os.path.isfile(t.get("file", "")) and os.path.isfile(t.get("preview", ""))]
    src_lat = ckpt.get("src_lat")
    if not (src_lat and os.path.isfile(src_lat)):
        src_lat = os.path.join(tmpd, f"{_sidk(sid)}_v{s['current']}_src.vae")
        try:
            progress(0.02, desc="Gaana engine ke liye taiyaar ho raha hai (ek hi baar)")
            lat = vae_encode(INS.wav_bytes(orig), progress, "Gaana engine ke liye taiyaar (VAE)")
            with open(src_lat, "wb") as f:
                f.write(np.asarray(lat, dtype="<f4").tobytes())
            ckpt["src_lat"] = src_lat; save_ck()
        except EngineDown:
            raise
        except Exception as e:
            print("[edit] VAE encode fail, audio bhejenge:", e); src_lat = None
    for k in range(len(takes), 2):          # resume: bane hue takes rakho, baaki banao
        seed = base_seed + 1000 + var * 3 + k * 7919     # same settings, naya seed (variation)
        if whole:
            req = SE.build_request(plan, "cover", caption=cap, lyrics=new_sung, seed=seed, strength=SE.CHANGE.get(strength, SE.CHANGE["Medium"]))
        else:
            req = SE.build_request(plan, "repaint", st, en, caption=cap, lyrics=new_sung, seed=seed)
            if extend:
                req["duration"] = en
        label = f"Take {k+1}/2 - " + ("poora gaana naye music ke saath" if whole else
                                      (f"gaana {int(en - dur)} sec aage badh raha hai" if extend else f"{st:.1f}-{en:.1f}s dobara ban raha hai"))
        data = _synth_edit(req, src, src if whole else None, label, progress, 0.05 + 0.42 * k, 0.05 + 0.42 * (k + 1), src_lat)
        raw = os.path.join(tmpd, f"{_sidk(sid)}_raw{k+1}.wav")
        with open(raw, "wb") as f:
            f.write(data)
        new = INS.load_audio(raw)
        if whole:
            out, lag = new, 0
        elif extend:
            base = np.pad(orig, ((0, 0), (0, max(0, new.shape[1] - orig.shape[1]))))
            out, lag = SE.splice(base, new, st, new.shape[1] / SE.SR)
        else:
            out, lag = SE.splice(orig, new, st, en)
        fn = os.path.join(tmpd, f"{_sidk(sid)}_take{k+1}.wav")
        with open(fn, "wb") as f:
            f.write(INS.wav_bytes(out))
        try: os.remove(raw)
        except OSError: pass
        progress(0.9 + 0.04 * k, desc=f"Take {k+1}: word check (sirf is hisse ka)")
        sc = _region_check(fn, st, en, region_text, lang) if region_text else None
        pv = os.path.join(tmpd, f"{_sidk(sid)}_take{k+1}_preview.wav")
        with open(pv, "wb") as f:
            f.write(INS.wav_bytes(SE.clip(out, st, en, 0.0 if whole else 1.5)))
        takes.append({"file": fn, "preview": pv, "seed": seed, "score": sc, "lag": lag}); save_ck()
    note = (f"Gaana {int(en - dur)} sec aage badhaya" if extend else "Music badla (poora gaana)" if whole else (("Music badla " if kind == "music" else "Dobara bana ") + f"{st:.1f}-{en:.1f}s"))
    meta = {"src_lat": src_lat, "kind": kind, "start": st, "end": en, "note": note, "caption": cap, "lyrics": new_sung, "line_text": region_text,
            "parent": s["current"], "takes": takes}
    old_sc = None
    wc = LIB.load_meta(sid, f"wc_v{s['current']}")
    if wc and line_idx is not None:
        old_sc = next((ln["score"] for ln in wc["lines"] if ln["i"] == int(line_idx)), None)
    def lab(t, i):
        return f"Take {i+1}" + (f" - is hisse ka word match {t['score']}%" if t["score"] is not None else "")
    md = (f"**2 takes taiyaar** ({note}). Dono suno, jo achha lage wo rakho - tabhi naya version (V{len(s['versions'])+1}) save hoga."
          + (f"  \nPehle is line ka match tha: {old_sc}%." if old_sc is not None else "")
          + ("  \n_Poora gaana badla hai: vocals/lyrics jitna ho sake wahi rakhe, par awaaz thodi badal sakti hai._" if whole else
             "  \nBaaki gaana bilkul wahi rahega (sirf ye hissa badla, kinaron par 0.25 s crossfade)."))
    return {"meta": meta, "lab": [lab(takes[0], 0), lab(takes[1], 1)], "md": md, "sid": sid}


def edit_keep(sid, meta, k):
    s = _own(sid)
    if not meta or not meta.get("takes"):
        raise gr.Error("Pehle 'Ye hissa dobara banao' ya 'Music badlo' chalao.")
    if meta.get("parent") != s["current"]:
        gr.Info("Dhyan: ye takes pichle current version se bane the.")
    t = meta["takes"][int(k)]
    data = open(t["file"], "rb").read()
    n = LIB.add_version(sid, data, ".wav", note=meta["note"] + f" (take {int(k)+1})",
                        extra={"kind": meta["kind"], "start": meta["start"], "end": meta["end"], "seed": t["seed"],
                               "region_score": t["score"], "parent": meta["parent"], "caption": meta["caption"],
                               "lyrics": meta.get("lyrics")})   # aage ke edits isi version ki lyrics / caption se
    for x in meta["takes"] + [{"file": meta.get("src_lat") or "", "preview": ""}]:
        for f in (x["file"], x["preview"]):
            try: os.remove(f)
            except OSError: pass
    gr.Info(f"Naya version V{n} save ho gaya (purane versions safe hain, Undo se wapas).")
    return [None] + edit_load(sid)


# ---------------------------------------------------------------- Stems + Mixer (Demucs htdemucs_6s, MIT)
STEM_ORDER = ["vocals", "drums", "bass", "guitar", "piano", "other"]


def stems_song_choices():
    try:
        lst = LIB.list_songs()
    except Exception:
        lst = []
    return gr.update(choices=[(LIB.song_label(x), x["id"]) for x in lst], value=lst[0]["id"] if lst else None)


def stems_run(sid, upload, progress=gr.Progress()):
    if upload:
        path = upload
    elif sid:
        path = LIB.song(sid)["path"]
    else:
        raise gr.Error("Pehle Meri Songs se gaana chuno ya file daalo.")
    try:
        files, _ = STEMS.separate(path, progress)
    except Exception as e:
        raise gr.Error(str(e))
    progress(1.0, desc="Stems taiyaar")
    ups = [gr.update(value=files.get(n), visible=n in files) for n in STEM_ORDER]
    return [files, gr.update(value=STEMS.zip_stems(files), visible=True), "Stems taiyaar. Neeche volume / mute set karke Mix banao."] + ups


def stems_mix(files, sid, save_ver, *vals):
    if not files:
        raise gr.Error("Pehle 'Stems banao' dabao.")
    k = len(STEM_ORDER)
    gains = dict(zip(STEM_ORDER, vals[:k])); mutes = dict(zip(STEM_ORDER, vals[k:2 * k])); pans = dict(zip(STEM_ORDER, vals[2 * k:3 * k]))
    try:
        out = STEMS.mix(files, gains, mutes, pans)
    except Exception as e:
        raise gr.Error(str(e))
    msg = "Mix ban gaya."
    if save_ver and sid and LIB.is_own_song(sid):
        LIB.add_version(sid, open(out, "rb").read(), ".wav", note="Mixer: " + ", ".join(
            f"{n} {'mute' if mutes[n] else str(int(gains[n])) + 'dB'}" for n in STEM_ORDER if n in files))
        msg += " Meri Songs mein naya version bhi save hua (Edit tab mein Undo se wapas)."
    return out, msg


def vc_run(sid, upload, vname, ref_up, consent, quality, semitone, vocal_db, save_ver, progress=gr.Progress()):
    """Asli voice clone: gaane ki awaaz -> chuni hui awaaz (Seed-VC)."""
    if not VC.available():
        raise gr.Error("Voice Clone install nahi hai. 1_INSTALL.bat dobara chalao (Voice Clone step).")
    song = upload or (LIB.song(sid)["path"] if sid else None)
    if not song:
        raise gr.Error("Pehle Meri Songs se gaana chuno ya file daalo.")
    if ref_up:
        if not consent:
            raise gr.Error("Sirf apni awaaz, ya jiski written permission ho. Permission wala box tick karo.")
        ref = ref_up
    elif vname and vname != NO_VOICE:
        ref = LIB.voice_file(vname)
        if not ref or not LIB.voice_info(vname).get("permission"):
            raise gr.Error("Is saved voice ki permission save nahi hai - recording dobara daal ke box tick karo.")
    else:
        raise gr.Error("Kiski awaaz chahiye? Saved voice chuno ya 5-25 sec ki saaf recording daalo (bina music).")
    try:
        out = VC.clone_song(song, ref, VC.STEPS.get(quality, 30), int(semitone or 0), float(vocal_db or 0), progress)
    except Exception as e:
        raise gr.Error(str(e))
    msg = "Gaana nayi awaaz mein taiyaar hai."
    if save_ver and sid and not upload and LIB.is_own_song(sid):
        LIB.add_version(sid, open(out, "rb").read(), ".wav", note="Voice Clone" + (f" ({vname})" if vname and not ref_up else ""))
        msg += " Meri Songs mein naya version bhi save hua."
    return out, msg


def stems_preset(name):
    k = len(STEM_ORDER)
    g = {n: 0 for n in STEM_ORDER}; m = {n: False for n in STEM_ORDER}
    if name == "Karaoke (bina awaaz)": m["vocals"] = True
    elif name == "Sirf awaaz (acapella)": m.update({n: True for n in STEM_ORDER if n != "vocals"})
    elif name == "Awaaz aage": g["vocals"] = 3; g["other"] = -2; g["guitar"] = -2; g["piano"] = -2
    elif name == "Bass + drums zyada": g["bass"] = 4; g["drums"] = 3
    elif name == "Unplugged (bina drums)": m["drums"] = True; g["bass"] = -4
    return [g[n] for n in STEM_ORDER] + [m[n] for n in STEM_ORDER] + [0] * k


# ---------------------------------------------------------------- Pakki job queue (jobs/jobs.json) + background worker + watchdog
import inspect
import jobs as JOBS
STORE = JOBS.Store()
GEN_KEYS = [k for k in inspect.signature(generate_raw).parameters if k not in ("progress", "_ckpt", "_save")]
EDIT_KEYS = ["sid", "kind", "start", "end", "line_idx", "line_text", "to_deva_v", "pron", "moods_v", "instr_v", "tags_v", "strength", "scope"]


def _h_generate(args, ckpt, progress, save, jdir):
    ckpt["_dir"] = jdir
    try:
        return generate_raw(**args, progress=progress, _ckpt=ckpt, _save=save)
    except gr.Error as e:
        raise JOBS.UserError(getattr(e, "message", None) or str(e))


def _h_edit(args, ckpt, progress, save, jdir):
    ckpt["_dir"] = jdir
    try:
        return edit_run_raw(**args, progress=progress, _ckpt=ckpt, _save=save)
    except gr.Error as e:
        raise JOBS.UserError(getattr(e, "message", None) or str(e))


WORKER = JOBS.Worker(STORE, {"generate": _h_generate, "edit": _h_edit}, restart_engine)


def submit_generate(*vals):
    """MUSIC BANAO: job line mein (disk par). Gradio ka koi timeout ab lamba gaana nahi maarega."""
    a = dict(zip(GEN_KEYS, vals))
    rv = _fp(a.get("ref_voice"))
    if rv:
        if not a.get("consent"):
            raise gr.Error("Custom voice ke liye confirm karo ki ye aapki awaaz hai ya singer ki permission hai.")
        if os.path.splitext(rv)[1].lower() not in (".wav", ".mp3"):
            raise gr.Error("Custom voice file WAV ya MP3 honi chahiye.")
    insp = a.get("insp")
    a["insp"] = None; a["ref_voice"] = None
    title = LIB.song_title(a.get("lyrics"), a.get("preset"), a.get("custom"))
    jid = STORE.add("generate", {}, title)
    jd = STORE.job_dir(jid)
    if rv:                                    # temp file app band hone par mit jaati - job folder mein copy
        dst = os.path.join(jd, "ref" + os.path.splitext(rv)[1].lower()); shutil.copyfile(rv, dst); a["ref_voice"] = dst
    if isinstance(insp, dict):
        import numpy as np
        i2 = {k: v for k, v in insp.items() if k != "ref"}
        if insp.get("ref") is not None:
            i2["ref_npy"] = os.path.join(jd, "insp_ref.npy"); np.save(i2["ref_npy"], insp["ref"])
        a["insp"] = i2
    STORE.update(jid, args=a)
    WORKER.start()
    n = sum(1 for j in STORE.all() if j["status"] in JOBS.ACTIVE)
    return jid, f"**'{title}'** line mein lag gaya" + (f" ({n-1} job pehle se line mein)" if n > 1 else "") + ". Neeche 'Job Queue' mein status dikhega."


def submit_edit(kind):
    def f(*vals):
        a = dict(zip(EDIT_KEYS[2:], vals[1:])); a["sid"] = vals[0]; a["kind"] = kind
        s0 = _own(a["sid"])
        if not s0.get("plan"):
            raise gr.Error("Is gaane ka engine plan save nahi hai, isliye edit nahi ho sakta.")
        if kind == "music" and not (a["moods_v"] or a["instr_v"] or (a["tags_v"] or "").strip()):
            raise gr.Error("Naya mood / instruments / tags chuno - kya badalna hai?")
        if kind != "extend" and not (kind == "music" and str(a["scope"]).startswith("Poora")):
            try: SE.check_region(a["start"], a["end"], 0)
            except ValueError as e: raise gr.Error(str(e))
        a["line_idx"] = None if a["line_idx"] in (None, "") else int(a["line_idx"])
        jid = STORE.add("edit", a, {"repaint": "Hissa dobara: ", "extend": "Extend: "}.get(kind, "Music badlo: ") + (s0.get("title") or ""))
        WORKER.start()
        return jid, "Edit job line mein lag gaya - neeche 'Job Queue' mein status. Takes banne par yahin dikhenge.", gr.update(visible=False)
    return f


def _when(ts):
    try: return datetime.datetime.fromtimestamp(ts).strftime("%d %b %H:%M")
    except Exception: return ""


def queue_rows():
    rows = []
    for j in sorted(STORE.all(), key=lambda j: -j["created"])[:30]:
        st = JOBS.STATUS_HI.get(j["status"], j["status"])
        if j["status"] in ("running", "retry"): st += f" {int(100 * (j.get('progress') or 0))}%"
        rows.append([j["id"], "Gaana" if j["kind"] == "generate" else "Edit", j.get("title") or "", st,
                     (j.get("desc") or "")[:120] if j["status"] != "failed" else (j.get("error") or j.get("desc") or "")[:160],
                     f"{j.get('attempts', 0)}/{JOBS.MAX_ATTEMPTS}", _when(j["created"])])
    return rows or [["-", "", "Koi job nahi", "", "", "", ""]]


def _job_line(j):
    if not j: return ""
    if j["status"] in ("queued",): return f"**{j.get('title')}**: line mein hai..."
    if j["status"] in ("running", "retry"): return f"**{j.get('title')}**: {int(100 * (j.get('progress') or 0))}% - {j.get('desc')}"
    if j["status"] == "failed": return f"**{j.get('title')}**: FAIL - {j.get('error') or j.get('desc')}"
    if j["status"] == "cancelled": return f"**{j.get('title')}**: cancel kiya."
    return f"**{j.get('title')}**: poora ho gaya."


N_GEN_OUT = 7 + len(BADGE_BASE)


def tick(watch_gen, watch_edit, seen, q_sel):
    """Har 2 sec: queue panel + jo job dekh rahe the wo poori hui to uska result UI mein."""
    seen = dict(seen or {}); NO = gr.update()
    jobs_all = STORE.all()
    act = [(f"{j.get('title') or j['id']} ({JOBS.STATUS_HI.get(j['status'])})", j["id"]) for j in jobs_all if j["status"] in JOBS.ACTIVE]
    if [list(x) for x in act] != seen.get("act"):      # sirf badlav par (khula dropdown band na ho)
        qsel = gr.update(choices=act, value=q_sel if q_sel in [v for _, v in act] else None); seen["act"] = [list(x) for x in act]
    else:
        qsel = gr.update()
    g = STORE.get(watch_gen) if watch_gen else None
    e = STORE.get(watch_edit) if watch_edit else None
    gen_out = [NO] * N_GEN_OUT; ed_out7 = [NO] * 5; songs = [NO] * 4
    if g and g["status"] == "done" and g.get("result"):
        gen_out = gen_outputs(g["result"]); watch_gen = None
    elif g and g["status"] in ("failed", "cancelled"):
        watch_gen = None
    if e and e["status"] == "done" and e.get("result"):
        ed_out7 = list(edit_outputs(e["result"])); watch_edit = None
    elif e and e["status"] in ("failed", "cancelled"):
        watch_edit = None
    ndone = sum(1 for j in jobs_all if j["status"] == "done")
    if ndone != seen.get("done", -1):
        if seen.get("done", -1) >= 0:
            songs = list(songs_refresh(None))
        seen["done"] = ndone
    status = " \n".join(x for x in (_job_line(g), _job_line(e)) if x)
    return [queue_rows(), status if status else NO, watch_gen, watch_edit, seen, qsel] + gen_out + ed_out7 + songs


def queue_cancel(jid):
    if not jid:
        raise gr.Error("Pehle job chuno.")
    STORE.cancel(jid)
    gr.Info("Cancel bhej diya (chalta engine step khatam hote hi ruk jayega).")
    return queue_rows()


def queue_clear():
    n = STORE.clear_finished()
    gr.Info(f"{n} poori / fail jobs list se hatayi (gaane Meri Songs mein safe hain).")
    return queue_rows()


def set_songs_folder(path):
    try:
        p = LIB.set_songs_dir(path)
    except Exception as e:
        raise gr.Error(f"Ye folder use nahi ho sakta: {e}")
    try:
        demo.allowed_paths = list(getattr(demo, "allowed_paths", None) or []) + [p]
    except Exception:
        pass
    gr.Info(f"Ab naye gaane yahan save honge: {p}")
    return (gr.update(value=p), f"Songs folder: `{p}`") + tuple(songs_refresh(None))


# JS: har box ka text browser mein bhi save (localStorage). Window badalne / tab focus par agar box
# bina aapke mitaaye khali ho gaya to text khud wapas aa jaata hai.
AUTOSAVE_JS = """
<script>
(function(){
  const IDS = ["akf_custom","akf_lyrics","akf_tags","akf_negative","akf_pron","akf_preview","akf_about"];
  const cleared = {};
  function box(id){ const r=document.getElementById(id); return r ? r.querySelector("textarea, input") : null; }
  function key(id){ return "akms_"+id; }
  function put(el, v){ el.value = v; el.dispatchEvent(new Event("input", {bubbles:true})); }
  document.addEventListener("input", function(e){
    for (const id of IDS){ const el=box(id); if (el && e.target===el){
      cleared[id] = (el.value === "");
      try { localStorage.setItem(key(id), el.value); } catch(_){}
    } }
  }, true);
  function sweep(){
    for (const id of IDS){ const el=box(id); if(!el) continue;
      let saved=null; try { saved = localStorage.getItem(key(id)); } catch(_){}
      if (el.value) { if (el.value !== saved) { try { localStorage.setItem(key(id), el.value); } catch(_){} } }
      else if (saved && !cleared[id] && document.activeElement !== el) { put(el, saved); }
    }
  }
  setInterval(sweep, 1500);
  window.addEventListener("focus", function(){ setTimeout(sweep, 200); });
  document.addEventListener("visibilitychange", function(){ if(!document.hidden) setTimeout(sweep, 200); });
  window.akCopy = async function(id){
    const el=box(id); if(!el) return;
    try { await navigator.clipboard.writeText(el.value); }
    catch(err){ el.focus(); el.select(); try{ document.execCommand("copy"); }catch(_){} }
  };
  window.akPaste = async function(id){
    try { const t = await navigator.clipboard.readText(); const el=box(id); if(el && t){
      const s=el.selectionStart ?? el.value.length, en=el.selectionEnd ?? el.value.length;
      put(el, el.value.slice(0,s)+t+el.value.slice(en)); cleared[id]=false; try{localStorage.setItem(key(id), el.value);}catch(_){}
    } } catch(err){ alert("Paste ke liye box mein click karke Ctrl+V dabao."); }
  };
})();
</script>
"""


def last_song_seed():
    """v12: sabse naye gaane ka dhun number (seed) - pasand aayi dhun rakho, baaki badlo."""
    lst = [x for x in LIB.list_songs() if x.get("seed") is not None]
    if not lst:
        gr.Info("Abhi koi gaana nahi bana - pehle ek gaana banao.")
        return gr.update()
    s = lst[0]                     # list_songs: newest pehle
    gr.Info(f"'{s.get('title')}' ki dhun (number {s['seed']}) lagi. Same settings = wahi gaana; thoda badlo to milta-julta.")
    return int(s["seed"])


def dhun_preview(sheet_text, lyrics_text):
    """v14: sheet samjho + guide dhun sunao (lyrics box ke sections ke hisaab se)."""
    sh = MEL.parse_sheet(sheet_text)
    md = MEL.summary_md(sh)
    if not MEL.has_melody(sh):
        return md, gr.update(visible=False)
    sung = LP.prepare(lyrics_text, True, "", auto_tags=False) if (lyrics_text or "").strip() else ""
    y, d, marks = MEL.build_guide(sh, sung or lyrics_text, MAX_SONG)
    os.makedirs(EDIT_TMP, exist_ok=True)
    fn = os.path.join(EDIT_TMP, f"dhun_{int(time.time()*1000)}.wav")
    with open(fn, "wb") as f:
        f.write(INS.wav_bytes(y))
    md += f"  \nGuide: {int(d)} sec" + (" (lyrics box ke hisaab se)" if (lyrics_text or "").strip() else " (lyrics khali - sheet 2 baar)") + "."
    return md, gr.update(value=fn, visible=True)


def sur_text_fill(t, sa, scale, raag, taal, tempo, bpm_num):
    """v13: Sur-Taal box -> khane bharo + batao kya samjha."""
    if not (t or "").strip():
        return [gr.update()] * 6 + [""]
    c, said = ADV.sur_text_to_controls(t, sa, scale, raag, taal, tempo, bpm_num)
    real = [x for x in said if not x.startswith("SARGAM")]
    msg = ("Samjha: **" + " | ".join(real) + "** - neeche ke khane bhar diye (badal bhi sakte ho)." if real else
           "Kuch samajh nahi aaya. Aise likho: raag yaman, dadra taal, dheema, sa C# (ya: A minor, keherwa, 90 bpm).")
    if len(real) < len(said):
        msg += "  \nDHYAN: sa-re-ga-ma wali exact dhun engine nahi bajata - raag / scale se wahi rang aata hai."
    upd = [gr.update(value=c[k]) for k in ("sa", "scale", "raag", "taal", "tempo")]
    upd.append(gr.update(value=c["bpm"], visible=ADV.TEMPO.get(c["tempo"], 0) == -1))
    return upd + [msg]


def submit_suno(cm, *vals):
    """Simple mode: sirf description -> lyrics AI likhega. Custom: lyrics + style."""
    v = list(vals)
    if cm == "Simple":
        if not (v[1] or "").strip() and v[0] == "Custom (khud likho)" and not v[3]:
            raise gr.Error("Song description likho (jaise: sad hindi song, piano, female vocals).")
        if not (v[4] or "").strip():
            v[30] = ""; v[31] = ""
    return submit_generate(*v)


# ======================= VOICE OVER (naya, Nov 2026)
import voiceover as VO
VO_AI, VO_REC = "AI awaaz (script likho)", "Meri awaaz (mic / upload)"
VO_NOMUSIC, VO_MYSONG, VO_UPLOAD = "Bina music", "Meri Songs ka gaana", "Apna music upload"


def vo_songs_dd(sel=None):
    lst = LIB.list_songs()
    ids = [s["id"] for s in lst]
    return gr.update(choices=[(LIB.song_label(s), s["id"]) for s in lst], value=sel if sel in ids else (ids[0] if ids else None))


def vo_made_dd(sel=None):
    fs = VO.list_made()
    return gr.update(choices=[(os.path.splitext(os.path.basename(f))[0], f) for f in fs], value=sel if sel in fs else (fs[0] if fs else None))


def vo_voice_info(label):
    return ("Voice taiyaar (offline)." if VO.is_ready(label) else
            f"Ye voice install nahi hui (~{VO.pack_mb(label)} MB). App offline hai - 1_INSTALL.bat ek baar chalao, saari awaazein aa jayengi.")


def vo_style_fn(style):
    p = VO.AD_STYLES.get(style)
    if not p:
        return [gr.update()] * 7
    return (gr.update(value=p["speed"]), gr.update(value=p["music_db"]), gr.update(value=p["duck_db"]), gr.update(value=p["intro"]),
            gr.update(value=p["tail"]), gr.update(value=p["fade"]), gr.update(value=True))


def vo_preview_fn(script, label, to_deva, pron, ad_mode=False):
    t = VO.preview_text(script, label, to_deva, pron, ad_mode)
    return t, script, ("_Ye text bola jayega. Yahan theek karo - wahi bola jayega (jab tak upar script na badlo)._" if t else "_Script khali hai._")


def vo_src_switch(src):
    return gr.update(visible=src == VO_AI), gr.update(visible=src == VO_REC)


def vo_music_switch(m):
    return gr.update(visible=m == VO_MYSONG), gr.update(visible=m == VO_UPLOAD), gr.update(visible=m != VO_NOMUSIC)


def vo_make(src, script, label, speed, to_deva, pron, preview, prev_src, rec, consent, msrc, song_id, mfile,
            voice_db, music_db, duck_db, intro, tail, fade_out, loop, title, ad_mode=False, progress=gr.Progress()):
    hide = gr.update(value=None, visible=False)
    try:
        music = None
        if msrc == VO_MYSONG:
            if not song_id:
                raise ValueError("Meri Songs mein koi gaana chuno (ya 'Bina music').")
            music = LIB.song(song_id)["path"]
        elif msrc == VO_UPLOAD:
            if not mfile:
                raise ValueError("Music file upload karo (ya 'Bina music').")
            music = mfile
        kw = dict(music_path=music, voice_db=float(voice_db), music_db=float(music_db), duck_db=float(duck_db),
                  intro=float(intro), tail=float(tail), fade_out=float(fade_out), loop_music=bool(loop), title=title)
        log = lambda m: progress(0.5, desc=m)
        progress(0.05, desc="Shuru...")
        if src == VO_AI:
            if not (script or "").strip():
                raise ValueError("Script likho - jo bolna hai.")
            use_prev = bool((preview or "").strip()) and (prev_src or "") == (script or "")
            text = preview if use_prev else script
            r = VO.make("ai", text, label, speed, False if use_prev else to_deva, "" if use_prev else pron,
                        ad_mode=False if use_prev else bool(ad_mode), log=log, **kw)
        else:
            if not consent:
                raise ValueError("Permission tick lagao: ye aapki apni awaaz hai, ya bolne wale ne permission di hai.")
            r = VO.make("rec", script if (script or "").strip() else "", rec_path=rec, log=log, **kw)
        progress(1.0, desc="Taiyaar")
        i = r["info"]
        md = (f"**Voice over taiyaar - {r['sec']} sec**  \nAwaaz: {i['voice']}" + (f"  |  Music: {i['music']}" if i["music"] else "  |  Bina music") +
              f"  \nFolder: `{VO.out_dir()}`" + ("  \n_" + VO.NOTE + "_" if i["ai_generated"] else ""))
        return (md, r["mp3"], gr.update(value=r["mp3"], visible=True), gr.update(value=r["voice_wav"], visible=True), vo_made_dd(r["mp3"]))
    except Exception as e:
        return (f"**Dikkat:** {e}", None, hide, hide, gr.update())

CSS = """
.gradio-container{max-width:1280px!important}
textarea{user-select:text!important;-webkit-user-select:text!important}
#ak_top{display:flex;align-items:center;justify-content:space-between}
#ak_create_btn{background:linear-gradient(90deg,#ff7a18,#ff3d77)!important;color:#fff!important;font-size:20px!important;font-weight:800!important;border:none!important;border-radius:14px!important;min-height:56px}
#ak_mode{border:none!important}
#ak_desc textarea{font-size:16px!important}
.ak-card{border-radius:16px!important}
#ak_hint{opacity:.75;font-size:13px}
"""
DARK_JS = "<script>(function(){function d(){document.body&&document.body.classList.add('dark');document.documentElement.classList.add('dark');}d();document.addEventListener('DOMContentLoaded',d);})();</script>"
MODE_SIMPLE, MODE_CUSTOM = "Simple", "Custom"


REMIX_HTML = os.path.join(HERE, "assets", "remix", "index.html")
def open_remix():
    """Remix Studio (browser Web Audio app) isi PC ke default browser mein kholo."""
    import webbrowser, pathlib
    if not os.path.isfile(REMIX_HTML):
        raise gr.Error("Remix Studio files nahi mili (assets/remix). Update dobara chalao.")
    ak_open_window(pathlib.Path(REMIX_HTML).as_uri(), name="remix")
    return "Remix Studio alag window mein khul gaya. Gaana 'Meri Songs' folder se upload kar sakte ho."

with gr.Blocks(title="AK Song Generator") as demo:
    gr.HTML(ak_header("AK SONG GENERATOR", "Likho, Create dabao, gaana taiyaar  |  100% OFFLINE"))
    ls_store = gr.BrowserState({}, storage_key="akmedia_music_drafts")
    preview_src = gr.State("")
    hist_step = gr.State(0)
    voice_auto = gr.State(False)
    with gr.Tabs():
        # ======================= CREATE
        with gr.Tab("Create"):
            with gr.Row(equal_height=False):
                # ---------- LEFT: likho aur Create
                with gr.Column(scale=2, min_width=360, variant="panel", elem_classes="ak-card"):
                    create_mode = gr.Radio([MODE_SIMPLE, MODE_CUSTOM], value=MODE_SIMPLE, show_label=False, elem_id="ak_mode")
                    custom = gr.Textbox(label="Song description", lines=4, elem_id="akf_custom",
                                        placeholder="e.g. romantic hindi song about monsoon, soft female vocals, guitar and flute")
                    negative = gr.Textbox(label="Negative - ye NAHI chahiye (optional)", elem_id="akf_negative", lines=1,
                                          placeholder="e.g. rap, autotune, lofi beat, edm, english words, female vocal")
                    with gr.Group(visible=False) as custom_box:
                        lyrics = gr.Textbox(label="Lyrics", lines=10, elem_id="akf_lyrics",
                                            placeholder="[verse]\nSubah ki pehli kiran...\n\n[chorus]\nGulab jal, roz ka saath...\n\nKhali chhodo to AI khud likhega.")
                        with gr.Row():
                            for t in ("[verse]", "[chorus]", "[bridge]", "[outro]"):
                                gr.Button(t, size="sm", min_width=60).click(lambda l, t=t: (l or "") + ("\n\n" if l else "") + t + "\n", lyrics, lyrics)
                        with gr.Row():
                            paste_btn = gr.Button("Paste", size="sm")
                            undo_btn = gr.Button("Pichla text wapas lao", size="sm")
                            ai_ly_btn = gr.Button("AI se lyrics likhwao", size="sm", variant="secondary")
                            struct = gr.Dropdown(list(ADV.STRUCTURES.keys()), value=None, label="Dhaancha", scale=2)
                        struct.change(lambda k, l: (l or "") + ADV.STRUCTURES.get(k, "") if k else l, [struct, lyrics], lyrics)
                        hint = gr.Markdown("", elem_id="ak_hint")
                    with gr.Row():
                        instrumental = gr.Checkbox(label="Instrumental (no vocals)", value=False)
                        lang = gr.Dropdown(list(LANGS.keys()), value="Hindi", label="Language", scale=1)
                    with gr.Row():
                        preset = gr.Dropdown(list(PRESETS.keys()), value="Custom (khud likho)", label="Genre (optional)", scale=2)
                        duration = gr.Dropdown(list(DUR.keys()), value="3 min (full song)", label=BADGE_BASE["duration"], scale=2)
                    # ---------- v12: Sur / Scale / Raag / Taal / BPM ab main screen par
                    with gr.Group():
                        gr.Markdown("**Sur / Scale / Raag / Taal / Speed** - jo chuno wahi lagega, baaki Auto")
                        # ---------- v13: apne shabdon mein likho, app samajh ke neeche ke khane bharega
                        with gr.Row():
                            sur_text = gr.Textbox(label="Sur-Taal apne shabdon mein (optional)", scale=4, lines=1,
                                                  placeholder="jaise: raag yaman, dadra taal, dheema, sa C#   |   A minor, keherwa, 90 bpm   |   bhairavi bhajan, kaali 2")
                            sur_text_btn = gr.Button("Samjho", size="sm", scale=1)
                        sur_text_md = gr.Markdown("")
                        with gr.Row():
                            sa = gr.Dropdown(list(ADV.SA.keys()), value="Auto (AI chune)", label=BADGE_BASE["sa"])
                            scale = gr.Dropdown(list(ADV.SCALE.keys()), value="Auto (AI chune)", label=BADGE_BASE["scale"])
                            raag = gr.Dropdown(list(ADV.RAAG.keys()), value="Koi nahi", label="Raag")
                        with gr.Row():
                            taal = gr.Dropdown(list(ADV.TAAL.keys()), value="Auto (AI chune)", label=BADGE_BASE["taal"])
                            tempo = gr.Dropdown(list(ADV.TEMPO.keys()), value="Auto (AI chune)", label=BADGE_BASE["tempo"])
                            bpm_num = gr.Number(label="Apna BPM (30-300)", value=100, precision=0, visible=False)
                        sur_md = gr.Markdown(ADV.summary("", "", "", "", "", 0))
                    # ---------- v14: Dhun sheet - apni likhi dhun (Sargam / C4 D4 / Chords)
                    with gr.Accordion("Dhun sheet - apni dhun likho / paste karo (optional)", open=False):
                        dhun_sheet = gr.Textbox(label="Dhun sheet", lines=8, max_lines=40,
                                                placeholder="Scale: G Major | 106 BPM | 4/4\nChords: G -> Em -> C -> D\n\ndhoop do pal ki (G -> Em)\nPa Pa Dha Pa Ga | Re Ga Re Sa Re\n\n"
                                                            "Har lyric line ke neeche uske sur. Sa' = upar ka Sa, .Ni = neeche ka Ni, re(k) = komal, - = sur lamba. C4 D4 A5 bhi chalega.")
                        with gr.Row():
                            dhun_strength = gr.Radio(list(MEL.STRENGTH.keys()), value="Medium", label="Dhun kitni pakki",
                                                     info="Pakki = dhun zyada waisi hi, par awaaz thodi kam natural ho sakti hai. Halki = AI ko thodi aazadi.", scale=3)
                            dhun_btn = gr.Button("Samjho + dhun suno", size="sm", scale=1)
                        dhun_md = gr.Markdown("")
                        dhun_audio = gr.Audio(label="Sheet ki dhun (guide)", interactive=False, visible=False)
                    with gr.Group():
                        control = gr.Radio(list(ADV.CONTROL.keys()), value=ADV.CONTROL_DEFAULT, label="AI kitna maane",
                                           info="Strict = sirf aapka likha (description, sur, taal), AI apni taraf se kuch nahi jodta")
                        with gr.Row():
                            seed = gr.Number(label="Dhun number (-1 = nayi dhun; pasand aayi dhun ka number daalo)", value=-1, precision=0, scale=3)
                            seed_last_btn = gr.Button("Pichle gaane ki dhun", size="sm", scale=1)
                    with gr.Row():
                        quality = gr.Radio([Q_FAST, Q_BEST] + ([Q_XL] if xl_available() else []), value=Q_FAST, label="Quality",
                                           info=None if xl_available() else "XL quality ke liye 4_XL_DOWNLOAD.bat chalao (graphics card wale PC par)")
                        variations = gr.Slider(1, 3, value=1, step=1, label="Kitne gaane ek saath (2 = Suno jaisa, time double)")
                    with gr.Row():
                        desi_cb = gr.Checkbox(label="Desi Style (RagaLoRA - Bollywood / ghazal / qawwali / bhajan)", value=False,
                                              interactive=desi_available(),
                                              info=None if desi_available() else "adapters\\RagaLoRA nahi mila - 1_INSTALL.bat dobara chalao")
                        desi_sc = gr.Slider(0.3, 1.0, value=0.8, step=0.05, label="Desi Style taakat")
                    with gr.Row():
                        var_cb = gr.Checkbox(label="Har baar nayi dhun (Variety) - Auto sur / taal / tempo / instruments badlega", value=True)
                        var_st = gr.Radio(["Halka", "Medium", "Zyada"], value="Medium", label="Variety kitni")
                    var_cb.change(lambda v: VARIETY.__setitem__("on", bool(v)), var_cb, None)
                    var_st.change(lambda v: VARIETY.__setitem__("strength", v), var_st, None)
                    desi_cb.change(lambda v: DESI.__setitem__("on", bool(v)), desi_cb, None)
                    desi_sc.change(lambda v: DESI.__setitem__("scale", float(v)), desi_sc, None)
                    with gr.Group():
                        gr.Markdown("**Meri awaaz (optional)** - saved voice chuno, ya nayi recording daal ke tick lagao. Khali chhodo to AI ki awaaz.")
                        voice_dd = gr.Dropdown([NO_VOICE] + LIB.list_voices(), value=NO_VOICE, label="Kiski awaaz mein gaana?")
                        voice_info_md = gr.Markdown("")
                        with gr.Accordion("+ Nayi awaaz (record / upload)", open=False):
                            ref_voice = gr.Audio(label="20-30 sec clean recording (WAV/MP3)", type="filepath", format="wav", sources=["upload", "microphone"])
                            consent = gr.Checkbox(label="Ye meri awaaz hai, ya singer ne written permission di hai", value=False)
                            with gr.Row():
                                voice_name = gr.Textbox(label="Naam", placeholder="e.g. Meri awaaz", scale=3)
                                voice_save_btn = gr.Button("Voice save karo", size="sm", scale=1)
                        with gr.Accordion("Saved voice: suno / naam badlo / delete", open=False):
                            voice_prev = gr.Audio(label="Preview", type="filepath", interactive=False)
                            with gr.Row():
                                voice_new_name = gr.Textbox(label="Naya naam", scale=2)
                                voice_ren_btn = gr.Button("Naam badlo", size="sm")
                                voice_del_btn = gr.Button("Delete", size="sm", variant="stop")
                            with gr.Row(visible=False) as voice_confirm:
                                voice_confirm_md = gr.Markdown("")
                                voice_del_yes_btn = gr.Button("Haan, delete karo", size="sm", variant="stop")
                                voice_del_no_btn = gr.Button("Nahi", size="sm")
                    btn = gr.Button("Create", variant="primary", size="lg", elem_id="ak_create_btn")
                    auto_md = gr.HTML("")
                    # ---------- More options (sab optional)
                    with gr.Accordion("More options - style reference, awaaz / saaz, uchchaaran", open=False):
                        with gr.Tab("Style reference"):
                            insp_file = gr.File(label="Pasand ka gaana (MP3 / WAV / M4A) - sirf vibe li jaati hai", file_types=[".mp3", ".wav", ".m4a"], type="filepath")
                            insp_btn = gr.Button("Gaana suno aur settings bharo", size="sm")
                            insp_strength = gr.Radio(INS_STRENGTHS, value="Halka", label="Inspiration strength")
                            insp_md = gr.Markdown("**" + INS.NOTE_TEXT + "**")
                        with gr.Tab("Awaaz / Saaz"):
                            vstyles = gr.Dropdown(list(VOCAL_STYLES.keys()), multiselect=True, max_choices=4, label=BADGE_BASE["vstyles"])
                            mstyles = gr.Dropdown(list(MUSIC_STYLES.keys()), multiselect=True, max_choices=4, label=f"Music styles ({len(MUSIC_STYLES)})")
                            instr = gr.Dropdown(INSTRUMENTS, multiselect=True, max_choices=10, label=BADGE_BASE["instr"])
                        with gr.Tab("Lyrics accuracy"):
                            exact = gr.Checkbox(True, label="EXACT LYRICS - meri lyrics bilkul waise hi gaao")
                            to_deva = gr.Checkbox(True, label="Roman Hinglish ko Devanagari mein badal ke gaao")
                            auto_len = gr.Checkbox(True, label="Lyrics lambi ho to length khud badhao")
                            pron_dict = gr.Textbox(label="Galat bole to sahi likho (shabd = kaise bolna hai)", lines=3, elem_id="akf_pron",
                                                   placeholder="pyaar = प्यार\nmohabbat = mo-hab-bat")
                            prev_btn = gr.Button("Preview - AI kya gaayega", size="sm")
                            preview = gr.Textbox(label="AI ye gaayega (edit kar sakte ho)", lines=5, elem_id="akf_preview")
                            with gr.Row():
                                word_check = gr.Checkbox(True, label="Word Check (galat shabd laal)")
                                best_take = gr.Checkbox(False, label="Auto best take (time zyada)", visible=False)
                            takes = gr.Slider(2, 4, value=2, step=1, label="Kitne takes", visible=False)
                        with gr.Tab("Pro"):
                            mode = gr.Radio(["Auto - AI sab khud chunega", "Manual - Tags, Seed, Creativity main dunga"], value="Auto - AI sab khud chunega", label="MODE")
                            with gr.Group(visible=False) as advbox:
                                moods = gr.Dropdown(ADV.MOOD_TAGS, multiselect=True, max_choices=6, label=BADGE_BASE["moods"])
                                prods = gr.Dropdown(ADV.PROD_TAGS, multiselect=True, max_choices=6, label="Sound / era tags")
                                tags_text = gr.Textbox(label="Apne style tags (comma se)", elem_id="akf_tags", placeholder="e.g. tabla solo, sad violin")
                                with gr.Row():
                                    creativity = gr.Slider(0.5, 1.2, value=0.85, step=0.05, label="Creativity")
                                enrich = gr.Checkbox(False, label="AI mere tags ko sudhaare")
                            mode.change(lambda m: gr.update(visible=m.startswith("Manual")), mode, advbox)
                            about_box = gr.Textbox(label="About Song (saari settings ek text mein)", lines=6, elem_id="akf_about",
                                                   placeholder="Sur: C# / Scale: minor / Taal: Keherwa / BPM: 92 / Mood: romantic")
                            with gr.Row():
                                about_fill = gr.Button("Fields mein bharo", size="sm")
                                about_copy = gr.Button("Copy", size="sm")
                                about_paste = gr.Button("Paste", size="sm")
                            about_msg = gr.Markdown("")
                # ---------- RIGHT: results 
                with gr.Column(scale=3, min_width=420):
                    q_status = gr.Markdown("")
                    a1 = gr.Audio(label="Aapka gaana", type="filepath")
                    a2 = gr.Audio(label="Version 2", type="filepath", visible=False)
                    a3 = gr.Audio(label="Version 3", type="filepath", visible=False)
                    with gr.Accordion("Lyrics / details / Word Check", open=False):
                        wc_out = gr.HTML(label="Word Check")
                        info = gr.Textbox(label="Lyrics / details", lines=10)
                    gr.Markdown("### Meri Songs")
                    with gr.Row():
                        songs_count = gr.Markdown("")
                        songs_refresh_btn = gr.Button("Refresh", size="sm", scale=0, min_width=100)
                    song_df = gr.Dataframe(headers=SONG_HEADERS, value=None, interactive=False, wrap=True, max_height=300,
                                           label="Line par click karke chuno")
                    song_ids = gr.State([])
                    song_dd = gr.Dropdown([], value=None, label="Gaana")
                    song_play = gr.Audio(label="Play", type="filepath", interactive=False)
                    with gr.Row():
                        song_dl = gr.DownloadButton("Download", value=None, visible=False, size="sm")
                    song_md = gr.Markdown("")
        # ======================= VOICE OVER
        with gr.Tab("Voice Over"):
            with gr.Row(equal_height=False):
                with gr.Column(scale=2, min_width=360, variant="panel", elem_classes="ak-card"):
                    vo_src = gr.Radio([VO_AI, VO_REC], value=VO_AI, show_label=False)
                    vo_script = gr.Textbox(label="Script (jo bolna hai)", lines=7, elem_id="akf_vo_script",
                                           placeholder="Namaste dosto! AK Media mein aapka swagat hai.\nAaj ka offer bahut khaas hai. [pause 1]\n\nAbhi call karo!\n\n(Khali line = lamba pause, [pause 2] = 2 sec ruko)")
                    with gr.Row():
                        vo_ad = gr.Checkbox(True, label="Ad / commercial script mode (quotes, ..., CAPS heading jaise PILLOW apne aap saaf)", scale=3)
                        vo_style = gr.Dropdown(list(VO.AD_STYLES.keys()), value="Normal (apni setting)", label="Ad style (speed + music set)", scale=2)
                        vo_sample = gr.Button("Sample ad script", size="sm", scale=0, min_width=130)
                    with gr.Group() as vo_ai_box:
                        with gr.Row():
                            vo_voice = gr.Dropdown(list(VO.VOICES.keys()), value=VO.DEFAULT_VOICE, label="AI awaaz", scale=2)
                            vo_speed = gr.Dropdown(list(VO.SPEEDS.keys()), value="Normal", label="Speed", scale=1)
                        vo_voice_md = gr.Markdown(vo_voice_info(VO.DEFAULT_VOICE))
                        with gr.Accordion("Uchchaaran (sahi bolna)", open=False):
                            vo_to_deva = gr.Checkbox(True, label="Roman Hinglish ko Hindi script mein badlo (English shabd English hi rahenge)")
                            vo_pron = gr.Textbox(label="Galat bole to sahi likho (shabd = kaise bolna hai)", lines=2, elem_id="akf_vo_pron",
                                                 placeholder="AK = ए के\nswagat = स्वागत")
                            vo_prev_btn = gr.Button("Preview - AI kya bolega", size="sm")
                            vo_preview = gr.Textbox(label="AI ye bolega (edit kar sakte ho)", lines=4)
                            vo_prev_md = gr.Markdown("")
                    with gr.Group(visible=False) as vo_rec_box:
                        vo_rec = gr.Audio(label="Apni awaaz record karo ya file do (WAV / MP3 / M4A)", type="filepath", sources=["microphone", "upload"])
                        vo_consent = gr.Checkbox(False, label="Ye meri awaaz hai, ya bolne wale ne permission di hai")
                        gr.Markdown("_Recording apne aap saaf hoti hai: shuru/aakhir ka sannata kat-ta hai, volume barabar._")
                    vo_music_src = gr.Radio([VO_NOMUSIC, VO_MYSONG, VO_UPLOAD], value=VO_MYSONG, label="Background music")
                    with gr.Row(visible=True) as vo_song_box:
                        vo_song = gr.Dropdown([], value=None, label="Meri Songs se gaana", scale=4)
                        vo_song_ref = gr.Button("Refresh", size="sm", scale=0, min_width=90)
                    vo_mfile = gr.Audio(label="Music file (MP3 / WAV / M4A)", type="filepath", sources=["upload"], visible=False)
                    with gr.Accordion("Mix settings", open=False, visible=True) as vo_mix_box:
                        with gr.Row():
                            vo_music_db = gr.Slider(-30, -3, value=-14, step=1, label="Music volume (dB)")
                            vo_duck = gr.Slider(0, 20, value=10, step=1, label="Awaaz par music kitna dheema (dB)")
                        with gr.Row():
                            vo_intro = gr.Slider(0, 10, value=2, step=0.5, label="Awaaz se pehle music (sec)")
                            vo_tail = gr.Slider(0, 10, value=3, step=0.5, label="Awaaz ke baad music (sec)")
                        with gr.Row():
                            vo_fade = gr.Slider(0, 8, value=2.5, step=0.5, label="Aakhir mein fade out (sec)")
                            vo_loop = gr.Checkbox(True, label="Music chhota ho to repeat karo")
                    with gr.Row():
                        vo_voice_db = gr.Slider(-6, 6, value=0, step=1, label="Awaaz volume (dB)", scale=2)
                        vo_title = gr.Textbox(label="Naam (optional)", placeholder="e.g. Diwali sale ad", scale=2)
                    vo_btn = gr.Button("Voice Over banao", variant="primary", size="lg")
                with gr.Column(scale=3, min_width=420):
                    vo_status = gr.Markdown("_Script likho (ya apni awaaz do), music chuno, 'Voice Over banao' dabao. "
                                            "Sab kuch aapke PC par offline banta hai._")
                    vo_out = gr.Audio(label="Voice over (music ke saath)", type="filepath", interactive=False)
                    with gr.Row():
                        vo_dl = gr.DownloadButton("Download MP3", value=None, visible=False, size="sm")
                        vo_dl_voice = gr.DownloadButton("Sirf awaaz (WAV)", value=None, visible=False, size="sm")
                    gr.Markdown("### Mere Voice Overs")
                    with gr.Row():
                        vo_made = gr.Dropdown([], value=None, label="Pichle voice overs (Desktop\\AK VOICEOVERS)", scale=4)
                        vo_made_ref = gr.Button("Refresh", size="sm", scale=0, min_width=90)
                    vo_made_play = gr.Audio(label="Play", type="filepath", interactive=False)
                    gr.Markdown("_" + VO.NOTE + "_")
        # ======================= LIBRARY details
        with gr.Tab("Library"):
            with gr.Row():
                song_title_box = gr.Textbox(label="Naam", scale=3)
                song_ren_btn = gr.Button("Naam badlo", size="sm", scale=1)
            song_about_view = gr.Textbox(label="Is gaane ki settings", lines=8, interactive=False)
            with gr.Row():
                song_same_seed = gr.Checkbox(False, label="Same seed bhi (bilkul wahi gaana)")
                song_with_lyrics = gr.Checkbox(True, label="Lyrics bhi wapas lao")
            with gr.Row():
                song_load_btn = gr.Button("Settings wapas lao (Create tab mein)", size="sm", variant="primary")
                song_del_btn = gr.Button("Delete", size="sm", variant="stop")
            with gr.Row(visible=False) as song_confirm:
                song_confirm_md = gr.Markdown("")
                song_del_yes_btn = gr.Button("Haan, delete karo", size="sm", variant="stop")
                song_del_no_btn = gr.Button("Nahi", size="sm")
            song_msg = gr.Markdown("")
        # ======================= EDIT
        with gr.Tab("Edit"):
            ed_md = gr.Markdown("_Create tab ki 'Meri Songs' list mein gaana chuno._")
            ed_wc = gr.State(None)
            ed_line_idx = gr.State(None)
            ed_meta = gr.State(None)
            with gr.Row():
                with gr.Column(scale=1):
                    ed_ver = gr.Dropdown([], value=None, label="Version (A)")
                    ed_ver_play = gr.Audio(label="Version A", type="filepath", interactive=False)
                with gr.Column(scale=1):
                    ed_cmp = gr.Dropdown([], value=None, label="Compare: Version (B)")
                    ed_cmp_play = gr.Audio(label="Version B", type="filepath", interactive=False)
            with gr.Row():
                ed_cur_btn = gr.Button("Version A ko current banao", size="sm")
                ed_undo_btn = gr.Button("Undo", size="sm")
            ed_wc_btn = gr.Button("Word check (timing ke saath)", size="sm")
            ed_score = gr.Markdown("")
            with gr.Row():
                ed_lines = gr.Dataframe(headers=["Line", "Start s", "End s", "Match", "Text", "Galat shabd"], value=None, interactive=False, wrap=True,
                                        max_height=300, label="Lines (click karo)", scale=3)
                ed_words = gr.Dataframe(headers=["Line", "Shabd", "Start s", "End s", "Match"], value=None, interactive=False, max_height=300,
                                        label="Kam match wale shabd", scale=2)
            with gr.Row():
                ed_start = gr.Slider(0, 480, value=0, step=0.1, label="Start (sec)")
                ed_end = gr.Slider(0, 480, value=5, step=0.1, label="End (sec)")
            ed_prev_btn = gr.Button("Is hisse ka preview suno", size="sm")
            ed_prev = gr.Audio(label="Chuna hua hissa", type="filepath", interactive=False)
            ed_line_text = gr.Textbox(label="Is line ka naya text (khali = wahi)", lines=2)
            ed_redo_btn = gr.Button("Ye hissa dobara banao (2 takes)", variant="primary")
            with gr.Accordion("Music badlo - mood / instruments / tags", open=False):
                ed_scope = gr.Radio(["Sirf chuna hua hissa (Start-End)", "Poora gaana"], value="Sirf chuna hua hissa (Start-End)", label="Kahan")
                with gr.Row():
                    ed_moods = gr.Dropdown(ADV.MOOD_TAGS, multiselect=True, max_choices=4, label="Naya mood")
                    ed_instr = gr.Dropdown(INSTRUMENTS, multiselect=True, max_choices=6, label="Naye instruments")
                ed_tags = gr.Textbox(label="Aur tags", placeholder="e.g. more energetic drums")
                ed_strength = gr.Radio(list(SE.CHANGE.keys()), value="Medium", label="Kitna badle")
                ed_music_btn = gr.Button("Music badlo (2 takes)", variant="secondary")
            with gr.Accordion("Gaana aage badhao (Extend) - 8 min tak", open=False):
                gr.Markdown("Gaane ke aakhir se naya hissa judta hai (wahi sur, taal, awaaz). Naye lyrics likho ya khali chhodo (outro banega). 2 takes milenge.")
                with gr.Row():
                    ext_sec = gr.Dropdown([("15 sec", 15), ("30 sec", 30), ("45 sec", 45), ("60 sec", 60), ("90 sec", 90)], value=30, label="Kitna aage", scale=1)
                    ext_lyrics = gr.Textbox(label="Naye lyrics (optional, [chorus] jaise tag bhi likh sakte ho)", lines=4, scale=3)
                ext_btn = gr.Button("Extend karo (2 takes)", variant="secondary")
            ed_takes_md = gr.Markdown("")
            with gr.Group(visible=False) as ed_takes_box:
                with gr.Row():
                    ed_t1 = gr.Audio(label="Take 1", type="filepath", interactive=False)
                    ed_t2 = gr.Audio(label="Take 2", type="filepath", interactive=False)
                with gr.Row():
                    ed_keep1 = gr.Button("Take 1 rakho", size="sm", variant="primary")
                    ed_keep2 = gr.Button("Take 2 rakho", size="sm", variant="primary")
        # ======================= QUEUE + SETTINGS
        with gr.Tab("Stems + Mixer"):
            gr.Markdown("**Asli Stems** - AI (Demucs) gaane ko 6 hisson mein todta hai: awaaz, drums, bass, guitar, piano, baaki. "
                        "Phir har hisse ka volume / mute / left-right set karke naya mix banao, ya stems ZIP le jao kisi bhi DAW mein "
                        "(FL Studio, Reaper, Cakewalk, BandLab). Sab PC par, CPU par 3 min gaane mein ~2-6 minute. "
                        "Upload sirf apne ya permission wale gaane ka karo.")
            st_files = gr.State({})
            with gr.Row():
                st_song = gr.Dropdown([], value=None, label="Meri Songs se gaana", scale=4)
                st_ref = gr.Button("Refresh", size="sm", scale=0, min_width=90)
                st_up = gr.Audio(label="Ya file daalo (MP3/WAV)", type="filepath", scale=3)
            st_btn = gr.Button("Stems banao", variant="primary", interactive=STEMS.available())
            st_msg = gr.Markdown("" if STEMS.available() else "Stems engine install nahi hai - 1_INSTALL.bat dobara chalao.")
            st_zip = gr.File(label="Saare stems (ZIP)", visible=False)
            st_play, st_gain, st_mute, st_pan = [], [], [], []
            for n in STEM_ORDER:
                with gr.Row():
                    st_play.append(gr.Audio(label=STEMS.NAMES_HI[n], type="filepath", interactive=False, visible=False, scale=4))
                    with gr.Column(scale=2, min_width=200):
                        st_gain.append(gr.Slider(-24, 12, value=0, step=1, label="Volume (dB)"))
                        with gr.Row():
                            st_mute.append(gr.Checkbox(False, label="Mute"))
                            st_pan.append(gr.Slider(-1, 1, value=0, step=0.1, label="Left / Right"))
            with gr.Row():
                st_pre = gr.Dropdown(["Normal", "Karaoke (bina awaaz)", "Sirf awaaz (acapella)", "Awaaz aage",
                                      "Bass + drums zyada", "Unplugged (bina drums)"], value="Normal", label="Jhatpat preset", scale=2)
                st_save = gr.Checkbox(True, label="Mix ko Meri Songs mein naya version banao", scale=2)
                st_mix_btn = gr.Button("Mix banao", variant="primary", scale=1)
            st_mix_out = gr.Audio(label="Naya mix", type="filepath", interactive=False)
            st_ref.click(stems_song_choices, None, st_song, queue=False)
            st_btn.click(stems_run, [st_song, st_up], [st_files, st_zip, st_msg] + st_play)
            st_pre.change(stems_preset, st_pre, st_gain + st_mute + st_pan, queue=False)
            st_mix_btn.click(stems_mix, [st_files, st_song, st_save] + st_gain + st_mute + st_pan, [st_mix_out, st_msg])
        with gr.Tab("Meri Awaaz (Voice Clone)"):
            gr.Markdown("**Asli Voice Clone** - koi bhi gaana chuno, AI uski awaaz ko aapki awaaz mein badal dega, music wahi rahega. "
                        "Training nahi chahiye: 5-25 sec ki saaf recording kaafi hai (bina music, shaant kamre mein, ho sake to gaate hue). "
                        "CPU par 3 min ke gaane mein kaafi minute lagte hain. Sirf apni awaaz ya permission wali awaaz use karo."
                        + ("" if VC.available() else "  \n_Voice Clone abhi install nahi hai - 1_INSTALL.bat dobara chalao._"))
            with gr.Row():
                vc_song = gr.Dropdown([], value=None, label="Meri Songs se gaana", scale=4)
                vc_ref_btn = gr.Button("Refresh", size="sm", scale=0, min_width=100)
                vc_up = gr.Audio(label="Ya gaana file daalo", type="filepath", scale=3)
            with gr.Row():
                vc_voice = gr.Dropdown([NO_VOICE] + LIB.list_voices(), value=NO_VOICE, label="Saved voice", scale=2)
                vc_ref = gr.Audio(label="Ya nayi recording (5-25 sec)", type="filepath", sources=["upload", "microphone"], scale=3)
            vc_consent = gr.Checkbox(False, label="Ye meri awaaz hai, ya singer ne written permission di hai")
            with gr.Row():
                vc_q = gr.Radio(list(VC.STEPS.keys()), value="Achha (30 steps)", label="Quality")
                vc_semi = gr.Slider(-12, 12, value=0, step=1, label="Sur upar/neeche (ladka<->ladki: +-12)")
                vc_vol = gr.Slider(-6, 6, value=0, step=0.5, label="Awaaz volume (dB)")
            with gr.Row():
                vc_save = gr.Checkbox(True, label="Meri Songs mein naya version banao")
                vc_btn = gr.Button("Meri awaaz mein badlo", variant="primary")
            vc_out = gr.Audio(label="Nayi awaaz wala gaana", type="filepath", interactive=False)
            vc_msg = gr.Markdown("")
            vc_ref_btn.click(stems_song_choices, None, vc_song, queue=False)
            vc_btn.click(vc_run, [vc_song, vc_up, vc_voice, vc_ref, vc_consent, vc_q, vc_semi, vc_vol, vc_save], [vc_out, vc_msg])
        with gr.Tab("Remix Studio"):
            gr.Markdown("**Remix Studio** - koi bhi gaana daalo, vocal alag karo, desi instruments lagao, WAV export karo. "
                        "Ye alag window mein khulta hai, sab aapke PC par hi chalta hai.")
            remix_btn = gr.Button("Remix Studio kholo", variant="primary")
            remix_msg = gr.Markdown("")
            remix_btn.click(open_remix, None, remix_msg, queue=False)
        with gr.Tab("Queue"):
            q_df = gr.Dataframe(headers=["Job", "Kya", "Naam", "Status", "Step / dikkat", "Koshish", "Kab"], value=None, interactive=False, wrap=True, max_height=320)
            with gr.Row():
                q_sel = gr.Dropdown([], value=None, label="Chalti job", scale=3)
                q_cancel_btn = gr.Button("Cancel karo", size="sm", variant="stop")
                q_clear_btn = gr.Button("Poori jobs hatao", size="sm")
        with gr.Tab("Settings"):
            songs_dir_box = gr.Textbox(value=LIB.SDIR, label="Meri Songs folder")
            with gr.Row():
                songs_dir_btn = gr.Button("Folder badlo", size="sm")
                songs_dir_def = gr.Button("Default: Desktop\\AK SONGS", size="sm")
            songs_dir_md = gr.Markdown(f"Songs folder: `{LIB.SDIR}`")
            gr.Markdown("Pehli baar model load 1-2 minute. CPU par 30 sec gaana approx 3-10 minute. Produced by AK MEDIA.")

    def _mode_switch(m):
        c = (m == MODE_CUSTOM)
        return (gr.update(visible=c),
                gr.update(label="Style of music" if c else "Song description",
                          placeholder="e.g. bollywood romantic, soft female vocals, guitar, flute" if c else
                          "e.g. romantic hindi song about monsoon, soft female vocals, guitar and flute"))
    create_mode.change(_mode_switch, create_mode, [custom_box, custom], queue=False)
    watch_gen = gr.State(None)
    watch_edit = gr.State(None)
    q_seen = gr.State({})
    q_timer = gr.Timer(2.0)
    preset.change(preset_changed, preset, custom)
    text_boxes = [custom, lyrics, tags_text, negative, pron_dict, preview, about_box]
    insp_state = gr.State(None)
    ctrl = {"preset": preset, "custom": custom, "lang": lang, "instrumental": instrumental, "sa": sa, "scale": scale, "raag": raag,
            "taal": taal, "tempo": tempo, "bpm_num": bpm_num, "duration": duration, "auto_len": auto_len, "moods": moods, "prods": prods,
            "mstyles": mstyles, "instr": instr, "vstyles": vstyles, "tags_text": tags_text, "negative": negative, "seed": seed,
            "creativity": creativity, "enrich": enrich, "quality": quality, "variations": variations, "mode": mode, "exact": exact,
            "to_deva": to_deva, "word_check": word_check, "best_take": best_take, "takes": takes, "insp_strength": insp_strength}
    badge_ctrls = [ctrl[k] for k in BADGE_BASE]
    for k in BADGE_BASE:   # user khud badle to AUTO badge hata do
        ctrl[k].input(lambda k=k: gr.update(label=BADGE_BASE[k]), None, ctrl[k], queue=False, show_progress="hidden")
    about_ctrls = [ctrl[k] for k in AB.KEYS]
    for c in about_ctrls:
        c.change(about_text, about_ctrls, about_box, trigger_mode="always_last", show_progress="hidden", concurrency_limit=None, queue=False)
    about_fill.click(apply_about, about_box, about_ctrls + [about_msg], queue=False)
    about_copy.click(None, None, None, js="() => { window.akCopy && window.akCopy('akf_about'); }")
    about_paste.click(None, None, None, js="() => { window.akPaste && window.akPaste('akf_about'); }")
    insp_btn.click(inspire_analyze, insp_file, [insp_md, insp_state, insp_file] + [ctrl[k] for k in INSP_FILL])
    insp_file.upload(inspire_analyze, insp_file, [insp_md, insp_state, insp_file] + [ctrl[k] for k in INSP_FILL])
    for tb in text_boxes:
        tb.change(autosave, text_boxes, ls_store, trigger_mode="always_last", show_progress="hidden",
                  concurrency_limit=None, queue=False)
    lyrics.change(lambda l: lyrics_hint(l), lyrics, hint, trigger_mode="always_last",
                  show_progress="hidden", concurrency_limit=None, queue=False)
    demo.load(restore_on_load, ls_store, text_boxes + [hint, preview_src] + [ctrl[k] for k in AB.KEYS if k not in ABOUT_IN_TEXT], queue=False).then(
        about_text, about_ctrls, about_box, queue=False)
    undo_btn.click(restore_prev, text_boxes + [hist_step], text_boxes + [hist_step], queue=False).then(
        lambda t: about_updates(t)[0] if (t or "").strip() else [gr.update() for _ in AB.KEYS], about_box, about_ctrls, queue=False)
    paste_btn.click(None, None, None, js="() => { window.akPaste && window.akPaste('akf_lyrics'); }")
    ai_ly_btn.click(ai_write_lyrics, [custom, preset, lang, quality, lyrics], lyrics)
    prev_btn.click(make_preview, [lyrics, to_deva, pron_dict], [preview, preview_src, hint], queue=False)
    # ---- Add Voice (saved voices)
    voice_save_btn.click(voice_save, [ref_voice, voice_name, consent], [voice_dd, voice_name, voice_info_md], queue=False)
    voice_dd.change(voice_pick, voice_dd, [ref_voice, consent, voice_auto, voice_prev, voice_new_name, voice_info_md, voice_confirm], queue=False)
    ref_voice.upload(voice_user_changed, voice_auto, [consent, voice_auto], queue=False)
    ref_voice.stop_recording(voice_user_changed, voice_auto, [consent, voice_auto], queue=False)
    voice_ren_btn.click(voice_rename, [voice_dd, voice_new_name], [voice_dd, voice_info_md], queue=False)
    voice_del_btn.click(voice_del_ask, voice_dd, [voice_confirm, voice_confirm_md], queue=False)
    voice_del_no_btn.click(lambda: gr.update(visible=False), None, voice_confirm, queue=False)
    voice_del_yes_btn.click(voice_del_yes, voice_dd, [voice_confirm, voice_dd], queue=False)
    # ---- Meri Songs
    songs_out = [song_dd, song_df, song_ids, songs_count]
    ed_out = [ed_md, ed_ver, ed_ver_play, ed_cmp, ed_cmp_play, ed_start, ed_end, ed_lines, ed_words, ed_score, ed_wc, ed_line_text, ed_takes_box]
    songs_refresh_btn.click(songs_refresh, song_dd, songs_out, queue=False)
    song_dd.change(song_select, song_dd, [song_play, song_dl, song_title_box, song_md, song_about_view, song_confirm], queue=False).then(
        edit_load, song_dd, ed_out, queue=False)
    song_df.select(song_df_select, song_ids, song_dd, queue=False)
    song_ren_btn.click(song_rename, [song_dd, song_title_box], songs_out, queue=False)
    song_del_btn.click(song_del_ask, song_dd, [song_confirm, song_confirm_md], queue=False)
    song_del_no_btn.click(lambda: gr.update(visible=False), None, song_confirm, queue=False)
    song_del_yes_btn.click(song_del_yes, song_dd, [song_confirm] + songs_out, queue=False)
    song_load_btn.click(song_load_settings, [song_dd, song_same_seed, song_with_lyrics], about_ctrls + [about_box, lyrics, song_msg], queue=False)
    demo.load(lambda: songs_refresh(None), None, songs_out, queue=False)
    demo.load(lambda: _voice_dd(None), None, voice_dd, queue=False)
    # ---- Song Edit
    ed_ver.change(edit_ver_play, [song_dd, ed_ver], ed_ver_play, queue=False)
    ed_cmp.change(edit_ver_play, [song_dd, ed_cmp], ed_cmp_play, queue=False)
    ed_cur_btn.click(edit_set_current, [song_dd, ed_ver], ed_out, queue=False).then(song_select, song_dd, [song_play, song_dl, song_title_box, song_md, song_about_view, song_confirm], queue=False)
    ed_undo_btn.click(edit_undo, song_dd, ed_out, queue=False).then(song_select, song_dd, [song_play, song_dl, song_title_box, song_md, song_about_view, song_confirm], queue=False)
    ed_wc_btn.click(edit_wordcheck, song_dd, [ed_lines, ed_words, ed_score, ed_wc])
    ed_lines.select(edit_pick_line, [ed_wc, song_dd], [ed_start, ed_end, ed_line_text, ed_line_idx], queue=False)
    ed_words.select(edit_pick_word, [ed_wc, song_dd], [ed_start, ed_end, ed_line_text, ed_line_idx], queue=False)
    ed_start.release(lambda: None, None, ed_line_idx, queue=False)   # slider khud chalaya = line ka text nahi badlega
    ed_end.release(lambda: None, None, ed_line_idx, queue=False)
    ed_prev_btn.click(edit_preview, [song_dd, ed_start, ed_end], ed_prev, queue=False)
    ed_in = [song_dd, ed_start, ed_end, ed_line_idx, ed_line_text, to_deva, pron_dict, ed_moods, ed_instr, ed_tags, ed_strength, ed_scope]
    ed_redo_btn.click(submit_edit("repaint"), ed_in, [watch_edit, ed_takes_md, ed_takes_box], queue=False)
    ed_music_btn.click(submit_edit("music"), ed_in, [watch_edit, ed_takes_md, ed_takes_box], queue=False)
    _ext = submit_edit("extend")
    ext_btn.click(lambda sid, sec, ly, td, pd: _ext(sid, 0, sec, None, ly, td, pd, None, None, "", "Medium", ""),
                  [song_dd, ext_sec, ext_lyrics, to_deva, pron_dict], [watch_edit, ed_takes_md, ed_takes_box], queue=False)
    for kb, k in ((ed_keep1, 0), (ed_keep2, 1)):
        kb.click(lambda sid, m, k=k: edit_keep(sid, m, k), [song_dd, ed_meta], [ed_meta] + ed_out, queue=False).then(
            song_select, song_dd, [song_play, song_dl, song_title_box, song_md, song_about_view, song_confirm], queue=False)
    btn.click(submit_suno, [create_mode, preset, custom, lang, instrumental, lyrics, duration, quality, variations, vstyles, mstyles, instr, ref_voice, consent, mode, sa, scale, raag, taal, tempo, bpm_num, moods, prods, tags_text, negative, seed, creativity, enrich,
                         exact, to_deva, pron_dict, preview, preview_src, auto_len, word_check, best_take, takes, insp_strength, insp_state, control, sur_text, dhun_sheet, dhun_strength],
              [watch_gen, q_status], queue=False)
    # v12: Sur / Taal live summary + apna BPM box + pichli dhun
    _sur_in = [sa, scale, raag, taal, tempo, bpm_num]
    for _c in _sur_in:
        _c.change(ADV.summary, _sur_in, sur_md, queue=False)
    tempo.change(lambda t: gr.update(visible=ADV.TEMPO.get(t, 0) == -1), tempo, bpm_num, queue=False)
    _sur_txt_out = [sa, scale, raag, taal, tempo, bpm_num, sur_text_md]
    dhun_btn.click(dhun_preview, [dhun_sheet, lyrics], [dhun_md, dhun_audio])
    sur_text_btn.click(sur_text_fill, [sur_text] + _sur_in, _sur_txt_out, queue=False)
    sur_text.submit(sur_text_fill, [sur_text] + _sur_in, _sur_txt_out, queue=False)
    sur_text.blur(sur_text_fill, [sur_text] + _sur_in, _sur_txt_out, queue=False)
    seed_last_btn.click(last_song_seed, None, seed, queue=False)
    assert len([a1, a2, a3, wc_out, info, about_box, auto_md] + badge_ctrls) == N_GEN_OUT
    q_timer.tick(tick, [watch_gen, watch_edit, q_seen, q_sel],
                 [q_df, q_status, watch_gen, watch_edit, q_seen, q_sel, a1, a2, a3, wc_out, info, about_box, auto_md] + badge_ctrls +
                 [ed_meta, ed_t1, ed_t2, ed_takes_md, ed_takes_box] + songs_out, queue=False, show_progress="hidden")
    q_cancel_btn.click(queue_cancel, q_sel, q_df, queue=False)
    q_clear_btn.click(queue_clear, None, q_df, queue=False)
    songs_dir_btn.click(set_songs_folder, songs_dir_box, [songs_dir_box, songs_dir_md] + songs_out, queue=False)
    songs_dir_def.click(lambda: set_songs_folder(""), None, [songs_dir_box, songs_dir_md] + songs_out, queue=False)
    demo.load(queue_rows, None, q_df, queue=False)

    # ---- Voice Over
    vo_src.change(vo_src_switch, vo_src, [vo_ai_box, vo_rec_box], queue=False)
    vo_music_src.change(vo_music_switch, vo_music_src, [vo_song_box, vo_mfile, vo_mix_box], queue=False)
    vo_voice.change(vo_voice_info, vo_voice, vo_voice_md, queue=False)
    vo_prev_src = gr.State("")
    vo_prev_btn.click(vo_preview_fn, [vo_script, vo_voice, vo_to_deva, vo_pron, vo_ad], [vo_preview, vo_prev_src, vo_prev_md], queue=False)
    vo_style.change(vo_style_fn, vo_style, [vo_speed, vo_music_db, vo_duck, vo_intro, vo_tail, vo_fade, vo_ad], queue=False)
    vo_sample.click(lambda: (VO.AD_SAMPLE, True, "English UK - Female (Emma)", VO.DEFAULT_AD_STYLE), None,
                    [vo_script, vo_ad, vo_voice, vo_style], queue=False)
    vo_song_ref.click(vo_songs_dd, vo_song, vo_song, queue=False)
    vo_made_ref.click(vo_made_dd, vo_made, vo_made, queue=False)
    vo_made.change(lambda f: f if f and os.path.isfile(f) else None, vo_made, vo_made_play, queue=False)
    vo_btn.click(vo_make, [vo_src, vo_script, vo_voice, vo_speed, vo_to_deva, vo_pron, vo_preview, vo_prev_src, vo_rec, vo_consent,
                           vo_music_src, vo_song, vo_mfile, vo_voice_db, vo_music_db, vo_duck, vo_intro, vo_tail, vo_fade, vo_loop, vo_title, vo_ad],
                 [vo_status, vo_out, vo_dl, vo_dl_voice, vo_made], concurrency_limit=1, concurrency_id="voiceover")
    demo.load(lambda: (vo_songs_dd(None), vo_made_dd(None)), None, [vo_song, vo_made], queue=False)


# ---------------------------------------------------------------- v16: apni alag App Window (browser tab nahi)
def _ak_find_window_exe():
    pf = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    cands = []
    for base in pf:
        if base:
            cands += [os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                      os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")]
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def ak_open_window(url, name="main", wait=False):
    """App ko apni alag window mein kholo: na address bar, na tabs. Window ka apna profile (sign-in/sync nahi),
    aur bahar ka har request ek band proxy (127.0.0.1:9) par jaata hai - yaani window bhi 100% offline."""
    exe = _ak_find_window_exe()
    if not exe:
        import webbrowser
        webbrowser.open(url)
        return None
    prof = os.path.join(HERE, "tools", "app_window_" + name)
    os.makedirs(prof, exist_ok=True)
    args = [exe, f"--app={url}", f"--user-data-dir={prof}", "--window-size=1400,920",
            "--no-first-run", "--no-default-browser-check", "--disable-sync", "--disable-background-networking",
            "--disable-component-update", "--disable-default-apps", "--disable-extensions", "--disable-domain-reliability",
            "--disable-client-side-phishing-detection", "--no-pings", "--metrics-recording-only", "--disable-breakpad",
            "--disable-features=Translate,OptimizationHints,MediaRouter,msEdgeSidebarV2,msImplicitSignin,EdgeCollections,msShoppingExp,msEdgeShopping,AutofillServerCommunication,InterestFeedContentSuggestions",
            "--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=127.0.0.1;localhost"]
    try:
        p = subprocess.Popen(args, creationflags=0x08000000 if os.name == "nt" else 0)
    except Exception as e:
        print("App window nahi khuli:", e)
        import webbrowser
        webbrowser.open(url)
        return None
    if wait:
        p.wait()
    return p

if __name__ == "__main__":
    import socket as _sk, webbrowser as _wb
    def _ak_port_busy(port):
        with _sk.socket(_sk.AF_INET, _sk.SOCK_STREAM) as _s:
            return _s.connect_ex(("127.0.0.1", port)) == 0
    if _ak_port_busy(UI_PORT):
        print("AK Song Generator pehle se chal raha hai - window khol rahe hain.")
        ak_open_window(f"http://127.0.0.1:{UI_PORT}/")
        raise SystemExit(0)
    start_engine()
    n = STORE.recover()
    if n: print(f"{n} adhoori job(s) mili - jahan ruka tha us step se dobara chalengi.")
    WORKER.start()
    demo.queue(default_concurrency_limit=1).launch(server_name="127.0.0.1", footer_links=["settings"], share=False, server_port=UI_PORT, inbrowser=False, prevent_thread_lock=True, favicon_path=_AKFAV, allowed_paths=[LIB.SDIR, LIB.VDIR, OUT, JOBS.JDIR, VO.out_dir()], css=CSS, head=AUTOSAVE_JS + DARK_JS, theme=gr.themes.Soft(primary_hue="orange", secondary_hue="pink", font=["Segoe UI", "system-ui", "Arial", "sans-serif"], font_mono=["Consolas", "Courier New", "monospace"]))
    print("AK Song Generator window khul rahi hai (100% offline). Window band karoge to app bhi band ho jayega.")
    _w = ak_open_window(f"http://127.0.0.1:{UI_PORT}/", wait=False)
    if _w is not None:
        _w.wait()
        time.sleep(2)
        print("Window band - app band ho raha hai. Adhoori job agli baar wahin se chalegi.")
        try: _stop()
        except Exception: pass
        try: demo.close()
        except Exception: pass
        os._exit(0)
    else:
        demo.block_thread()
