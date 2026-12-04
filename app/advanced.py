# AK Song Generator - Advanced controls: Sur (Sa / key), Scale, Raag colour, Taal, BPM, Style Tags.
# Engine accepts: keyscale "<note> major|minor", timesignature "2"|"3"|"4"|"6", bpm int, seed, lm_temperature,
# lm_negative_prompt, use_cot_caption. Raag and Taal also go into the caption as words (AI follows them roughly).
import random, re

SA = {  # Indian Sa -> western note (harmonium keys)
    "Auto (AI chune)": "",
    "C  (Safed 1)": "C", "C# (Kaali 1)": "C#", "D  (Safed 2)": "D", "D# (Kaali 2)": "D#",
    "E  (Safed 3)": "E", "F  (Safed 4)": "F", "F# (Kaali 3)": "F#", "G  (Safed 5)": "G",
    "G# (Kaali 4)": "G#", "A  (Safed 6)": "A", "A# (Kaali 5)": "A#", "B  (Safed 7)": "B",
}
SCALE = {"Auto (AI chune)": "", "Major (khushi / bright)": "major", "Minor (dard / emotional)": "minor"}

# raag -> (mode, caption words)
RAAG = {
    "Koi nahi": ("", ""),
    "Yaman (romantic, shaam)": ("major", "melody inspired by raag yaman, sharp fourth, romantic evening mood"),
    "Bhairavi (bhakti, dard)": ("minor", "melody inspired by raag bhairavi, flat second and flat notes, devotional and emotional"),
    "Kafi (folk, holi)": ("minor", "melody inspired by raag kafi, dorian folk feel"),
    "Khamaj (light, thumri)": ("major", "melody inspired by raag khamaj, mixolydian light classical thumri feel"),
    "Bhairav (subah, gambhir)": ("major", "melody inspired by raag bhairav, flat second and flat sixth, serious morning mood"),
    "Todi (gehra dard)": ("minor", "melody inspired by raag todi, deep pathos"),
    "Desh (desh bhakti, baarish)": ("major", "melody inspired by raag desh, monsoon and patriotic feel"),
    "Pahadi (pahaad, pyaar)": ("major", "melody inspired by raag pahadi, pentatonic folk hills romance"),
    "Bhimpalasi (intezaar)": ("minor", "melody inspired by raag bhimpalasi, longing afternoon mood"),
    "Darbari (shaahi, raat)": ("minor", "melody inspired by raag darbari kanada, majestic slow night mood"),
    "Malkauns (raat, rahasya)": ("minor", "melody inspired by raag malkauns, pentatonic mysterious late night"),
    "Shivranjani (judaai)": ("minor", "melody inspired by raag shivranjani, pentatonic separation sadness"),
    "Bilawal (seedha, khush)": ("major", "melody in bilawal thaat, pure natural notes, cheerful"),
    "Kalyani / Mohanam (South)": ("major", "carnatic inspired melody, raga mohanam pentatonic, bright"),
}

# taal -> (timesignature, caption words)
TAAL = {
    "Auto (AI chune)": ("", ""),
    "Keherwa - 8 maatra (filmy, pop)": ("4", "keherwa taal 8 beat rhythm"),
    "Dadra - 6 maatra (ghazal, lori)": ("3", "dadra taal 6 beat swaying rhythm"),
    "Teentaal - 16 maatra (classical)": ("4", "teentaal 16 beat classical rhythm"),
    "Rupak - 7 maatra": ("", "rupak taal 7 beat rhythm"),
    "Jhaptaal - 10 maatra": ("", "jhaptaal 10 beat rhythm"),
    "Ektaal - 12 maatra": ("3", "ektaal 12 beat slow rhythm"),
    "Deepchandi - 14 maatra (thumri)": ("", "deepchandi taal 14 beat thumri rhythm"),
    "Bhajani theka (bhajan)": ("4", "bhajani theka devotional rhythm"),
    "Garba / Dandiya (6/8)": ("6", "garba dandiya 6/8 rhythm"),
    "Bhangra chaal": ("4", "bhangra dhol chaal groove"),
    "4/4 (Western normal)": ("4", ""),
    "3/4 (Waltz)": ("3", "waltz feel"),
    "6/8": ("6", "6/8 compound feel"),
    "2/4 (March, dhol fast)": ("2", "2/4 march feel"),
}
TEMPO = {"Auto (AI chune)": 0, "Bahut slow (60)": 60, "Slow (75)": 75, "Medium (95)": 95,
         "Upbeat (110)": 110, "Fast (125)": 125, "Dance (128)": 128, "Bahut fast (150)": 150,
         "Main khud likhunga (neeche number)": -1}

MOOD_TAGS = ["romantic", "happy", "sad", "heartbreak", "energetic", "chill", "dreamy", "dark", "mysterious",
             "epic", "devotional", "nostalgic", "playful", "sensual", "motivational", "peaceful", "angry",
             "festive", "hopeful", "lonely"]
PROD_TAGS = ["90s bollywood", "2000s bollywood", "modern bollywood", "indie acoustic", "live band", "unplugged",
             "orchestral", "cinematic", "lofi", "radio ready mix", "warm analog", "crisp modern mix",
             "heavy bass", "reverb rich", "minimal", "big chorus", "catchy hook", "wedding vibe", "rain sounds", "club mix"]
STRUCTURES = {
    "Ad Jingle (15-30 sec)": "[intro]\n\n[hook]\n\n[outro]\n",
    "Reel song (30-60 sec)": "[intro]\n\n[verse]\n\n[chorus]\n\n[outro]\n",
    "Full song (3 min)": "[intro]\n\n[verse 1]\n\n[pre-chorus]\n\n[chorus]\n\n[verse 2]\n\n[pre-chorus]\n\n[chorus]\n\n[bridge]\n\n[chorus]\n\n[outro]\n",
    "Ghazal": "[intro - harmonium alaap]\n\n[matla]\n\n[sher 1]\n\n[sher 2]\n\n[maqta]\n\n[outro]\n",
    "Bhajan": "[intro]\n\n[sthayi]\n\n[antara 1]\n\n[sthayi]\n\n[antara 2]\n\n[sthayi]\n\n[outro]\n",
}

# v12: Raag ka asli rang - sirf naam nahi, uske saaz aur gaane ka tareeka bhi caption mein
RAAG_COLOR = "indian classical melodic phrasing, tanpura drone, meend and gamak ornaments"
SAFE_SA = ["C", "C#", "D", "D#", "E", "F", "G", "G#", "A"]   # aam gaane wale sur (ladka / ladki dono ke liye theek)

# v12: "AI kitna maane" - main screen
CONTROL = {
    "Meri baat maano (Strict)": dict(temp=0.6, variety=False),
    "Balanced": dict(temp=None, variety=True),
    "AI ko aazadi (naye idea)": dict(temp=1.0, variety=True, strength="Zyada"),
}
CONTROL_DEFAULT = "Balanced"


def raag_from_text(t):
    """Style box mein 'raag yaman' likha ho to RAAG list ka naam lautao (warna None)."""
    tl = (t or "").lower()
    for k in RAAG:
        if k == "Koi nahi": continue
        w = k.split(" (")[0].split(" /")[0].lower()
        if re.search(r"\b(raag|raga|rag)\s+" + re.escape(w) + r"\b", tl):
            return k
    return None


def build(sa, scale, raag, taal, tempo, bpm_num, moods, prods, tags_text, seed=None):
    """returns (extra_caption_bits, engine_fields). v12: 3rd value notes (Hinglish) via build_notes()."""
    bits, f, notes = [], {}, []
    rmode, rcap = RAAG.get(raag, ("", ""))
    umode = SCALE.get(scale, "")
    if umode and rmode and umode != rmode:
        notes.append(f"DHYAN: Raag {raag.split(' (')[0]} {rmode} jaisa hai, aapne Scale {umode} chuna - aapka Scale rakha.")
    mode = umode or rmode
    root = SA.get(sa, "")
    if mode and not root:
        # v12: pehle sirf 'minor key' shabd jaata tha (AI aksar bhool jaata). Ab sur bhi chun ke engine ko pakka bhejte hain.
        rng = random.Random(int(seed) if seed is not None else None)
        root = rng.choice(SAFE_SA)
        notes.append(f"Sur Auto tha - {root} {mode} lagaya taaki {'raag' if rmode and not umode else 'scale'} pakka lage.")
    if root:
        f["keyscale"] = f"{root} {mode or 'major'}"
        bits.append(f"{mode or 'major'} key")
    if rcap:
        bits.append(rcap); bits.append(RAAG_COLOR)
    ts, tcap = TAAL.get(taal, ("", ""))
    if ts: f["timesignature"] = ts
    if tcap: bits.append(tcap + ", tabla playing this taal clearly")
    b = TEMPO.get(tempo, 0)
    if b == -1: b = int(bpm_num or 0)
    if b and 30 <= b <= 300: f["bpm"] = int(b)
    elif TEMPO.get(tempo, 0) == -1:
        notes.append("DHYAN: BPM 30-300 ke beech likho - abhi Auto speed liya.")
    if moods: bits.append(", ".join(moods[:6]) + " mood")
    if prods: bits.append(", ".join(prods[:6]))
    if tags_text and tags_text.strip(): bits.append(tags_text.strip().strip(","))
    build.notes = notes
    return bits, f
build.notes = []


def summary(sa, scale, raag, taal, tempo, bpm_num):
    """Main screen par live: engine ko kya pakka jayega."""
    out = []
    root = SA.get(sa, ""); mode = SCALE.get(scale, "") or RAAG.get(raag, ("", ""))[0]
    if root or mode: out.append(f"Sur: **{root or '(auto chunega)'} {mode or 'major'}**")
    if raag and raag != "Koi nahi": out.append(f"Raag: **{raag.split(' (')[0]}**")
    ts, _ = TAAL.get(taal, ("", ""))
    if taal and not str(taal).startswith("Auto"):
        out.append(f"Taal: **{taal.split(' - ')[0]}**" + ("" if ts else " (sirf shabdon se - engine mein 7/10/14 maatra ka setting nahi)"))
    b = TEMPO.get(tempo, 0)
    if b == -1: b = int(bpm_num or 0)
    if b: out.append(f"BPM: **{b}**")
    return ("Engine ko pakka jayega: " + " | ".join(out)) if out else "Sab Auto - AI khud chunega."


# ======================= v13: "Sur-Taal apne shabdon mein" box
# User likhta hai (Hinglish / Hindi / English): "Yaman raag, dadra taal, dheema, sa C#"
# -> app samajh ke Sur / Scale / Raag / Taal / Speed bhar deta hai.
RAAG_WORDS = [   # (shabd, RAAG key) - lambe naam pehle (bhairavi > bhairav)
    (r"bhairavi|bhairvi|भैरवी", "Bhairavi (bhakti, dard)"),
    (r"bhimpalasi|bheempalasi|bhimpalas|भीमपलासी", "Bhimpalasi (intezaar)"),
    (r"shivranjani|shivaranjani|शिवरंजनी", "Shivranjani (judaai)"),
    (r"malkauns|malkaush|malkosh|malkons|मालकौंस", "Malkauns (raat, rahasya)"),
    (r"darbari|दरबारी", "Darbari (shaahi, raat)"),
    (r"yaman|yeman|yemen kalyan|यमन", "Yaman (romantic, shaam)"),
    (r"bhairav|भैरव", "Bhairav (subah, gambhir)"),
    (r"kafi|kaafi|काफी|काफ़ी", "Kafi (folk, holi)"),
    (r"khamaj|khamaaj|खमाज", "Khamaj (light, thumri)"),
    (r"todi|tod[iy]|तोड़ी|तोडी", "Todi (gehra dard)"),
    (r"pahadi|pahari|पहाड़ी|पहाडी", "Pahadi (pahaad, pyaar)"),
    (r"bilawal|bilaval|बिलावल", "Bilawal (seedha, khush)"),
    (r"mohanam|kalyani|मोहनम", "Kalyani / Mohanam (South)"),
]
TAAL_WORDS = [
    (r"teen\s*taal|teentaal|teental|tintal|teen\s*tal|तीनताल|तीन ताल|16\s*(maatra|matra|beat)", "Teentaal - 16 maatra (classical)"),
    (r"keherwa|kaharwa|kehrwa|kaherwa|keharwa|कहरवा|केहरवा|8\s*(maatra|matra)", "Keherwa - 8 maatra (filmy, pop)"),
    (r"dadra|daadra|दादरा|6\s*(maatra|matra)", "Dadra - 6 maatra (ghazal, lori)"),
    (r"rupak|roopak|रूपक|7\s*(maatra|matra|beat)", "Rupak - 7 maatra"),
    (r"jhap\s*taal|jhaptaal|jhaptal|झपताल|10\s*(maatra|matra|beat)", "Jhaptaal - 10 maatra"),
    (r"ek\s*taal|ektaal|ektal|एकताल|12\s*(maatra|matra|beat)", "Ektaal - 12 maatra"),
    (r"deepchandi|dipchandi|दीपचंदी|14\s*(maatra|matra|beat)", "Deepchandi - 14 maatra (thumri)"),
    (r"bhajani|bhajan\s*theka|भजनी", "Bhajani theka (bhajan)"),
    (r"garba|dandiya|गरबा|डांडिया", "Garba / Dandiya (6/8)"),
    (r"bhangra|भांगड़ा", "Bhangra chaal"),
    (r"waltz|3/4", "3/4 (Waltz)"),
    (r"6/8", "6/8"),
    (r"march|2/4", "2/4 (March, dhol fast)"),
    (r"4/4", "4/4 (Western normal)"),
]
TEMPO_WORDS = [   # pehle 'bahut ...' wale
    (r"(bahut|bohot|bahot|very|ekdum)\s*(slow|dheema|dhima|dheere|dhire|aaram)|बहुत धीमा", "Bahut slow (60)"),
    (r"(bahut|bohot|bahot|very|ekdum)\s*(fast|tez|tej|tezz)|बहुत तेज", "Bahut fast (150)"),
    (r"\bdance\b|dj|club|नाच", "Dance (128)"),
    (r"\b(slow|dheema|dhima|dheemi|dheere|dhire|aaram se|thehra)\b|धीमा|धीमी", "Slow (75)"),
    (r"\b(upbeat|josh|chalta|chalti)\b", "Upbeat (110)"),
    (r"\b(fast|tez|tej|tezz|jaldi)\b|तेज", "Fast (125)"),
    (r"\b(medium|madhyam|normal speed|beech)\b|मध्यम", "Medium (95)"),
]
_SA_KEY = {v: k for k, v in SA.items() if v}
_KAALI = {"1": "C#", "2": "D#", "3": "F#", "4": "G#", "5": "A#"}
_SAFED = {"1": "C", "2": "D", "3": "E", "4": "F", "5": "G", "6": "A", "7": "B"}
_FLAT = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}
SARGAM_RE = re.compile(r"\b(sa|re|ga|ma|pa|dha|ni)(\s*[-,]?\s*(sa|re|ga|ma|pa|dha|ni)){3,}\b|सा\s*रे\s*गा", re.I)


def parse_sur_text(t):
    """Free text -> dict(sa, scale, raag, taal, tempo, bpm) (sirf jo mila) + samjha hua list."""
    out, said = {}, []
    if not t or not t.strip():
        return out, said
    raw = t.strip()
    tl = raw.lower()
    for pat, key in RAAG_WORDS:
        if re.search(r"(?<![a-z])(" + pat + r")(?![a-z])", tl):
            out["raag"] = key; said.append("Raag " + key.split(" (")[0]); break
    if "raag" not in out and re.search(r"\b(raag|raga|rag)\s+desh\b|राग देश", tl):
        out["raag"] = "Desh (desh bhakti, baarish)"; said.append("Raag Desh")
    for pat, key in TAAL_WORDS:
        if re.search(r"(?<![a-z0-9])(" + pat + r")(?![a-z])", tl):
            out["taal"] = key; said.append("Taal " + key.split(" - ")[0]); break
    m = re.search(r"(\d{2,3})\s*(bpm|b\.p\.m)", tl) or re.search(r"(bpm|tempo|speed)\s*[:=]?\s*(\d{2,3})", tl)
    if m:
        n = int(m.group(1) if m.group(1).isdigit() else m.group(2))
        if 30 <= n <= 300:
            out["tempo"] = "Main khud likhunga (neeche number)"; out["bpm"] = n; said.append(f"BPM {n}")
    if "tempo" not in out:
        for pat, key in TEMPO_WORDS:
            if re.search(pat, tl):
                out["tempo"] = key; said.append("Speed " + key); break
    # Sur (Sa): "C#", "sa D", "kaali 2", "safed 5", "A minor", "Bb major"
    root = None
    m = re.search(r"\b(kaali|kali|black)\s*([1-5])\b", tl)
    if m: root = _KAALI[m.group(2)]
    m = None if root else re.search(r"\b(safed|safaid|white)\s*([1-7])\b", tl)
    if m: root = _SAFED[m.group(2)]
    if not root:
        m = (re.search(r"\b(?:sa|sur|key|scale|swar)\s*(?:=|:|-|hai|ho|par|pe)?\s*([A-Ga-g])\s*(#|♯|b|♭|sharp|flat)?(?![a-z])", raw, re.I)
             or re.search(r"(?<![A-Za-z])([A-G])\s*(#|♯|b|♭|sharp|flat)?\s*(?=major|minor|maj\b|min\b|m\b)", raw)
             or re.search(r"(?<![A-Za-z])([A-G])(#|♯)(?![A-Za-z])", raw))
        if m:
            n = m.group(1).upper(); acc = (m.group(2) or "").lower()
            if acc in ("#", "♯", "sharp"): n += "#"
            elif acc in ("b", "♭", "flat"): n = _FLAT.get(n + "b", n)
            n = {"E#": "F", "B#": "C"}.get(n, n)
            if n in _SA_KEY: root = n
    if root:
        out["sa"] = _SA_KEY[root]; said.append("Sa " + root)
    if re.search(r"\bminor\b|\bmin\b|[A-G]#?m\b|dard|udaas|udas|sad|गम|दर्द", raw if re.search(r"[A-G]#?m\b", raw) else tl):
        out["scale"] = "Minor (dard / emotional)"; said.append("Scale Minor")
    elif re.search(r"\bmajor\b|\bmaj\b|khushi|khush|happy|bright|खुशी", tl):
        out["scale"] = "Major (khushi / bright)"; said.append("Scale Major")
    if SARGAM_RE.search(raw):
        said.append("SARGAM: note-by-note dhun engine nahi bajata - raag/scale se wahi rang aayega")
    return out, said


def sur_text_to_controls(t, sa, scale, raag, taal, tempo, bpm_num, only_auto=False):
    """Box padh ke dropdown values lautao. only_auto=True: sirf Auto/Koi nahi wale bhare (generate ke waqt)."""
    p, said = parse_sur_text(t)
    cur = dict(sa=sa, scale=scale, raag=raag, taal=taal, tempo=tempo, bpm=bpm_num)
    def is_auto(k):
        v = str(cur[k] or "")
        return v == "" or v.startswith("Auto") or v == "Koi nahi"
    for k in ("sa", "scale", "raag", "taal", "tempo"):
        if k in p and (not only_auto or is_auto(k)):
            cur[k] = p[k]
    if "bpm" in p and (not only_auto or is_auto("tempo") or cur["tempo"] == p.get("tempo")):
        cur["bpm"] = p["bpm"]
    return cur, said
