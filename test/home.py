# 新しい版を開き、ホームの部品（更新・スペック診断・診断レポート・説明）が本物のOSで動くか
import http.client, json, os, re, subprocess, sys, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8"); exe = os.path.abspath(sys.argv[1]); admin = sys.argv[2] == "admin"
RX = r"http://127\.0\.0\.1:\d+/\?k=[0-9a-f]+"
def ps(): return subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | % { $_.CommandLine }"], capture_output=True).stdout.decode("utf-8", "replace") if os.name == "nt" else ""
before = set(re.findall(RX, ps())); print("前からある窓", len(before))
log = open("h.log", "wb"); subprocess.Popen([exe], cwd=os.path.dirname(exe), stdout=log, stderr=log, env={**os.environ, "CRAFTLINK_BROWSER": "1"}); u = None
for _ in range(60):
    t = open("h.log", encoding="utf-8", errors="replace").read()
    m = [x for x in re.findall(RX, t + ps()) if x not in before]
    if m: u = m[0]; break
    time.sleep(1)
assert u, t[-500:]
h = urllib.request.urlopen(u, timeout=10).read().decode(); T = re.search(r'T="([0-9a-f]+)"', h)[1]
def api(p):
    c = http.client.HTTPConnection(u.split("/")[2], timeout=60); c.request("POST", p, b"{}", {"X-Token": T}); r = c.getresponse(); b = json.loads(r.read()); assert r.status == 200, (p, b); return b
s = api("/update-check"); print(s); assert s["version"] == "1.4.3" and s["message"] == "最新の版を使っています"
assert h.count("upd-box") >= (3 if admin else 2)
if admin:
    assert '<section id="home"' in h
    g = api("/guide"); assert "使用許諾契約書" in g["license"] and "id=\"lic\"" in h; print("契約書 OK")
    if len(sys.argv) > 3:
        st = api("/state"); assert not st["agreed"] and st["reagree"], st
        api("/agree"); st = api("/state"); assert st["agreed"] and not st["reagree"]; print("もう一度の同意 OK")
    r = api("/spec"); print(json.dumps(r, ensure_ascii=False)); assert all(x["level"] != "unknown" for x in r)
    print(api("/diagnose")); 
if not admin:
    assert not api("/status")["agreed"] and "第10条" in api("/terms")["license"] and 'id="terms"' in h
    c = http.client.HTTPConnection(u.split("/")[2]); c.request("POST", "/play", b"{}", {"X-Token": T}); assert c.getresponse().status == 400
    api("/agree"); assert api("/status")["agreed"]; print("友達用の同意 OK")
print("OK", sys.argv[1]); api("/quit"); time.sleep(3); os._exit(0)
