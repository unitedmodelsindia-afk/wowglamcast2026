# AK Song Generator - pakki job queue (jobs/jobs.json). Har generate / edit job apni poori settings + checkpoint ke saath disk par.
# App band / PC shutdown ho jaye to agli baar khulte hi adhoori jobs "jahan ruka tha us step se dobara" chalti hain:
# poore ho chuke takes / steps rakhe jaate hain, beech mein ruka diffusion step (engine ka ek kaam) sirf wahi step dobara chalta hai.
import os, json, time, threading, uuid, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
JDIR = os.environ.get("AK_JOBS_DIR", os.path.join(HERE, "jobs"))
MAX_ATTEMPTS = 3
ACTIVE = ("queued", "running", "retry")
STATUS_HI = {"queued": "line mein", "running": "chal raha hai", "retry": "dobara koshish", "done": "poora",
             "failed": "fail", "cancelled": "cancel"}


class UserError(Exception):
    """User ki galti (consent, file type...) - retry nahi."""


class Cancelled(Exception):
    pass


class Store:
    def __init__(self, d=None):
        self.d = d or JDIR
        self.path = os.path.join(self.d, "jobs.json")
        self.lock = threading.RLock()
        self._jobs = None
        self._last_flush = 0

    def _load(self):
        if self._jobs is None:
            try:
                with open(self.path, encoding="utf-8") as f:
                    self._jobs = json.load(f)
            except Exception:
                self._jobs = []
        return self._jobs

    def _flush(self):
        os.makedirs(self.d, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._jobs, f, ensure_ascii=False, indent=1, default=str)
        os.replace(tmp, self.path)   # atomic
        self._last_flush = time.time()

    def job_dir(self, jid):
        d = os.path.join(self.d, jid)
        os.makedirs(d, exist_ok=True)
        return d

    def add(self, kind, args, title=""):
        with self.lock:
            jobs = self._load()
            jid = time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:4]
            jobs.append({"id": jid, "kind": kind, "title": title, "args": args, "status": "queued", "attempts": 0,
                         "created": time.time(), "updated": time.time(), "progress": 0.0, "desc": "Line mein hai",
                         "ckpt": {}, "result": None, "error": "", "resumed": False, "cancel": False})
            self._flush()
            return jid

    def get(self, jid):
        with self.lock:
            return next((j for j in self._load() if j["id"] == jid), None)

    def all(self):
        with self.lock:
            return list(self._load())

    def update(self, jid, flush=True, **kw):
        with self.lock:
            j = self.get(jid)
            if not j:
                return None
            j.update(kw); j["updated"] = time.time()
            if flush or time.time() - self._last_flush > 5:
                self._flush()
            return j

    def next_active(self):
        with self.lock:
            act = [j for j in self._load() if j["status"] in ACTIVE and not j.get("cancel")]
            return sorted(act, key=lambda j: j["created"])[0] if act else None

    def recover(self):
        """App start: jo 'running' tha wo beech mein ruka -> wapas line mein (checkpoint se aage)."""
        n = 0
        with self.lock:
            for j in self._load():
                if j["status"] in ("running", "retry"):
                    j["status"] = "queued"; j["resumed"] = True
                    j["desc"] = "App band ho gaya tha - jahan ruka tha us step se dobara chalega"
                    n += 1
            if n:
                self._flush()
        return n

    def cancel(self, jid):
        with self.lock:
            j = self.get(jid)
            if not j or j["status"] not in ACTIVE:
                return False
            j["cancel"] = True
            if j["status"] != "running":
                j["status"] = "cancelled"; j["desc"] = "Cancel kiya"
            self._flush()
            return True

    def clear_finished(self, keep_days=0):
        with self.lock:
            jobs = self._load()
            gone = [j for j in jobs if j["status"] not in ACTIVE]
            self._jobs = [j for j in jobs if j["status"] in ACTIVE]
            for j in gone:
                shutil.rmtree(os.path.join(self.d, j["id"]), ignore_errors=True)
            self._flush()
            return len(gone)


class Worker:
    """Ek background thread: line se ek-ek job. Engine crash/hang -> restart + retry (MAX_ATTEMPTS)."""

    def __init__(self, store, handlers, restart_engine, log=print):
        self.store, self.handlers, self.restart_engine, self.log = store, handlers, restart_engine, log
        self.thread = None
        self.current = None
        self.stop = False

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.store.recover()
        self.thread = threading.Thread(target=self._loop, name="ak-music-jobs", daemon=True)
        self.thread.start()

    def _progress(self, jid):
        def cb(frac=0.0, desc=""):
            j = self.store.get(jid)
            if j and j.get("cancel"):
                raise Cancelled()
            self.store.update(jid, flush=False, progress=float(frac or 0), desc=str(desc or ""))
        return cb

    def run_one(self, j):
        jid = j["id"]
        h = self.handlers[j["kind"]]
        while True:
            att = j["attempts"] + 1
            self.store.update(jid, status="running", attempts=att,
                              desc=("Jahan ruka tha us step se dobara" if (j.get("resumed") or att > 1) else "Shuru"))
            ckpt = j.get("ckpt") or {}
            def save_ckpt(ckpt=ckpt):
                self.store.update(jid, ckpt=ckpt)
            try:
                res = h(j["args"], ckpt, self._progress(jid), save_ckpt, self.store.job_dir(jid))
                self.store.update(jid, status="done", result=res, progress=1.0, desc="Poora ho gaya", ckpt=ckpt, error="")
                return
            except Cancelled:
                self.store.update(jid, status="cancelled", desc="Cancel kiya", ckpt=ckpt)
                return
            except UserError as e:
                self.store.update(jid, status="failed", error=str(e), desc="Fail: " + str(e), ckpt=ckpt)
                return
            except Exception as e:
                self.log(f"[jobs] {jid} attempt {att} fail: {e!r}")
                j = self.store.update(jid, ckpt=ckpt, error=f"{type(e).__name__}: {e}")
                if att >= MAX_ATTEMPTS:
                    self.store.update(jid, status="failed", desc=f"{MAX_ATTEMPTS} baar koshish ke baad bhi fail: {e}")
                    return
                self.store.update(jid, status="retry", desc=f"Engine dikkat ({e}) - engine restart karke jahan ruka tha us step se dobara (koshish {att+1}/{MAX_ATTEMPTS})")
                try:
                    self.restart_engine()
                except Exception as e2:
                    self.log(f"[jobs] engine restart fail: {e2!r}")
                time.sleep(2)

    def _loop(self):
        while not self.stop:
            try:
                j = self.store.next_active()
                if not j:
                    time.sleep(1.0); continue
                self.current = j["id"]
                self.run_one(j)
            except Exception as e:      # worker kabhi na mare
                self.log(f"[jobs] worker error: {e!r}")
                time.sleep(2)
            finally:
                self.current = None
