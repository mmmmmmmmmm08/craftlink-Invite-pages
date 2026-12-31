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
os.environ["JAVA_TOOL_OPTIONS"] = "-Xlog:gc:file=" + os.path.abspath("gc-%p.log").replace("\\", "/") if mc != "1.16.5" else ""
if WIN: os.environ["JAVA_TOOL_OPTIONS"] = "-Xlog:gc:file=gc-%p.log"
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

root_c = "neoforge" if loader == "neoforge" and mc != "1.20.1" else "forge"
def c(x, w=2):
    n = len(a("/state")["logs"]); a("/command", {"cmd": x}); time.sleep(w); print(">>", x); print("\n".join(a("/state")["logs"][-28:]) if w > 2 else "\n".join(a("/state")["logs"][-6:]))
c("forceload add 0 0 31 31")
for x in range(1, 9): a("/command", {"cmd": f"setblock {x} 120 1 hopper"}); a("/command", {"cmd": f"setblock {x} 122 1 furnace"}); a("/command", {"cmd": f"summon cow {x} 124 3"})
time.sleep(3)
c(root_c + " tps", 4); c(root_c + " track start be 20", 1); time.sleep(22); c(root_c + " track be", 4); c(root_c + " track start te 5", 6); c(root_c + " track te", 4)
c(root_c + " track start entity 20", 1); time.sleep(22); c(root_c + " track entity", 4); c(root_c + " entity list", 4)
time.sleep(16); r = a("/heavy"); print("原因調べ:", json.dumps(r, ensure_ascii=False)); print(json.dumps(a("/state")["load"], ensure_ascii=False)[:900])
a("/stop"); time.sleep(8); os._exit(0)
