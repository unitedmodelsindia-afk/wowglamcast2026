# AK Song Generator - Word Check: gaane ko sun ke dekho kaunse shabd chhoote / galat bole.
# faster-whisper small (CPU int8) + rapidfuzz alignment. Poora mix sunta hai (vocals alag nahi karta).
import os, re, html
from rapidfuzz import fuzz
from translit import norm
import lyrics_prep as LP

HERE = os.path.dirname(os.path.abspath(__file__))
WHISPER_DIR = os.environ.get("AK_WHISPER_DIR", os.path.join(HERE, "models", "whisper-small"))
_model = None


def available():
    return os.path.exists(os.path.join(WHISPER_DIR, "model.bin"))


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(WHISPER_DIR, device="cpu", compute_type="int8",
                              cpu_threads=max(1, (os.cpu_count() or 2) - 1))
    return _model


def transcribe(audio_path, lang="hi"):
    m = _get_model()
    segs, _ = m.transcribe(audio_path, language=(lang or None), beam_size=5, vad_filter=False,
                           condition_on_previous_text=False, no_speech_threshold=0.5,
                           temperature=(0.0, 0.2, 0.4))
    words = []
    for s in segs:
        words += [w for w in re.split(r"[\s,.!?।;:\-\"']+", s.text) if w]
    return words


def _sim(a, b):
    if not a or not b:
        return 0
    return fuzz.ratio(a, b)


def _collapse_loops(words, k=3):
    """Whisper kabhi ek shabd baar baar likh deta hai (hallucination) - 3 se zyada repeat hatao."""
    out = []
    for w in words:
        if len(out) >= k and all(x == w for x in out[-k:]):
            continue
        out.append(w)
    return out


def align(lyric_words, heard_words, with_idx=False):
    """Needleman-Wunsch + merge (2 lyric shabd = 1 suna gaya, ya ulta). returns list of (word, score 0-100)."""
    A = [norm(w) for w in lyric_words]
    B = [norm(w) for w in heard_words]
    n, m = len(A), len(B)
    GAP, HGAP, NEG = -40, -15, -10 ** 9
    S = [[NEG] * (m + 1) for _ in range(n + 1)]
    P = [[None] * (m + 1) for _ in range(n + 1)]
    S[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            if i == 0 and j == 0:
                continue
            best, bp = NEG, None
            if i > 0 and j > 0:
                sc = _sim(A[i - 1], B[j - 1])
                v = S[i - 1][j - 1] + (sc - 55)
                if v > best: best, bp = v, ("m", sc)
            if i > 1 and j > 0:   # do lyric shabd ek saath sune ("o sajna" -> "osajna")
                sc = _sim(A[i - 2] + A[i - 1], B[j - 1])
                v = S[i - 2][j - 1] + 2 * (sc - 55) - 5
                if v > best: best, bp = v, ("l2", sc)
            if i > 0 and j > 1:   # ek lyric shabd do tukdon mein suna ("tujhse" -> "tujh se")
                sc = _sim(A[i - 1], B[j - 2] + B[j - 1])
                v = S[i - 1][j - 2] + (sc - 55) - 5
                if v > best: best, bp = v, ("h2", sc)
            if i > 0:
                v = S[i - 1][j] + GAP
                if v > best: best, bp = v, ("del", 0)
            if j > 0:
                v = S[i][j - 1] + HGAP
                if v > best: best, bp = v, ("ins", 0)
            S[i][j], P[i][j] = best, bp
    res = [0] * n
    idx = [None] * n          # har lyric shabd ko kaunsa suna gaya shabd mila (timing ke liye)
    i, j = n, m
    while i > 0 or j > 0:
        kind, sc = P[i][j]
        if kind == "m": res[i - 1] = sc; idx[i - 1] = (j - 1, j - 1); i -= 1; j -= 1
        elif kind == "l2": res[i - 1] = res[i - 2] = sc; idx[i - 1] = idx[i - 2] = (j - 1, j - 1); i -= 2; j -= 1
        elif kind == "h2": res[i - 1] = sc; idx[i - 1] = (j - 2, j - 1); i -= 1; j -= 2
        elif kind == "del": res[i - 1] = 0; i -= 1
        else: j -= 1
    if with_idx:
        return list(zip(lyric_words, res)), idx
    return list(zip(lyric_words, res))


def check(audio_path, lyrics, lang="hi"):
    """returns dict(score, missed, html, heard)"""
    lw = LP.sung_words(lyrics)
    if not lw:
        return {"score": None, "missed": [], "html": "", "heard": ""}
    heard = _collapse_loops(transcribe(audio_path, lang))
    al = align(lw, heard)
    ok = sum(1 for _, s in al if s >= 70)
    near = sum(1 for _, s in al if 55 <= s < 70)
    score = round(100.0 * (ok + 0.5 * near) / len(al), 1)
    missed = [w for w, s in al if s < 55]
    # line-wise HTML
    out, k = [], 0
    for line in LP.sung_lines(lyrics):
        ws = [x for x in re.split(r"[\s,.!?।;:\-]+", line) if x]
        parts = []
        for w in ws:
            s = al[k][1] if k < len(al) else 0; k += 1
            col = "#1a9c3e" if s >= 70 else ("#d98c00" if s >= 55 else "#e01b24")
            deco = "" if s >= 55 else "text-decoration:underline;font-weight:700;"
            parts.append(f'<span style="color:{col};{deco}">{html.escape(w)}</span>')
        out.append(" ".join(parts))
    h = (f'<div style="font-size:15px;line-height:1.7"><b>Word match: {score}%</b> '
         f'<span style="color:#1a9c3e">hara = sahi</span>, <span style="color:#d98c00">orange = thoda alag</span>, '
         f'<span style="color:#e01b24">laal = chhoota / galat</span><br>' + "<br>".join(out) + "</div>")
    return {"score": score, "missed": missed, "html": h, "heard": " ".join(heard)}


# ---------------------------------------------------------------- timings (Song Edit ke liye)
def transcribe_timed(audio_path, lang="hi"):
    """[(word, start_sec, end_sec)] - faster-whisper word timestamps."""
    m = _get_model()
    segs, _ = m.transcribe(audio_path, language=(lang or None), beam_size=5, vad_filter=False, word_timestamps=True,
                           condition_on_previous_text=False, no_speech_threshold=0.5, temperature=(0.0, 0.2, 0.4))
    out = []
    for sg in segs:
        for w in (sg.words or []):
            for t in [x for x in re.split(r"[\s,.!?।;:\-\"']+", w.word) if x]:
                out.append((t, float(w.start), float(w.end)))
    return out


def timed_lines(lyrics, heard_timed, duration=None):
    """lyrics ki har line + har shabd ka andaza time (suna gaya shabd se), score ke saath.
    returns {"score", "lines": [{"i","text","start","end","score","words":[{"w","s","start","end"}]}]}"""
    lw = LP.sung_words(lyrics)
    if not lw:
        return {"score": None, "lines": []}
    heard = [h[0] for h in heard_timed]
    al, idx = align(lw, heard, with_idx=True)
    times = []
    for k, ij in enumerate(idx):
        times.append((heard_timed[ij[0]][1], heard_timed[ij[1]][2]) if ij else None)
    # na mile shabd: padosiyon ke beech andaza
    n = len(times); dur = float(duration or (heard_timed[-1][2] + 2 if heard_timed else 0))
    for k in range(n):
        if times[k] is None:
            prv = next((times[j][1] for j in range(k - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(k + 1, n) if times[j]), dur)
            times[k] = (prv, max(prv, nxt))
    ok = sum(1 for _, s in al if s >= 70); near = sum(1 for _, s in al if 55 <= s < 70)
    score = round(100.0 * (ok + 0.5 * near) / len(al), 1)
    lines, k = [], 0
    for li, line in enumerate(LP.sung_lines(lyrics)):
        ws = [x for x in re.split(r"[\s,.!?।;:\-]+", line) if x]
        words = []
        for w in ws:
            if k < n:
                words.append({"w": w, "s": al[k][1], "start": round(times[k][0], 2), "end": round(times[k][1], 2)})
            k += 1
        if not words:
            continue
        sc = round(sum(x["s"] for x in words) / len(words))
        lines.append({"i": li, "text": line, "start": words[0]["start"], "end": max(x["end"] for x in words), "score": sc, "words": words})
    return {"score": score, "lines": lines}


def check_timed(audio_path, lyrics, lang="hi", duration=None):
    return timed_lines(lyrics, transcribe_timed(audio_path, lang), duration)
