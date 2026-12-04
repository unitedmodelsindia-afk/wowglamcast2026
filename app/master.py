"""Auto Master: gaane ki loudness Suno/Spotify jaisi (~-14 LUFS) + peak limiter (-1 dB). Sirf numpy, koi naya install nahi."""
import numpy as np
SR = 48000

def _kweight_rms(x, sr):
    # ITU-R BS.1770 jaisa K-weighting (high-shelf + high-pass) -> loudness (LUFS approx)
    from scipy.signal import lfilter
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    y = lfilter(b2, a2, lfilter(b1, a1, x, axis=1), axis=1)
    blk, hop = int(0.4 * sr), int(0.1 * sr)
    ms = [np.mean(y[:, i:i + blk] ** 2, axis=1).sum() for i in range(0, max(1, y.shape[1] - blk), hop)]
    ms = np.array([m for m in ms if m > 0]) if ms else np.array([1e-9])
    l = -0.691 + 10 * np.log10(ms + 1e-12)
    ms = ms[l > -70]
    if not len(ms): return -70.0
    rel = -0.691 + 10 * np.log10(ms.mean()) - 10
    ms = ms[(-0.691 + 10 * np.log10(ms)) > rel]
    return float(-0.691 + 10 * np.log10(ms.mean() + 1e-12))

def _biquad(kind, f0, gain_db, q, sr):
    """RBJ cookbook biquad: 'peak' ya 'hshelf' ya 'hp'."""
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / sr; c, s_ = np.cos(w), np.sin(w); al = s_ / (2 * q)
    if kind == "peak":
        b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == "hshelf":
        r = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * c + r), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - r)]
        a = [(A + 1) - (A - 1) * c + r, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - r]
    else:  # highpass
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    return np.array(b) / a[0], np.array(a) / a[0]

# Bollywood jaisa saaf mix: rumble hatao, mud kam, vocals aage, upar chamak
TONE = [("hp", 30, 0, 0.707), ("peak", 120, -1.5, 0.8), ("peak", 280, -2.5, 1.0),
        ("peak", 3200, 2.5, 1.0), ("peak", 5500, 1.5, 1.2), ("hshelf", 10000, 2.5, 0.707)]

def tone(x, sr=SR):
    """Halka EQ. AK_NO_TONE=1 se band."""
    import os
    if os.environ.get("AK_NO_TONE") == "1": return x
    from scipy.signal import lfilter
    y = x.astype(np.float64)
    for k, f, g, q in TONE:
        if f < sr / 2:
            b, a = _biquad(k, f, g, q, sr); y = lfilter(b, a, y, axis=1)
    return y.astype(np.float32)

def master(x, sr=SR, target=-14.0, ceil_db=-1.0):
    """x: float32 [2, N]. Loudness target tak gain, phir soft limiter. Wapas float32 [2, N]."""
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 1: x = np.stack([x, x])
    try:
        x = tone(x, sr)
    except Exception:
        pass
    try:
        lufs = _kweight_rms(x.astype(np.float64), sr)
    except Exception:
        lufs = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9) - 3
    gain = 10 ** (np.clip(target - lufs, -12, 12) / 20)
    y = x * gain
    c = 10 ** (ceil_db / 20)
    a = np.abs(y); k = 0.8 * c          # k tak bilkul saaf, upar se narm compress (tanh)
    over = a > k
    y[over] = np.sign(y[over]) * (k + (c - k) * np.tanh((a[over] - k) / (c - k)))
    return y.astype(np.float32), lufs


def end_clean(y, sr=SR, fade=4.0):
    """v9: aakhir ka sannata kaato (0.5 sec chhod ke) aur last `fade` sec mein narm fade out. y: [2, N]."""
    y = np.asarray(y, dtype=np.float32)
    if y.ndim == 1: y = np.stack([y, y])
    n = y.shape[1]
    if n < sr * 20: return y
    hop = int(sr * 0.25); e = np.sqrt(np.mean(y[:, : n // hop * hop].reshape(2, -1, hop) ** 2, axis=(0, 2)) + 1e-12)
    thr = max(1e-4, 0.03 * np.median(e))
    loud = np.where(e > thr)[0]
    if len(loud):
        end = min(n, (loud[-1] + 3) * hop)
        if end > sr * 20: y = y[:, :end]; n = end
    f = int(min(fade * sr, n // 4))
    y[:, n - f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32) ** 1.5
    return y


def abrupt_end(y, sr=SR):
    """v11: True agar gaana aakhri 2 sec tak poori taakat se chal raha ho (AI ne ending nahi di = length kam padi)."""
    y = np.asarray(y, dtype=np.float32)
    if y.ndim == 1: y = np.stack([y, y])
    n = y.shape[1]
    if n < sr * 20: return False
    hop = int(sr * 0.5)
    e = np.sqrt(np.mean(y[:, : n // hop * hop].reshape(y.shape[0], -1, hop) ** 2, axis=(0, 2)) + 1e-12)
    tail = e[-4:]                      # aakhri 2 sec
    return bool(np.min(tail) > 0.45 * np.median(e))
