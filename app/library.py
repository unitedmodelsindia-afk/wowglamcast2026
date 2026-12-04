# AK Song Generator - "Meri saved voices" + "Meri Songs" library (sirf stdlib, koi naya model/download nahi).
# voices_saved/<naam>/ref.wav|mp3 + info.json   (permission=true tabhi save hota hai)
# <Songs folder>/<title>/<title>.mp3|wav (V1) + '<title> v2.wav' ... (Song Edit versions) + lyrics.txt + lyrics_sung.txt
#   + about.txt + info.json. Songs folder default = Desktop\AK SONGS (pehle se bana "AK Songs"/"AK SONGS" ho to wahi), Settings se badal sakte ho.
# voices_saved/ app folder mein; installer ise kabhi nahi chhoota (build.py exclude karta hai), update par safe.
# Uninstall "data bhi delete karo?" = Yes par voices_saved mitta hai; Desktop ka AK SONGS kabhi nahi.
import os, re, json, shutil, datetime, wave

HERE = os.path.dirname(os.path.abspath(__file__))
VDIR = os.environ.get("AK_VOICES_DIR", os.path.join(HERE, "voices_saved"))
SETTINGS = os.environ.get("AK_SETTINGS_FILE", os.path.join(HERE, "user_settings.json"))   # installer kabhi nahi chhoota
SONGS_FOLDER_NAME = "AK SONGS"


def desktop_dir():
    """Asli Desktop (OneDrive wala Desktop bhi). Windows: Known Folder API -> registry -> OneDrive/Desktop -> ~/Desktop."""
    if os.name == "nt":
        try:
            import ctypes, uuid
            from ctypes import wintypes
            class GUID(ctypes.Structure):
                _fields_ = [("d1", wintypes.DWORD), ("d2", wintypes.WORD), ("d3", wintypes.WORD), ("d4", ctypes.c_ubyte * 8)]
            u = uuid.UUID("{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}")   # FOLDERID_Desktop
            g = GUID(u.fields[0], u.fields[1], u.fields[2], (ctypes.c_ubyte * 8).from_buffer_copy(u.bytes[8:]))
            out = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(out)) == 0:
                path = out.value; ctypes.windll.ole32.CoTaskMemFree(out)
                if path and os.path.isdir(path):
                    return path
        except Exception:
            pass
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                path = os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0])
                if os.path.isdir(path):
                    return path
        except Exception:
            pass
        up = os.environ.get("USERPROFILE", os.path.expanduser("~"))
        for od in [os.environ.get("OneDrive"), os.environ.get("OneDriveConsumer"), os.path.join(up, "OneDrive")]:
            if od and os.path.isdir(os.path.join(od, "Desktop")):
                return os.path.join(od, "Desktop")
        return os.path.join(up, "Desktop")
    return os.path.join(os.path.expanduser("~"), "Desktop")


def default_songs_dir(desktop=None, create=True):
    """Desktop par pehle se 'AK SONGS' / 'AK Songs' (koi bhi case) ho to wahi, warna 'AK SONGS' banao."""
    desk = desktop or desktop_dir()
    if not os.path.isdir(desk):
        return os.path.join(HERE, "songs")          # Desktop hi nahi (server/sandbox): app folder
    try:
        for n in sorted(os.listdir(desk)):
            if n.strip().lower() == SONGS_FOLDER_NAME.lower() and os.path.isdir(os.path.join(desk, n)):
                return os.path.join(desk, n)
    except OSError:
        pass
    d = os.path.join(desk, SONGS_FOLDER_NAME)
    if create:
        try:
            os.makedirs(d, exist_ok=True)
        except OSError:
            return os.path.join(HERE, "songs")
    return d


def load_settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _initial_songs_dir():
    if os.environ.get("AK_SONGS_DIR"):
        return os.environ["AK_SONGS_DIR"]
    d = load_settings().get("songs_dir")
    if d and os.path.isdir(d):
        return d
    return default_songs_dir()


SDIR = _initial_songs_dir()


def set_songs_dir(path):
    """Settings se naya Songs folder. Purane gaane wahin rehte hain (move nahi karte)."""
    global SDIR
    p = os.path.abspath(os.path.expanduser(os.path.expandvars((path or "").strip().strip('"'))))
    if not (path or "").strip():
        p = default_songs_dir()
    os.makedirs(p, exist_ok=True)
    t = os.path.join(p, ".ak_write_test")
    with open(t, "w") as f:
        f.write("ok")
    os.remove(t)
    st = load_settings(); st["songs_dir"] = p
    tmp = SETTINGS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, SETTINGS)
    SDIR = p
    return p
PERMISSION_NOTE = ("User ne save karte waqt confirm kiya: ye unki apni awaaz hai, ya is singer ne written permission di hai. "
                   "Kisi celebrity ki awaaz bina permission use nahi hogi.")
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}


def safe_name(name, maxlen=50):
    """Windows-safe folder naam (Hindi/Unicode akshar chalte hain)."""
    s = _BAD.sub(" ", str(name or ""))
    s = " ".join(s.split()).strip(" .")[:maxlen].strip(" .")
    if s.lower() in _RESERVED:
        s += "_"
    return s


def _inside(root, path):
    r = os.path.realpath(root); p = os.path.realpath(path)
    try:
        return p != r and os.path.normcase(os.path.commonpath([r, p])) == os.path.normcase(r)
    except ValueError:          # Windows: alag drive
        return False


def _read_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {} if default is None else default


def _write_json(p, obj):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def _now():
    return datetime.datetime.now()


def wav_seconds(path):
    try:
        with wave.open(path, "rb") as w:
            return round(w.getnframes() / float(w.getframerate()), 1)
    except Exception:
        return None


# ================================================================ saved voices
def _vdir(name):
    n = safe_name(name)
    if not n:
        raise ValueError("Voice ka naam likho.")
    d = os.path.join(VDIR, n)
    if not _inside(VDIR, d):
        raise ValueError("Ye naam nahi chalega, doosra naam likho.")
    return n, d


def list_voices():
    if not os.path.isdir(VDIR):
        return []
    out = []
    for n in os.listdir(VDIR):
        d = os.path.join(VDIR, n)
        if os.path.isdir(d) and voice_file(n):
            out.append(n)
    return sorted(out, key=str.lower)


def voice_file(name):
    try:
        n, d = _vdir(name)
    except ValueError:
        return None
    info = _read_json(os.path.join(d, "info.json"))
    f = os.path.join(d, info.get("file") or "")
    if info.get("file") and os.path.isfile(f):
        return f
    for e in (".wav", ".mp3"):
        f = os.path.join(d, "ref" + e)
        if os.path.isfile(f):
            return f
    return None


def voice_info(name):
    try:
        n, d = _vdir(name)
    except ValueError:
        return {}
    return _read_json(os.path.join(d, "info.json"))


def save_voice(src, name, consent):
    """Nayi voice save. Permission tick ke bina kabhi nahi."""
    if not consent:
        raise ValueError("Save karne se pehle permission tick karo: ye aapki apni awaaz hai, ya singer ki written permission hai.")
    if not src or not os.path.isfile(src):
        raise ValueError("Pehle Custom Voice mein recording upload / record karo.")
    ext = os.path.splitext(src)[1].lower()
    if ext not in (".wav", ".mp3"):
        raise ValueError("Voice file WAV ya MP3 honi chahiye.")
    n, d = _vdir(name)
    if os.path.exists(d):
        raise ValueError(f"'{n}' naam ki voice pehle se hai. Doosra naam likho (ya purani ka naam badlo / delete karo).")
    os.makedirs(d)
    try:
        shutil.copyfile(src, os.path.join(d, "ref" + ext))
        t = _now()
        info = {"name": n, "file": "ref" + ext, "date": t.strftime("%Y-%m-%d"), "created": t.isoformat(timespec="seconds"),
                "permission": True, "permission_note": PERMISSION_NOTE,
                "seconds": wav_seconds(os.path.join(d, "ref" + ext)) if ext == ".wav" else None}
        _write_json(os.path.join(d, "info.json"), info)
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise
    return n, info


def rename_voice(old, new):
    o, od = _vdir(old)
    n, nd = _vdir(new)
    if not os.path.isdir(od):
        raise ValueError("Ye voice nahi mili.")
    if o == n:
        return n
    if os.path.exists(nd) and os.path.realpath(nd) != os.path.realpath(od):   # Windows: sirf case badla to same folder
        raise ValueError(f"'{n}' naam ki voice pehle se hai.")
    tmp = od + ".__ren"
    os.rename(od, tmp); os.rename(tmp, nd)
    p = os.path.join(nd, "info.json")
    info = _read_json(p); info["name"] = n
    _write_json(p, info)
    return n


def delete_voice(name):
    n, d = _vdir(name)
    if not os.path.isdir(d):
        raise ValueError("Ye voice nahi mili.")
    shutil.rmtree(d)
    return n


# ================================================================ songs library
def song_title(lyrics="", preset="", custom=""):
    """Gaane ka naam: lyrics ki pehli asli line (6 shabd), warna type ka naam."""
    for line in (lyrics or "").splitlines():
        line = re.sub(r"\[[^\]]*\]", " ", line)
        line = re.sub(r"\([^)]*\)", " ", line).strip(" .,!?-~'\"")
        if len(re.sub(r"\W", "", line)) >= 2:
            t = " ".join(line.split()[:6])
            if safe_name(t):
                return safe_name(t, 40)
    p = (preset or "").split(" - ")[0].split(" (")[0].strip()
    if not p or p.lower().startswith("custom"):
        p = " ".join((custom or "").split()[:5]) or "Mera gaana"
    return safe_name(p, 40) or "Mera gaana"


def _sdir(sid):
    d = os.path.join(SDIR, str(sid or ""))
    if not sid or not _inside(SDIR, d) or os.path.dirname(os.path.realpath(d)) != os.path.realpath(SDIR):
        raise ValueError("Song nahi mila.")
    return d


def save_song(audio, title, about="", lyrics="", sung="", seed=None, score=None, extra=None, when=None):
    """Bana hua gaana library mein copy. Returns song id (folder naam)."""
    if not audio or not os.path.isfile(audio):
        raise ValueError("Audio file nahi mili.")
    os.makedirs(SDIR, exist_ok=True)
    t = when or _now()
    title = safe_name(title, 40) or "Mera gaana"
    base = title                     # folder sirf gaane ke naam se
    sid, i = base, 2
    while os.path.exists(os.path.join(SDIR, sid)):
        sid = f"{base} ({i})"; i += 1
    d = os.path.join(SDIR, sid)
    os.makedirs(d)
    ext = os.path.splitext(audio)[1].lower() or ".mp3"
    try:
        shutil.copyfile(audio, os.path.join(d, sid + ext))
        for fn, txt in (("lyrics.txt", lyrics), ("lyrics_sung.txt", sung), ("about.txt", about)):
            with open(os.path.join(d, fn), "w", encoding="utf-8") as f:
                f.write(txt or "")
        info = {"title": title, "file": sid + ext, "created": t.isoformat(timespec="seconds"),
                "seed": int(seed) if seed not in (None, "") else None,
                "word_score": score, "source_file": os.path.basename(audio)}
        info.update(extra or {})
        _write_json(os.path.join(d, "info.json"), info)
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise
    return sid


def _txt(d, fn):
    try:
        with open(os.path.join(d, fn), encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def song(sid):
    d = _sdir(sid)
    if not os.path.isdir(d):
        raise ValueError("Song nahi mila (shayad delete ho gaya).")
    info = _read_json(os.path.join(d, "info.json"))
    f = os.path.join(d, info.get("file") or "")
    if not (info.get("file") and os.path.isfile(f)):
        f = next((os.path.join(d, x) for x in sorted(os.listdir(d)) if x.lower().endswith((".mp3", ".wav"))), None)
    vs = _versions(info, f)
    cur = next((v for v in vs if v["v"] == info.get("current")), vs[-1] if vs else None)
    if cur and os.path.isfile(os.path.join(d, cur["file"])):
        f = os.path.join(d, cur["file"])
    return dict(info, id=sid, path=f, versions=vs, current=cur["v"] if cur else 1, about=_txt(d, "about.txt"), lyrics=_txt(d, "lyrics.txt"), sung=_txt(d, "lyrics_sung.txt"))


def list_songs():
    """Newest pehle."""
    if not os.path.isdir(SDIR):
        return []
    out = []
    for sid in os.listdir(SDIR):
        d = os.path.join(SDIR, sid)
        if not os.path.isdir(d) or sid.endswith(".__ren"):
            continue
        try:
            s = song(sid)
        except Exception:
            continue
        if s.get("path"):
            out.append(s)
    out.sort(key=lambda s: (s.get("created") or s["id"][:19], s["id"]), reverse=True)
    return out


def song_label(s):
    try:
        when = datetime.datetime.fromisoformat(s.get("created")).strftime("%d %b %Y %H:%M")
    except Exception:
        when = s["id"][:16]
    sc = f"  ({s['word_score']}%)" if s.get("word_score") is not None else ""
    return f"{when} - {s.get('title') or s['id']}{sc}"


def rename_song(sid, new_title):
    d = _sdir(sid)
    if not os.path.isdir(d):
        raise ValueError("Song nahi mila.")
    t = safe_name(new_title, 40)
    if not t:
        raise ValueError("Naya naam likho.")
    base = t                         # folder sirf gaane ke naam se
    nid, i = base, 2
    while nid != sid and os.path.exists(os.path.join(SDIR, nid)) and \
            os.path.realpath(os.path.join(SDIR, nid)) != os.path.realpath(d):
        nid = f"{base} ({i})"; i += 1
    p = os.path.join(d, "info.json")
    info = _read_json(p); info["title"] = t
    # audio files bhi naye naam se (purane 'song.mp3' wale bhi)
    def _ren(fn):
        if not fn: return fn
        stem, ext = os.path.splitext(fn)
        m = re.search(r"( v\d+)$", stem) or re.match(r"^(v\d+)$", stem)
        new = nid + ((" " + m.group(1).strip()) if m else "") + ext
        if new != fn and os.path.isfile(os.path.join(d, fn)) and not os.path.exists(os.path.join(d, new)):
            os.rename(os.path.join(d, fn), os.path.join(d, new)); return new
        return fn
    info["file"] = _ren(info.get("file"))
    for x in info.get("versions") or []:
        x["file"] = info["file"] if int(x.get("v", 0)) == 1 and x.get("file") and not os.path.isfile(os.path.join(d, x["file"])) else _ren(x.get("file"))
    _write_json(p, info)
    if nid != sid:
        tmp = d + ".__ren"
        os.rename(d, tmp); os.rename(tmp, os.path.join(SDIR, nid))
    return nid


def delete_song(sid):
    d = _sdir(sid)
    if not os.path.isdir(d):
        raise ValueError("Song nahi mila.")
    shutil.rmtree(d)
    return sid


# ================================================================ versions (Song Edit): V1 = original, V2, V3 ... same folder
ORIGIN = "AK Song Generator"   # sirf is app ke banaye gaane edit (repaint / cover) ho sakte hain


def _versions(info, first_path=None):
    vs = list(info.get("versions") or [])
    if not vs and (info.get("file") or first_path):
        vs = [{"v": 1, "file": info.get("file") or os.path.basename(first_path), "note": "Original",
               "created": info.get("created"), "word_score": info.get("word_score")}]
    return vs


def is_own_song(sid):
    """Edit ki permission: sirf Meri Songs library ka, isi app ka banaya gaana."""
    try:
        s = song(sid)
    except Exception:
        return False
    return s.get("origin") == ORIGIN and bool(s.get("path")) and _inside(SDIR, s["path"])


def version_path(sid, v):
    d = _sdir(sid)
    s = song(sid)
    for x in s["versions"]:
        if int(x["v"]) == int(v):
            return os.path.join(d, x["file"])
    raise ValueError(f"Version V{v} nahi mila.")


def add_version(sid, audio_bytes, ext=".wav", note="", extra=None):
    d = _sdir(sid)
    p = os.path.join(d, "info.json")
    info = _read_json(p)
    vs = _versions(info)
    n = max([int(x["v"]) for x in vs] or [1]) + 1
    fn = f"{sid} v{n}{ext}"
    with open(os.path.join(d, fn), "wb") as f:
        f.write(audio_bytes)
    e = {"v": n, "file": fn, "note": note, "created": _now().isoformat(timespec="seconds")}
    e.update(extra or {})
    vs.append(e)
    info["versions"] = vs; info["current"] = n
    _write_json(p, info)
    return n


def set_current(sid, v):
    d = _sdir(sid)
    p = os.path.join(d, "info.json")
    info = _read_json(p)
    vs = _versions(info)
    if not any(int(x["v"]) == int(v) for x in vs):
        raise ValueError(f"Version V{v} nahi mila.")
    info["versions"] = vs; info["current"] = int(v)
    _write_json(p, info)
    return int(v)


def save_meta(sid, key, obj):
    """song folder mein chhota json (jaise wc_v2.json = us version ka word check)."""
    d = _sdir(sid)
    _write_json(os.path.join(d, safe_name(key) + ".json"), obj)


def load_meta(sid, key):
    try:
        d = _sdir(sid)
    except ValueError:
        return None
    return _read_json(os.path.join(d, safe_name(key) + ".json"), default=None) or None
