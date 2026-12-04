import runpy, threading, time, os, sys, urllib.request, re, json
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
res = {}
def chk():
    o = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    t0 = time.time()
    while time.time() - t0 < int(os.environ.get("WAIT", "90")):
        try:
            o.open("http://127.0.0.1:7864/", timeout=5).read(); break
        except Exception:
            time.sleep(5)
    res["ui_up_after_sec"] = round(time.time() - t0)
    import offline_guard as g
    try:
        h = o.open("http://127.0.0.1:7864/", timeout=20).read().decode("utf-8", "ignore")
        res["ui_ok"] = len(h) > 1000; res["google_fonts_in_ui"] = "fonts.googleapis" in h
        t = o.open("http://127.0.0.1:7864/theme.css", timeout=20).read().decode("utf-8", "ignore")
        res["google_fonts_in_theme"] = "googleapis" in t
    except Exception as e:
        res["ui_err"] = str(e)
    res["blocked_during_run"] = list(g.BLOCKED)
    try:
        urllib.request.urlopen("https://huggingface.co", timeout=8); res["outside_net"] = "OPEN (BAD)"
    except Exception as e:
        res["outside_net"] = "blocked: " + str(e)[:80]
    print("RESULT " + json.dumps(res)); sys.stdout.flush()
    open(os.path.join(os.environ.get("GITHUB_WORKSPACE", "."), "offline_result.json"), "w").write(json.dumps(res, indent=1))
    os._exit(0)
threading.Thread(target=chk, daemon=True).start()
sys.argv = ["app.py"]
runpy.run_path("app.py", run_name="__main__")
