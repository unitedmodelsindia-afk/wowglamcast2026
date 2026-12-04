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
    time.sleep(20)
    import subprocess
    ws = os.environ.get("GITHUB_WORKSPACE", ".")
    ps = subprocess.run(["powershell", "-NoProfile", "-Command",
        "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*app_window_main*' } | Select-Object -First 1 -ExpandProperty CommandLine"],
        capture_output=True, text=True).stdout
    res["app_window_open"] = "--app=" in ps
    res["window_proxy_locked"] = "127.0.0.1:9" in ps
    shot = os.path.join(ws, "v16_window.png")
    subprocess.run(["powershell", "-NoProfile", "-Command",
        "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height; $g=[System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size); $bmp.Save('%s')" % shot])
    res["blocked_after_window"] = list(g.BLOCKED)
    print("RESULT " + json.dumps(res)); sys.stdout.flush()
    open(os.path.join(ws, "offline_result.json"), "w").write(json.dumps(res, indent=1))
    # window band karo -> app khud band hona chahiye
    subprocess.run(["powershell", "-NoProfile", "-Command",
        "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*app_window_main*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"])
    time.sleep(40)
    print("APP DID NOT EXIT AFTER WINDOW CLOSE"); sys.stdout.flush()
    open(os.path.join(ws, "exit_fail.txt"), "w").write("x")
    os._exit(3)
threading.Thread(target=chk, daemon=True).start()
sys.argv = ["app.py"]
runpy.run_path("app.py", run_name="__main__")
