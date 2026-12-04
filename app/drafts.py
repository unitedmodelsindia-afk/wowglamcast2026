# AK Song Generator - text boxes ka autosave (server side file). Browser localStorage alag se app.py JS mein.
# drafts/draft.json = abhi ka text, drafts/history.json = pichle versions (jab text mita ya har 2 minute).
import os, json, time

HERE = os.path.dirname(os.path.abspath(__file__))
DDIR = os.environ.get("AK_DRAFT_DIR", os.path.join(HERE, "drafts"))
FIELDS = ["custom", "lyrics", "tags_text", "negative", "pron_dict", "preview", "about"]
MAX_HIST = 40


def _p(n):
    return os.path.join(DDIR, n)


def _read(n, default):
    try:
        with open(_p(n), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _write(n, obj):
    os.makedirs(DDIR, exist_ok=True)
    tmp = _p(n) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _p(n))  # atomic: aadha likha file kabhi nahi


def load():
    d = _read("draft.json", {})
    return {k: d.get(k, "") or "" for k in FIELDS} | {"ts": d.get("ts", 0)}


def history():
    return _read("history.json", [])


def _filled(d):
    return any((d.get(k) or "").strip() for k in FIELDS)


def _push(snap):
    h = history()
    if h and all((h[-1].get(k) or "") == (snap.get(k) or "") for k in FIELDS):
        return
    h.append(snap); h = h[-MAX_HIST:]
    _write("history.json", h)


def save(values, ts=None):
    """values: dict field->text. Purana version history mein jaata hai agar koi box kaafi chhota/khali hua."""
    old = load()
    new = {k: (values.get(k) or "") for k in FIELDS}
    new["ts"] = ts or time.time()
    if all(new[k] == old[k] for k in FIELDS):
        return new
    shrunk = any(len(old[k]) > 10 and len(new[k]) < 0.7 * len(old[k]) for k in FIELDS)
    h = history()
    stale = (not h) or (time.time() - h[-1].get("ts", 0) > 120)
    if _filled(old) and (shrunk or stale):
        _push(old)
    _write("draft.json", new)
    return new


def restore_previous(current, step=0):
    """current se alag, sabse naya bhara hua purana version. step = kitni baar button dabaya (aur peeche jao)."""
    snaps = [s for s in history() if _filled(s)]
    d = load()
    if _filled(d):
        snaps.append(d)
    found = []
    for s in reversed(snaps):
        if any((s.get(k) or "") != (current.get(k) or "") for k in FIELDS):
            if not found or any((s.get(k) or "") != (found[-1].get(k) or "") for k in FIELDS):
                found.append(s)
    if not found:
        return None, 0
    idx = step % len(found)
    return found[idx], idx + 1
