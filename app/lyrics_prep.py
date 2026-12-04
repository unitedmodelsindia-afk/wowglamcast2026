# AK Song Generator - lyrics taiyaari (pronunciation ke liye)
# 1) normalize lines + structure tags  2) Roman Hinglish -> Devanagari (offline, rule + dictionary)
# 3) pronunciation dictionary (word = kaise bolna hai)  4) syllable count -> zaroori duration
import re, unicodedata
from translit import deva_to_roman

TAG_RE = re.compile(r"^\s*\[[^\]]*\]\s*$")
DEVA_RE = re.compile(r"[\u0900-\u097f]")

# ---------------------------------------------------------------- normalize + tags
def normalize(text):
    t = unicodedata.normalize("NFC", text or "")
    t = t.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    t = t.replace("\u2026", ",").replace("...", ",").replace("\u2019", "'").replace("\u2018", "'")
    t = t.replace("\u201c", "").replace("\u201d", "").replace('"', "")
    t = re.sub(r"[\u200b\u200e\u200f\ufeff]", "", t)          # chhupe characters
    out = []
    for ln in t.split("\n"):
        ln = re.sub(r"[ ]{2,}", " ", ln).strip()
        ln = re.sub(r"([,!?।])\1+", r"\1", ln)
        if TAG_RE.match(ln):
            ln = "[" + ln.strip()[1:-1].strip().lower() + "]"
        out.append(ln)
    t = "\n".join(out)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t


def has_tags(text):
    return any(TAG_RE.match(l) for l in (text or "").split("\n"))


def add_tags(text):
    """Agar [verse]/[chorus] tags nahi hain to khud lagao. Dohraya hua stanza = chorus."""
    t = normalize(text)
    if not t or has_tags(t):
        return t
    stanzas = [s.strip() for s in re.split(r"\n\s*\n", t) if s.strip()]
    if len(stanzas) == 1:  # blank line nahi -> 4-4 line ke stanze
        lines = stanzas[0].split("\n")
        stanzas = ["\n".join(lines[i:i + 4]) for i in range(0, len(lines), 4)]
    seen = {}
    for s in stanzas:
        k = re.sub(r"\W+", "", s.lower()); seen[k] = seen.get(k, 0) + 1
    out, v = ["[intro]", ""], 0
    for s in stanzas:
        k = re.sub(r"\W+", "", s.lower())
        if seen[k] > 1:
            out.append("[chorus]")
        else:
            v += 1; out.append(f"[verse {v}]" if len(stanzas) > 2 else "[verse]")
        out += [s, ""]
    out.append("[outro]")
    return "\n".join(out).strip()


def sung_lines(text):
    return [l for l in (text or "").split("\n") if l.strip() and not TAG_RE.match(l)]


def sung_words(text):
    w = []
    for l in sung_lines(text):
        w += [x for x in re.split(r"[\s,.!?।;:\-]+", l) if x]
    return w

# ---------------------------------------------------------------- pronunciation dictionary
def parse_dict(s):
    d = []
    for ln in (s or "").replace(",", "\n").split("\n"):
        if "=" in ln:
            a, b = ln.split("=", 1)
            a, b = a.strip(), b.strip()
            if a and b:
                d.append((a, b))
    return d


def apply_dict(text, pairs):
    for a, b in pairs:
        pat = r"(?<![\w\u0900-\u097f])" + re.escape(a) + r"(?![\w\u0900-\u097f])"
        text = re.sub(pat, lambda m: b, text, flags=re.IGNORECASE)
    return text

# ---------------------------------------------------------------- Roman Hinglish -> Devanagari
# Aam gaano ke shabd - yahan sahi spelling (rule se galat ban sakte the)
WORDS = {
 "sapna": "सपना", "sapne": "सपने", "sapno": "सपनों", "sapnon": "सपनों", "apna": "अपना", "apne": "अपने", "apni": "अपनी",
 "zamana": "ज़माना",
 "zamaana": "ज़माना",
 "zamane": "ज़माने",
 "zamaane": "ज़माने",
 "zamaney": "ज़माने",
 "toofan": "तूफ़ान",
 "toofaan": "तूफ़ान",
 "tufan": "तूफ़ान",
 "tufaan": "तूफ़ान",
 "mehal": "महल",
 "mahal": "महल",
 "mehel": "महल",
 "sahara": "सहारा",
 "sahaara": "सहारा",
 "sahare": "सहारे",
 "sahaare": "सहारे",
 "kinara": "किनारा",
 "kinaara": "किनारा",
 "kinare": "किनारे",
 "kinaare": "किनारे",
 "sitara": "सितारा",
 "sitaara": "सितारा",
 "sitare": "सितारे",
 "sitaare": "सितारे",
 "nazara": "नज़ारा",
 "nazaara": "नज़ारा",
 "nazare": "नज़ारे",
 "nazaare": "नज़ारे",
 "hamara": "हमारा",
 "hamaara": "हमारा",
 "tumhara": "तुम्हारा",
 "tumhaara": "तुम्हारा",
 "tumhare": "तुम्हारे",
 "tumhari": "तुम्हारी",
 "hamari": "हमारी",
 "hamare": "हमारे",
 "dobara": "दोबारा",
 "dubara": "दोबारा",
 "bechara": "बेचारा",
 "awara": "आवारा",
 "aawara": "आवारा",
 "ishara": "इशारा",
 "ishaara": "इशारा",
 "ishq": "इश्क़",
 "mohabbat": "मोहब्बत",
 "muhabbat": "मोहब्बत",
 "jaana": "जाना",
 "jana": "जाना",
 "jaane": "जाने",
 "jane": "जाने",
 "aana": "आना",
 "ana": "आना",
 "aane": "आने",
 "tanha": "तन्हा",
 "tanhaai": "तन्हाई",
 "tanhai": "तन्हाई",
 "judaai": "जुदाई",
 "judai": "जुदाई",
 "wafa": "वफ़ा",
 "bewafa": "बेवफ़ा",
 "khuda": "ख़ुदा",
 "duaa": "दुआ",
 "dua": "दुआ",
 "aasmaan": "आसमान",
 "aasman": "आसमान",
 "asman": "आसमान",
 "jahaan": "जहान",
 "jahan": "जहाँ",
 "armaan": "अरमान",
 "arman": "अरमान",
 "imaan": "ईमान",
 "iman": "ईमान",
 "kahaani": "कहानी",
 "kahani": "कहानी",
 "deewana": "दीवाना",
 "diwana": "दीवाना",
 "deewani": "दीवानी",
 "diwani": "दीवानी",
 "mastana": "मस्ताना",
 "fasana": "फ़साना",
 "afsana": "अफ़साना",
 "raaz": "राज़",
 "raz": "राज़",
 "saaz": "साज़",
 "awaaz": "आवाज़",
 "awaz": "आवाज़",
 "aawaz": "आवाज़",
 "yaad": "याद",
 "yaadein": "यादें",
 "yaadon": "यादों",
 "baarish": "बारिश",
 "barish": "बारिश",
 "pehchaan": "पहचान",
 "pehchan": "पहचान",
 "naadaan": "नादान",
 "nadan": "नादान",
 "mehfil": "महफ़िल",
 "mehboob": "महबूब",
 "mehbooba": "महबूबा",
 "mehek": "महक",
 "mehka": "महका",
 "kehna": "कहना",
 "kehte": "कहते",
 "rehna": "रहना",
 "rehte": "रहते",
 "pehle": "पहले",
 "pehla": "पहला",
 "sehra": "सेहरा",
 "shehar": "शहर",
 "shehr": "शहर",
 "dopehar": "दोपहर",
 "main": "मैं", "mai": "मैं", "mein": "में", "me": "में", "hai": "है", "hain": "हैं", "hu": "हूँ", "hoon": "हूँ", "hun": "हूँ",
 "ho": "हो", "tha": "था", "thi": "थी", "the": "थे", "na": "ना", "nahi": "नहीं", "nahin": "नहीं", "nai": "नहीं",
 "ka": "का", "ki": "की", "ke": "के", "ko": "को", "se": "से", "pe": "पे", "par": "पर", "aur": "और", "ya": "या",
 "ye": "ये", "yeh": "ये", "wo": "वो", "woh": "वो", "vo": "वो", "jo": "जो", "to": "तो", "toh": "तो", "bhi": "भी",
 "hi": "ही", "kya": "क्या", "kyun": "क्यों", "kyon": "क्यों", "kyu": "क्यों", "kaise": "कैसे", "kahan": "कहाँ", "kab": "कब",
 "jab": "जब", "tab": "तब", "ab": "अब", "sab": "सब", "kuch": "कुछ", "kuchh": "कुछ", "koi": "कोई", "kaun": "कौन",
 "tu": "तू", "tum": "तुम", "tumhe": "तुम्हें", "tumhein": "तुम्हें", "tumko": "तुमको", "tujhe": "तुझे", "tujhko": "तुझको",
 "mujhe": "मुझे", "mujhko": "मुझको", "hum": "हम", "humein": "हमें", "hume": "हमें", "aap": "आप", "apna": "अपना",
 "apni": "अपनी", "apne": "अपने", "mera": "मेरा", "meri": "मेरी", "mere": "मेरे", "tera": "तेरा", "teri": "तेरी",
 "tere": "तेरे", "tumhara": "तुम्हारा", "tumhari": "तुम्हारी", "hamara": "हमारा", "hamari": "हमारी", "uska": "उसका",
 "uski": "उसकी", "iska": "इसका", "is": "इस", "us": "उस", "un": "उन", "in": "इन",
 "dil": "दिल", "pyar": "प्यार", "pyaar": "प्यार", "ishq": "इश्क़", "ishk": "इश्क़", "mohabbat": "मोहब्बत", "muhabbat": "मोहब्बत",
 "jaan": "जान", "jaana": "जाना", "jana": "जाना", "sanam": "सनम", "sajna": "सजना", "sajan": "साजन", "saajan": "साजन",
 "yaar": "यार", "yara": "यारा", "yaara": "यारा", "dost": "दोस्त", "zindagi": "ज़िंदगी", "zindagee": "ज़िंदगी",
 "khwab": "ख़्वाब", "khwaab": "ख़्वाब", "sapna": "सपना", "sapne": "सपने", "aankh": "आँख", "aankhen": "आँखें",
 "aankhon": "आँखों", "ankhon": "आँखों", "nain": "नैन", "naina": "नैना", "chand": "चाँद", "chaand": "चाँद",
 "raat": "रात", "din": "दिन", "subah": "सुबह", "shaam": "शाम", "sham": "शाम", "baarish": "बारिश", "barish": "बारिश",
 "dhadkan": "धड़कन", "dhadkane": "धड़कनें", "saath": "साथ", "sath": "साथ", "baat": "बात", "baatein": "बातें",
 "pal": "पल", "lamha": "लम्हा", "lamhe": "लम्हे", "duniya": "दुनिया", "khushi": "ख़ुशी", "gham": "ग़म", "gam": "ग़म",
 "dard": "दर्द", "rab": "रब", "khuda": "ख़ुदा", "maula": "मौला", "sajde": "सजदे", "ibadat": "इबादत",
 "tanha": "तन्हा", "tanhai": "तन्हाई", "judaai": "जुदाई", "judai": "जुदाई", "wafa": "वफ़ा", "bewafa": "बेवफ़ा",
 "aasman": "आसमान", "aasmaan": "आसमान", "zameen": "ज़मीन", "zamin": "ज़मीन", "hawa": "हवा", "hawaon": "हवाओं",
 "phool": "फूल", "gulab": "गुलाब", "khushboo": "ख़ुशबू", "khushbu": "ख़ुशबू", "rang": "रंग", "roshni": "रोशनी",
 "pehli": "पहली", "pehla": "पहला", "pehle": "पहले", "kehna": "कहना", "kehte": "कहते", "kaha": "कहा", "keh": "कह",
 "rehna": "रहना", "rehte": "रहते", "reh": "रह", "sheher": "शहर", "shehar": "शहर", "pehchan": "पहचान", "pehchaan": "पहचान",
 "beta": "बेटा", "beti": "बेटी", "maa": "माँ", "papa": "पापा", "ghar": "घर", "gaon": "गाँव", "gaanv": "गाँव",
 "chal": "चल", "chalo": "चलो", "chale": "चले", "chala": "चला", "aa": "आ", "aaja": "आजा", "aaj": "आज", "kal": "कल",
 "raha": "रहा", "rahi": "रही", "rahe": "रहे", "gaya": "गया", "gayi": "गई", "gaye": "गए", "aaya": "आया", "aayi": "आई",
 "aaye": "आए", "diya": "दिया", "liya": "लिया", "kiya": "किया", "hua": "हुआ", "hui": "हुई", "hue": "हुए",
 "karna": "करना", "karta": "करता", "karti": "करती", "karte": "करते", "kar": "कर", "karo": "करो",
 "bas": "बस", "ek": "एक", "do": "दो", "teen": "तीन", "hazaar": "हज़ार", "hazar": "हज़ार", "zara": "ज़रा",
 "jaise": "जैसे", "waise": "वैसे", "aise": "ऐसे", "jaisa": "जैसा", "bina": "बिना", "bin": "बिन", "sang": "संग",
 "ang": "अंग", "mann": "मन", "man": "मन", "tan": "तन", "dhol": "ढोल", "nach": "नाच", "naach": "नाच", "nacho": "नाचो",
 "gaana": "गाना", "geet": "गीत", "sur": "सुर", "taal": "ताल", "dhun": "धुन", "mehfil": "महफ़िल", "shor": "शोर",
 "beqarar": "बेक़रार", "bekarar": "बेक़रार", "sukoon": "सुकून", "sukun": "सुकून", "intezaar": "इंतज़ार", "intezar": "इंतज़ार",
 "tadap": "तड़प", "ladki": "लड़की", "ladka": "लड़का", "badal": "बादल", "baadal": "बादल", "pagal": "पागल", "paagal": "पागल",
 "galti": "ग़लती", "fikar": "फ़िक्र", "fikr": "फ़िक्र", "zaroor": "ज़रूर", "zarur": "ज़रूर", "zaroorat": "ज़रूरत",
 "haan": "हाँ", "han": "हाँ", "o": "ओ", "oh": "ओह", "hey": "हे", "re": "रे", "ri": "री", "ve": "वे", "mahi": "माही", "maahi": "माही",
 "soniye": "सोणिए", "sohni": "सोहणी", "kudi": "कुड़ी", "munda": "मुंडा", "tenu": "तैनू", "menu": "मैनू", "nu": "नू",
 "nachle": "नचले", "chhod": "छोड़", "chod": "छोड़", "thoda": "थोड़ा", "thodi": "थोड़ी", "bada": "बड़ा", "badi": "बड़ी",
 "pyaari": "प्यारी", "pyari": "प्यारी", "sundar": "सुंदर", "khoobsurat": "ख़ूबसूरत", "khubsurat": "ख़ूबसूरत",
 "roz": "रोज़", "jal": "जल", "kiran": "किरण", "sooraj": "सूरज", "suraj": "सूरज", "dhoop": "धूप", "dhup": "धूप",
 "chehra": "चेहरा", "chehre": "चेहरे", "nazar": "नज़र", "nazren": "नज़रें", "nazrein": "नज़रें", "dekho": "देखो", "dekha": "देखा",
 "dekh": "देख", "sun": "सुन", "suno": "सुनो", "bol": "बोल", "bolo": "बोलो", "ja": "जा", "jao": "जाओ", "le": "ले", "de": "दे",
}

_CONS = [("chh", "छ"), ("ksh", "क्ष"), ("shr", "श्र"), ("gy", "ग्य"), ("kh", "ख"), ("gh", "घ"), ("ch", "च"), ("jh", "झ"),
         ("th", "थ"), ("dh", "ध"), ("ph", "फ"), ("bh", "भ"), ("sh", "श"), ("rh", "ढ़"),
         ("k", "क"), ("g", "ग"), ("c", "क"), ("j", "ज"), ("t", "त"), ("d", "द"), ("n", "न"), ("p", "प"), ("f", "फ़"),
         ("b", "ब"), ("m", "म"), ("y", "य"), ("r", "र"), ("l", "ल"), ("v", "व"), ("w", "व"), ("s", "स"), ("h", "ह"),
         ("z", "ज़"), ("q", "क़"), ("x", "क्स")]
# (roman, independent, matra)
_VOW = [("aa", "आ", "ा"), ("ai", "ऐ", "ै"), ("au", "औ", "ौ"), ("ou", "औ", "ौ"), ("ee", "ई", "ी"), ("ii", "ई", "ी"),
        ("oo", "ऊ", "ू"), ("uu", "ऊ", "ू"), ("a", "अ", ""), ("i", "इ", "ि"), ("u", "उ", "ु"), ("e", "ए", "े"),
        ("o", "ओ", "ो")]


def _word_rule(w):
    lw = w.lower()
    # Hinglish aadatein
    lw = re.sub(r"eh(?=[^aeiou]|$)", "ah", lw)            # pehla -> pahla
    end_nasal = ""
    m2 = re.search(r"(aayein|ayein|aaein|aen|aein|aayen|ayen)$", lw)
    if m2 and len(lw) > len(m2.group(1)) + 1:              # hawayein -> हवाएँ
        return _word_rule(lw[: -len(m2.group(1))] + "aa") + "एँ"
    m2 = re.search(r"(iyaan|iyan|iyaa|iya)$", lw)
    if m2 and len(lw) > len(m2.group(1)) + 1:              # khushiyan -> ख़ुशियाँ, duniya
        tail = "ियाँ" if m2.group(1).endswith("n") else "िया"
        return _word_rule(lw[: -len(m2.group(1))]).rstrip("ा") + tail
    m = re.search(r"(ain|ein|oon|on|en|in|an)$", lw)
    if m and len(lw) > 3 and m.group(1) in ("ain", "ein", "oon"):
        end_nasal = {"ain": "ैं", "ein": "ें", "oon": "ूँ"}[m.group(1)]
        lw = lw[: -len(m.group(1))]
    elif m and len(lw) > 4 and m.group(1) == "on":       # dilon, raaton -> ों
        end_nasal = "ों"; lw = lw[:-2]
    out, i, n, prev_cons = [], 0, len(lw), False
    while i < n:
        ch = lw[i]
        # anusvara: n/m + consonant (rang, zindagi, sundar)
        if ch == "n" and prev_cons is False and out and i + 1 < n and lw[i + 1] not in "aeiouy" and lw[i + 1] != "n":
            out.append("ं"); i += 1; prev_cons = False; continue
        hit = None
        for r, d in _CONS:
            if lw.startswith(r, i):
                hit = (r, d); break
        if hit:
            if prev_cons:
                out.append("्")
            out.append(hit[1]); i += len(hit[0]); prev_cons = True; continue
        vh = None
        for r, ind, mat in _VOW:
            if lw.startswith(r, i):
                vh = (r, ind, mat); break
        if vh:
            r, ind, mat = vh
            at_end = i + len(r) >= n
            if prev_cons:
                if r == "a" and at_end:
                    mat = "ा"                                  # tera -> तेरा
                elif r == "i" and at_end:
                    mat = "ी"                                  # pehli -> पहली
                elif r == "u" and at_end:
                    mat = "ू"
                out.append(mat)
            else:
                if r == "i" and at_end: ind = "ई"
                out.append(ind)
            i += len(r); prev_cons = False; continue
        out.append(ch); i += 1; prev_cons = False
    s = "".join(out)
    return s + end_nasal


def roman_to_deva(text):
    """Sirf roman (a-z) shabd badlo, tags [..] aur pehle se Hindi script wale shabd waise hi rakho."""
    res = []
    for line in (text or "").split("\n"):
        if TAG_RE.match(line):
            res.append(line); continue
        def conv(m):
            w = m.group(0)
            lw = w.lower()
            if lw in WORDS:
                return WORDS[lw]
            return _word_rule(lw)
        res.append(re.sub(r"[A-Za-z]+", conv, line))
    return "\n".join(res)


def is_roman_hindi(text):
    """Text mostly roman hai aur Hindi jaisa lagta hai?"""
    words = [w.lower() for w in sung_words(text)]
    if not words:
        return False
    roman = [w for w in words if re.fullmatch(r"[a-z']+", w)]
    if len(roman) < 0.6 * len(words):
        return False
    hits = sum(1 for w in roman if w in WORDS)
    return hits >= max(2, 0.2 * len(roman))

# ---------------------------------------------------------------- syllables -> duration
def syllables(text):
    n = 0
    for w in sung_words(text):
        r = deva_to_roman(w).lower() if DEVA_RE.search(w) else w.lower()
        n += max(1, len(re.findall(r"[aeiouy]+", r)))
    return n


def suggest_duration(text, bpm=0):
    """Gaane ke liye kam se kam kitne second chahiye (skip na ho)."""
    syl = syllables(text)
    if syl == 0:
        return 0, 0
    # Test (Nov 2026): 25 sec mein ~15 syllable hi gaaye gaye (intro + gap), 60 sec mein ~66.
    # Isliye safe: ~1.6 syllable / sec + har section 2 sec + intro/outro 12 sec.
    rate = 1.6
    if bpm and bpm > 0:
        rate = max(1.3, min(2.6, 1.6 * bpm / 100.0))
    sections = sum(1 for l in (text or "").split("\n") if TAG_RE.match(l))
    secs = syl / rate + 2.0 * max(0, sections - 1) + 12
    return syl, int(-(-secs // 5) * 5)


# ---------------------------------------------------------------- v9: lyrics safai
# Engine sirf [intro]/[verse]/[chorus]... ko structure maanta hai. (round brackets) wale shabd GAAYE jaate hain,
# aur [Male]/[Female]/[soft piano] jaise tag awaaz ko patla kar dete hain. Isliye engine ko bhejne se pehle safai.
OK_TAGS = re.compile(r"^(intro|verse( ?\d+)?|pre[- ]?chorus|chorus|hook|post[- ]?chorus|bridge|inst|instrumental|interlude|break|outro|end"
                     r"|sthayi|antara( ?\d+)?|matla|sher( ?\d+)?|maqta)$")
_TAG_MAP = {"music": "inst", "instrumental break": "inst", "solo": "inst", "alaap": "inst", "aalap": "inst",
            "pre chorus": "pre-chorus", "prechorus": "pre-chorus", "ending": "outro", "fade out": "outro", "final chorus": "chorus"}
_DIR_WORDS = set("""slow fast soft softly loud whisper whispering humming hum music piano guitar violin flute tabla strings beat beats drop
pause repeat x2 x3 male female duet chorus verse intro outro bridge sing sung singer vocal vocals voice echo fade high low emotional sad
happy instrumental break solo backing harmony starts start ends end with and the a of in on build up down""".split())

def clean_lyrics(text):
    """Return (saaf lyrics, notes). Hindi shabd kabhi nahi hatate."""
    t = (text or "").replace("**", "").replace("__", "")
    t = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", "", t)               # emoji
    notes, dropped_paren, dropped_tags, voice_tags = [], 0, 0, 0
    out = []
    for ln in t.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        st = ln.strip()
        m = re.fullmatch(r"[\[\(\{]\s*([^\]\)\}]*)\s*[\]\)\}]\s*:?", st)
        if m and not DEVA_RE.search(st) and not (st.startswith("(") and _is_hindi_words(m.group(1))):
            name = re.sub(r"[^a-z0-9 \-]", " ", m.group(1).lower()); name = re.sub(r"\s+", " ", name).strip()
            name = re.sub(r"^(verse|antara|sher)\s*-?\s*(\d+).*$", r"\1 \2", name)
            name = _TAG_MAP.get(name, name)
            base = name.split(" - ")[0].strip()
            if OK_TAGS.match(base):
                out.append(f"[{base}]")
            else:
                if re.search(r"\b(male|female|duet|man|woman|boy|girl|both|all)\b", name): voice_tags += 1
                else: dropped_tags += 1
            continue
        # line ke andar (English direction) hatao; (Hindi backing shabd) rehne do
        def _par(mm):
            nonlocal dropped_paren
            inner = mm.group(1)
            if DEVA_RE.search(inner) or _is_hindi_words(inner): return mm.group(0)
            dropped_paren += 1; return ""
        ln2 = re.sub(r"\(([^)]*)\)", _par, ln)
        ln2 = re.sub(r"\[[^\]]*\]", "", ln2)                                 # line ke beech [..] bhi gaaya jaata
        ln2 = re.sub(r"^\s*(\d+[.)]|[-*•])\s+", "", ln2)                      # "1." / "-" list nishaan
        ln2 = re.sub(r"^\s*(male|female|both|duet|chorus)\s*:\s*", "", ln2, flags=re.I)
        out.append(ln2.rstrip())
    if dropped_paren: notes.append(f"{dropped_paren} English direction (bracket wale) hataye - warna AI unhe gaa deta.")
    if voice_tags: notes.append(f"{voice_tags} Male/Female tag hataye - ek hi lead awaaz rahegi (awaaz patli nahi hogi).")
    if dropped_tags: notes.append(f"{dropped_tags} anjaan [tag] hataye (sirf [verse]/[chorus]/[bridge]/[inst]/[outro] jaise chalte hain).")
    return "\n".join(out), notes

def _is_hindi_words(s):
    ws = [w.lower() for w in re.findall(r"[A-Za-z']+", s or "")]
    if not ws: return False
    if any(w in _DIR_WORDS for w in ws) and not any(w in WORDS for w in ws): return False
    return sum(1 for w in ws if w in WORDS) >= max(1, len(ws) // 2)

def fill_structure(t, need, target):
    """Lyrics 3 min se chhoti ho to beech mein [inst] break jodo, taaki AI aakhir mein loop na chalaye."""
    if not t or not need or need >= target - 25: return t, ""   # v11: break tabhi jab sach mein jagah ho
    lines = t.split("\n"); idx = [i for i, l in enumerate(lines) if re.match(r"^\[(chorus|hook)", l.strip())]
    gap = target - need; added = 0
    for i in reversed(idx[:-1] if len(idx) > 1 else idx):
        if gap < 30: break           # v11: har break ke baad bhi outro ki jagah bache
        j = i + 1
        while j < len(lines) and lines[j].strip() and not TAG_RE.match(lines[j]): j += 1
        lines[j:j] = ["", "[inst]", ""]; gap -= 20; added += 1
    t = "\n".join(lines)
    if gap >= 30 and not re.search(r"\[inst\]\s*\[outro\]\s*$", t):
        t = re.sub(r"\n*\[outro\]\s*$", "\n\n[inst]\n\n[outro]", t); added += 1; gap -= 20
    t = re.sub(r"(\[inst\]\s*){2,}", "[inst]\n\n", t)                     # do [inst] saath nahi
    msg = f"Lyrics ~{int(need)} sec ki thi, gaana {int(target)} sec: {added} music break jode taaki end mein loop na ho." if added else ""
    if need < target * 0.6:
        msg += f" DHYAN: lyrics chhoti hai - 3 min ke achhe gaane ke liye 2 verse + chorus 3 baar (~16-20 line) likho, warna AI dohraayega."
    return t, msg.strip()

def prepare(lyrics, to_deva=False, pron_dict="", auto_tags=True):
    """User lyrics -> jo engine ko bhejna hai. Shabd kabhi nahi badalte, sirf script / spelling (dict)."""
    t, _n = clean_lyrics(lyrics)
    t = normalize(t)
    pairs = parse_dict(pron_dict)
    t = apply_dict(t, pairs)
    if to_deva:
        t = roman_to_deva(t)
        t = apply_dict(t, pairs)
    if auto_tags:
        t = add_tags(t)
        if t and not re.search(r"\[(outro|end|fade[^\]]*)\]\s*$", t, re.I):
            t = t.rstrip() + "\n\n[outro]"   # aakhri line ke baad jagah - gaana beech mein na kate
    return t
