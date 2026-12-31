# 完成したアプリを実際に動かして、サーバーの導入から友達の参加準備までを確かめる。
# 使い方: python flow.py 管理アプリ Joinアプリ ローダー Minecraftの版
import json, os, re, socket, struct, subprocess, sys, time, urllib.request, urllib.error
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
        r = urllib.request.Request(re.sub(r"/\?.*", "", s.u) + p, json.dumps(b).encode() if b else b"", {"X-Token": s.t})
        try: return json.load(urllib.request.urlopen(r, timeout=120))
        except urllib.error.HTTPError as e:
            t = e.read().decode()
            raise SystemExit(f"{p} → {t}")

def wait(what, f, sec):
    end, last = time.time() + sec, None
    while time.time() < end:
        r, last = f()
        if r: print("OK", what, flush=True); return r
        time.sleep(2)
    print("時間切れ:", what, json.dumps(last, ensure_ascii=False)[-4000:]); os._exit(1)


import hashlib, glob, threading, shutil
PACK = loader == "pack"
root = os.path.join(os.path.dirname(os.path.abspath(admin)), "ServerData") if WIN else os.path.expanduser("~/CraftLink/サーバーデータ")
os.environ["JAVA_TOOL_OPTIONS"] = "-Xlog:gc:file=" + os.path.abspath("gc-%p.log").replace("\\", "/") if PACK else ""
if WIN and PACK: os.environ["JAVA_TOOL_OPTIONS"] = "-Xlog:gc:file=gc-%p.log"
a = App(admin); print("版:", a("/update-state")["version"]); a("/agree")
def idle():
    s = a("/state"); return (not s["busy"] and s), s["logs"][-15:]
def ready():
    s = a("/state")
    if not s["running"] and not s["busy"]:
        print("起動できません", "\n".join(map(str, s["logs"][-60:])), json.dumps(s["report"], ensure_ascii=False)[:2500]); os._exit(1)
    return s["status"]["state"] == "running", [s["status"], s["logs"][-25:]]
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "craftlink-ci-test"}), timeout=120).read()
if PACK:
    import urllib.parse
    q = urllib.parse.urlencode({"query": "", "facets": json.dumps([["project_type:modpack"], ["categories:neoforge"], ["versions:1.21.1"]]), "limit": 40})
    best = None
    for h in json.loads(get("https://api.modrinth.com/v2/search?" + q))["hits"]:
        if h["server_side"] == "unsupported": continue
        v = json.loads(get(f"https://api.modrinth.com/v2/project/{h['project_id']}/version?" + urllib.parse.urlencode({"loaders": '["neoforge"]', "game_versions": '["1.21.1"]'})))
        if not v: continue
        n = len(v[0]["dependencies"]); print(h["title"], n)
        if n <= int(mc) and (not best or n > best[0]): best = (n, h["title"], v[0])
    f = next((x for x in best[2]["files"] if x["primary"]), best[2]["files"][0])
    print("使うパック:", best[1], best[2]["version_number"], best[0], f["filename"])
    p = os.path.abspath("test.mrpack"); open(p, "wb").write(get(f["url"]))
    t = time.time(); a("/pack-import", {"name": "test", "client": p, "server": ""}); time.sleep(1)
    wait("パックの取り込み", idle, 900); print("取り込みにかかった秒:", round(time.time() - t))
    s = a("/state"); print("\n".join(s["logs"][-6:])); assert s["current"] == "test"
    print("個数:", {k: len(v) for k, v in s["files"].items()}, s["settings"]); a("/perf-save", {"light": False, "tune": False, "restart": True})
    d = os.path.join(root, "servers", "test")
    if s["settings"]["memory_mb"] > 9216: a("/server-save", {**s["settings"], "memory_mb": 9216})
else:
    l = a("/forge-list", {"loader": loader}); c = next(r for r in l["list"] if r["mc"] == mc)
    a("/server-new", {"name": "test", "minecraft": mc, "loader": loader, "forge": c.get("recommended") or c["latest"], "memory_mb": 3072, "game_port": 25566, "client_memory_mb": 2048})
    a("/install"); time.sleep(1); wait("サーバーの導入", idle, 600)
    a("/perf-save", {"light": True, "tune": False, "restart": True})
    d = os.path.join(root, "servers", "test"); os.makedirs(d + "/kubejs/server_scripts"); open(d + "/kubejs/server_scripts/x.js", "w").write("// test")
a("/eula")
def start(what):
    t = time.time()
    for _ in range(12):
        a("/start", {"force": True}); time.sleep(3)
        while True:
            s = a("/state")
            if not s["running"] and not s["busy"]: break
            if s["status"]["state"] == "running": print("OK", what, "起動の秒:", round(time.time() - t), flush=True); return
            if time.time() - t > 900: print("時間切れ", s["status"], s["logs"][-20:]); os._exit(1)
            time.sleep(2)
        mv = [x for c in (s["report"] or {"causes": []})["causes"] for x in c.get("move", [])]
        print("起動できません:", [(c["title"], c["detail"][:300]) for c in (s["report"] or {"causes": []})["causes"]])
        if not mv and PACK: # 移したModを前提にしていたMod（管理者が原因の表示を見て移すのと同じ操作）
            mv = [m for c in s["report"]["causes"] for m in re.findall(r"（([^（）]+\.jar)）", c["detail"]) if c["title"].startswith("前提Modが入っていません")]
        if not mv: print("\n".join(map(str, s["logs"][-60:]))); os._exit(1)
        for x in set(mv): print("画面だけのModへ移す:", x); a("/move", {"from": "mods", "name": x})
    os._exit(1)
def loadnow():
    v = a("/state")["load"]; return v and (v["mspt"] or v["cpu"] >= 0 and "遅れ" in v["title"]) and v, v
def show(v): return {k: v[k] for k in v if k != "points"}
start("サーバーの起動")

HOG = "import time,sys\nN=int(sys.argv[1])<<20\nb=bytearray(b'CraftLink!'*N)\nprint('ok',flush=True)\nimport sys\nsys.stdin.readline()\nassert b.count(b'CraftLink!')==N\nprint('same',flush=True)"
def mon():
    for _ in range(4): v = a("/monitor"); time.sleep(2)
    return a("/monitor")
v = mon(); print("状況:", json.dumps({k: v[k] for k in v if k != "points"}, ensure_ascii=False), len(v["points"]))
assert v["cpu"] >= 0 and v["ram_mb"] > 4000 and 0 < v["free_mb"] < v["ram_mb"] and v["disk_free_mb"] > 0 and v["net_kb"] >= 0, v
assert any("サーバー" in x["name"] for x in v["apps"]), v["apps"]
burn = [subprocess.Popen([sys.executable, "-c", "import time\nt=time.time()\nwhile time.time()-t<14: pass"]) for _ in range(os.cpu_count())]
v = mon(); print("CPUをいっぱいに使ったとき:", v["cpu"], v["title"]); assert v["cpu"] > 80
for x in burn: x.wait()
n = threading.Thread(target=lambda: urllib.request.urlopen("https://github.com/mmmmmmmmmm08/craftlink-Invite-pages/raw/main/CraftLink.exe").read()); hi = 0; n.start()
for _ in range(6): hi = max(hi, a("/monitor")["net_kb"]); time.sleep(1)
print("ダウンロード中の通信 KB/秒:", hi)
size = max(120, (a("/monitor")["free_mb"] - 2500) // 10) if WIN else 120
hog = subprocess.Popen([sys.executable, "-c", HOG, str(size)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); hog.stdout.readline(); time.sleep(3)
if WIN:
    def mem(p): return int(subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Process -Id {p}).WorkingSet64"], capture_output=True, text=True).stdout) >> 20
    sv = re.findall(r"(\d+)", subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"name='java.exe'\" | % { $_.ProcessId }"], capture_output=True, text=True).stdout)[0]
    b, bs = mem(hog.pid), mem(sv); a("/monitor"); time.sleep(4); v = a("/monitor"); print("解放の前:", v["free_mb"], v["title"]); t9 = time.time(); r = a("/mem-free"); print("かかった秒", round(time.time() - t9, 1)); print("解放:", json.dumps(r, ensure_ascii=False)); e, es = mem(hog.pid), mem(sv)
    print("休んでいるアプリ", b, "→", e, "MB　サーバー", bs, "→", es, "MB"); 
    for _ in range(4): time.sleep(5); print("その後の空き", a("/monitor")["free_mb"])
    assert e < b / 4 and es > bs * .8 and r["after_mb"] - r["before_mb"] > 500
hog.stdin.write("\n"); hog.stdin.flush(); assert hog.stdout.readline().strip() == "same"; print("中身はそのまま")
def cpu():
    if WIN: return float(subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Process -Id {a.p.pid}).CPU"], capture_output=True, text=True).stdout)
    t = subprocess.run(["ps", "-o", "time=", "-p", str(a.p.pid)], capture_output=True, text=True).stdout.strip().split(":"); return float(t[-2]) * 60 + float(t[-1])
c0, t0 = cpu(), time.time()
while time.time() - t0 < 30: a("/monitor"); time.sleep(2)
print("測っている間の CraftLink のCPU（1コアに対する%）:", round(100 * (cpu() - c0) / (time.time() - t0), 1))
assert a("/state")["running"]; a("/stop"); wait("停止", lambda: ((lambda x: (not x["running"], 0))(a("/state"))), 120); a("/quit"); time.sleep(2); print("すべてOK"); os._exit(0)
