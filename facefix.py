# -*- coding: utf-8 -*-
"""AK Cine Studio - Face Fix (100% offline).
YuNet (OpenCV) face detect + GFPGAN v1.4 (ONNX) restore, paste back with soft mask.
Kaam: AI video mein bigde chehre / aankhen / daant saaf karna."""
import os
import numpy as np
import cv2

TPL = np.array([[192.98138, 239.94708], [318.90277, 240.19360], [256.63416, 314.01935],
                [201.26117, 371.41043], [313.08905, 371.15118]], np.float32)


def imread(p):
    return cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)


def imwrite(p, img):
    ok, buf = cv2.imencode(".png", img, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    if ok:
        buf.tofile(p)


class FaceFixer:
    def __init__(self, model_dir, use_gpu=True, strength=0.8, log=None):
        import onnxruntime as ort
        self.strength = float(strength)
        prov = ["CPUExecutionProvider"]
        avail = ort.get_available_providers()
        if use_gpu:
            for p in ("DmlExecutionProvider", "CUDAExecutionProvider"):
                if p in avail:
                    prov.insert(0, p)
                    break
        so = ort.SessionOptions()
        so.log_severity_level = 3
        try:
            self.sess = ort.InferenceSession(os.path.join(model_dir, "gfpgan_1.4.onnx"), so, providers=prov)
        except Exception:
            self.sess = ort.InferenceSession(os.path.join(model_dir, "gfpgan_1.4.onnx"), so,
                                             providers=["CPUExecutionProvider"])
        self.provider = self.sess.get_providers()[0]
        self.det = cv2.FaceDetectorYN.create(os.path.join(model_dir, "yunet.onnx"), "", (320, 320), 0.75, 0.3, 50)
        m = np.zeros((512, 512), np.float32)
        cv2.rectangle(m, (40, 40), (472, 472), 1.0, -1)
        self.mask = cv2.GaussianBlur(m, (0, 0), 22)
        if log:
            log(f"     Face Fix ready ({'GPU' if self.provider != 'CPUExecutionProvider' else 'CPU'}).")

    def faces(self, img):
        h, w = img.shape[:2]
        r = min(1.0, 960.0 / max(h, w))
        small = cv2.resize(img, (int(w * r), int(h * r)), interpolation=cv2.INTER_AREA) if r < 1 else img
        self.det.setInputSize((small.shape[1], small.shape[0]))
        _, f = self.det.detect(small)
        out = []
        if f is None:
            return out
        for row in f:
            bw = row[2] / r
            if bw < 40:  # bahut chhota chehra - chhod do
                continue
            lm = row[4:14].reshape(5, 2) / r
            eyes = lm[:2][np.argsort(lm[:2, 0])]
            mouth = lm[3:5][np.argsort(lm[3:5, 0])]
            out.append(np.array([eyes[0], eyes[1], lm[2], mouth[0], mouth[1]], np.float32))
        return out

    def restore(self, crop):
        x = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        x = (x - 0.5) / 0.5
        x = x.transpose(2, 0, 1)[None]
        y = self.sess.run(None, {self.sess.get_inputs()[0].name: x})[0][0]
        y = np.clip(y, -1, 1).transpose(1, 2, 0)
        y = ((y + 1) / 2 * 255.0).round().astype(np.uint8)
        return cv2.cvtColor(y, cv2.COLOR_RGB2BGR)

    def fix(self, img):
        fs = self.faces(img)
        if not fs:
            return img, 0
        h, w = img.shape[:2]
        res = img.astype(np.float32)
        for lm in fs:
            M, _ = cv2.estimateAffinePartial2D(lm, TPL, method=cv2.LMEDS)
            if M is None:
                continue
            crop = cv2.warpAffine(img, M, (512, 512), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            out = self.restore(crop)
            if self.strength < 1:
                out = cv2.addWeighted(out, self.strength, crop, 1 - self.strength, 0)
            Mi = cv2.invertAffineTransform(M)
            back = cv2.warpAffine(out, Mi, (w, h), flags=cv2.INTER_CUBIC)
            msk = cv2.warpAffine(self.mask, Mi, (w, h), flags=cv2.INTER_LINEAR)[..., None]
            res = res * (1 - msk) + back.astype(np.float32) * msk
        return np.clip(res, 0, 255).astype(np.uint8), len(fs)

    def fix_dir(self, d, check=None, progress=None):
        n = 0
        files = sorted(f for f in os.listdir(d) if f.lower().endswith(".png"))
        for i, fn in enumerate(files):
            if check:
                check()
            p = os.path.join(d, fn)
            img = imread(p)
            if img is None:
                continue
            out, k = self.fix(img)
            if k:
                imwrite(p, out)
                n += 1
            if progress:
                progress(i + 1, len(files))
        return n
