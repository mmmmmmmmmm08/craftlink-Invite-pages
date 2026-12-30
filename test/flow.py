# 完成したアプリを実際に動かして、サーバーの導入から友達の参加準備までを確かめる。
# 使い方: python flow.py 管理アプリ Joinアプリ ローダー Minecraftの版
import http.client, json, os, re, socket, struct, subprocess, sys, time, urllib.request, urllib.error
sys.stdout.reconfigure(encoding="utf-8")
admin, join, loader, mc = sys.argv[1:5]
WIN, MAC = os.name == "nt", sys.platform == "darwin"

def urls(exe):
    if WIN:
        q = "Get-CimInstance Win32_Process | % { $_.CommandLine }"
        t = subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True).stdout.decode("utf-8", "replace")
        return [m for m in re.findall(r"--app=(http://127\.0\.0\.1:\d+/\?k=[0-9a-f]+)", t)]
    return re.findall(r"操作画面: (\S+)", open(os.path.basename(exe) + ".log", encoding="utf-8").read())

class App:
    def __init__(s, exe):
        before = set(urls(exe)) if WIN else set()
        s.log = open(os.path.basename(exe) + ".log", "wb")
        s.p = subprocess.Popen([exe], stdout=s.log, stderr=s.log, env={**os.environ, "CRAFTLINK_BROWSER": "1"})
        end = time.time() + 60
        while True:
            u = [x for x in urls(exe) if x not in before]
            if u: break
            if time.time() > end: raise SystemExit("画面が開きません: " + exe + open(os.path.basename(exe) + ".log", encoding="utf-8", errors="replace").read())
            time.sleep(1)
        s.u = u[0]
        s.t = re.search(r'T="([0-9a-f]+)"', urllib.request.urlopen(s.u, timeout=20).read().decode())[1]
    def __call__(s, p, b={}):
        h = http.client.HTTPConnection(s.u.split("/")[2], timeout=120)  # 画面と同じく、つないだままにする
        h.request("POST", p, json.dumps(b).encode(), {"X-Token": s.t})
        r = h.getresponse(); t = r.read().decode(); h.close()
        if r.status != 200: raise SystemExit(f"{p} → {t}")
        return json.loads(t)

def wait(what, f, sec):
    end, last = time.time() + sec, None
    while time.time() < end:
        r, last = f()
        if r: print("OK", what, flush=True); return r
        time.sleep(2)
    print("時間切れ:", what, json.dumps(last, ensure_ascii=False)[-4000:]); os._exit(1)

root0 = lambda: os.path.join(os.path.dirname(os.path.abspath(admin)), "data") if WIN else os.path.expanduser("~/CraftLink/サーバーデータ")
a = App(admin)
print("版:", a("/update-state")["version"])
l = a("/forge-list", {"loader": loader})
rows = l if isinstance(l, list) else next(v for v in l.values() if isinstance(v, list))
print("一覧:", len(rows), json.dumps(rows[:3]), {k: v for k, v in l.items() if not isinstance(v, list)} if isinstance(l, dict) else "")
c = next(r for r in rows if r["mc"] == mc)
ver = c.get("recommended") or c["latest"]
a("/server-new", {"name": "test", "minecraft": mc, "loader": loader, "forge": ver, "memory_mb": 2048, "game_port": 25566})
a("/server-use", {"name": "test"})
st = a("/state"); assert st["current"] == "test", st["current"]
a("/agree"); a("/install"); time.sleep(1)
def idle():
    s = a("/state"); return (not s["busy"] and s), s["logs"][-15:]
wait("サーバーの導入", idle, 600)
def insp():
    import glob
    for r in (os.path.join(os.path.dirname(os.path.abspath(admin)), "data"), os.path.expanduser("~/CraftLink/サーバーデータ")):
        for f in glob.glob(r + "/forge-install.log"): print("導入の記録:", open(f, "rb").read().decode("utf-8", "replace")[-2500:])
if any("導入に失敗" in str(x) for x in a("/state")["logs"]): insp(); os._exit(1)
a("/eula")
for m in ([] if mc == "1.16.5" else ["voicechat"] if loader in ("", "fabric") else ["jei"]):
    hit = a("/search", {"source": "modrinth", "query": {"voicechat": "Simple Voice Chat", "jei": "JEI"}[m], "offset": 0})
    hits = hit if isinstance(hit, list) else next(v for v in hit.values() if isinstance(v, list))
    h = next((x for x in hits if x["title"].startswith({"voicechat": "Simple Voice", "jei": "Just Enough Items"}[m])), hits[0])
    print("Mod追加:", h["title"], json.dumps(a("/mod-add", {"source": h.get("source", "modrinth"), "id": h["id"]}), ensure_ascii=False)[:200])
    time.sleep(1); wait("Modの追加", idle, 200)
bad = a("/check"); print("互換性チェック:", json.dumps(bad, ensure_ascii=False)[:1200])
if bad:
    import zipfile, glob
    for f in glob.glob(root0() + "/servers/test/mods/*.jar"):
        z = zipfile.ZipFile(f)
        for n in z.namelist():
            if n.endswith("mods.toml"): t = z.read(n).decode(); print(f, n, t[t.find("modId=\"minecraft") - 60:][:700])
print("UDP:", json.dumps(a("/udp"), ensure_ascii=False))
a("/start", {"force": True}); time.sleep(3)
def ready():
    s = a("/state")
    if not s["running"] and not s["busy"]:
        print("起動できません", "\n".join(map(str, s["logs"][-60:])), json.dumps(s["report"], ensure_ascii=False)[:2000]); os._exit(1)
    return s["status"]["state"] == "running", [s["status"], s["logs"][-25:]]
wait("サーバーの起動", ready, 420)
def net():
    n = a("/invites"); return n["net"]["state"] == "online" if "net" in n and isinstance(n["net"], dict) else "online" in json.dumps(n), n
root = os.path.join(os.path.dirname(os.path.abspath(admin)), "data") if WIN else os.path.expanduser("~/CraftLink/サーバーデータ")
def alone():
    b = os.path.join(root, "bin"); print(os.listdir(b))
    r = subprocess.run([os.path.join(b, os.listdir(b)[0])], input=json.dumps({"mode": "host", "key": "1" * 64, "allow": ""}) + "\n", capture_output=True, text=True, timeout=30); print(r)
if not any(net()[0] or time.sleep(2) for _ in range(20)):
    print("接続できていません", json.dumps(net()[1], ensure_ascii=False)[:800]); alone(); os._exit(1)
print("OK 接続の準備")
link = a("/invite-new", {"name": "CI", "days": 1, "max": 1, "keep": True})
link = link if isinstance(link, str) else link.get("link") or link.get("app")
j = App(join)
s = j("/add", {"link": link}); j("/play", {"server": s["added"]})
def done():
    s = j("/status")
    if s["error"]: print("Joinのエラー:", s["error"]); os._exit(1)
    return "準備できました" in s["message"] and s, s
s = wait("友達側の準備", done, 600)
conf = os.environ["APPDATA"] if WIN else os.path.expanduser("~/Library/Application Support" if MAC else "~/.config")
mcdir = os.path.join(conf, "minecraft" if MAC else ".minecraft")
prof = json.load(open(os.path.join(mcdir, "launcher_profiles.json"), encoding="utf-8"))["profiles"]
p = next(v for v in prof.values() if v["name"] == "みんなのサーバー") if any(v.get("name") == "みんなのサーバー" for v in prof.values()) else list(prof.values())[-1]
print("起動構成:", json.dumps(p, ensure_ascii=False)[:500])
assert os.path.exists(os.path.join(mcdir, "versions", p["lastVersionId"], p["lastVersionId"] + ".json")), os.listdir(os.path.join(mcdir, "versions"))
print("OK 起動構成の版:", p["lastVersionId"], [os.path.basename(f) for f in __import__("glob").glob(__import__("glob").escape(p["gameDir"]) + "/mods/*")])

def varint(n):
    o = b""
    while True:
        b, n = n & 127, n >> 7
        o += bytes([b | (128 if n else 0)])
        if not n: return o
def ping(port):
    c = socket.create_connection(("127.0.0.1", port), 20); c.settimeout(20)
    h = b"\0" + varint(0) + varint(9) + b"127.0.0.1" + struct.pack(">H", port) + b"\1"
    c.sendall(varint(len(h)) + h + b"\1\0")
    d = b""
    while b"}" not in d[-3:]:
        x = c.recv(65536)
        if not x: break
        d += x
        if d.count(b"{") == d.count(b"}") and d.count(b"{"): break
    return d[d.index(b"{"):].decode("utf-8", "replace")
sv = json.loads(json.dumps(s))["servers"][0]; print("サーバー:", {k: v for k, v in sv.items() if k != "token"})
port = sv.get("port") or 25600
print("OK 友達側の入口からゲームの応答:", ping(port)[:160])
u = a("/udp"); ports = [x["port"] for x in u["list"] or []]
print("UDPポート:", ports, "警告:", s.get("warning"))
print("友達:", json.dumps(a("/invites"), ensure_ascii=False)[:600])
j("/disconnect"); j("/quit")
a("/stop"); wait("サーバーの停止", lambda: ((lambda x: (not x["running"], x["logs"][-5:]))(a("/state"))), 120)
a("/quit"); time.sleep(3); print("すべてOK", loader or "forge", mc)
os._exit(0)
