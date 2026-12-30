# Mac の友達用アプリが、署名を確かめて自分を新しい版に入れ替えられるかを試す（試験用の鍵と版）
import http.client, http.server, json, os, re, subprocess, threading, time, urllib.request
W = os.path.dirname(os.path.abspath(__file__)); APP = "/Applications/CraftLink Join.app"; exe = APP + "/Contents/MacOS/CraftLink-Join"
subprocess.run(["unzip", "-q", W + "/up/old.zip", "-d", "/Applications"], check=True)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a): super().__init__(*a, directory=W + "/up")
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 47111), H).serve_forever, daemon=True).start()
log = open("up.log", "wb"); subprocess.Popen([exe], stdout=log, stderr=log, env={**os.environ, "CRAFTLINK_BROWSER": "1"})
def ui(n):
    for _ in range(90):
        l = re.findall(r"操作画面: (\S+)", open("up.log", encoding="utf-8").read())
        if len(l) >= n:
            try: return l[n - 1], re.search(r'T="([0-9a-f]+)"', urllib.request.urlopen(l[n - 1], timeout=5).read().decode())[1]
            except OSError: pass
        time.sleep(1)
    raise SystemExit("開きません\n" + open("up.log", encoding="utf-8").read())
def api(u, p):
    h = http.client.HTTPConnection(u[0].split("/")[2], timeout=60); h.request("POST", p, b"{}", {"X-Token": u[1]}); r = h.getresponse(); return json.loads(r.read())
u = ui(1); print(api(u, "/update-state")); v = api(u, "/update-check"); print(v); assert v["next"] == "1.3.0"
api(u, "/update-go")
for _ in range(20):
    time.sleep(1)
    try: print(api(u, "/update-state")["message"])
    except OSError: break
v = ui(2); s = api(v, "/update-state"); print(s); assert s["version"] == "1.3.0" and not s["note"]
time.sleep(4); print(os.listdir(APP + "/Contents/MacOS")); assert os.listdir(APP + "/Contents/MacOS") == ["CraftLink-Join"]
print(subprocess.run(["codesign", "--verify", "--deep", "--strict", "-v", APP], capture_output=True, text=True))
api(v, "/quit"); time.sleep(3)
subprocess.run(["open", APP], check=True); time.sleep(8); r = subprocess.run(["pgrep", "-fl", APP], capture_output=True, text=True).stdout; print(r); assert r
print("すべてOK 更新")
os._exit(0)
