# AK Song Generator - Song Edit: bane hue gaane ka sirf ek hissa dobara banao (repaint) / music badlo (repaint ya cover).
# Sirf "Meri Songs" library ke, isi app ke banaye gaane (library.is_own_song). Upload kiya gaana yahan kabhi nahi aata.
# Engine (acestep.cpp /synth): task_type "repaint" + repainting_start/end + src "audio" part -> poora gaana lautata hai,
# zone ke bahar source latents. Hum phir waveform par khud splice + crossfade karte hain taaki baaki gaana sample-by-sample same rahe.
import re, copy
import numpy as np
import lyrics_prep as LP

SR = 48000
FADE = 0.25          # sec crossfade har kinare par (region ke andar)
MIN_REGION = 2.0     # engine ko kam se kam itna hissa
CHANGE = {"Thoda badlo": 0.55, "Medium": 0.4, "Zyada badlo": 0.25}   # cover-nofsq audio_cover_strength (kam = zyada badlav)


def region_for_line(line, dur, pad=0.4):
    s = max(0.0, float(line["start"]) - pad)
    e = min(float(dur), float(line["end"]) + pad)
    if e - s < MIN_REGION:
        mid = (s + e) / 2
        s = max(0.0, mid - MIN_REGION / 2); e = min(float(dur), s + MIN_REGION)
    return round(s, 2), round(e, 2)


def region_for_word(word, dur, pad=1.0):
    return region_for_line({"start": word["start"], "end": word["end"]}, dur, pad)


def check_region(start, end, dur):
    s, e = float(start or 0), float(end or 0)
    if dur and e > dur: e = float(dur)
    if s < 0: s = 0.0
    if e - s < 1.0:
        raise ValueError("Hissa kam se kam 1 second ka chuno (Start < End).")
    return round(s, 2), round(e, 2)


def replace_line(sung, line_idx, new_text, to_deva=True, pron_dict=""):
    """sung lyrics mein ek line badlo (Roman likho to Devanagari bhi). line_idx = sung_lines index."""
    if line_idx is None or not (new_text or "").strip():
        return sung
    conv = LP.prepare(new_text, to_deva, pron_dict, auto_tags=False)
    conv = " ".join(l.strip() for l in conv.split("\n") if l.strip())
    out, k = [], -1
    for l in (sung or "").split("\n"):
        if l.strip() and not LP.TAG_RE.match(l):
            k += 1
            if k == int(line_idx):
                out.append(conv); continue
        out.append(l)
    return "\n".join(out)


def music_caption(caption, moods=None, instr=None, tags=""):
    """naya caption: purane mein naya mood / instruments / tags aage (zyada asar)."""
    bits = []
    if moods: bits.append(", ".join(moods) + " mood")
    if instr: bits.append("featuring " + ", ".join(instr))
    if (tags or "").strip(): bits.append(" ".join(tags.split()))
    if not bits:
        return caption
    return ", ".join(bits) + ", " + (caption or "")


def build_request(plan, kind, start=None, end=None, caption=None, lyrics=None, seed=None, strength=None):
    """plan = gaane ka saved engine plan (info.json "plan"). kind: repaint | cover"""
    p = copy.deepcopy(plan or {})
    for k in ("audio_codes", "lm_mode", "lm_model", "lm_batch_size", "use_cot_caption", "lm_negative_prompt", "lm_temperature"):
        p.pop(k, None)
    p["output_format"] = "wav16"
    if caption is not None: p["caption"] = caption
    if lyrics is not None: p["lyrics"] = lyrics
    if seed is not None: p["seed"] = int(seed)
    if kind == "repaint":
        p["task_type"] = "repaint"
        p["repainting_start"] = float(start); p["repainting_end"] = float(end)
    elif kind == "cover":
        p["task_type"] = "cover-nofsq"
        p["audio_cover_strength"] = float(strength if strength is not None else CHANGE["Medium"])
    else:
        raise ValueError(kind)
    return p


def _mono(x):
    return x.mean(0) if x.ndim == 2 else x


def find_lag(orig, new, start, end, max_lag=4096):
    """mp3 decode delay se new thoda khisak sakta hai: region ke bahar wale hisse se lag nikaalo (samples)."""
    a, b = _mono(orig), _mono(new)
    n = min(len(a), len(b))
    w = int(2.0 * SR)
    s0 = int(start * SR) - w - max_lag
    if s0 < max_lag:                       # region shuru mein: baad wala hissa lo
        s0 = int(end * SR) + max_lag
    s1 = s0 + w
    if s0 < max_lag or s1 + max_lag > n:
        return 0
    seg = a[s0:s1]
    if np.abs(seg).max() < 1e-4:
        return 0
    win = b[s0 - max_lag:s1 + max_lag]
    # FFT cross-correlation
    L = 1 << int(np.ceil(np.log2(len(win) + len(seg))))
    c = np.fft.irfft(np.fft.rfft(win, L) * np.conj(np.fft.rfft(seg, L)), L)[:2 * max_lag + 1]
    k = int(np.argmax(c)); lag = k - max_lag
    seg2 = win[k:k + len(seg)]
    den = float(np.linalg.norm(seg) * np.linalg.norm(seg2)) + 1e-9
    if c[k] / den < 0.9:          # bahar ka hissa bhi alag (pakka match nahi) -> khisko mat
        return 0
    return lag


def splice(orig, new, start, end, fade=FADE):
    """orig, new: float32 [2, N]. Region [start, end) mein new, baaki orig BILKUL same; kinaron par crossfade."""
    N = orig.shape[1]
    lag = find_lag(orig, new, start, end)
    if lag:
        new = np.roll(new, -lag, axis=1)
    if new.shape[1] < N:
        new = np.pad(new, ((0, 0), (0, N - new.shape[1])))
    new = new[:, :N]
    s, e = int(round(start * SR)), int(round(end * SR))
    s, e = max(0, min(s, N)), max(0, min(e, N))
    f = int(min(fade * SR, max(1, (e - s) // 4)))
    out = orig.copy()
    if e <= s:
        return out, lag
    out[:, s:e] = new[:, s:e]
    if f > 1:
        r = np.linspace(0, 1, f, dtype=np.float32)
        if s > 0:
            out[:, s:s + f] = orig[:, s:s + f] * (1 - r) + new[:, s:s + f] * r
        if e < N:
            out[:, e - f:e] = new[:, e - f:e] * (1 - r) + orig[:, e - f:e] * r
    return out, lag


def clip(x, start, end, ctx=0.0):
    N = x.shape[1]
    s = max(0, int((start - ctx) * SR)); e = min(N, int((end + ctx) * SR))
    return x[:, s:e]


def lines_table(wc):
    rows = []
    for ln in (wc or {}).get("lines", []):
        bad = [w["w"] for w in ln["words"] if w["s"] < 55]
        rows.append([ln["i"] + 1, f"{ln['start']:.1f}", f"{ln['end']:.1f}", f"{ln['score']}%", ln["text"], ", ".join(bad)])
    return rows


def words_table(wc, only_bad=True):
    rows = []
    for ln in (wc or {}).get("lines", []):
        for w in ln["words"]:
            if not only_bad or w["s"] < 70:
                rows.append([ln["i"] + 1, w["w"], f"{w['start']:.1f}", f"{w['end']:.1f}", f"{int(w['s'])}%"])
    return rows
