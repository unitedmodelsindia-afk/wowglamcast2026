# -*- coding: utf-8 -*-
"""AK Watermark Remover - AI reels (Veo / Gemini / Flow) ka star watermark hatao.
Windows app. FFmpeg exe ke andar hi hai. Quality, size, length same rehti hai."""
import os, sys, re, json, subprocess, threading, tempfile, queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP = "AK Watermark Remover"
VER = "1.0"
NOWIN = 0x08000000 if os.name == "nt" else 0


def res(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    p = os.path.join(base, name)
    return p if os.path.exists(p) else name


FFMPEG = res("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
FFPROBE = res("ffprobe.exe" if os.name == "nt" else "ffprobe")
CFG = os.path.join(os.path.expanduser("~"), ".ak_wm_remover.json")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, creationflags=NOWIN, **kw)


def probe(path):
    r = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height:stream_tags=rotate:format=duration", "-of", "json", path])
    d = json.loads(r.stdout or "{}")
    s = (d.get("streams") or [{}])[0]
    w, h = int(s.get("width", 0)), int(s.get("height", 0))
    rot = str((s.get("tags") or {}).get("rotate", "0"))
    if rot in ("90", "270", "-90"):
        w, h = h, w
    dur = float((d.get("format") or {}).get("duration", 0) or 0)
    return w, h, dur


def has_audio(path):
    r = run([FFPROBE, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path])
    return bool(r.stdout.strip())


def star_box(w, h):
    """Veo/Gemini star: bottom-right, 144px margin + 72px star on a 1080 short side."""
    k = min(w, h) / 1080.0
    size = int(round(92 * k))
    off = int(round(134 * k))
    x, y = w - off - size, h - off - size
    return [max(1, x), max(1, y), size, size]


def clamp_box(b, w, h):
    x, y, bw, bh = [int(v) for v in b]
    bw, bh = max(4, bw), max(4, bh)
    x = min(max(1, x), w - bw - 1)
    y = min(max(1, y), h - bh - 1)
    bw = min(bw, w - x - 1)
    bh = min(bh, h - y - 1)
    return [x, y, bw, bh]


def build_filter(box, mode):
    x, y, bw, bh = box
    if mode == "blur":
        return (f"[0:v]split[m][c];[c]crop={bw}:{bh}:{x}:{y},boxblur=10:2[b];"
                f"[m][b]overlay={x}:{y}[v]")
    return f"[0:v]delogo=x={x}:y={y}:w={bw}:h={bh}[v]"


class App:
    def __init__(self, root):
        self.root = root
        root.title(f"{APP}  v{VER}  -  AK MEDIA")
        root.geometry("980x720")
        root.minsize(860, 640)
        self.files = []
        self.info = {}
        self.boxes = {}
        self.cur = None
        self.preview_img = None
        self.scale = 1.0
        self.drag = None
        self.q = queue.Queue()
        self.busy = False
        self.stop = False
        self.cfg = self.load_cfg()
        self.ui()
        root.after(100, self.poll)

    # ---------- settings ----------
    def load_cfg(self):
        try:
            with open(CFG, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save_cfg(self):
        try:
            with open(CFG, "w", encoding="utf-8") as f:
                json.dump({"out": self.out_var.get(), "mode": self.mode_var.get(),
                           "ba": self.ba_var.get(), "pos": self.pos_var.get()}, f)
        except Exception:
            pass

    # ---------- UI ----------
    def ui(self):
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except Exception:
            pass
        st.configure("Big.TButton", font=("Segoe UI", 11, "bold"), padding=8)
        st.configure("TLabel", font=("Segoe UI", 10))
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill="x")
        ttk.Button(top, text="+ Video daalo", style="Big.TButton", command=self.add).pack(side="left")
        ttk.Button(top, text="Hatao", command=self.remove).pack(side="left", padx=6)
        ttk.Button(top, text="Sab saaf", command=self.clear).pack(side="left")
        ttk.Label(top, text="  Ek saath kai videos daal sakte ho", foreground="#666").pack(side="left")

        body = ttk.Frame(self.root, padding=(8, 0))
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body)
        left.pack(side="left", fill="y")
        self.lb = tk.Listbox(left, width=38, font=("Segoe UI", 10), activestyle="none", exportselection=False)
        self.lb.pack(fill="y", expand=True)
        self.lb.bind("<<ListboxSelect>>", self.on_select)

        opt = ttk.LabelFrame(left, text="Settings", padding=8)
        opt.pack(fill="x", pady=8)
        self.pos_var = tk.StringVar(value=self.cfg.get("pos", "auto"))
        ttk.Radiobutton(opt, text="Gemini/Veo star - auto jagah", variable=self.pos_var, value="auto",
                        command=self.reset_box).pack(anchor="w")
        ttk.Radiobutton(opt, text="Apna box (preview pe mouse se banao)", variable=self.pos_var, value="manual").pack(anchor="w")
        ttk.Separator(opt).pack(fill="x", pady=6)
        self.mode_var = tk.StringVar(value=self.cfg.get("mode", "clean"))
        ttk.Radiobutton(opt, text="Clean hatao (best, recommended)", variable=self.mode_var, value="clean").pack(anchor="w")
        ttk.Radiobutton(opt, text="Blur karo", variable=self.mode_var, value="blur").pack(anchor="w")
        ttk.Separator(opt).pack(fill="x", pady=6)
        self.ba_var = tk.BooleanVar(value=self.cfg.get("ba", False))
        ttk.Checkbutton(opt, text="Before / After video bhi banao", variable=self.ba_var).pack(anchor="w")
        ttk.Button(opt, text="Is video ka box sab videos pe lagao", command=self.apply_all).pack(fill="x", pady=(8, 0))

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.canvas = tk.Canvas(right, bg="#111", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<ButtonPress-1>", self.c_down)
        self.canvas.bind("<B1-Motion>", self.c_move)
        self.canvas.bind("<ButtonRelease-1>", self.c_up)
        self.canvas.bind("<Configure>", lambda e: self.show_preview())
        nav = ttk.Frame(right)
        nav.pack(fill="x", pady=4)
        ttk.Label(nav, text="Frame:").pack(side="left")
        self.t_var = tk.DoubleVar(value=0)
        self.t_scale = ttk.Scale(nav, from_=0, to=10, variable=self.t_var, orient="horizontal")
        self.t_scale.pack(side="left", fill="x", expand=True, padx=6)
        self.t_scale.bind("<ButtonRelease-1>", lambda e: self.load_frame())
        ttk.Button(nav, text="Check (saaf frame dekho)", command=lambda: self.load_frame(test=True)).pack(side="left")
        self.hint = ttk.Label(right, text="Video daalo. Laal box = jo hatega. Box galat ho to 'Apna box' chuno aur mouse se banao.",
                              foreground="#555", wraplength=600)
        self.hint.pack(fill="x")

        bot = ttk.Frame(self.root, padding=8)
        bot.pack(fill="x")
        ttk.Label(bot, text="Save folder:").pack(side="left")
        self.out_var = tk.StringVar(value=self.cfg.get("out", ""))
        ttk.Entry(bot, textvariable=self.out_var, width=50).pack(side="left", padx=4)
        ttk.Button(bot, text="Chuno", command=self.pick_out).pack(side="left")
        ttk.Label(bot, text="(khali = video wale folder me)", foreground="#777").pack(side="left", padx=4)
        self.go_btn = ttk.Button(bot, text="WATERMARK HATAO", style="Big.TButton", command=self.start)
        self.go_btn.pack(side="right")
        self.stop_btn = ttk.Button(bot, text="Roko", command=self.do_stop, state="disabled")
        self.stop_btn.pack(side="right", padx=6)

        stf = ttk.Frame(self.root, padding=(8, 0, 8, 8))
        stf.pack(fill="x")
        self.pb = ttk.Progressbar(stf, maximum=100)
        self.pb.pack(fill="x")
        self.status = ttk.Label(stf, text="Ready")
        self.status.pack(anchor="w")

    # ---------- files ----------
    def add(self):
        fs = filedialog.askopenfilenames(title="Videos chuno",
                                         filetypes=[("Videos", "*.mp4 *.mov *.mkv *.webm *.m4v *.avi"), ("All", "*.*")])
        for f in fs:
            if f in self.files:
                continue
            try:
                w, h, d = probe(f)
                if not w:
                    raise RuntimeError("video nahi mila")
            except Exception as e:
                messagebox.showerror(APP, f"Ye file nahi khuli:\n{f}\n{e}")
                continue
            self.files.append(f)
            self.info[f] = (w, h, d)
            self.boxes[f] = star_box(w, h)
            self.lb.insert("end", f"{os.path.basename(f)}   ({w}x{h}, {d:.0f}s)")
        if self.files and self.cur is None:
            self.lb.selection_set(0)
            self.on_select()

    def remove(self):
        s = self.lb.curselection()
        if not s or self.busy:
            return
        i = s[0]
        f = self.files.pop(i)
        self.lb.delete(i)
        self.info.pop(f, None); self.boxes.pop(f, None)
        self.cur = None
        self.canvas.delete("all")
        if self.files:
            self.lb.selection_set(min(i, len(self.files) - 1)); self.on_select()

    def clear(self):
        if self.busy:
            return
        self.files, self.info, self.boxes, self.cur = [], {}, {}, None
        self.lb.delete(0, "end"); self.canvas.delete("all")

    def pick_out(self):
        d = filedialog.askdirectory()
        if d:
            self.out_var.set(d)

    def on_select(self, e=None):
        s = self.lb.curselection()
        if not s:
            return
        self.cur = self.files[s[0]]
        w, h, d = self.info[self.cur]
        self.t_scale.configure(to=max(0.1, d - 0.1))
        self.t_var.set(min(d / 2, max(0, d - 0.2)))
        self.load_frame()

    def reset_box(self):
        if self.cur:
            w, h, _ = self.info[self.cur]
            self.boxes[self.cur] = star_box(w, h)
            self.draw_box()

    def apply_all(self):
        if not self.cur:
            return
        bw0, bh0 = self.info[self.cur][:2]
        b = self.boxes[self.cur]
        for f in self.files:
            w, h, _ = self.info[f]
            if (w, h) == (bw0, bh0):
                self.boxes[f] = list(b)
            else:  # alag size: same jagah ratio se
                self.boxes[f] = clamp_box([b[0] * w / bw0, b[1] * h / bh0, b[2] * w / bw0, b[3] * h / bh0], w, h)
        self.pos_var.set("manual")
        self.status.config(text="Box sab videos pe laga diya.")

    # ---------- preview ----------
    def load_frame(self, test=False):
        if not self.cur:
            return
        f = self.cur
        w, h, d = self.info[f]
        t = max(0.0, min(self.t_var.get(), max(0, d - 0.05)))
        ch = max(200, self.canvas.winfo_height() or 560)
        ph = min(h, ch)
        tmp = os.path.join(tempfile.gettempdir(), "akwm_prev.png")
        if test:
            vf = build_filter(clamp_box(self.boxes[f], w, h), self.mode_var.get()) + f";[v]scale=-2:{ph}[o]"
            cmd = [FFMPEG, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-filter_complex", vf,
                   "-map", "[o]", "-frames:v", "1", "-update", "1", tmp]
        else:
            cmd = [FFMPEG, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-vf", f"scale=-2:{ph}",
                   "-frames:v", "1", "-update", "1", tmp]
        r = run(cmd)
        if r.returncode or not os.path.exists(tmp):
            self.status.config(text="Preview nahi bana: " + (r.stderr or "")[-200:])
            return
        try:
            self.preview_img = tk.PhotoImage(file=tmp)
        except Exception as e:
            self.status.config(text=f"Preview error: {e}")
            return
        self.scale = self.preview_img.height() / float(h)
        self.testing = test
        self.show_preview()
        self.status.config(text="Check: watermark ki jagah dekho - saaf dikh raha hai?" if test else "Ready")

    def show_preview(self):
        if self.preview_img is None:
            return
        self.canvas.delete("all")
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.ox = max(0, (cw - self.preview_img.width()) // 2)
        self.oy = max(0, (ch - self.preview_img.height()) // 2)
        self.canvas.create_image(self.ox, self.oy, image=self.preview_img, anchor="nw")
        if not getattr(self, "testing", False):
            self.draw_box()

    def draw_box(self):
        self.canvas.delete("box")
        if not self.cur or self.preview_img is None:
            return
        x, y, bw, bh = self.boxes[self.cur]
        s = self.scale
        self.canvas.create_rectangle(self.ox + x * s, self.oy + y * s, self.ox + (x + bw) * s, self.oy + (y + bh) * s,
                                     outline="#ff3040", width=2, tags="box")

    def to_vid(self, ex, ey):
        w, h, _ = self.info[self.cur]
        return (min(max(0, (ex - self.ox) / self.scale), w), min(max(0, (ey - self.oy) / self.scale), h))

    def c_down(self, e):
        if not self.cur or self.busy:
            return
        vx, vy = self.to_vid(e.x, e.y)
        x, y, bw, bh = self.boxes[self.cur]
        if x <= vx <= x + bw and y <= vy <= y + bh:
            self.drag = ("move", vx - x, vy - y)
        else:
            self.drag = ("new", vx, vy)
        self.pos_var.set("manual")
        if getattr(self, "testing", False):
            self.load_frame()

    def c_move(self, e):
        if not self.drag or not self.cur:
            return
        w, h, _ = self.info[self.cur]
        vx, vy = self.to_vid(e.x, e.y)
        if self.drag[0] == "move":
            _, dx, dy = self.drag
            b = self.boxes[self.cur]
            self.boxes[self.cur] = clamp_box([vx - dx, vy - dy, b[2], b[3]], w, h)
        else:
            _, sx, sy = self.drag
            self.boxes[self.cur] = clamp_box([min(sx, vx), min(sy, vy), abs(vx - sx), abs(vy - sy)], w, h)
        self.draw_box()

    def c_up(self, e):
        self.drag = None

    # ---------- processing ----------
    def out_path(self, f, suffix):
        d = self.out_var.get().strip() or os.path.dirname(f)
        os.makedirs(d, exist_ok=True)
        b = os.path.splitext(os.path.basename(f))[0]
        return os.path.join(d, f"{b}{suffix}.mp4")

    def start(self):
        if self.busy or not self.files:
            if not self.files:
                messagebox.showinfo(APP, "Pehle video daalo.")
            return
        self.save_cfg()
        self.busy, self.stop = True, False
        self.go_btn.config(state="disabled"); self.stop_btn.config(state="normal")
        jobs = []
        for f in self.files:
            w, h, d = self.info[f]
            box = star_box(w, h) if self.pos_var.get() == "auto" else self.boxes[f]
            jobs.append((f, clamp_box(box, w, h), d))
        threading.Thread(target=self.worker, args=(jobs, self.mode_var.get(), self.ba_var.get()), daemon=True).start()

    def do_stop(self):
        self.stop = True
        p = getattr(self, "proc", None)
        if p and p.poll() is None:
            p.terminate()

    def ff(self, cmd, dur, label, i, n):
        self.proc = subprocess.Popen(cmd + ["-progress", "pipe:1", "-nostats"], stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, creationflags=NOWIN)
        err = []
        threading.Thread(target=lambda: err.extend(self.proc.stderr.readlines()), daemon=True).start()
        for line in self.proc.stdout:
            m = re.match(r"out_time_(?:us|ms)=(\d+)", line.strip())
            if m and dur > 0:
                pct = min(100, int(m.group(1)) / 1e6 / dur * 100)
                self.q.put(("pb", (i * 100 + pct) / n, f"{label}  {pct:.0f}%"))
        self.proc.wait()
        return self.proc.returncode, "".join(err[-15:])

    def worker(self, jobs, mode, ba):
        n = len(jobs)
        done, fails = [], []
        for i, (f, box, dur) in enumerate(jobs):
            if self.stop:
                break
            name = os.path.basename(f)
            out = self.out_path(f, "_clean")
            aud = has_audio(f)
            cmd = [FFMPEG, "-y", "-v", "error", "-i", f, "-filter_complex", build_filter(box, mode),
                   "-map", "[v]"]
            if aud:
                cmd += ["-map", "0:a:0", "-c:a", "copy"]
            cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", out]
            rc, err = self.ff(cmd, dur, f"[{i+1}/{n}] {name}", i, n)
            if rc != 0 and aud and not self.stop:  # audio copy fail ho to AAC me
                k = cmd.index("copy")
                cmd = cmd[:k] + ["aac", "-b:a", "192k"] + cmd[k + 1:]
                rc, err = self.ff(cmd, dur, f"[{i+1}/{n}] {name}", i, n)
            if rc != 0:
                if not self.stop:
                    fails.append(f"{name}: {err.strip()[-300:]}")
                continue
            done.append(out)
            if ba and not self.stop:
                w, h, _ = self.info[f]
                half = 540 if h >= w else 960
                bo = self.out_path(f, "_before_after")
                vf = (f"[0:v]scale={half}:-2,drawtext=text='BEFORE':x=20:y=20:fontsize=36:fontcolor=white:box=1:boxcolor=black@0.6[a];"
                      f"[1:v]scale={half}:-2,drawtext=text='AFTER':x=20:y=20:fontsize=36:fontcolor=white:box=1:boxcolor=black@0.6[b];"
                      f"[a][b]hstack[v]")
                fontfile = "C\\:/Windows/Fonts/arialbd.ttf" if os.name == "nt" else ""
                if fontfile:
                    vf = vf.replace("drawtext=", f"drawtext=fontfile='{fontfile}':")
                cmd = [FFMPEG, "-y", "-v", "error", "-i", f, "-i", out, "-filter_complex", vf, "-map", "[v]"]
                if aud:
                    cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "160k"]
                cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", bo]
                rc, err = self.ff(cmd, dur, f"[{i+1}/{n}] Before/After", i, n)
                if rc == 0:
                    done.append(bo)
        self.q.put(("done", done, fails))

    def poll(self):
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == "pb":
                    self.pb["value"] = m[1]; self.status.config(text=m[2])
                elif m[0] == "done":
                    _, done, fails = m
                    self.busy = False
                    self.go_btn.config(state="normal"); self.stop_btn.config(state="disabled")
                    self.pb["value"] = 100 if done else 0
                    if self.stop:
                        self.status.config(text="Rok diya.")
                    else:
                        self.status.config(text=f"Ho gaya! {len(done)} file bani.")
                        msg = f"Ho gaya! {len(done)} file ban gayi."
                        if fails:
                            msg += "\n\nIn me dikkat aayi:\n" + "\n".join(fails)
                        if done and messagebox.askyesno(APP, msg + "\n\nFolder kholein?"):
                            try:
                                os.startfile(os.path.dirname(done[0]))
                            except Exception:
                                pass
                        elif not done:
                            messagebox.showerror(APP, msg)
        except queue.Empty:
            pass
        self.root.after(150, self.poll)


def main():
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    try:
        root.iconbitmap(res("app.ico"))
    except Exception:
        pass
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
