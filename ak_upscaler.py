# -*- coding: utf-8 -*-
"""AK Cine Studio (pehle: AK Video Upscaler Pro) - AK MEDIA
AI video ko frame-by-frame (har ek image) Real-ESRGAN se upscale karta hai:
720p -> Full HD 1080p / 2K / Ultra HD 4K. Camera jaisa look, HDR look, HDR10 export.
Audio, timing aur lip-sync same rehte hain. Windows exe, sab kuch andar hi hai."""
import os, sys, json, time, shutil, subprocess, threading, queue, tempfile, math, glob, traceback
from fractions import Fraction

APP = "AK Cine Studio"
VER = "2.1"
NOWIN = 0x08000000 if os.name == "nt" else 0
EXE = ".exe" if os.name == "nt" else ""


def res(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def tool(name):
    p = res(name + EXE)
    if os.path.exists(p):
        return p
    p2 = res("bin", name + EXE)
    if os.path.exists(p2):
        return p2
    return shutil.which(name) or name


FFMPEG = os.path.abspath(tool("ffmpeg")) if os.path.exists(tool("ffmpeg")) else tool("ffmpeg")
FFPROBE = tool("ffprobe")
ESRGAN = os.environ.get("AK_ESRGAN") or tool("realesrgan-ncnn-vulkan")
ESRGAN_MODELS = res("esrgan_models")
RIFE = os.environ.get("AK_RIFE") or tool("rife-ncnn-vulkan")
RIFE_MODEL = res("rife-v4.6")
LVP_DIR = res("lavapipe")
FACE_DIR = os.environ.get("AK_FACE_DIR") or res("facefix_models")


def soft_env():
    """CPU mode: Mesa lavapipe (software Vulkan) - GPU na ho tab bhi chalega."""
    e = dict(os.environ)
    js = [os.path.join(LVP_DIR, f) for f in (os.listdir(LVP_DIR) if os.path.isdir(LVP_DIR) else [])
          if f.endswith(".json")]
    if js:
        e["VK_DRIVER_FILES"] = js[0]
        e["VK_ICD_FILENAMES"] = js[0]
    return e


CFG = os.path.join(os.path.expanduser("~"), ".ak_upscaler_pro.json")

SIZES = {  # label -> short side
    "Full HD 1080p": 1080,
    "2K QHD 1440p": 1440,
    "Ultra HD 4K 2160p": 2160,
}
MODELS = {
    "Best - Asli camera detail (Real-ESRGAN x4plus)": "realesrgan-x4plus",
    "Fast - Video model (AnimeVideo v3)": "realesr-animevideov3",
}
VID_EXT = (".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".3gp", ".mts", ".ts")
SOURCES = {
    "AI video (Flow / Veo / Kling)": "ai",
    "Mobile shoot - Cinema 24 fps": "mob24",
    "Mobile shoot - Same FPS": "mob",
}
LOOKS = {
    "Original rang (sirf upscale)": "orig",
    "Natural Pro (saaf, crisp)": "natural",
    "Cinematic Camera (film look)": "cine",
    "HDR Look (gehra contrast, chamakdaar)": "hdr",
}


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, creationflags=NOWIN,
                          encoding="utf-8", errors="replace", **kw)


def probe(path):
    r = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height,r_frame_rate,avg_frame_rate,nb_frames,color_transfer,color_primaries,color_space:stream_tags=rotate:"
             "stream_side_data=rotation:format=duration", "-of", "json", path])
    d = json.loads(r.stdout or "{}")
    s = (d.get("streams") or [{}])[0]
    w, h = int(s.get("width", 0) or 0), int(s.get("height", 0) or 0)
    rot = str((s.get("tags") or {}).get("rotate", "0"))
    for sd in s.get("side_data_list") or []:
        if "rotation" in sd:
            rot = str(abs(int(sd["rotation"])))
    if rot in ("90", "270"):
        w, h = h, w
    fps = Fraction(0)
    for k in ("avg_frame_rate", "r_frame_rate"):
        try:
            f = Fraction(s.get(k, "0/0"))
            if 1 <= f <= 240:
                fps = f
                break
        except Exception:
            pass
    if not fps:
        fps = Fraction(24)
    dur = float((d.get("format") or {}).get("duration", 0) or 0)
    a = run([FFPROBE, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
             "-of", "csv=p=0", path])
    return {"w": w, "h": h, "fps": fps, "dur": dur, "audio": bool(a.stdout.strip()),
            "trc": s.get("color_transfer", ""), "prim": s.get("color_primaries", ""),
            "csp": s.get("color_space", ""),
            "frames": int(round(dur * float(fps))) if dur else 0}


REELS = {
    "Original size (jaisa video)": "orig",
    "Reels / Shorts 9:16 (blur bg)": "9x16b",
    "Reels / Shorts 9:16 (crop)": "9x16c",
    "Square 1:1 (blur bg)": "1x1b",
    "Square 1:1 (crop)": "1x1c",
    "YouTube 16:9 (blur bg)": "16x9b",
    "YouTube 16:9 (crop)": "16x9c",
}
FACEFIX = {"Face Fix: Off": 0.0, "Face Fix: Halka (natural)": 0.5, "Face Fix: Full (AI chehra saaf)": 0.85}
FEATURES = [
    ("AI Upscale har frame", "720p video ko Full HD 1080p, 2K ya 4K banata hai. Real-ESRGAN AI har ek frame ko alag se saaf karta hai."),
    ("Face Fix (NEW)", "AI video mein bigde chehre, aankhen aur daant GFPGAN AI se saaf. Halka ya Full, dono option."),
    ("Reels / Shorts mode (NEW)", "Ek click mein 9:16, 1:1 ya 16:9. Blur background ya crop, Instagram aur YouTube Shorts ready."),
    ("Pro camera look", "Natural Pro, Cinematic, HDR look, sharpness aur film grain. Plastic AI skin hatata hai."),
    ("Mobile Pro mode", "iPhone ya kisi bhi Android ka video: shake hatao (gimbal jaisa), noise saaf, HDR theek, lip-sync safe FPS."),
    ("Smooth Motion", "RIFE AI se 2x FPS (24 se 48), makhan jaisi motion."),
    ("Asli HDR10 export", "HDR TV aur YouTube HDR ke liye 10-bit HDR10 file."),
    ("10 Voice effects", "Voice Clean, Deep Hero, Male se Female, Bachcha, Radio, Echo, Robot aur Mute. 'Suno' se 10 sec pehle sun lo."),
    ("Background music", "Apna MP3 lagao, video jitna lamba khud katega, end mein fade, volume aap chuno."),
    ("Logo watermark", "Apna logo kisi bhi kone mein, size aur opacity apni marzi."),
    ("Drag & Drop + Batch", "Video, folder, logo, music seedha window mein daalo. Ek saath kai videos."),
    ("Pehle / Baad Preview", "Poora video chalane se pehle 1 frame pe result dekh lo."),
    ("100% Offline", "Sab kuch aapke PC pe. Internet nahi chahiye, video kahin bahar nahi jaata."),
]


def frame_size(w, h, o):
    """(tw, th, need) - output size aur kitna bada karna hai."""
    S = o["short"]
    m = o.get("reels", "orig")
    if m == "orig":
        tw, th = target_size(w, h, S)
        return tw, th, S / float(min(w, h))
    L = int(round(S * 16 / 9 / 2.0)) * 2
    FW, FH = {"9x16": (S, L), "1x1": (S, S), "16x9": (L, S)}[m[:-1]]
    need = max(FW / w, FH / h) if m.endswith("c") else min(FW / w, FH / h)
    return FW, FH, need


def size_chain(o, tw, th, flags="lanczos+accurate_rnd+full_chroma_int"):
    m = o.get("reels", "orig")
    if m == "orig":
        return f"scale={tw}:{th}:flags={flags}"
    if m.endswith("c"):
        return f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags={flags},crop={tw}:{th},setsar=1"
    bw, bh = tw // 4 // 2 * 2, th // 4 // 2 * 2
    return (f"split[rA][rB];[rA]scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},"
            f"boxblur=18:2,eq=brightness=-0.07:saturation=0.9,scale={tw}:{th},setsar=1[rG];"
            f"[rB]scale={tw}:{th}:force_original_aspect_ratio=decrease:flags={flags},setsar=1[rF];"
            f"[rG][rF]overlay=(W-w)/2:(H-h)/2")


def pick_scale(model, need):
    if model == "realesrgan-x4plus":
        return model, 4
    sc = 2 if need <= 2.0 else (3 if need <= 3.0 else 4)
    return f"realesr-animevideov3-x{sc}", sc


def target_size(w, h, short):
    """Same aspect ratio, short side = target. Even numbers."""
    if w <= h:
        tw = short
        th = int(round(h * short / w / 2.0)) * 2
    else:
        th = short
        tw = int(round(w * short / h / 2.0)) * 2
    return tw, th


def look_filters(look, sharp, grain, deflicker, still=False):
    f = []
    if deflicker and not still:
        f.append("deflicker=mode=pm:size=5")
    if look == "natural":
        f += ["eq=contrast=1.04:saturation=1.06:gamma=1.01"]
    elif look == "cine":
        f += ["curves=master='0/0.02 0.25/0.21 0.5/0.5 0.75/0.79 1/0.97'",
              "colorbalance=rs=-0.03:gs=-0.005:bs=0.04:rh=0.04:gh=0.01:bh=-0.035",
              "eq=saturation=1.04", "vignette=angle=PI/5.5"]
    elif look == "hdr":
        f += ["unsharp=13:13:0.5:5:5:0", "curves=master='0/0 0.2/0.17 0.5/0.52 0.8/0.84 1/1'",
              "eq=saturation=1.16:contrast=1.03"]
    if sharp > 0:
        f.append(f"unsharp=5:5:{sharp:.2f}:3:3:0")
    if grain > 0:
        f.append(f"noise=alls={int(grain)}:allf=t" if not still else f"noise=alls={int(grain)}")
    return f


class Cancelled(Exception):
    pass


class Job:
    """Ek video ka poora kaam. GUI aur --cli dono ise chalate hain."""

    def __init__(self, src, outdir, opts, log, progress, stop_flag):
        self.src, self.outdir, self.o = os.path.abspath(src), os.path.abspath(outdir), opts
        self.log, self.progress, self.stop = log, progress, stop_flag
        self.proc = None

    def check(self):
        if self.stop():
            if self.proc and self.proc.poll() is None:
                try:
                    self.proc.kill()
                except Exception:
                    pass
            raise Cancelled()

    def ff(self, args, what, cwd=None):
        self.check()
        r = run([FFMPEG, "-hide_banner", "-y", "-v", "error"] + args, cwd=cwd)
        if r.returncode != 0:
            raise RuntimeError(f"{what} fail hua:\n{r.stderr[-1500:]}")

    def watch(self, cmd, outdir, total, base_done, all_total, stage, env=None):
        """Run ncnn tool, count files for progress."""
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                                     creationflags=NOWIN, text=True, encoding="utf-8", errors="replace")
        lines = []

        def reader():
            for ln in self.proc.stdout:
                lines.append(ln.rstrip())
                del lines[:-40]
        t = threading.Thread(target=reader, daemon=True)
        t.start()
        while self.proc.poll() is None:
            time.sleep(0.4)
            self.check()
            n = len(os.listdir(outdir)) if os.path.isdir(outdir) else 0
            self.progress(base_done + min(n, total), all_total, stage)
        t.join(timeout=2)
        n = len(os.listdir(outdir)) if os.path.isdir(outdir) else 0
        return self.proc.returncode, n, "\n".join(lines)

    def run(self):
        o = self.o
        info = probe(self.src)
        if not info["w"]:
            raise RuntimeError("Video padh nahi paya (kharab ya unsupported file).")
        tw, th, need = frame_size(info["w"], info["h"], o)
        self.tw, self.th = tw, th
        name = os.path.splitext(os.path.basename(self.src))[0]
        tag = {1080: "FullHD_1080p", 1440: "2K_1440p", 2160: "4K_UHD"}[o["short"]]
        if o.get("reels", "orig") != "orig":
            tag = {"9x16": "Reels9x16", "1x1": "Square", "16x9": "YouTube16x9"}[o["reels"][:-1]] + "_" + tag
        if o["hdr10"]:
            tag += "_HDR10"
        out = os.path.join(self.outdir, f"{name}_AK_{tag}.mp4")
        k = 2
        while os.path.exists(out):
            out = os.path.join(self.outdir, f"{name}_AK_{tag}_{k}.mp4")
            k += 1
        self.log(f"Video: {info['w']}x{info['h']}, {float(info['fps']):.3f} fps, {info['dur']:.2f} sec "
                 f"=> output {tw}x{th}")

        work = tempfile.mkdtemp(prefix="ak_upx_", dir=o.get("tmp") or None)
        try:
            fr = os.path.join(work, "src")
            os.makedirs(fr)
            self.log("1/4  Video ko images (frames) mein tod raha hoon...")
            self.progress(0, 1, "Frames nikal raha hoon")
            fps = info["fps"]
            if o.get("source", "ai").startswith("mob"):
                vf, fps = self.mobile_prep(info, work)
                self.ff(["-i", self.src, "-map", "0:v:0", "-vf", vf, "-pix_fmt", "rgb24",
                         os.path.join(fr, "%06d.png")], "Mobile frame extract", cwd=work)
            else:
                self.ff(["-i", self.src, "-map", "0:v:0", "-fps_mode", "passthrough", "-pix_fmt", "rgb24",
                         os.path.join(fr, "%06d.png")], "Frame extract")
            frames = sorted(os.listdir(fr))
            self.log(f"     {len(frames)} frames mile ({float(fps):.3f} per second).")

            if o["smooth"]:
                self.log("     Smooth Motion: RIFE se beech ke frames bana raha hoon (2x FPS)...")
                fr2 = os.path.join(work, "src2")
                os.makedirs(fr2)
                code, n, txt = self.watch([RIFE, "-i", fr, "-o", fr2, "-m", RIFE_MODEL,
                                           "-n", str(len(frames) * 2)] + self.gpu_args("rife"),
                                          fr2, len(frames) * 2, 0, len(frames) * 2, "Smooth motion")
                if code != 0 or n < len(frames) * 2 - 2:
                    self.log("     Smooth Motion nahi chala, normal FPS pe jaari hai.\n     " + txt[-300:])
                    shutil.rmtree(fr2, ignore_errors=True)
                else:
                    shutil.rmtree(fr, ignore_errors=True)
                    fr = fr2
                    frames = sorted(os.listdir(fr))
                    fps = fps * 2
                    self.log(f"     Ab {len(frames)} frames, {float(fps):.2f} fps.")

            model, scale = pick_scale(o["model"], need)
            fixer = self.face_fixer()
            self.log(f"2/4  AI upscale har frame pe: model {model}, {scale}x  ({o['device_label']})")

            # batches => disk kam bharega
            B = o.get("batch", 40)
            total = len(frames)
            segs = []
            done = 0
            vf = self.final_filter(tw, th)
            t0 = time.time()
            for bi in range(0, total, B):
                self.check()
                chunk = frames[bi:bi + B]
                bin_ = os.path.join(work, "bin")
                bout = os.path.join(work, "bout")
                shutil.rmtree(bin_, ignore_errors=True)
                shutil.rmtree(bout, ignore_errors=True)
                os.makedirs(bin_)
                os.makedirs(bout)
                for j, fn in enumerate(chunk):
                    os.replace(os.path.join(fr, fn), os.path.join(bin_, f"{j + 1:06d}.png"))
                code, n, txt = self.upscale_dir(bin_, bout, model, scale, len(chunk), done, total)
                if n < len(chunk):
                    raise RuntimeError("AI upscale fail hua. Graphics driver update karke dobara try karo, "
                                       "ya Device mein 'CPU' chuno.\n" + txt[-800:])
                el = time.time() - t0
                done += len(chunk)
                per = el / done
                self.log(f"     Frames {done}/{total} ho gaye  |  {per:.1f} sec/frame  |  "
                         f"baaki ~{fmt_t(per * (total - done))}")
                if fixer:
                    nf = fixer.fix_dir(bout, self.check)
                    self.log(f"     Face Fix: {nf}/{len(chunk)} frames mein chehra theek kiya.")
                self.progress(done, total, "AI upscale + encode")
                seg = os.path.join(work, f"seg{len(segs):04d}.mp4")
                self.encode_seg(bout, fps, vf, seg)
                segs.append(seg)
                shutil.rmtree(bin_, ignore_errors=True)
                shutil.rmtree(bout, ignore_errors=True)

            self.log("3/4  Saare parts jod raha hoon + original audio laga raha hoon...")
            lst = os.path.join(work, "list.txt")
            with open(lst, "w", encoding="utf-8") as f:
                for s in segs:
                    f.write("file '" + s.replace("\\", "/").replace("'", "'\\''") + "'\n")
            args = ["-f", "concat", "-safe", "0", "-i", lst, "-i", self.src]
            if o.get("voice", "orig") != "orig" or o.get("music"):
                self.log("     Voice: " + {v: k for k, v in VOICES.items()}.get(o.get("voice", "orig"), "")
                         + ("  + background music" if o.get("music") else ""))
            args += audio_args(o, info["audio"], info["dur"], 2) + ["-map", "0:v:0"]
            args += ["-c:v", "copy", "-movflags", "+faststart"]
            if o["hdr10"]:
                args += ["-tag:v", "hvc1"]
            args += [out]
            self.ff(args, "Final join")
            oi = probe(out)
            self.log(f"4/4  Ho gaya!  {oi['w']}x{oi['h']}, {oi['dur']:.2f} sec  ->  {out}")
            return out
        finally:
            shutil.rmtree(work, ignore_errors=True)

    def mobile_prep(self, info, work):
        """iPhone / Android: HDR->normal, constant FPS (lip-sync safe), stabilise, denoise."""
        o = self.o
        f = []
        trc = (info.get("trc") or "").lower()
        if trc in ("arib-std-b67", "smpte2084"):
            self.log(f"     Phone HDR video mila ({'HLG/Dolby Vision' if trc == 'arib-std-b67' else 'HDR10'}) "
                     "- normal screen ke liye sahi rang mein badal raha hoon...")
            f += [f"zscale=tin={trc}:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=100",
                  "format=gbrpf32le", "zscale=p=bt709", "tonemap=tonemap=hable:desat=0",
                  "zscale=t=bt709:m=bt709:r=tv", "format=yuv420p"]
        if o.get("source") == "mob24":
            fps = Fraction(24)
            self.log("     Cinema 24 fps (film jaisa motion).")
        else:
            src = float(info["fps"])
            fps = min((Fraction(24000, 1001), Fraction(24), Fraction(25), Fraction(30000, 1001), Fraction(30),
                       Fraction(50), Fraction(60000, 1001), Fraction(60)), key=lambda x: abs(float(x) - src))
            self.log(f"     FPS fix: {float(fps):.3f} constant (mobile ka badalta FPS audio sync bigaadta hai).")
        if o.get("stab", True):
            self.log("     Stabilise: haath ka shake nap raha hoon (pass 1)...")
            try:
                self.ff(["-i", self.src, "-map", "0:v:0", "-vf",
                         ",".join(f + ["vidstabdetect=shakiness=6:accuracy=15:result=ak.trf"]), "-f", "null", "-"],
                        "Stabilise detect", cwd=work)
                f.append("vidstabtransform=input=ak.trf:smoothing=24:optzoom=1:zoomspeed=0.2:interpol=bicubic")
                self.log("     Stabilise: shake hata raha hoon (gimbal jaisa).")
            except Cancelled:
                raise
            except Exception as e:
                self.log("     vidstab nahi chala, simple deshake use kar raha hoon. " + str(e)[-150:])
                f.append("deshake")
        f.append("hqdn3d=2.5:2:4:4")
        f.append(f"fps={fps.numerator}/{fps.denominator}")
        return ",".join(f), fps

    def face_fixer(self):
        st = self.o.get("facefix", 0)
        if not st:
            return None
        try:
            import facefix
            return facefix.FaceFixer(FACE_DIR, use_gpu=self.o.get("device") != "cpu", strength=st, log=self.log)
        except Exception as e:
            self.log("     Face Fix nahi chal paya, bina uske jaari hai: " + str(e)[:200])
            return None

    def gpu_args(self, kind):
        d = self.o.get("device", "auto")
        if d == "cpu":
            return ["-g", "-1"]
        if d.startswith("gpu"):
            return ["-g", d[3:]]
        return []

    def upscale_dir(self, bin_, bout, model, scale, n, done, total):
        base = [ESRGAN, "-i", bin_, "-o", bout, "-n", model, "-s", str(scale), "-f", "png",
                "-m", ESRGAN_MODELS]
        if self.o.get("tile"):
            base += ["-t", str(self.o["tile"])]
        d = self.o.get("device", "auto")
        if d == "cpu":
            return self.watch(base + ["-g", "0", "-t", "200"], bout, n, done, total, "AI upscale (CPU)",
                              env=soft_env())
        cmd = base + (["-g", d[3:]] if d.startswith("gpu") else [])
        code, got, txt = self.watch(cmd, bout, n, done, total, "AI upscale")
        if got < n and d == "auto":
            self.log("     GPU nahi mila / fail hua - ab CPU mode pe chala raha hoon (dheema hoga)...\n     "
                     + txt[-200:].replace("\n", " | "))
            self.o["device"] = "cpu"
            shutil.rmtree(bout, ignore_errors=True)
            os.makedirs(bout)
            return self.upscale_dir(bin_, bout, model, scale, n, done, total)
        return code, got, txt

    def final_filter(self, tw, th):
        o = self.o
        f = [size_chain(o, tw, th)]
        f += look_filters(o["look"], o["sharp"], o["grain"], o["deflicker"])
        self.vf_pre, self.tw = ",".join(f), tw
        f = []
        if o["hdr10"]:
            f += ["scale=out_color_matrix=bt709:out_range=tv", "format=yuv444p",
                  "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
                  "zscale=t=linear:npl=203", "format=gbrpf32le", "zscale=p=bt2020",
                  "zscale=t=smpte2084:m=bt2020nc:r=tv", "format=yuv420p10le"]
        else:
            f += ["scale=out_color_matrix=bt709:out_range=tv", "format=yuv420p"]
        self.vf_tail = ",".join(f)
        return self.vf_pre + "," + self.vf_tail

    def encode_seg(self, bout, fps, vf, seg):
        o = self.o
        args = ["-framerate", f"{fps.numerator}/{fps.denominator}", "-i", os.path.join(bout, "%06d.png")]
        lg = logo_filter(o, self.tw)
        if lg:
            args += ["-i", o["logo"], "-filter_complex",
                     f"[0:v]{self.vf_pre}[b];[1:v]{lg[0]}[l];[b][l]{lg[1]},{self.vf_tail}[v]", "-map", "[v]"]
        else:
            args += ["-vf", vf]
        args += ["-r", f"{fps.numerator}/{fps.denominator}"]
        if o["hdr10"]:
            args += ["-c:v", "libx265", "-preset", "medium", "-crf", str(o["crf"] + 2),
                     "-x265-params", "log-level=error:hdr10=1:hdr10-opt=1:repeat-headers=1:colorprim=bt2020:"
                     "transfer=smpte2084:colormatrix=bt2020nc:range=limited:"
                     "master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1):"
                     "max-cll=1000,400",
                     "-color_primaries", "bt2020", "-color_trc", "smpte2084", "-colorspace", "bt2020nc"]
        else:
            args += ["-c:v", "libx264", "-preset", o["preset"], "-crf", str(o["crf"]), "-profile:v", "high",
                     "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
                     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
        args += ["-an", seg]
        self.ff(args, "Encode")


LOGO_POS = {"Upar daayen": "TR", "Upar baayen": "TL", "Neeche daayen": "BR", "Neeche baayen": "BL", "Beech mein": "C"}
LOGO_SIZE = {"Chhota (8%)": 8, "Medium (12%)": 12, "Bada (18%)": 18, "Extra bada (25%)": 25}
LOGO_OP = {"100% (pura)": 1.0, "85%": 0.85, "70%": 0.7, "50% (halka)": 0.5, "30% (bahut halka)": 0.3}
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def logo_filter(o, tw):
    """(logo chain, overlay) or None. Size = % of video width, margin = 3%."""
    lp = o.get("logo") or ""
    if not lp or not os.path.isfile(lp):
        return None
    lw = max(16, int(tw * o.get("logo_size", 12) / 100) // 2 * 2)
    m = max(8, int(tw * 0.03))
    xy = {"TR": (f"W-w-{m}", f"{m}"), "TL": (f"{m}", f"{m}"), "BR": (f"W-w-{m}", f"H-h-{m}"),
          "BL": (f"{m}", f"H-h-{m}"), "C": ("(W-w)/2", "(H-h)/2")}[o.get("logo_pos", "TR")]
    chain = f"scale={lw}:-1:flags=lanczos,format=rgba,colorchannelmixer=aa={o.get('logo_op', 0.85)}"
    return chain, f"overlay={xy[0]}:{xy[1]}:format=auto"


VOICES = {
    "Original (jaisi hai)": "orig",
    "Voice Clean (noise hatao, saaf)": "clean",
    "Deep Hero (bhaari mardana)": "deep",
    "Male se Female": "m2f",
    "Female se Male": "f2m",
    "Bachche ki awaaz": "kid",
    "Radio / Phone call": "radio",
    "Hall / Stage echo": "hall",
    "Robot / Villain": "robot",
    "Mute (sirf music)": "mute",
}
MUSIC_VOL = {"Music halka (15%)": 0.15, "Music medium (30%)": 0.3, "Music tez (60%)": 0.6, "Music full (100%)": 1.0}
AUD_EXT = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".wma")
_NORM = "loudnorm=I=-16:TP=-1.5:LRA=11"


def _pitch(k, extra=""):
    return f"aresample=48000,asetrate={int(48000 * k)},aresample=48000,atempo={1 / k:.5f}" + extra


def voice_af(v):
    return {
        "orig": "",
        "clean": "highpass=f=80,lowpass=f=12000,afftdn=nf=-25,"
                 "acompressor=threshold=-20dB:ratio=3:attack=5:release=120," + _NORM,
        "deep": _pitch(0.84, ",equalizer=f=110:t=q:w=1:g=4,acompressor=threshold=-18dB:ratio=3," + _NORM),
        "m2f": _pitch(1.26, ",highpass=f=160,equalizer=f=3000:t=q:w=1:g=2," + _NORM),
        "f2m": _pitch(0.8, ",equalizer=f=150:t=q:w=1:g=3," + _NORM),
        "kid": _pitch(1.45, ",highpass=f=200," + _NORM),
        "radio": "highpass=f=320,lowpass=f=3400,acompressor=threshold=-22dB:ratio=6,volume=2," + _NORM,
        "hall": "aecho=0.8:0.85:60|130|220:0.35|0.22|0.12," + _NORM,
        "robot": _pitch(0.9, ",afftfilt=real='hypot(re,im)*sin(0)':imag='hypot(re,im)*cos(0)':win_size=512:overlap=0.75,"
                 "aecho=0.8:0.6:15:0.4," + _NORM),
    }.get(v, "")


def audio_args(o, has_audio, dur, music_idx):
    """Inputs 0=video, 1=source. Returns extra input + map/filter + codec args."""
    v = o.get("voice", "orig")
    mus = o.get("music") if o.get("music") and os.path.isfile(o.get("music")) else ""
    voice = has_audio and v != "mute"
    if not voice and not mus:
        return ["-an"] if v == "mute" or not has_audio else []
    a = []
    if mus:
        a += ["-stream_loop", "-1", "-i", mus]
    fc = []
    if voice:
        af = voice_af(v)
        fc.append(f"[1:a:0]aresample=48000{',' + af if af else ''}[vo]")
    if mus:
        d = max(0.5, dur)
        fo = max(0.0, d - 2)
        vol = o.get("music_vol", 0.3) if voice else 1.0
        fc.append(f"[{music_idx}:a:0]aresample=48000,atrim=0:{d:.3f},asetpts=N/SR/TB,volume={vol},"
                  f"afade=t=out:st={fo:.3f}:d={min(2, d):.3f}[mu]")
    if voice and mus:
        fc.append("[vo][mu]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[ao]")
    else:
        fc.append(f"[{'vo' if voice else 'mu'}]anull[ao]")
    a += ["-filter_complex", ";".join(fc), "-map", "[ao]", "-c:a", "aac", "-b:a", "320k", "-ar", "48000"]
    return a


def fmt_t(s):
    s = int(max(0, s))
    return f"{s // 60} min {s % 60:02d} sec" if s >= 60 else f"{s} sec"


def default_opts():
    return {"source": "ai", "stab": True, "short": 1080, "model": "realesrgan-x4plus", "look": "natural", "sharp": 0.3, "grain": 0,
            "deflicker": True, "smooth": False, "hdr10": False, "device": "auto", "device_label": "Auto",
            "crf": 15, "preset": "slow", "batch": 40, "tile": 0,
            "logo": "", "logo_pos": "TR", "logo_size": 12, "logo_op": 0.85,
            "voice": "orig", "music": "", "music_vol": 0.3, "facefix": 0.0, "reels": "orig"}


# ------------------------------------------------------------------ GUI
def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    try:
        from PIL import Image, ImageTk
    except Exception:
        Image = ImageTk = None

    BG, PANEL, CARD, FG, MUTED, ACC, ACC2 = "#110b1d", "#1a1230", "#261a44", "#f4effd", "#a99bcb", "#ff3d9a", "#8f5bff"
    NEWC = "#ffd23f"

    class App:
        def __init__(self, root):
            self.root = root
            root.title(f"{APP}  v{VER}  -  AK MEDIA")
            sh = root.winfo_screenheight()
            root.geometry(f"1120x{min(740, sh - 90)}+20+10")
            if sh < 900 and os.name == "nt":
                try:
                    root.state("zoomed")
                except Exception:
                    pass
            root.minsize(980, 640)
            root.configure(bg=BG)
            try:
                root.iconbitmap(res("app.ico"))
            except Exception:
                pass
            self.files = []
            self.q = queue.Queue()
            self.busy = False
            self.stopping = False
            self.cfg = self.load_cfg()
            self.style()
            self.build()
            root.after(120, self.poll)

        def load_cfg(self):
            try:
                with open(CFG, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}

        def save_cfg(self):
            try:
                with open(CFG, "w", encoding="utf-8") as f:
                    json.dump({k: v.get() for k, v in self.vars.items()}, f)
            except Exception:
                pass

        def style(self):
            st = ttk.Style()
            try:
                st.theme_use("clam")
            except Exception:
                pass
            st.configure(".", background=BG, foreground=FG, fieldbackground=CARD, font=("Segoe UI", 10))
            st.configure("TFrame", background=BG)
            st.configure("Panel.TFrame", background=PANEL)
            st.configure("TLabel", background=BG, foreground=FG)
            st.configure("P.TLabel", background=PANEL, foreground=FG)
            st.configure("M.TLabel", background=PANEL, foreground=MUTED, font=("Segoe UI", 9))
            st.configure("H.TLabel", background=PANEL, foreground=ACC, font=("Segoe UI", 10, "bold"))
            st.configure("TCheckbutton", background=PANEL, foreground=FG)
            st.map("TCheckbutton", background=[("active", PANEL)])
            st.configure("TRadiobutton", background=PANEL, foreground=FG)
            st.map("TRadiobutton", background=[("active", PANEL)])
            st.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=FG, arrowcolor=ACC)
            st.map("TCombobox", fieldbackground=[("readonly", CARD)], foreground=[("readonly", FG)])
            self.root.option_add("*TCombobox*Listbox.background", CARD)
            self.root.option_add("*TCombobox*Listbox.foreground", FG)
            self.root.option_add("*TCombobox*Listbox.selectBackground", ACC)
            st.configure("TButton", background=CARD, foreground=FG, borderwidth=0, padding=(10, 6))
            st.map("TButton", background=[("active", "#3a2a63")])
            st.configure("Go.TButton", background=ACC, foreground="#ffffff", font=("Segoe UI", 12, "bold"), padding=(18, 10))
            st.map("Go.TButton", background=[("active", "#ff66b2"), ("disabled", "#555")])
            st.configure("Stop.TButton", background=ACC2, foreground="#ffffff", font=("Segoe UI", 11, "bold"), padding=(14, 10))
            st.configure("Horizontal.TProgressbar", troughcolor=CARD, background=ACC, bordercolor=CARD,
                         lightcolor=ACC, darkcolor=ACC, thickness=14)
            st.configure("Horizontal.TScale", background=PANEL, troughcolor=CARD)

        def build(self):
            hdr = tk.Frame(self.root, bg=BG)
            hdr.pack(fill="x", padx=16, pady=(12, 4))
            try:
                self.logo_img = tk.PhotoImage(file=res("logo44.png"))
                tk.Label(hdr, image=self.logo_img, bg=BG).pack(side="left")
            except Exception:
                tk.Label(hdr, text="AK", bg=ACC, fg="#fff", font=("Segoe UI Black", 16), padx=8).pack(side="left")
            tk.Label(hdr, text="  Cine Studio", bg=BG, fg=FG, font=("Segoe UI Semibold", 18)).pack(side="left")
            tk.Label(hdr, text="   AI Upscale  |  Face Fix  |  Reels  |  Voice  |  100% Offline", bg=BG, fg=MUTED,
                     font=("Segoe UI", 10)).pack(side="left", pady=(6, 0))
            tk.Label(hdr, text="AK MEDIA", bg=BG, fg=ACC, font=("Segoe UI", 10, "bold")).pack(side="right")
            ttk.Button(hdr, text="\u2605 Features", command=self.show_features).pack(side="right", padx=(0, 14))

            # bottom
            bot = tk.Frame(self.root, bg=BG)
            bot.pack(side="bottom", fill="x", padx=16, pady=(0, 14))
            self.go = ttk.Button(bot, text="SHURU KARO", style="Go.TButton", command=self.start)
            self.go.pack(side="right")
            self.stopb = ttk.Button(bot, text="Roko", style="Stop.TButton", command=self.stop)
            self.st_lbl = tk.Label(bot, text="Tayyar", bg=BG, fg=MUTED, font=("Segoe UI", 10), anchor="w")
            self.st_lbl.pack(fill="x")
            self.pb = ttk.Progressbar(bot, maximum=1000)
            self.pb.pack(fill="x", pady=(4, 0), padx=(0, 16))
            body = tk.Frame(self.root, bg=BG)
            body.pack(fill="both", expand=True, padx=16, pady=8)

            # left: files
            left = ttk.Frame(body, style="Panel.TFrame", padding=12)
            left.pack(side="left", fill="both", expand=True)
            row = ttk.Frame(left, style="Panel.TFrame")
            row.pack(fill="x")
            ttk.Label(row, text="VIDEOS", style="H.TLabel").pack(side="left")
            ttk.Button(row, text="Sab hatao", command=self.clear).pack(side="right")
            ttk.Button(row, text="Hatao", command=self.remove).pack(side="right", padx=6)
            ttk.Button(row, text="+ Video daalo", command=self.add).pack(side="right")
            self.lb = tk.Listbox(left, bg=CARD, fg=FG, selectbackground=ACC, selectforeground="#ffffff",
                                 font=("Segoe UI", 10), borderwidth=0, highlightthickness=0, activestyle="none")
            self.lb.pack(fill="both", expand=True, pady=8)
            self.lb.bind("<<ListboxSelect>>", lambda e: self.show_info())
            self.info = ttk.Label(left, text="Video / folder / logo PNG / music MP3 yahan DRAG & DROP karo, ya '+ Video daalo' dabao.", style="M.TLabel")
            self.info.pack(fill="x")

            self.lgf = lgf = ttk.Frame(left, style="Panel.TFrame")
            lgf.pack(fill="x", pady=(6, 0))
            self.vcf = ttk.Frame(left, style="Panel.TFrame")
            self.vcf.pack(fill="x", pady=(6, 0))
            self.frf = ttk.Frame(left, style="Panel.TFrame")
            self.frf.pack(fill="x", pady=(6, 0))

            pv = ttk.Frame(left, style="Panel.TFrame")
            pv.pack(fill="x", pady=(8, 0))
            ttk.Button(pv, text="Preview: Pehle / Baad (1 frame)", command=self.preview).pack(side="left")
            ttk.Label(pv, text="  settings check karne ke liye, poora video chalane se pehle", style="M.TLabel").pack(side="left")

            ttk.Label(left, text="LOG", style="H.TLabel").pack(anchor="w", pady=(10, 2))
            self.logt = tk.Text(left, height=6, bg="#0c0815", fg="#c9d1e3", font=("Consolas", 9),
                                borderwidth=0, highlightthickness=0, wrap="word")
            self.logt.pack(fill="both", expand=False)

            # right: settings
            right = ttk.Frame(body, style="Panel.TFrame", padding=14)
            right.pack(side="right", fill="y", padx=(12, 0))
            c = self.cfg
            self.vars = {
                "size": tk.StringVar(value=c.get("size", "Full HD 1080p")),
                "model": tk.StringVar(value=c.get("model", list(MODELS)[0])),
                "look": tk.StringVar(value=c.get("look", "Natural Pro (saaf, crisp)")),
                "sharp": tk.DoubleVar(value=c.get("sharp", 0.3)),
                "grain": tk.IntVar(value=c.get("grain", 0)),
                "deflicker": tk.BooleanVar(value=c.get("deflicker", True)),
                "smooth": tk.BooleanVar(value=c.get("smooth", False)),
                "hdr10": tk.BooleanVar(value=c.get("hdr10", False)),
                "source": tk.StringVar(value=c.get("source", list(SOURCES)[0])),
                "stab": tk.BooleanVar(value=c.get("stab", True)),
                "logo": tk.StringVar(value=c.get("logo", "")),
                "voice": tk.StringVar(value=c.get("voice", list(VOICES)[0])),
                "facefix": tk.StringVar(value=c.get("facefix", list(FACEFIX)[0])),
                "reels": tk.StringVar(value=c.get("reels", list(REELS)[0])),
                "music": tk.StringVar(value=c.get("music", "")),
                "music_vol": tk.StringVar(value=c.get("music_vol", list(MUSIC_VOL)[1])),
                "logo_pos": tk.StringVar(value=c.get("logo_pos", list(LOGO_POS)[0])),
                "logo_size": tk.StringVar(value=c.get("logo_size", list(LOGO_SIZE)[1])),
                "logo_op": tk.StringVar(value=c.get("logo_op", list(LOGO_OP)[1])),
                "device": tk.StringVar(value=c.get("device", "Auto (GPU, warna CPU)")),
                "quality": tk.StringVar(value=c.get("quality", "Ultra (best)")),
                "out": tk.StringVar(value=c.get("out", os.path.join(os.path.expanduser("~"), "Videos", "AK Cine Studio"))),
            }
            if self.vars["look"].get() not in LOOKS:
                self.vars["look"].set("Natural Pro (saaf, crisp)")
            for k, d in (("logo_pos", LOGO_POS), ("logo_size", LOGO_SIZE), ("logo_op", LOGO_OP)):
                if self.vars[k].get() not in d:
                    self.vars[k].set(list(d)[1 if k != "logo_pos" else 0])
            if self.vars["logo"].get() and not os.path.isfile(self.vars["logo"].get()):
                self.vars["logo"].set("")
            for k, d in (("voice", VOICES), ("music_vol", MUSIC_VOL)):
                if self.vars[k].get() not in d:
                    self.vars[k].set(list(d)[0 if k == "voice" else 1])
            if self.vars["music"].get() and not os.path.isfile(self.vars["music"].get()):
                self.vars["music"].set("")
            for k, d in (("facefix", FACEFIX), ("reels", REELS)):
                if self.vars[k].get() not in d:
                    self.vars[k].set(list(d)[0])
            frf = self.frf
            ttk.Label(frf, text="FACE", style="H.TLabel").pack(side="left")
            ttk.Combobox(frf, textvariable=self.vars["facefix"], values=list(FACEFIX), state="readonly",
                         width=28).pack(side="left", padx=(10, 12))
            ttk.Label(frf, text="REELS", style="H.TLabel").pack(side="left")
            ttk.Combobox(frf, textvariable=self.vars["reels"], values=list(REELS), state="readonly",
                         width=28).pack(side="left", padx=(6, 0))
            vcf = self.vcf
            ttk.Label(vcf, text="VOICE", style="H.TLabel").pack(side="left")
            ttk.Combobox(vcf, textvariable=self.vars["voice"], values=list(VOICES), state="readonly",
                         width=26).pack(side="left", padx=(6, 4))
            ttk.Button(vcf, text="Suno", width=5, command=self.voice_test).pack(side="left")
            ttk.Button(vcf, text="Music", width=6, command=self.pick_music).pack(side="left", padx=(8, 0))
            ttk.Button(vcf, text="X", width=2, command=lambda: self.set_music("")).pack(side="left", padx=(2, 4))
            self.mus_lbl = tk.Label(vcf, text="", bg=CARD, fg=FG, font=("Segoe UI", 9), width=12, anchor="w", padx=4)
            self.mus_lbl.pack(side="left", fill="y")
            ttk.Combobox(vcf, textvariable=self.vars["music_vol"], values=list(MUSIC_VOL), state="readonly",
                         width=16).pack(side="left", padx=(4, 0))
            self.set_music(self.vars["music"].get(), quiet=True)
            lgf = self.lgf
            ttk.Label(lgf, text="LOGO", style="H.TLabel").pack(side="left")
            self.logo_lbl = tk.Label(lgf, text="", bg=CARD, fg=FG, font=("Segoe UI", 9), width=18, anchor="w", padx=6)
            self.logo_lbl.pack(side="left", padx=(8, 4), fill="y")
            ttk.Button(lgf, text="Chuno", width=6, command=self.pick_logo).pack(side="left")
            ttk.Button(lgf, text="X", width=2, command=lambda: self.set_logo("")).pack(side="left", padx=(2, 6))
            for k, d, w in (("logo_pos", LOGO_POS, 12), ("logo_size", LOGO_SIZE, 13), ("logo_op", LOGO_OP, 11)):
                ttk.Combobox(lgf, textvariable=self.vars[k], values=list(d), state="readonly", width=w).pack(
                    side="left", padx=2)
            self.set_logo(self.vars["logo"].get(), quiet=True)
            if self.vars["source"].get() not in SOURCES:
                self.vars["source"].set(list(SOURCES)[0])
            if self.vars["size"].get() not in SIZES:
                self.vars["size"].set("Full HD 1080p")
            if self.vars["model"].get() not in MODELS:
                self.vars["model"].set(list(MODELS)[0])

            def sec(t):
                ttk.Label(right, text=t, style="H.TLabel").pack(anchor="w", pady=(5, 1))

            def combo(var, vals, w=40):
                cb = ttk.Combobox(right, textvariable=var, values=vals, state="readonly", width=w)
                cb.pack(anchor="w", fill="x")
                return cb

            sec("VIDEO KAHAN SE?  (AI ya Mobile)")
            combo(self.vars["source"], list(SOURCES)).bind("<<ComboboxSelected>>", lambda e: self.show_info())
            sec("OUTPUT SIZE")
            combo(self.vars["size"], list(SIZES))
            sec("AI MODEL")
            combo(self.vars["model"], list(MODELS))
            sec("LOOK  (professional camera shot)")
            combo(self.vars["look"], list(LOOKS))

            sec("SHARPNESS")
            sh = ttk.Frame(right, style="Panel.TFrame")
            sh.pack(fill="x")
            self.sh_lbl = ttk.Label(sh, text="", style="P.TLabel", width=5)
            ttk.Scale(sh, from_=0, to=1.0, variable=self.vars["sharp"],
                      command=lambda e: self.sh_lbl.config(text=f"{self.vars['sharp'].get():.2f}")).pack(side="left", fill="x", expand=True)
            self.sh_lbl.pack(side="left")
            self.sh_lbl.config(text=f"{self.vars['sharp'].get():.2f}")
            sec("FILM GRAIN  (plastic skin hatao)")
            gr = ttk.Frame(right, style="Panel.TFrame")
            gr.pack(fill="x")
            self.gr_lbl = ttk.Label(gr, text="", style="P.TLabel", width=5)
            ttk.Scale(gr, from_=0, to=12, variable=self.vars["grain"],
                      command=lambda e: (self.vars["grain"].set(int(float(e))), self.gr_lbl.config(text=str(self.vars['grain'].get())))).pack(side="left", fill="x", expand=True)
            self.gr_lbl.pack(side="left")
            self.gr_lbl.config(text=str(self.vars["grain"].get()))

            sec("EXTRA")
            ttk.Checkbutton(right, text="Deflicker (roshni ki jhilmil hatao)", variable=self.vars["deflicker"]).pack(anchor="w")
            ttk.Checkbutton(right, text="Smooth Motion - 2x FPS (24 -> 48, RIFE AI)", variable=self.vars["smooth"]).pack(anchor="w")
            ttk.Checkbutton(right, text="Stabilise - mobile shake hatao (gimbal jaisa)", variable=self.vars["stab"]).pack(anchor="w")
            ttk.Checkbutton(right, text="Asli HDR10 file (sirf HDR TV / YouTube HDR)", variable=self.vars["hdr10"]).pack(anchor="w")

            sec("QUALITY / DEVICE")
            qd = ttk.Frame(right, style="Panel.TFrame")
            qd.pack(fill="x")
            ttk.Combobox(qd, textvariable=self.vars["quality"], values=["Ultra (best)", "High", "Fast encode"],
                         state="readonly", width=14).pack(side="left")
            ttk.Combobox(qd, textvariable=self.vars["device"], values=["Auto (GPU, warna CPU)", "GPU 0", "GPU 1",
                         "CPU (bahut dheema)"], state="readonly", width=22).pack(side="left", padx=(6, 0), fill="x", expand=True)

            sec("SAVE FOLDER")
            of = ttk.Frame(right, style="Panel.TFrame")
            of.pack(fill="x")
            ttk.Entry(of, textvariable=self.vars["out"], width=30).pack(side="left", fill="x", expand=True)
            ttk.Button(of, text="...", width=3, command=self.pick_out).pack(side="left", padx=(4, 0))
            ttk.Button(of, text="Kholo", command=self.open_out).pack(side="left", padx=(4, 0))

            self.log(f"{APP} v{VER} tayyar. Video daalo, settings chuno, 'SHURU KARO' dabao.")
            self.log("Tip: pehle 'Preview' se 1 frame dekh lo. GPU (Nvidia/AMD/Intel) ho to bahut tez chalta hai.")

        # ---- helpers
        def show_features(self):
            top = tk.Toplevel(self.root, bg=BG)
            top.title(f"{APP} v{VER} - Features")
            top.transient(self.root)
            tk.Label(top, text=f"{APP}  v{VER}", bg=BG, fg=ACC, font=("Segoe UI Semibold", 16)).pack(
                anchor="w", padx=18, pady=(14, 2))
            tk.Label(top, text="Har feature ek nazar mein", bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(
                anchor="w", padx=18, pady=(0, 8))
            box = tk.Frame(top, bg=BG)
            box.pack(fill="both", expand=True, padx=18)
            for i, (t, d) in enumerate(FEATURES):
                card = tk.Frame(box, bg=CARD, padx=10, pady=5)
                card.grid(row=i // 2, column=i % 2, sticky="nsew", padx=4, pady=4)
                tk.Label(card, text="\u2605 " + t, bg=CARD, fg=NEWC if "NEW" in t else ACC,
                         font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
                tk.Label(card, text=d, bg=CARD, fg=FG, font=("Segoe UI", 9), anchor="w", justify="left",
                         wraplength=330).pack(fill="x")
            box.columnconfigure(0, weight=1, uniform="c")
            box.columnconfigure(1, weight=1, uniform="c")
            ttk.Button(top, text="Theek hai", command=top.destroy).pack(pady=12)

        def log(self, t):
            self.logt.insert("end", t + "\n")
            self.logt.see("end")

        def add(self):
            fs = filedialog.askopenfilenames(title="Video chuno", filetypes=[
                ("Video", "*.mp4 *.mov *.mkv *.webm *.avi *.m4v"), ("Sab", "*.*")])
            self.add_files(fs)

        def pick_logo(self):
            f = filedialog.askopenfilename(title="Logo chuno (PNG transparent best)", filetypes=[
                ("Image", "*.png *.jpg *.jpeg *.webp *.bmp")])
            if f:
                self.set_logo(f)

        def set_logo(self, f, quiet=False):
            self.vars["logo"].set(f)
            if f:
                self.logo_lbl.config(text=os.path.basename(f)[:24], fg=ACC)
                if not quiet:
                    self.log("Logo laga diya: " + os.path.basename(f) + "  (har output video pe aayega)")
            else:
                self.logo_lbl.config(text="(koi logo nahi)  drag karo", fg=MUTED)
                if not quiet:
                    self.log("Logo hata diya.")
            self.save_cfg()

        def pick_music(self):
            f = filedialog.askopenfilename(title="Background music chuno", filetypes=[
                ("Audio", "*.mp3 *.wav *.m4a *.aac *.flac *.ogg *.wma")])
            if f:
                self.set_music(f)

        def set_music(self, f, quiet=False):
            self.vars["music"].set(f)
            self.mus_lbl.config(text=os.path.basename(f)[:16] if f else "(no music)", fg=ACC if f else MUTED)
            if not quiet:
                self.log(("Music laga: " + os.path.basename(f)) if f else "Music hata diya.")
            self.save_cfg()

        def voice_test(self):
            f = self.cur()
            if not f:
                messagebox.showinfo("AK", "Pehle ek video chuno (list mein click karo).")
                return
            o = self.opts()
            self.log("Voice test bana raha hoon (10 sec)...")

            def job():
                try:
                    info = probe(f)
                    outp = os.path.join(tempfile.gettempdir(), "ak_voice_test.mp4")
                    cmd = [FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=320x180:r=10:d=10",
                           "-t", "10", "-i", f] + audio_args(o, info["audio"], min(10, info["dur"] or 10), 2) + \
                          ["-map", "0:v", "-c:v", "libx264", "-preset", "ultrafast", "-shortest", outp]
                    r = run(cmd)
                    if r.returncode != 0:
                        raise RuntimeError(r.stderr[-300:])
                    self.root.after(0, lambda: self.log("Voice test chal raha hai."))
                    if os.name == "nt":
                        os.startfile(outp)
                except Exception as e:
                    err = str(e)
                    self.root.after(0, lambda: self.log("Voice test nahi bana: " + err))
            threading.Thread(target=job, daemon=True).start()

        def add_files(self, items):
            auds = [i for i in items if str(i).lower().strip('"').endswith(AUD_EXT)]
            if auds:
                self.set_music(os.path.abspath(str(auds[-1]).strip('"')))
                items = [i for i in items if i not in auds]
                if not items:
                    return
            imgs = [i for i in items if str(i).lower().strip('"').endswith(IMG_EXT)]
            if imgs:
                self.set_logo(os.path.abspath(str(imgs[-1]).strip('"')))
                items = [i for i in items if i not in imgs]
                if not items:
                    return
            fs = []
            for it in items:
                it = os.path.abspath(str(it).strip().strip('"'))
                if os.path.isdir(it):
                    for r, _, names in os.walk(it):
                        fs += [os.path.join(r, n) for n in sorted(names) if n.lower().endswith(VID_EXT)]
                elif it.lower().endswith(VID_EXT) and os.path.isfile(it):
                    fs.append(it)
            skipped = len(items) - len([i for i in items if os.path.isdir(str(i).strip('"'))]) - len(fs)
            if skipped > 0:
                self.log(f"{skipped} file video nahi thi, chhod di.")
            for f in fs:
                if f not in self.files:
                    self.files.append(f)
                    self.lb.insert("end", "  " + os.path.basename(f))
            if fs:
                self.log(f"{len(fs)} video jud gaye.")
                self.lb.selection_clear(0, "end")
                self.lb.selection_set("end")
                self.show_info()

        def remove(self):
            for i in reversed(self.lb.curselection()):
                self.lb.delete(i)
                del self.files[i]

        def clear(self):
            self.lb.delete(0, "end")
            self.files = []
            self.info.config(text="")

        def cur(self):
            s = self.lb.curselection()
            if s:
                return self.files[s[0]]
            return self.files[0] if self.files else None

        def show_info(self):
            f = self.cur()
            if not f:
                return
            try:
                i = probe(f)
                tw, th = target_size(i["w"], i["h"], SIZES[self.vars["size"].get()])
                n = i["frames"]
                if SOURCES[self.vars["source"].get()] == "mob24":
                    n = int(i["dur"] * 24)
                n *= (2 if self.vars["smooth"].get() else 1)
                self.info.config(text=f"{i['w']}x{i['h']}  |  {float(i['fps']):.2f} fps  |  {i['dur']:.1f} sec  |  "
                                      f"~{n} frames AI se banenge  ->  {tw}x{th}")
            except Exception as e:
                self.info.config(text=f"Info nahi mila: {e}")

        def pick_out(self):
            d = filedialog.askdirectory()
            if d:
                self.vars["out"].set(d)

        def open_out(self):
            d = self.vars["out"].get()
            os.makedirs(d, exist_ok=True)
            if os.name == "nt":
                os.startfile(d)

        def opts(self):
            v = self.vars
            o = default_opts()
            o["short"] = SIZES[v["size"].get()]
            o["model"] = MODELS[v["model"].get()]
            o["look"] = LOOKS[v["look"].get()]
            o["sharp"] = round(float(v["sharp"].get()), 2)
            o["grain"] = int(v["grain"].get())
            o["deflicker"] = bool(v["deflicker"].get())
            o["smooth"] = bool(v["smooth"].get())
            o["hdr10"] = bool(v["hdr10"].get())
            o["source"] = SOURCES[v["source"].get()]
            o["stab"] = bool(v["stab"].get())
            o["logo"] = v["logo"].get()
            o["voice"] = VOICES[v["voice"].get()]
            o["facefix"] = FACEFIX[v["facefix"].get()]
            o["reels"] = REELS[v["reels"].get()]
            o["music"] = v["music"].get()
            o["music_vol"] = MUSIC_VOL[v["music_vol"].get()]
            o["logo_pos"] = LOGO_POS[v["logo_pos"].get()]
            o["logo_size"] = LOGO_SIZE[v["logo_size"].get()]
            o["logo_op"] = LOGO_OP[v["logo_op"].get()]
            d = v["device"].get()
            o["device"] = "cpu" if d.startswith("CPU") else ("gpu0" if d == "GPU 0" else ("gpu1" if d == "GPU 1" else "auto"))
            o["device_label"] = d
            q = v["quality"].get()
            o["crf"], o["preset"] = {"Ultra (best)": (14, "slow"), "High": (17, "medium"),
                                     "Fast encode": (19, "veryfast")}.get(q, (15, "slow"))
            if o["short"] >= 2160:
                o["batch"] = 24
            return o

        # ---- run
        def start(self):
            if self.busy:
                return
            if not self.files:
                messagebox.showinfo(APP, "Pehle video daalo.")
                return
            out = self.vars["out"].get().strip()
            try:
                os.makedirs(out, exist_ok=True)
            except Exception as e:
                messagebox.showerror(APP, f"Save folder nahi bana: {e}")
                return
            self.save_cfg()
            self.busy, self.stopping = True, False
            self.go.state(["disabled"])
            self.stopb.pack(side="right", padx=8)
            o = self.opts()
            files = list(self.files)
            threading.Thread(target=self.worker, args=(files, out, o), daemon=True).start()

        def stop(self):
            self.stopping = True
            self.log("Rok raha hoon...")

        def worker(self, files, out, o):
            done_files = []
            for i, f in enumerate(files):
                if self.stopping:
                    break
                self.q.put(("log", f"\n=== ({i + 1}/{len(files)}) {os.path.basename(f)} ==="))
                self.q.put(("file", (i, len(files))))
                t0 = time.time()
                try:
                    job = Job(f, out, dict(o), lambda t: self.q.put(("log", t)),
                              lambda a, b, s: self.q.put(("prog", (a, b, s))), lambda: self.stopping)
                    r = job.run()
                    done_files.append(r)
                    self.q.put(("log", f"     Time laga: {fmt_t(time.time() - t0)}"))
                except Cancelled:
                    self.q.put(("log", "Roka gaya."))
                    break
                except Exception as e:
                    self.q.put(("log", "GALTI: " + str(e)))
            self.q.put(("done", done_files))

        def poll(self):
            try:
                while True:
                    k, v = self.q.get_nowait()
                    if k == "log":
                        self.log(v)
                    elif k == "file":
                        self.fi = v
                    elif k == "prog":
                        a, b, s = v
                        self.pb["value"] = 1000 * a / max(1, b)
                        pre = ""
                        if getattr(self, "fi", None) and self.fi[1] > 1:
                            pre = f"Video {self.fi[0] + 1}/{self.fi[1]}  |  "
                        self.st_lbl.config(text=f"{pre}{s}:  frame {a} / {b}")
                    elif k == "done":
                        self.busy = False
                        self.go.state(["!disabled"])
                        self.stopb.pack_forget()
                        self.pb["value"] = 1000 if v else 0
                        self.st_lbl.config(text=f"Ho gaya: {len(v)} video ready" if v else "Ruka / fail")
                        if v:
                            if messagebox.askyesno(APP, f"{len(v)} video upscale ho gaye.\nFolder kholun?"):
                                self.open_out()
                    elif k == "preview":
                        self.show_preview(*v)
                    elif k == "pverr":
                        messagebox.showerror(APP, v)
            except queue.Empty:
                pass
            self.root.after(150, self.poll)

        # ---- preview
        def preview(self):
            f = self.cur()
            if not f:
                messagebox.showinfo(APP, "Pehle video daalo.")
                return
            if Image is None:
                messagebox.showerror(APP, "Preview module missing.")
                return
            if self.busy:
                messagebox.showinfo(APP, "Abhi kaam chal raha hai.")
                return
            self.log("Preview bana raha hoon (1 frame, 10-60 sec lag sakte hain)...")
            o = self.opts()
            threading.Thread(target=self.make_preview, args=(f, o), daemon=True).start()

        def make_preview(self, f, o):
            try:
                a, b = render_preview(f, o, lambda t: self.q.put(("log", t)))
                self.q.put(("preview", (a, b)))
            except Exception as e:
                self.q.put(("pverr", "Preview nahi bana:\n" + str(e)[-600:]))

        def show_preview(self, a, b):
            top = tk.Toplevel(self.root, bg=BG)
            top.title("Pehle / Baad  -  drag karke compare karo")
            ia, ib = Image.open(a), Image.open(b)
            sw, sh = self.root.winfo_screenwidth() - 120, self.root.winfo_screenheight() - 200
            r = min(sw / ib.width, sh / ib.height, 1.0)
            W, H = int(ib.width * r), int(ib.height * r)
            ia = ia.resize((W, H), Image.BICUBIC)
            ib = ib.resize((W, H), Image.LANCZOS)
            cv = tk.Canvas(top, width=W, height=H, bg=BG, highlightthickness=0)
            cv.pack(padx=10, pady=(10, 4))
            tk.Label(top, text="Bayein: PEHLE (original, bas bada kiya)    |    Daayein: BAAD (AK AI upscale)    "
                               "-  mouse ghumao line hilane ke liye",
                     bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(pady=(0, 10))
            top.ia, top.ib = ia, ib
            st = {"x": W // 2}

            def draw(x):
                x = max(1, min(W - 1, x))
                comp = ib.copy()
                comp.paste(ia.crop((0, 0, x, H)), (0, 0))
                top.ph = ImageTk.PhotoImage(comp)
                cv.delete("all")
                cv.create_image(0, 0, image=top.ph, anchor="nw")
                cv.create_line(x, 0, x, H, fill=ACC, width=3)
                cv.create_text(12, 12, text="PEHLE", fill="white", anchor="nw", font=("Segoe UI", 12, "bold"))
                cv.create_text(W - 12, 12, text="BAAD", fill=ACC, anchor="ne", font=("Segoe UI", 12, "bold"))
            cv.bind("<Motion>", lambda e: draw(e.x))
            draw(st["x"])
            self.log("Preview ready.")

    root = tk.Tk()
    app = App(root)
    try:
        import windnd

        def dropped(paths):
            ps = [p.decode("utf-8", "replace") if isinstance(p, bytes) else p for p in paths]
            root.after(10, lambda: app.add_files(ps))
        windnd.hook_dropfiles(root, func=dropped, force_unicode=True)
    except Exception as e:
        app.log("Drag & drop band (" + str(e)[:80] + ") - '+ Video daalo' use karo.")
    if "--features" in sys.argv:
        root.after(1500, app.show_features)
    start = [a for a in sys.argv[1:] if not a.startswith("--")]
    if start:  # EXE icon pe video chhoda
        root.after(300, lambda: app.add_files(start))
    root.mainloop()


def render_preview(f, o, log):
    info = probe(f)
    tw, th, need = frame_size(info["w"], info["h"], o)
    work = tempfile.mkdtemp(prefix="ak_pv_")
    try:
        src = os.path.join(work, "in")
        out = os.path.join(work, "out")
        os.makedirs(src)
        os.makedirs(out)
        t = max(0.0, info["dur"] / 2)
        r = run([FFMPEG, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-pix_fmt", "rgb24",
                 os.path.join(src, "000001.png")])
        if r.returncode != 0:
            raise RuntimeError(r.stderr)
        model, scale = pick_scale(o["model"], need)
        job = Job(f, work, dict(o), log, lambda *a: None, lambda: False)
        code, n, txt = job.upscale_dir(src, out, model, scale, 1, 0, 1)
        if n < 1:
            raise RuntimeError("AI upscale nahi chala:\n" + txt)
        fx = job.face_fixer()
        if fx:
            log("Face Fix: " + ("chehra mila, theek kiya." if fx.fix_dir(out) else "is frame mein chehra nahi mila."))
        before = os.path.join(tempfile.gettempdir(), "ak_preview_before.png")
        after = os.path.join(tempfile.gettempdir(), "ak_preview_after.png")
        run([FFMPEG, "-v", "error", "-y", "-i", os.path.join(src, "000001.png"), "-vf",
             size_chain(o, tw, th, "bicubic"), before])
        lf = ",".join([size_chain(o, tw, th, "lanczos")] + look_filters(o["look"], o["sharp"], o["grain"], False, still=True))
        lg = logo_filter(o, tw)
        if lg:
            r = run([FFMPEG, "-v", "error", "-y", "-i", os.path.join(out, "000001.png"), "-i", o["logo"],
                     "-filter_complex", f"[0:v]{lf}[b];[1:v]{lg[0]}[l];[b][l]{lg[1]}", after])
        else:
            r = run([FFMPEG, "-v", "error", "-y", "-i", os.path.join(out, "000001.png"), "-vf", lf, after])
        if r.returncode != 0:
            raise RuntimeError(r.stderr)
        return before, after
    finally:
        shutil.rmtree(work, ignore_errors=True)


def cli(argv):
    """ak_upscaler.exe --cli input.mp4 outdir [size] [model] [look] [device]"""
    o = default_opts()
    src, outdir = argv[0], argv[1]
    if len(argv) > 2:
        o["short"] = int(argv[2])
    if len(argv) > 3:
        o["model"] = argv[3]
    if len(argv) > 4:
        o["look"] = argv[4]
    if len(argv) > 5:
        o["device"] = argv[5]
    for a in argv[6:]:
        if a == "smooth":
            o["smooth"] = True
        if a == "hdr10":
            o["hdr10"] = True
        if a.startswith("source="):
            o["source"] = a[7:]
        if a.startswith("face="):
            o["facefix"] = float(a[5:])
        if a.startswith("reels="):
            o["reels"] = a[6:]
        if a.startswith("voice="):
            o["voice"] = a[6:]
        if a.startswith("music="):
            o["music"] = os.path.abspath(a[6:])
        if a.startswith("logo="):
            o["logo"] = os.path.abspath(a[5:])
        if a.startswith("logopos="):
            o["logo_pos"] = a[8:]
        if a == "nostab":
            o["stab"] = False
        if a.startswith("grain="):
            o["grain"] = int(a[6:])
    os.makedirs(outdir, exist_ok=True)
    job = Job(src, outdir, o, lambda t: print(t, flush=True),
              lambda a, b, s: None, lambda: False)
    print(job.run())


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        try:
            cli(sys.argv[2:])
        except Exception:
            traceback.print_exc()
            sys.exit(1)
    else:
        gui()
