# AK Song Generator - Variety Engine
# Problem: "Auto" par AI har baar lagbhag wahi sur (key), wahi taal (4/4), wahi tempo aur wahi
# instruments chunta tha, kyunki caption bhi har baar ek jaisa hota tha. Ye module har gaane ke liye
# genre ke hisaab se alag key / scale / tempo / taal / instruments / vocal rang chunta hai.
# User ne jo khud chuna hai (Sur, Scale, Taal, Tempo) use kabhi nahi chhoota - sirf "Auto" wale.
import random, re

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# genre -> bpm range, minor chance, taal choices [(timesignature, caption words, weight)], instrument palettes
PROFILES = {
    "romantic": dict(bpm=(68, 96), minor=0.45, ts=[("4", "", 6), ("3", "gentle 6/8 sway", 3)],
                     pal=["acoustic guitar, soft piano, lush strings, light tabla",
                          "rubab, santoor, warm pads, soft dholak",
                          "electric piano, nylon guitar, cello, finger snaps",
                          "bansuri flute, sitar fills, string section, soft kick",
                          "piano ballad, violin solo, subtle 808, airy pads"]),
    "sad": dict(bpm=(60, 84), minor=0.85, ts=[("4", "", 6), ("3", "slow 3/4 waltz feel", 3)],
                pal=["solo piano, cello, soft strings", "sarangi, harmonium, slow tabla",
                     "acoustic guitar fingerpicking, ambient pads", "esraj, piano, distant choir pads"]),
    "dance": dict(bpm=(110, 132), minor=0.4, ts=[("4", "", 10)],
                  pal=["dhol, tumbi, heavy bass, synth stabs", "punchy 808, brass hits, shehnai hook",
                       "edm synth leads, sidechain bass, dholak loops", "funky bass guitar, claps, retro synths",
                       "tabla trap beat, sub bass, sitar riff"]),
    "devotional": dict(bpm=(70, 100), minor=0.5, ts=[("4", "bhajani theka", 5), ("3", "dadra 6 beat", 3)],
                       pal=["harmonium, manjira, dholak, tanpura drone", "flute, santoor, temple bells, mridangam",
                            "sitar, tabla, soft choir", "shehnai, nagada, tanpura"]),
    "sufi": dict(bpm=(80, 110), minor=0.7, ts=[("4", "", 5), ("3", "qawwali 6 beat clap rhythm", 3)],
                 pal=["harmonium, dholak, handclaps, chorus", "rubab, oud, frame drum, strings",
                      "electric guitar, tabla, harmonium, sufi rock drums"]),
    "ghazal": dict(bpm=(62, 86), minor=0.65, ts=[("3", "dadra taal 6 beat swaying rhythm", 6), ("4", "slow keherwa", 3)],
                   pal=["harmonium, tabla, sarangi", "santoor, soft tabla, violin", "piano, sitar, soft strings"]),
    "folk": dict(bpm=(90, 125), minor=0.45, ts=[("4", "", 4), ("6", "garba 6/8 rhythm", 3), ("2", "folk dhol 2/4", 2)],
                 pal=["dholak, algoza, ektara", "dhol, tumbi, chimta", "mandolin, dholki, flute"]),
    "lofi": dict(bpm=(70, 90), minor=0.55, ts=[("4", "", 10)],
                 pal=["dusty drums, rhodes piano, vinyl crackle", "lofi guitar, soft sitar sample, tape hiss",
                      "jazzy keys, mellow bass, rain ambience"]),
    "pop": dict(bpm=(90, 120), minor=0.4, ts=[("4", "", 9), ("3", "6/8 groove", 1)],
                pal=["bright synths, punchy drums, guitar plucks", "acoustic guitar, claps, bass, catchy hook",
                     "piano, modern trap hats, warm bass", "ukulele, glockenspiel, claps", "electric guitar, live drums, bass"]),
    "cinematic": dict(bpm=(70, 120), minor=0.6, ts=[("4", "", 6), ("3", "3/4", 2)],
                      pal=["orchestra, big drums, brass", "piano, strings, ambient textures", "synth drones, pulses, taiko"]),
}

KEYWORDS = [
    ("sad", r"sad|dard|heartbreak|melanchol|emotional ballad|judaai|lonely"),
    ("dance", r"dance|party|bhangra|club|edm|wedding|punjabi"),
    ("devotional", r"bhajan|devotional|aarti|bhakti|kirtan"),
    ("sufi", r"sufi|qawwali"),
    ("ghazal", r"ghazal"),
    ("folk", r"folk|garba|dandiya|lok geet"),
    ("lofi", r"lofi|lo-fi|chill"),
    ("cinematic", r"film score|cinematic|thriller|horror|action|bgm|no vocals"),
    ("romantic", r"romantic|love|pyaar|ballad"),
    ("pop", r"pop|jingle|ad |commercial|corporate"),
]

VOCALS = ["soft breathy male vocals", "warm deep male vocals", "powerful high-pitched male vocals",
          "sweet melodious female vocals", "husky soulful female vocals", "bright powerful female vocals",
          "male and female duet vocals", "young raw indie male vocals"]
VOCAL_WORDS = re.compile(r"male|female|duet|vocals|singer|voice", re.I)
INSTR_WORDS = re.compile(r"guitar|piano|strings|tabla|dhol|flute|bansuri|sitar|synth|harmonium|drums|bass|violin|santoor|sarangi", re.I)
SECTION_FX = ["dynamic arrangement that builds into a big chorus", "stripped-down verse and full chorus",
              "memorable instrumental hook between lines", "key change lift in final chorus",
              "call and response backing vocals", "unexpected bridge with tempo half-time feel"]


def detect(caption):
    c = (caption or "").lower()
    for g, rx in KEYWORDS:
        if re.search(rx, c):
            return g
    return "pop"


def _pick_w(rng, items):
    tot = sum(w for *_, w in items)
    x = rng.uniform(0, tot)
    for it in items:
        x -= it[-1]
        if x <= 0:
            return it
    return items[-1]


def apply(caption, adv, seed, instrumental=False, strength="Medium"):
    """caption + adv (ADV.build fields) -> (naya caption, naya adv, note). Sirf Auto wali cheezein bharta hai."""
    rng = random.Random(int(seed))
    g = detect(caption)
    pr = PROFILES[g]
    adv = dict(adv or {})
    bits, note = [], []
    if "keyscale" not in adv and not re.search(r"\b(major|minor) key\b", caption or "", re.I):
        mode = "minor" if rng.random() < pr["minor"] else "major"
        adv["keyscale"] = f"{rng.choice(NOTES)} {mode}"
        note.append(adv["keyscale"])
    if "bpm" not in adv:
        lo, hi = pr["bpm"]
        adv["bpm"] = rng.randint(lo, hi)
        note.append(f"{adv['bpm']} BPM")
    if "timesignature" not in adv and not re.search(r"taal|beat rhythm|6/8|3/4|2/4|waltz", caption or "", re.I):
        ts, words, _ = _pick_w(rng, pr["ts"])
        adv["timesignature"] = ts
        if words: bits.append(words)
        note.append(f"{ts}-taal" if ts != "4" else "4/4")
    if strength != "Halka":
        if not INSTR_WORDS.search(caption or ""):
            bits.append(rng.choice(pr["pal"]))
        elif strength == "Zyada":
            bits.append("featuring " + rng.choice(pr["pal"]))
        if not instrumental and not VOCAL_WORDS.search(caption or ""):
            bits.append(rng.choice(VOCALS))
        bits.append(rng.choice(SECTION_FX))
    new_cap = ", ".join([caption] + bits) if caption else ", ".join(bits)
    return new_cap, adv, f"Variety ({g}): " + ", ".join(note + bits[:2])


def fallback_caption(lang, instrumental, seed):
    rng = random.Random(int(seed))
    l = (lang or "Hindi").split(" (")[0]
    l = "" if l.startswith("Auto") else l + " "
    g = rng.choice(["romantic", "pop", "sad", "folk", "dance", "lofi"])
    pal = rng.choice(PROFILES[g]["pal"])
    if instrumental:
        return f"melodic {g} instrumental, {pal}"
    return f"melodious {l}{g} song, {rng.choice(VOCALS)}, {pal}, catchy chorus"
