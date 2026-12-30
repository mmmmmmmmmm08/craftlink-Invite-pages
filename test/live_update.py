# 前に配った本物の 1.1.0 が、公開中の新しい版へ更新できるか
import hashlib, http.client, json, os, re, subprocess, sys, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
B = "https://mmmmmmmmmm08.github.io/craftlink-Invite-pages/"
def urls():
    t = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | % { $_.CommandLine }"], capture_output=True).stdout.decode("utf-8", "replace")
    return set(re.findall(r"--app=(http://127\.0\.0\.1:\d+/\?k=[0-9a-f]+)", t))
def new(before):
    for _ in range(60):
        for u in urls() - before:
            try: return u, re.search(r'T="([0-9a-f]+)"', urllib.request.urlopen(u, timeout=10).read().decode())[1]
            except OSError: pass
        time.sleep(1)
    print("画面が開きません", before)
    print(subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | ? { $_.Name -match 'edge|Craft' } | % { \"$($_.ProcessId) $($_.ParentProcessId) $($_.CreationDate.ToString('HH:mm:ss.fff')) $($_.CommandLine)\".Substring(0, [Math]::Min(330, \"$($_.ProcessId) $($_.ParentProcessId) $($_.CreationDate.ToString('HH:mm:ss.fff')) $($_.CommandLine)\".Length)) }; netstat -ano | findstr LISTENING | findstr 127.0.0.1; Get-Process msedge,CraftLink* | % { \"$($_.Id) [$($_.MainWindowTitle)]\" }"], capture_output=True).stdout.decode("utf-8", "replace"))
    print("時刻", time.strftime("%H:%M:%S")); sys.stdout.flush(); os._exit(1)
def api(u, p):
    h = http.client.HTTPConnection(u[0].split("/")[2], timeout=90); h.request("POST", p, b"{}", {"X-Token": u[1]}); return json.loads(h.getresponse().read())
AG = sys.argv[1] == "agree"
for n in (["CraftLink-Join.exe"] if len(sys.argv) > 2 else []) + ["CraftLink.exe"]:
    d = os.path.abspath("t-" + n); os.mkdir(d); f = os.path.join(d, n); open(f, "wb").write(open("old/" + n, "rb").read())
    seen = urls(); subprocess.Popen([f], cwd=d); u = new(seen); s = api(u, "/update-state"); assert s["version"] == "1.4.2", s
    if n == "CraftLink.exe" and AG: api(u, "/agree"); assert api(u, "/state")["agreed"]
    s = api(u, "/update-check"); print(n, "1.4.2 →", s["next"], s["notes"][:30]); assert s["next"] == "1.4.3"
    seen = urls(); api(u, "/update-go")
    v = None
    for _ in range(90):
        time.sleep(1)
        try: print(api(u, "/update-state")["message"])
        except OSError: print("前の版が終わった", time.strftime("%H:%M:%S")); break
    v = new(seen); s = api(v, "/update-state"); print(n, s); assert s["version"] == "1.4.3" and not s["note"]
    if n == "CraftLink.exe" and AG:
        t = api(v, "/state"); assert t["agreed"]; print("同意済みの管理者には再び聞かない OK")
    if n != "CraftLink.exe": assert not api(v, "/status")["agreed"]; print("友達には同意画面が出る OK")
    print("OK", n, flush=True); api(v, "/quit"); time.sleep(4)
print("すべてOK"); os._exit(0)
