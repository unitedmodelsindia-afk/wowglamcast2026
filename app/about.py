# AK Song Generator - "Song ke baare mein (About Song)": saari settings ek copy-paste text mein.
# serialize(vals) -> text   (har control badalne par box mein likha jaata hai)
# parse(text)     -> {control: value}  (tolerant: Hindi/English keys, koi bhi order, "/" ya nayi line se alag,
#                    jo line na ho wo control waisa hi rehta hai; na pehchaane shabd -> free Tags)
import re
from styles import VOCAL_STYLES, MUSIC_STYLES, INSTRUMENTS
import advanced as ADV

# app.py ye dicts set karta hai (PRESETS, LANGS, DUR) - import loop se bachne ke liye
PRESETS, LANGS, DUR = {}, {}, {}
STRENGTHS = ["Halka", "Medium", "Zyada"]

# control order (app.py isi order mein inputs deta hai)
KEYS = ["preset", "custom", "lang", "instrumental", "sa", "scale", "raag", "taal", "tempo", "bpm_num", "duration",
        "auto_len", "moods", "prods", "mstyles", "instr", "vstyles", "tags_text", "negative", "seed", "creativity",
        "enrich", "quality", "variations", "mode", "exact", "to_deva", "word_check", "best_take", "takes", "insp_strength"]

# line name -> aliases (lowercase). Pehla naam hi serialize mein likha jaata hai.
ALIASES = {
    "Type": ["type", "preset", "kis type", "music type", "prakar", "प्रकार", "टाइप"],
    "Detail": ["detail", "details", "extra", "extra detail", "description", "desc", "vibe", "vivran", "विवरण"],
    "Language": ["language", "lang", "bhasha", "bhaasha", "भाषा"],
    "Sur": ["sur", "sa", "key", "swar", "सुर", "सा", "स्वर"],
    "Scale": ["scale", "mode of scale", "स्केल"],
    "Raag": ["raag", "raga", "rag", "राग"],
    "Taal": ["taal", "tal", "taala", "time signature", "time", "meter", "ताल"],
    "BPM": ["bpm", "speed", "tempo", "laya", "lay", "raftaar", "रफ़्तार", "रफ्तार", "लय"],
    "Length": ["length", "duration", "lambai", "time length", "लंबाई", "लम्बाई"],
    "Auto length": ["auto length", "length badhao", "auto len"],
    "Mood": ["mood", "moods", "feel", "bhaav", "भाव", "मूड"],
    "Sound": ["sound", "era", "production", "sound / era", "sound/era", "साउंड"],
    "Music style": ["music style", "music styles", "style", "styles", "genre", "genres", "शैली"],
    "Instruments": ["instruments", "instrument", "instr", "vaadya", "saaz", "saz", "वाद्य", "साज़", "साज"],
    "Vocal": ["vocal", "vocals", "voice", "singer type", "vocal style", "vocal styles", "awaaz", "awaz", "आवाज़", "आवाज"],
    "Tags": ["tags", "tag", "style tags", "free tags", "टैग"],
    "Negative": ["negative", "avoid", "nahi chahiye", "ye nahi chahiye", "not", "नहीं चाहिए"],
    "Seed": ["seed", "सीड"],
    "Creativity": ["creativity", "temperature", "temp"],
    "AI sudhaare": ["ai sudhaare", "enrich", "ai tags sudhaare"],
    "Quality": ["quality", "kwality", "क्वालिटी"],
    "Versions": ["versions", "version", "variations", "kitne versions"],
    "Mode": ["mode", "मोड"],
    "Exact lyrics": ["exact lyrics", "exact"],
    "Hindi script": ["hindi script", "devanagari", "to deva", "script"],
    "Word check": ["word check", "wordcheck"],
    "Best take": ["best take", "auto best take"],
    "Takes": ["takes", "kitne takes"],
    "Inspiration": ["inspiration", "inspiration strength", "inspire", "strength"],
}
_A2K = {}
for k, al in ALIASES.items():
    for a in al + [k.lower()]:
        _A2K[a] = k
_KEY_RE = re.compile(r"(?:^|(?<=[\n/|;•]))\s*[-*•]?\s*(" + "|".join(sorted((re.escape(a) for a in _A2K), key=len, reverse=True))
                     + r")\s*[:=]\s*", re.I | re.M)

INSTR_ALIAS = {"flute": "bansuri flute", "bansuri": "bansuri flute", "guitar": "acoustic guitar", "acoustic": "acoustic guitar",
               "electric": "electric guitar", "bass": "bass guitar", "dholki": "dholak", "drums": "orchestral drums",
               "synth": "synth pads", "pads": "synth pads", "808": "808 bass", "hi-hats": "trap hi-hats", "hihats": "trap hi-hats",
               "hi hats": "trap hi-hats", "clap": "claps", "keys": "piano", "string": "strings", "sax": "saxophone",
               "violins": "violin", "trumpets": "trumpet", "tabla drums": "tabla", "बांसुरी": "bansuri flute", "तबला": "tabla",
               "ढोल": "dhol", "ढोलक": "dholak", "हारमोनियम": "harmonium", "सितार": "sitar", "गिटार": "acoustic guitar",
               "पियानो": "piano", "वायलिन": "violin", "शहनाई": "shehnai", "संतूर": "santoor", "सारंगी": "sarangi"}
STYLE_ALIAS = {"lofi": "Lo-fi Chill", "lo-fi": "Lo-fi Chill", "edm": "EDM Drop", "bhangra": "Punjabi Bhangra",
               "hip hop": "Desi Hip Hop", "hiphop": "Desi Hip Hop", "ghazal": "Ghazal Classic", "bhajan": "Devotional Bhajan",
               "romantic": "Bollywood Romantic", "bollywood": "Bollywood Romantic", "rock": "Pop Rock", "jazz": "Jazz Lounge",
               "garba": "Garba / Dandiya", "lavani": "Marathi Lavani / Koli", "kuthu": "South Kuthu", "synthwave": "80s Synthwave",
               "orchestra": "Cinematic Orchestra", "cinematic": "Cinematic Orchestra", "house": "Deep House", "r&b": "R&B Groove"}
ON = {"on", "haan", "han", "ha", "yes", "y", "true", "1", "chalu", "हाँ", "हां"}
OFF = {"off", "nahi", "nahin", "na", "no", "n", "false", "0", "band", "नहीं"}


def _short(k, sep):
    return k.split(sep)[0].strip() if k else ""


def _onoff(v):
    return "on" if v else "off"


def _lst(v):
    return ", ".join(str(x) for x in (v or []))


def serialize(vals):
    v = {k: vals.get(k) for k in KEYS}
    L = []
    def add(name, val):
        L.append(f"{name}: {val}")
    add("Type", v["preset"] or "")
    if (v["custom"] or "").strip(): add("Detail", " ".join(v["custom"].split()))
    add("Language", _short(v["lang"], " (") or "Hindi")
    sa = ADV.SA.get(v["sa"] or "", "")
    add("Sur", sa or "auto")
    add("Scale", ADV.SCALE.get(v["scale"] or "", "") or "auto")
    add("Raag", "none" if (not v["raag"] or v["raag"] == "Koi nahi") else _short(v["raag"], " ("))
    add("Taal", "auto" if (not v["taal"] or v["taal"].startswith("Auto")) else _short(v["taal"], " - ").split(" (")[0])
    t = ADV.TEMPO.get(v["tempo"] or "", 0)
    if t == -1: t = int(v["bpm_num"] or 0)
    add("BPM", t if t else "auto")
    d = DUR.get(v["duration"] or "", 0)
    add("Length", f"{d} sec" if d else "auto")
    add("Mood", _lst(v["moods"]) or "-")
    add("Sound", _lst(v["prods"]) or "-")
    add("Music style", _lst(v["mstyles"]) or "-")
    add("Instruments", _lst(v["instr"]) or "-")
    add("Vocal", "none (instrumental)" if v["instrumental"] else (_lst(v["vstyles"]) or "auto"))
    add("Tags", " ".join((v["tags_text"] or "").split()) or "-")
    add("Negative", " ".join((v["negative"] or "").split()) or "-")
    add("Seed", int(v["seed"]) if v["seed"] not in (None, "") else -1)
    add("Creativity", round(float(v["creativity"] if v["creativity"] is not None else 0.85), 2))
    add("Mode", "Manual" if str(v["mode"] or "").startswith("Manual") else "Auto")
    q = str(v["quality"] or "")
    add("Quality", "XL" if q.startswith("XL") else ("Best" if q.startswith("Best") else "Fast"))
    add("Versions", int(v["variations"] or 1))
    add("Exact lyrics", _onoff(v["exact"] is not False))
    add("Hindi script", _onoff(v["to_deva"] is not False))
    add("Auto length", _onoff(v["auto_len"] is not False))
    add("Word check", _onoff(v["word_check"] is not False))
    add("Best take", _onoff(bool(v["best_take"])))
    add("Takes", int(v["takes"] or 2))
    add("AI sudhaare", _onoff(bool(v["enrich"])))
    add("Inspiration", v["insp_strength"] or "Halka")
    return "\n".join(L)


# ---------------------------------------------------------------- parse
def _split_items(val):
    return [x.strip(" .") for x in re.split(r"[,+&]|\band\b|\baur\b|\n", val) if x.strip(" .")]


def _match(word, options, alias=None):
    w = word.strip().lower()
    if not w: return None
    if alias and w in alias: return alias[w]
    for o in options:
        if o.lower() == w: return o
    for o in options:  # "punjabi bhangra" vs "Punjabi Bhangra"
        if re.sub(r"[^a-z0-9]", "", o.lower()) == re.sub(r"[^a-z0-9]", "", w): return o
    return None


def _note(val):
    m = re.match(r"\s*([A-Ga-g])\s*([#♯b♭]|sharp|flat)?", val)
    if not m:
        m2 = re.search(r"(kaali|safed)\s*(\d)", val, re.I)
        if m2:
            for k, n in ADV.SA.items():
                if m2.group(1).lower() in k.lower() and f" {m2.group(2)})" in k: return n
        return None
    n = m.group(1).upper(); acc = (m.group(2) or "").lower()
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    i = names.index(n)
    if acc in ("#", "♯", "sharp"): i += 1
    elif acc in ("b", "♭", "flat"): i -= 1
    return names[i % 12]


def _bool(val):
    w = val.strip().lower().split(" ")[0] if val.strip() else ""
    if w in ON: return True
    if w in OFF: return False
    return None


def parse(text):
    """returns (values dict for controls that were found, list of notes)."""
    text = (text or "").replace("\r", "")
    text = re.sub(r"[ \t]*[\(\[]\s*auto\s*[\)\]]", "", text, flags=re.I)   # "Sur: C# (auto)" = AI ne bhara tha, value wahi
    out, notes, unknown = {}, [], []
    ms = list(_KEY_RE.finditer(text))
    pre = text[:ms[0].start()] if ms else text
    if pre.strip(): unknown += [x for x in re.split(r"[\n/|;]", pre) if x.strip()]
    for i, m in enumerate(ms):
        key = _A2K[m.group(1).lower().strip()]
        val = text[m.end(): ms[i + 1].start() if i + 1 < len(ms) else len(text)]
        val, _, rest = val.strip().partition("\n")     # value = sirf apni line; agli bina-key lines -> Tags
        if rest.strip(): unknown += [x for x in rest.split("\n") if x.strip().strip("/|;").strip()]
        val = val.strip().strip("/|;").strip()
        lv = val.lower()
        empty = lv in ("", "-", "--", "none", "koi nahi", "kuch nahi", "nil", "n/a")
        auto = lv.startswith("auto") or lv in ("ai", "ai chune")
        if key == "Type":
            if not val: continue
            hit = next((p for p in PRESETS if p.lower() == lv), None) or \
                  next((p for p in PRESETS if lv and (lv in p.lower() or p.lower().split(" - ")[0] == lv.split(" - ")[0])), None)
            if hit: out["preset"] = hit
            else: notes.append(f"Type '{val}' nahi mila - Detail mein daala."); unknown.append(val)
        elif key == "Detail":
            out["custom"] = "" if empty else val
        elif key == "Language":
            hit = next((k for k in LANGS if k.lower().startswith(lv[:4])), None) if lv else None
            if hit: out["lang"] = hit
        elif key == "Sur":
            if auto or empty: out["sa"] = "Auto (AI chune)"; continue
            n = _note(val)
            if n: out["sa"] = next(k for k, x in ADV.SA.items() if x == n)
            else: unknown.append(val)
            if re.search(r"\bmin(or)?\b|\bm\b|दर्द", lv) or re.match(r"\s*[a-g][#b]?m\b", lv): out["scale"] = "Minor (dard / emotional)"
            elif re.search(r"\bmaj(or)?\b", lv): out["scale"] = "Major (khushi / bright)"
        elif key == "Scale":
            if "min" in lv or "dard" in lv or "sad" in lv: out["scale"] = "Minor (dard / emotional)"
            elif "maj" in lv or "khush" in lv or "bright" in lv: out["scale"] = "Major (khushi / bright)"
            elif auto or empty: out["scale"] = "Auto (AI chune)"
        elif key == "Raag":
            if empty: out["raag"] = "Koi nahi"; continue
            w = re.split(r"[\s(/,]", lv)[0]
            hit = next((k for k in ADV.RAAG if k.lower().startswith(w)), None) if w else None
            if hit: out["raag"] = hit
            else: unknown.append("raag " + val)
        elif key == "Taal":
            if auto or empty: out["taal"] = "Auto (AI chune)"; continue
            w = re.split(r"[\s(,]", lv)[0]
            hit = next((k for k in ADV.TAAL if k.lower().startswith(w)), None) or \
                  next((k for k in ADV.TAAL if w and w in k.lower()), None)
            if hit: out["taal"] = hit
            else: unknown.append(val)
        elif key == "BPM":
            m2 = re.search(r"\d{2,3}", val)
            if m2 and 30 <= int(m2.group()) <= 300:
                out["tempo"] = "Main khud likhunga (neeche number)"; out["bpm_num"] = int(m2.group())
            elif auto or empty: out["tempo"] = "Auto (AI chune)"
            else:
                hit = next((k for k in ADV.TEMPO if k.lower().startswith(lv.split(" ")[0])), None)
                if hit: out["tempo"] = hit
        elif key == "Length":
            if auto or empty: out["duration"] = next(k for k, x in DUR.items() if x == 0); continue
            m2 = re.search(r"(\d+(?:\.\d+)?)\s*(min|m\b|minute|मिनट)?", lv)
            if m2:
                sec = float(m2.group(1)) * (60 if m2.group(2) else 1)
                best = min((x for x in DUR.values() if x), key=lambda x: abs(x - sec))
                out["duration"] = next(k for k, x in DUR.items() if x == best)
                if best != int(sec): notes.append(f"Length {int(sec)} sec option nahi hai - {best} sec rakha.")
        elif key in ("Mood", "Sound", "Music style", "Instruments", "Vocal"):
            if key == "Vocal" and ("instrumental" in lv or lv in ("none", "no vocals", "koi nahi") or lv.startswith("none")):
                out["instrumental"] = True; out["vstyles"] = []; continue
            if key == "Vocal" and auto:
                out["instrumental"] = False; out["vstyles"] = []; continue
            tgt = {"Mood": ("moods", ADV.MOOD_TAGS, None, 6), "Sound": ("prods", ADV.PROD_TAGS, None, 6),
                   "Music style": ("mstyles", list(MUSIC_STYLES), STYLE_ALIAS, 4),
                   "Instruments": ("instr", INSTRUMENTS, INSTR_ALIAS, 10), "Vocal": ("vstyles", list(VOCAL_STYLES), None, 4)}[key]
            got = []
            for it in ([] if empty else _split_items(val)):
                h = _match(it, tgt[1], tgt[2])
                if h and h not in got: got.append(h)
                elif not h:
                    if key == "Vocal":
                        g = it.lower()
                        unknown.append(("male vocals" if g in ("male", "man", "mard", "ladka") else
                                        "female vocals" if g in ("female", "woman", "ladki", "aurat") else
                                        "male and female duet vocals" if "duet" in g else it))
                    elif key == "Instruments": unknown.append(it)
                    elif key == "Mood": unknown.append(it + " mood" if " " not in it else it)
                    else: unknown.append(it)
            if len(got) > tgt[3]:
                notes.append(f"{key}: {tgt[3]} tak hi chal sakte hain - pehle {tgt[3]} rakhe."); got = got[:tgt[3]]
            out[tgt[0]] = got
            if key == "Vocal": out["instrumental"] = False
        elif key == "Tags":
            out["tags_text"] = "" if empty else val
        elif key == "Negative":
            out["negative"] = "" if empty else val
        elif key == "Seed":
            m2 = re.search(r"-?\d+", val)
            if m2: out["seed"] = int(m2.group())
            elif auto or empty or "random" in lv: out["seed"] = -1
        elif key == "Creativity":
            m2 = re.search(r"\d+(?:\.\d+)?", val)
            if m2: out["creativity"] = max(0.5, min(1.2, float(m2.group())))
        elif key == "Mode":
            out["mode"] = "Manual - Tags, Seed, Creativity main dunga" if lv.startswith("man") else "Auto - AI sab khud chunega"
        elif key == "Quality":
            out["quality"] = ("XL (sabse best - graphics card chahiye)" if lv.startswith("xl") else
                              "Best (better awaaz, slow)" if lv.startswith(("best", "high", "acchi", "achhi")) else "Fast (jaldi)")
        elif key == "Versions":
            m2 = re.search(r"\d", val)
            if m2: out["variations"] = max(1, min(3, int(m2.group())))
        elif key == "Takes":
            m2 = re.search(r"\d", val)
            if m2: out["takes"] = max(2, min(4, int(m2.group())))
        elif key == "Inspiration":
            hit = next((s for s in STRENGTHS if lv.startswith(s.lower()[:3])), None) or \
                  {"low": "Halka", "light": "Halka", "med": "Medium", "high": "Zyada", "strong": "Zyada"}.get(lv[:5].strip(), None) or \
                  next((s for k, s in (("low", "Halka"), ("light", "Halka"), ("med", "Medium"), ("high", "Zyada"), ("strong", "Zyada")) if lv.startswith(k)), None)
            if hit: out["insp_strength"] = hit
        else:
            b = _bool(val)
            if b is None: continue
            out[{"Exact lyrics": "exact", "Hindi script": "to_deva", "Auto length": "auto_len", "Word check": "word_check",
                 "Best take": "best_take", "AI sudhaare": "enrich"}[key]] = b
    unknown = [u.strip() for u in unknown if u.strip() and u.strip() not in ("-",)]
    if unknown:
        base = out.get("tags_text", None)
        extra = ", ".join(dict.fromkeys(unknown))
        out["tags_text"] = (base + ", " + extra) if base else extra
        notes.append("Ye shabd Tags mein daale: " + extra)
    # mood / sound / tags / negative / seed sirf Manual mode mein lagte hain
    if any(out.get(k) for k in ("moods", "prods", "tags_text", "negative")) or (out.get("seed", -1) not in (-1, None)):
        if "mode" not in out:
            out["mode"] = "Manual - Tags, Seed, Creativity main dunga"
    return out, notes
