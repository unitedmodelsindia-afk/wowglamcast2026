# AK Song Generator v14 - "Dhun sheet": user ki likhi dhun (Sargam / Western notes / Chords) -> guide audio.
# Guide audio engine ko "source" ki tarah jaata hai (task cover-nofsq) -> AI usi dhun / chords / speed par gaana banata hai.
# Sheet har baar alag format mein ho sakti hai, isliye parser dheela (tolerant) hai:
#   Scale: G Major | 106 BPM | 4/4 | Kaherwa | Sa = G | Re = A ... | Chords G -> Em -> C -> D
#   Sargam line: "Pa Pa Dha Pa Ga | Re Ga Re Sa Re"  (Sa' = upar ka Sa, .Ni / Ni, = neeche ka, re(k)/komal, Ma'/tivra)
#   Devanagari: सा रे ग म प ध नि ;  Western: C4 D#4 A5 Bb3 ;  "-" = pichla sur lamba
#   Lyric line ke saath ( G -> Em ) = us line ke chords
import re, difflib
import numpy as np

SR = 48000
STRENGTH = {"Halki": 0.3, "Medium": 0.45, "Pakki": 0.6}    # engine audio_cover_strength (zyada = dhun zyada waisi)
PCN = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def key_name(sh):
    return PCN[sh["root"]] + " " + (sh["mode"] or "major")
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SHUDH = {"sa": 0, "re": 2, "ga": 4, "ma": 5, "pa": 7, "dha": 9, "ni": 11}
KOMAL = {"re": 1, "ga": 3, "dha": 8, "ni": 10}
MINOR_DEG = {"sa": 0, "re": 2, "ga": 3, "ma": 5, "pa": 7, "dha": 8, "ni": 10}
SARGAM_ALIAS = {"sa": "sa", "saa": "sa", "re": "re", "ri": "re", "rey": "re", "ga": "ga", "gaa": "ga", "ma": "ma", "maa": "ma",
                "pa": "pa", "paa": "pa", "dha": "dha", "dhaa": "dha", "da": "dha", "dh": "dha", "ni": "ni", "nee": "ni",
                "सा": "sa", "स": "sa", "रे": "re", "रि": "re", "र": "re", "ग": "ga", "गा": "ga", "म": "ma", "मा": "ma",
                "प": "pa", "पा": "pa", "ध": "dha", "धा": "dha", "नि": "ni", "नी": "ni"}
SARGAM_TOK = re.compile(r"(?P<pre>[.\u0323_]?)(?P<name>dhaa|dha|saa|sa|re|rey|ri|gaa|ga|maa|ma|paa|pa|da|ni|nee|सा|रे|रि|गा|ग|मा|म|पा|प|धा|ध|नि|नी)"
                        r"(?P<mod>\(k\)|\(komal\)|\(t\)|\(tivra\)|_k|\.k)?(?P<post>['’ʼ`˙*]+|\.(?![a-z])|,+)?", re.I)
WEST_TOK = re.compile(r"^([A-Ga-g])([#♯b♭]?)(-?\d)$")
CHORD_TOK = re.compile(r"^([A-G])([#♯b♭]?)(m(?!aj)|min|maj7|maj|m7|7|sus2|sus4|dim|aug|add9|6|9)?(?:/[A-G][#b]?)?$")


def _midi_name(t):
    m = WEST_TOK.match(t.strip())
    if not m: return None
    n = NOTE[m.group(1).upper()] + (1 if m.group(2) in "#♯" and m.group(2) else -1 if m.group(2) in "b♭" and m.group(2) else 0)
    return 12 * (int(m.group(3)) + 1) + n


def _root(name, acc=""):
    return (NOTE[name.upper()] + (1 if acc in ("#", "♯") else -1 if acc in ("b", "♭") else 0)) % 12


def parse_chord(tok):
    m = CHORD_TOK.match(tok.strip())
    if not m: return None
    r = _root(m.group(1), m.group(2) or "")
    q = (m.group(3) or "").lower()
    if q in ("m", "min", "m7"): iv = [0, 3, 7] + ([10] if q == "m7" else [])
    elif q == "dim": iv = [0, 3, 6]
    elif q == "aug": iv = [0, 4, 8]
    elif q == "sus2": iv = [0, 2, 7]
    elif q == "sus4": iv = [0, 5, 7]
    elif q == "7": iv = [0, 4, 7, 10]
    elif q in ("maj7",): iv = [0, 4, 7, 11]
    else: iv = [0, 4, 7]
    return [r + i for i in iv]


def _chords_in(text):
    out = []
    for t in re.split(r"[\s,→\->|/()\[\]]+", text):
        t = t.strip()
        if t and CHORD_TOK.match(t):
            out.append(t)
    return out


def _sargam_line(line):
    """line -> list of semitone offsets from Sa (or ('abs', midi)) + bar breaks ('|'); None agar sargam line nahi."""
    toks = re.split(r"\s+|,(?=\s)", line.replace("|", " | ").replace("–", " - ").replace("—", " - "))
    toks = [t for t in toks if t]
    notes, good, bad, miss = [], 0, 0, 0
    for t in toks:
        if t in ("|", "||"):
            notes.append("|"); miss = 0; continue
        if t in ("-", "--", "—", "ऽ", "S"):
            notes.append("-"); good += 0.5; miss = 0; continue
        mid = _midi_name(t)
        if mid is not None:
            notes.append(("abs", mid)); good += 1; miss = 0; continue
        evs, pos = [], 0
        for m in SARGAM_TOK.finditer(t):
            if m.start() != pos: break
            name = SARGAM_ALIAS.get(m.group("name").lower(), SARGAM_ALIAS.get(m.group("name")))
            if not name: break
            mod = (m.group("mod") or "").lower(); post = m.group("post") or ""; pre = m.group("pre") or ""
            komal = "k" in mod and name in KOMAL
            tivra = "t" in mod and name == "ma"
            octv = 0
            if post and post[0] in "'’ʼ`˙*": octv = 1
            elif post and post[0] in ".,": octv = -1
            if pre: octv = -1
            evs.append(("rel", name, komal, tivra, octv)); pos = m.end()
        if evs and pos == len(t.rstrip(",;")):
            notes += evs; good += 1; miss = 0
        else:
            bad += 1; miss += 1
            if good >= 3 and miss >= 2:          # sur khatam, aage sirf baatein (jaise: "par low octave mein rakho")
                bad -= miss; break
    n_notes = sum(1 for x in notes if isinstance(x, tuple))
    if n_notes >= 3 and good >= max(3, 2 * bad):
        return notes
    return None


def _clean_lyric(s):
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^\w\u0900-\u097F ]+", " ", s)
    return " ".join(s.lower().split())


def parse_sheet(text):
    """-> dict: root(0-11 or None), mode, bpm, beats, sa_map{name:pc}, prog[chords], entries[{lyric, notes, chords, sec}], verse{notes,chords}"""
    sh = {"root": None, "mode": "", "bpm": 0, "beats": 0, "sa_map": {}, "prog": [], "bridge": [], "entries": [], "verse": None, "said": []}
    if not text or not text.strip():
        return sh
    lines = [l.rstrip() for l in text.replace("\r", "").split("\n")]
    full = text
    m = re.search(r"(?:scale|key|sur|swar)\s*[:=\-]?\s*([A-G])\s*([#♯b♭])?\s*(major|minor|maj|min|m\b)?", full, re.I) \
        or re.search(r"(?<![A-Za-z])([A-G])\s*([#♯b♭])?\s*(major|minor)", full, re.I)
    if m:
        sh["root"] = _root(m.group(1), m.group(2) or "")
        q = (m.group(3) or "").lower()
        sh["mode"] = "minor" if q.startswith("min") or q == "m" else "major" if q else ""
    m = re.search(r"\bsa\s*[=:]\s*([A-G])\s*([#♯b♭])?", full, re.I)
    if m:
        sh["root"] = _root(m.group(1), m.group(2) or "")
    for nm, n, acc in re.findall(r"\b(sa|re|ga|ma|pa|dha|ni)\s*=\s*([A-G])\s*([#♯b♭])?", full, re.I):
        sh["sa_map"].setdefault(nm.lower(), _root(n, acc))
    if not sh["mode"]:
        if re.search(r"\bminor\b", full, re.I): sh["mode"] = "minor"
        elif re.search(r"\bmajor\b", full, re.I): sh["mode"] = "major"
    m = re.search(r"(\d{2,3})\s*bpm", full, re.I) or re.search(r"(?:bpm|tempo)\s*[:=]?\s*(\d{2,3})", full, re.I)
    if m and 40 <= int(m.group(1)) <= 220: sh["bpm"] = int(m.group(1))
    m = re.search(r"\b([2-7])\s*/\s*(4|8)\b", full)
    if m:
        sh["beats"] = {"6/8": 6, "3/4": 3, "2/4": 2, "4/4": 4, "7/8": 7, "5/4": 5}.get(f"{m.group(1)}/{m.group(2)}", int(m.group(1)))
    elif re.search(r"dadra|दादरा|waltz", full, re.I): sh["beats"] = 3
    # chord progressions
    for l in lines:
        ll = l.lower()
        if re.search(r"chord|progression", ll):
            main = re.split(r"\(\s*bridge|bridge\s*(mein|me|:)", l, flags=re.I)
            sh["prog"] = _chords_in(main[0].split(":", 1)[-1]) or sh["prog"]
            if len(main) > 1:
                sh["bridge"] = _chords_in(" ".join(x for x in main[1:] if x))
    # sargam lines + unki lyric line (upar wali) + chords
    sec = "chorus"
    prev_text = ""
    for i, l in enumerate(lines):
        s = l.strip()
        if not s:
            continue
        low = s.lower()
        if re.search(r"\bverse\b|antara|अंतरा", low) and not _sargam_line(s.split(":", 1)[-1]): sec = "verse"
        if re.search(r"chorus|hook|mukhda|sthayi|मुखड़ा", low) and not _sargam_line(s.split(":", 1)[-1]): sec = "chorus"
        if re.search(r"\bbridge\b", low) and not _sargam_line(s.split(":", 1)[-1]): sec = "bridge"
        body = s
        if ":" in s:
            head, rest = s.split(":", 1)
            if _sargam_line(rest) and not _sargam_line(head):
                body = rest
                if re.search(r"verse", head, re.I): sec = "verse"
        notes = _sargam_line(re.sub(r"\([^)]*\)", " ", body))
        if notes:
            chords = _chords_in(" ".join(re.findall(r"\(([^)]*)\)", body)))
            lyric = prev_text
            chords = chords or _chords_in(" ".join(re.findall(r"\(([^)]*)\)", prev_text)))
            ent = {"lyric": _clean_lyric(lyric), "notes": notes, "chords": chords, "sec": sec}
            if sec == "verse" and re.search(r"pattern|verse", s, re.I) and sh["verse"] is None:
                vc = _chords_in(" ".join(re.findall(r"\(([^)]*)\)", s)))
                sh["verse"] = {"notes": notes, "chords": vc}
            else:
                sh["entries"].append(ent)
            prev_text = ""
        else:
            prev_text = s
    if sh["root"] is None and sh["prog"]:
        c = CHORD_TOK.match(sh["prog"][0]); sh["root"] = _root(c.group(1), c.group(2) or "")
        if not sh["mode"]: sh["mode"] = "minor" if (c.group(3) or "").startswith("m") else "major"
    n_lines = len(sh["entries"]) + (1 if sh["verse"] else 0)
    if sh["root"] is not None: sh["said"].append("Sa " + ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][sh["root"]] + (" " + sh["mode"] if sh["mode"] else ""))
    if sh["bpm"]: sh["said"].append(f"{sh['bpm']} BPM")
    if sh["beats"]: sh["said"].append(f"{sh['beats']} beat/bar")
    if sh["prog"]: sh["said"].append("Chords " + " ".join(sh["prog"]))
    if n_lines: sh["said"].append(f"{n_lines} dhun line")
    return sh


def has_melody(sh):
    return bool(sh.get("entries") or sh.get("verse"))


def _pc(sh, ev):
    """note event -> midi."""
    if ev[0] == "abs":
        return ev[1]
    _, name, komal, tivra, octv = ev
    root = sh["root"] if sh["root"] is not None else 0
    base = 60 + root if root <= 6 else 48 + root          # Sa ~ C4..F#4 ya G3..B3 (gaane ki range)
    if name in sh["sa_map"] and not komal and not tivra:
        off = (sh["sa_map"][name] - root) % 12
        if name == "sa": off = 0
    else:
        off = (MINOR_DEG if sh["mode"] == "minor" else SHUDH)[name]
        if komal: off = KOMAL.get(name, off)
        if tivra: off = 6
    return base + off + 12 * octv


def _bars(notes):
    """notes list -> list of bars (har bar = list of events/'-')."""
    bars, cur = [], []
    for x in notes:
        if x == "|":
            if cur: bars.append(cur); cur = []
        else:
            cur.append(x)
    if cur: bars.append(cur)
    out = []
    for b in bars:                       # bar mein 8 se zyada sur: do bar mein baanto
        if len([x for x in b if x != "-"]) > 8:
            h = len(b) // 2; out += [b[:h], b[h:]]
        else:
            out.append(b)
    return out


def _tone(f, n, amp):
    t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(4 * np.pi * f * t) + 0.25 * np.sin(6 * np.pi * f * t)
         + 0.12 * np.sin(8 * np.pi * f * t)) * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t))
    a = min(int(0.02 * SR), n // 4); r = min(int(0.08 * SR), n // 3)
    env = np.ones(n); env[:a] = np.linspace(0, 1, a); env[n - r:] *= np.linspace(1, 0, r)
    return (y * env * amp).astype(np.float32)


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _drum(n, kind):
    t = np.arange(n) / SR
    if kind == "kick":
        f = 110 * np.exp(-t * 30) + 45
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * 0.5).astype(np.float32)
    rng = np.random.default_rng(7)
    return (rng.standard_normal(n) * np.exp(-t * 60) * 0.08).astype(np.float32)


class _Track:
    def __init__(self, bpm, beats):
        self.bpm, self.beats = bpm, beats
        self.beat = 60.0 / bpm
        self.mel, self.chd, self.drm = [], [], []
        self.t = 0.0
        self.marks = []          # (time, label) - kis line kab

    def bar(self, events, chord, sh, label=None):
        if label is not None: self.marks.append((round(self.t, 2), label))
        bl = self.beat * self.beats
        if chord:
            self.chd.append((self.t, bl, chord))
        for k in range(self.beats):
            self.drm.append((self.t + k * self.beat, "kick" if k in (0, self.beats // 2) else "hat"))
        if events:
            n = len(events)
            if n <= self.beats:
                durs = [self.beat] * n; durs[-1] = bl - self.beat * (n - 1)
            else:
                durs = [bl / n] * n
            tt = self.t
            for ev, d in zip(events, durs):
                if ev == "-":
                    if self.mel: self.mel[-1] = (self.mel[-1][0], self.mel[-1][1] + d, self.mel[-1][2])
                else:
                    self.mel.append((tt, d, _pc(sh, ev)))
                tt += d
        self.t += bl

    def render(self):
        N = int((self.t + 1.0) * SR)
        mel = np.zeros(N, np.float32); chd = np.zeros(N, np.float32); drm = np.zeros(N, np.float32)
        for st, d, m in self.mel:
            n = int(d * SR * 0.97); i = int(st * SR)
            mel[i:i + n] += _tone(_hz(m), n, 0.32)[:max(0, N - i)]
        for st, d, notes in self.chd:
            n = int(d * SR); i = int(st * SR)
            for k, m in enumerate(notes):
                mel_ = _tone(_hz(48 + (m % 12) + (12 if (m % 12) < 4 else 0)), n, 0.07)
                chd[i:i + n] += mel_[:max(0, N - i)]
            b = _tone(_hz(36 + notes[0] % 12), n, 0.12)          # bass
            chd[i:i + n] += b[:max(0, N - i)]
        for st, kind in self.drm:
            i = int(st * SR); n = int(0.25 * SR)
            drm[i:i + n] += _drum(n, kind)[:max(0, N - i)]
        y = mel + chd + drm
        pk = float(np.abs(y).max()) or 1.0
        y = y / pk * 0.8
        return np.stack([y, y])


def _chord_for(tok_list, k, nb):
    if not tok_list: return None
    return parse_chord(tok_list[min(len(tok_list) - 1, int(k * len(tok_list) / max(1, nb)))])


def build_guide(sh, lyrics="", max_sec=300, bpm=None, beats=None):
    """Lyrics ke sections ke hisaab se poori dhun. -> (stereo float32 [2,N], duration sec, notes list)"""
    import lyrics_prep as LP
    bpm = int(bpm or sh["bpm"] or 100); beats = int(beats or sh["beats"] or 4)
    tr = _Track(bpm, beats)
    prog = list(sh["prog"])
    if not prog and sh["root"] is not None:
        nm = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][sh["root"]]
        prog = [nm + ("m" if sh["mode"] == "minor" else "")]
    pi = [0]

    def next_prog():
        c = parse_chord(prog[pi[0] % len(prog)]) if prog else None
        pi[0] += 1
        return c

    entries = sh["entries"]; verse = sh["verse"]
    by_sec = {}
    for e in entries: by_sec.setdefault(e["sec"], []).append(e)
    cyc = {}

    def pick(sec_name, text):
        t = _clean_lyric(text)
        best, sc = None, 0.0
        for e in entries:
            if e["lyric"]:
                r = difflib.SequenceMatcher(None, t, e["lyric"]).ratio()
                if r > sc: best, sc = e, r
        if best is not None and sc >= 0.55:
            return best
        if sec_name == "verse" and verse:
            return {"notes": verse["notes"], "chords": verse["chords"]}
        pool = by_sec.get("chorus" if sec_name in ("chorus", "hook") else sec_name) or (by_sec.get("verse") if sec_name == "verse" else None) or entries
        if not pool and verse: return {"notes": verse["notes"], "chords": verse["chords"]}
        k = cyc.get(sec_name, 0); cyc[sec_name] = k + 1
        return pool[k % len(pool)]

    def play_line(e, label):
        bars = _bars(e["notes"])
        for k, b in enumerate(bars):
            ch = _chord_for(e.get("chords"), k, len(bars)) or next_prog()
            tr.bar(b, ch, sh, label if k == 0 else None)

    for k in range(2):                                    # intro: 2 bar sirf chords
        tr.bar([], next_prog(), sh, "intro" if k == 0 else None)
    secs = []
    cur = ("verse", [])
    for l in (lyrics or "").split("\n"):
        s = l.strip()
        if not s: continue
        if LP.TAG_RE.match(s):
            tag = s.strip("[] ").lower()
            if cur[1] or cur[0] != "verse": secs.append(cur)
            name = ("chorus" if re.search(r"chorus|hook|mukhda|sthayi|matla", tag) else "bridge" if "bridge" in tag
                    else "inst" if re.search(r"inst|interlude|solo|break", tag) else "outro" if "outro" in tag else
                    "intro" if "intro" in tag else "verse")
            cur = (name, [])
        else:
            cur[1].append(s)
    secs.append(cur)
    secs = [x for x in secs if x[1] or x[0] == "inst"]
    if not any(x[1] for x in secs):                     # lyrics nahi: sheet jaisi hai waisi 2 baar
        secs = [("sheet", [None] * len(entries))] * 2 if entries else [("verse", [None] * 4)]
    for name, ls in secs:
        if tr.t > max_sec - 20: break
        if name == "inst":
            for _ in range(4): tr.bar([], next_prog(), sh, "inst" if _ == 0 else None)
            continue
        for j, text in enumerate(ls):
            if tr.t > max_sec - 15: break
            e = entries[j % len(entries)] if (text is None and entries) else pick(name, text or "")
            play_line(e, (text or "")[:40])
        tr.bar([], next_prog(), sh)                       # section ke baad saans
    for k in range(3):                                    # outro
        tr.bar([], next_prog(), sh, "outro" if k == 0 else None)
    y = tr.render()
    fade = int(2.0 * SR); y[:, -fade:] *= np.linspace(1, 0, fade)[None, :]
    return y.astype(np.float32), round(tr.t + 1.0, 1), tr.marks


def summary_md(sh):
    if not has_melody(sh):
        if sh["said"]:
            return "Samjha: **" + " | ".join(sh["said"]) + "** - par sur (Sa Re Ga / C4 D4) wali line nahi mili, isliye sirf scale/BPM/chords lagenge."
        return "Sheet samajh nahi aayi. Har lyric line ke neeche uske sur likho: Pa Pa Dha Pa Ga | Re Ga Re Sa Re  (ya C4 D4 E4)."
    return ("Samjha: **" + " | ".join(sh["said"]) + "**. Gaana banate waqt app pehle ye dhun bajayega, phir AI usi par gaayega. "
            "'Samjho + dhun suno' se pehle sun ke check kar lo.")
