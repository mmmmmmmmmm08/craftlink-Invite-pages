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
v = wait("重さの表示", loadnow, 60); time.sleep(17); v = a("/state")["load"]; print("重さ:", json.dumps(show(v), ensure_ascii=False))
assert v["mem_mb"] > 300 and v["cpu"] >= 0, v
log = "\n".join(a("/state")["logs"]); assert "ms/tick" not in log and "Mean tick" not in log, log

if not PACK and loader in ("", "neoforge"): # 装置とモブを置いてから調べる
    a("/command", {"cmd": "forceload add 0 0 31 31"})
    for x in range(1, 9): a("/command", {"cmd": f"setblock {x} 120 1 hopper"}); a("/command", {"cmd": f"summon cow {x} 124 3"})
r = a("/heavy")
if not PACK and loader in ("", "neoforge"):
    assert (r["blocks"] or mc == "1.20.1" and "装置の時間は調べられません" in r["advice"][-1]) and r["mobs"] and r["dims"] and all(x["ms"] < 5 and "X:" in x["where"] for x in r["blocks"] + r["mobs"]), r
    a("/command", {"cmd": "forceload remove 0 0 31 31"}); print("原因調べ:", json.dumps(r, ensure_ascii=False)[:2500])
def regions(): return sum(os.path.getsize(x) for x in glob.glob(d + "/server/world/region/*.mca"))
def gen(sec):
    a("/command", {"cmd": "save-all flush"}); time.sleep(5); b, n0 = regions(), a("/state")["pregen"]["pct"]
    a("/pregen-start", {"radius": 500}); t = time.time(); vs = []
    while time.time() - t < sec:
        time.sleep(5); s = a("/state")
        if s["load"]: vs.append(s["load"]["mspt"])
        if not s["pregen"]["on"]: break
    a("/pregen-stop"); time.sleep(6); g = json.load(open(d + "/pregen.json"))
    a("/command", {"cmd": "save-all flush"}); time.sleep(5)
    print("地形:", {k: g[k] for k in ("done", "total", "x", "z")}, "秒", round(time.time() - t), "地形ファイル", b >> 10, "→", regions() >> 10, "KB")
    return g
g = gen(60); assert g["done"] > 5, a("/state")["logs"][-20:]
a("/command", {"cmd": "forceload query"}); time.sleep(3); q = [x for x in a("/state")["logs"] if "orce" in x][-1:]; print("残り:", q)
def javas():
    if WIN: return re.findall(r"(\d+)", subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"name='java.exe' or name='javaw.exe'\" | % { $_.ProcessId }"], capture_output=True, text=True).stdout)
    return subprocess.run(["pgrep", "-f", "nogui"], capture_output=True, text=True).stdout.split()
old = javas(); print("java:", old); assert old
for p in old: subprocess.run(["taskkill", "/F", "/PID", p] if WIN else ["kill", "-9", p], capture_output=True)
def again():
    s = a("/state"); n = javas(); return s["status"]["state"] == "running" and n and n != old, [s["status"], s["logs"][-8:]]
wait("落ちたあとの自動の再起動", again, 600); print("お知らせ:", a("/state")["notices"])
def gc(tag):
    fs = max(glob.glob("**/gc-*.log*", recursive=True) + glob.glob(d + "/server/gc-*.log*"), key=os.path.getmtime, default=None)
    if not fs: return print("GCの記録なし")
    p = [float(x) for x in re.findall(r"Pause [^\n]*? ([\d.]+)ms", open(fs, errors="replace").read())]
    p.sort(); print("GC", tag, "回数", len(p), "合計ms", round(sum(p)), "最長", p[-1:], "95%", p[int(len(p) * .95):][:1])
def stop(): a("/stop"); wait("停止", lambda: ((lambda x: (not x["running"], x["logs"][-5:]))(a("/state"))), 180)
if PACK: # 軽量モードなし・ありで、同じ量の地形を作って比べる
    for light in (False, True):
        stop(); a("/perf-save", {"light": light, "tune": False, "restart": False}); os.remove(d + "/pregen.json")
        a("/world-new", {"name": "w" + str(int(light)), "seed": "12345", "type": "normal", "structures": "true"}); time.sleep(1); start("起動 軽量モード=" + str(light))
        time.sleep(20); a("/pregen-start", {"radius": 500}); t = time.time()
        while a("/state")["pregen"]["on"] and time.time() - t < 240: time.sleep(2)
        s = a("/state"); print("軽量モード", light, "秒", round(time.time() - t), "進み", s["pregen"]["text"], "重さ", json.dumps(show(s["load"]), ensure_ascii=False)); gc(str(light)); a("/pregen-stop")
link = a("/invite-new", {"name": "CI", "days": 1, "max": 1, "keep": True}); link = link if isinstance(link, str) else link.get("link") or link.get("app")
j = App(join); j("/agree"); s = j("/add", {"link": link}); t = time.time(); j("/play", {"server": s["added"]})
def done():
    s = j("/status")
    if s["error"]: print("Joinのエラー:", s["error"]); os._exit(1)
    return "準備できました" in s["message"] and s, s
wait("友達側の準備", done, 900); print("友達の準備の秒:", round(time.time() - t))
conf = os.environ["APPDATA"] if WIN else os.path.expanduser("~/Library/Application Support")
prof = json.load(open(os.path.join(conf, "minecraft" if MAC else ".minecraft", "launcher_profiles.json"), encoding="utf-8"))["profiles"]["mcsync"]
print("起動構成:", prof["javaArgs"], prof["lastVersionId"]); assert "-Xmx%dM" % a("/state")["settings"]["client_memory_mb"] in prof["javaArgs"]
n = {x: sum(len(f) for _, _, f in os.walk(os.path.join(prof["gameDir"], x))) for x in ("mods", "config", "kubejs", "defaultconfigs")}; print("友達に届いた数:", n)
if not PACK: assert n["kubejs"] == 1
s = a("/state")["files"]; assert n["mods"] == len(s["mods"]) + len(s["client-mods"]), (n, len(s["mods"]), len(s["client-mods"]))
j("/quit"); stop(); print("診断レポート:", a("/diagnose")); a("/quit"); time.sleep(3); print("すべてOK", loader or "forge", mc); os._exit(0)
