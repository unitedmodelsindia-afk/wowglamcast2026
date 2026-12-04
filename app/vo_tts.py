# AK Song Generator - Voice Over TTS worker (alag process mein chalta hai).
# Kyun alag process: sherpa-onnx ka apna onnxruntime hai; app ke onnxruntime (Inspire) se Windows par DLL takraav na ho.
# stdin: JSON {"engine":"kokoro"|"vits", "model":..., "tokens":..., "data_dir":..., "lang":"hi", "items":[{"text":..., "gap":sec}], "speed":1.0, "sid":0, "out":"x.wav", "threads":2}
# stdout: JSON {"ok":true, "sr":22050, "sec":12.3}  ya  {"ok":false, "error":"..."}
import sys, json, wave
import numpy as np


def main():
    req = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    import sherpa_onnx
    th = int(req.get("threads", 2))
    if req.get("engine") == "kokoro":
        lex = req["lexicon_gb"] if req.get("lang", "") == "en" and req.get("lexicon_gb") else req["lexicon_en"]
        mc = sherpa_onnx.OfflineTtsModelConfig(
            kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(model=req["model"], voices=req["voices"], tokens=req["tokens"],
                                                         lexicon=lex, data_dir=req["data_dir"], dict_dir=req.get("dict_dir", ""),
                                                         lang=req.get("lang", "")),
            num_threads=th, provider="cpu")
    else:
        mc = sherpa_onnx.OfflineTtsModelConfig(
            vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=req["model"], tokens=req["tokens"], data_dir=req["data_dir"]),
            num_threads=th, provider="cpu")
    cfg = sherpa_onnx.OfflineTtsConfig(model=mc, max_num_sentences=1)
    tts = sherpa_onnx.OfflineTts(cfg)
    sr, parts = None, []
    for it in req["items"]:
        txt = (it.get("text") or "").strip()
        if txt:
            a = tts.generate(txt, sid=int(req.get("sid", 0)), speed=float(req.get("speed", 1.0)))
            sr = sr or a.sample_rate
            parts.append(np.asarray(a.samples, dtype=np.float32))
        g = float(it.get("gap", 0) or 0)
        if g > 0:
            parts.append(np.zeros(int((sr or 22050) * g), dtype=np.float32))
    sr = sr or 22050
    x = np.concatenate(parts) if parts else np.zeros(1, np.float32)
    x16 = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(req["out"], "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x16.tobytes())
    print(json.dumps({"ok": True, "sr": sr, "sec": round(len(x) / sr, 2)}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}))
        sys.exit(1)
