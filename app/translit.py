"""Devanagari / Urdu -> roman (simple) + phonetic normalise, taaki Hindi transcript aur Hinglish script match ho sake."""
import re, unicodedata

V_IND = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri", "ए": "e", "ऐ": "ai",
         "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e"}
MATRA = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri", "े": "e", "ै": "ai", "ो": "o",
         "ौ": "au", "ॉ": "o", "ॅ": "e"}
CONS = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh",
        "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d",
        "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r",
        "ल": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
        "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f", "य़": "y"}
NUKTA = {"क": "q", "ख": "kh", "ग": "g", "ज": "z", "ड": "r", "ढ": "rh", "फ": "f"}
URDU = {"ا": "a", "آ": "aa", "ب": "b", "پ": "p", "ت": "t", "ٹ": "t", "ث": "s", "ج": "j", "چ": "ch", "ح": "h",
        "خ": "kh", "د": "d", "ڈ": "d", "ذ": "z", "ر": "r", "ڑ": "r", "ز": "z", "ژ": "zh", "س": "s", "ش": "sh",
        "ص": "s", "ض": "z", "ط": "t", "ظ": "z", "ع": "a", "غ": "gh", "ف": "f", "ق": "q", "ک": "k", "ك": "k",
        "گ": "g", "ل": "l", "م": "m", "ن": "n", "ں": "n", "و": "o", "ہ": "h", "ھ": "h", "ة": "h", "ء": "",
        "ی": "i", "ي": "i", "ے": "e", "ئ": "i", "ۓ": "e", "ؤ": "o", "ى": "a"}


def deva_to_roman(s):
    s = unicodedata.normalize("NFC", s)
    out, i, n = [], 0, len(s)
    while i < n:
        ch = s[i]
        if ch in CONS or (i + 1 < n and s[i + 1] == "़" and ch in NUKTA):
            c = CONS.get(ch, "")
            j = i + 1
            if j < n and s[j] == "़":
                c = NUKTA.get(ch, c); j += 1
            if j < n and s[j] in MATRA:
                out.append(c + MATRA[s[j]]); j += 1
            elif j < n and s[j] == "्":
                out.append(c); j += 1
            else:
                nxt = s[j] if j < n else " "
                # schwa deletion at word end
                if not ("\u0900" <= nxt <= "\u097f"): out.append(c)
                else: out.append(c + "a")
            i = j; continue
        if ch in V_IND: out.append(V_IND[ch])
        elif ch in MATRA: out.append(MATRA[ch])
        elif ch in "ंँ": out.append("n")
        elif ch == "ः": out.append("h")
        elif ch in "।॥": out.append(".")
        elif ch in URDU: out.append(URDU[ch])
        elif "\u0966" <= ch <= "\u096f": out.append(str(ord(ch) - 0x966))
        elif "\u0610" <= ch <= "\u065f": pass  # urdu diacritics
        else: out.append(ch)
        i += 1
    return "".join(out)


FOLD = [("aa", "a"), ("ee", "i"), ("ii", "i"), ("oo", "u"), ("uu", "u"), ("ou", "o"), ("au", "o"), ("ai", "e"),
        ("w", "v"), ("ph", "f"), ("z", "j"), ("q", "k"), ("x", "ks"), ("c", "k")]


def norm(s):
    """compare-friendly roman form"""
    s = deva_to_roman(s or "").lower()
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"([bcdfgjklmnprstvz])h", r"\1", s)  # kh->k, sh->s, th->t ...
    for a, b in FOLD:
        s = s.replace(a, b)
    s = re.sub(r"(.)\1+", r"\1", s)
    s = re.sub(r"\by\b", "", s)
    return re.sub(r"\s+", " ", s).strip()


def has_script(s):
    return bool(re.search(r"[\u0900-\u097f\u0600-\u06ff]", s or ""))


def skel(s):
    """sirf consonant skeleton (schwa/vowel farak ignore)"""
    return re.sub(r"[aeiou ]+", "", norm(s))
