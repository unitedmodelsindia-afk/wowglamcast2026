# AK Song Generator - 100% OFFLINE TALA (lock)
# App chalte waqt PC ke bahar koi bhi network connection band. Sirf isi PC ke andar (127.0.0.1) baat hoti hai:
# browser UI <-> app <-> music engine. Koi upload, koi online service, koi update check, koi tracking nahi.
import os, socket

for _k, _v in {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_DATASETS_OFFLINE": "1",
               "HF_HUB_DISABLE_TELEMETRY": "1", "DO_NOT_TRACK": "1", "GRADIO_ANALYTICS_ENABLED": "False",
               "GRADIO_SERVER_NAME": "127.0.0.1", "PIP_NO_INDEX": "1", "UV_OFFLINE": "1"}.items():
    os.environ[_k] = _v

BLOCKED = []


def _local(addr):
    try:
        if isinstance(addr, (str, bytes)):
            return True                      # unix socket / pipe = PC ke andar
        h = str(addr[0]).strip("[]").lower()
    except Exception:
        return False
    return h in ("localhost", "::1", "0.0.0.0", "") or h.startswith("127.") or h.startswith("::ffff:127.")


def _deny(addr):
    BLOCKED.append(str(addr)[:80])
    raise OSError(f"AK Song Generator OFFLINE hai - bahar ka connection band: {addr}")


_orig_connect = socket.socket.connect
_orig_connect_ex = socket.socket.connect_ex
_orig_gai = socket.getaddrinfo


def _connect(self, addr):
    if not _local(addr):
        _deny(addr)
    return _orig_connect(self, addr)


def _connect_ex(self, addr):
    if not _local(addr):
        _deny(addr)
    return _orig_connect_ex(self, addr)


def _gai(host, *a, **k):
    h = (host.decode() if isinstance(host, bytes) else str(host or "")).strip("[]").lower()
    if h and not (h in ("localhost", "::1", "0.0.0.0") or h.startswith("127.")):
        _deny(h)
    return _orig_gai(host, *a, **k)


def lock():
    if os.environ.get("AK_ALLOW_NET") == "1":   # sirf 1_INSTALL ke liye, app mein kabhi nahi
        return False
    socket.socket.connect = _connect
    socket.socket.connect_ex = _connect_ex
    socket.getaddrinfo = _gai
    return True


LOCKED = lock()
