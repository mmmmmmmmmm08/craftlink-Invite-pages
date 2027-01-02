# 完成したアプリを実際に動かして、サーバーの導入から友達の参加準備までを確かめる。
# 使い方: python t17.py 管理アプリ Joinアプリ ローダー Minecraftの版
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


import zipfile
root = os.path.join(os.path.dirname(os.path.abspath(admin)), "ServerData") if WIN else os.path.expanduser("~/CraftLink/サーバーデータ")
a = App(admin); print("版:", a("/update-state")["version"]); a("/agree")
def idle():
    s = a("/state"); return (not s["busy"] and s), s["logs"][-15:]
def ready():
    s = a("/state")
    if not s["running"] and not s["busy"]:
        print("起動できません", "\n".join(map(str, s["logs"][-60:])), json.dumps(s["report"], ensure_ascii=False)[:2500]); os._exit(1)
    return s["status"]["state"] == "running", [s["status"], s["logs"][-25:]]

def errs(): return [x for x in a("/state")["logs"] if x.startswith("エラー")]
def job(what, p, b={}, sec=300):
    a(p, b); time.sleep(1); wait(what, idle, sec); e = errs()
    if e: print("失敗:", what, e); os._exit(1)
def ls(k): return a("/state")["files"][k]
l = a("/forge-list", {"loader": loader}); c = next(r for r in l["list"] if r["mc"] == mc)
for ld in ("", "neoforge", "fabric", "quilt"):
    for m in ("1.20.1", "1.21.1"): x = a("/loader-versions", {"loader": ld, "mc": m})["list"]; print("全バージョン:", ld or "forge", m, len(x), x[:3], x[-2:]); assert len(x) > 5
x = a("/loader-versions", {"loader": loader, "mc": mc})["list"]; assert c["latest"] in x and (not c.get("recommended") or c["recommended"] in x), (c, x)
old = [v for v in x if v not in (c["latest"], c.get("recommended")) and "-" not in v][0]; print("推奨でも最新でもない版で試す:", old, c)
a("/server-new", {"name": "test", "minecraft": mc, "loader": loader, "forge": old, "memory_mb": 3072, "game_port": 25566, "client_memory_mb": 2048})
job("サーバーの導入", "/install", {}, 600); print("使う版:", a("/state")["settings"]["forge"]); a("/eula")
print("名前の変更:", a("/server-rename", {"name": "test", "to": "みんなの冒険"}), a("/state")["current"]); assert a("/state")["current"] == "みんなの冒険"
d = os.path.join(root, "servers", "みんなの冒険"); assert os.path.isdir(d) and not os.path.exists(os.path.join(root, "servers", "test"))
for m in ("waystones", "appleskin"): job("Modの追加 " + m, "/mod-add", {"ID": m})
job("前提Mod", "/mod-add-missing"); print("Mod:", ls("mods"), ls("client-mods"))
b0 = ls("client-mods")
job("シェーダーON", "/shader-mods", {"on": True}); s = a("/state"); print("シェーダー:", s["shader_mods"], ls("client-mods")); assert s["shader_mods"]["on"]
job("シェーダーOFF", "/shader-mods", {"on": False}); assert ls("client-mods") == b0, ls("client-mods")
job("シェーダーON", "/shader-mods", {"on": True})
r = a("/check"); print("確認:", json.dumps(r, ensure_ascii=False)[:1500])
for x in r:
    if x.get("fix") == "move": job("おすすめどおり移す", "/move", {"from": x["from"], "name": x["arg"]})
r = a("/check"); print("確認2:", r); assert not [x for x in r if x["level"] == "ng"]
job("日本語化ON", "/ja", {"on": True}); print(a("/state")["ja"])
def tr():
    j = a("/state")["ja"]; return not j["busy"] or "つながりません" in j["text"], j
t0 = time.time(); wait("翻訳", tr, 600); print("翻訳の秒:", round(time.time() - t0), a("/state")["ja"]); print([x for x in a("/state")["logs"] if "翻訳" in x or "訳" in x]); assert a("/state")["ja"]["text"].startswith("✔"), a("/state")["ja"]
def pack(p):
    z = zipfile.ZipFile(p); n = {x.split("/")[1]: json.loads(z.read(x)) for x in z.namelist() if x.endswith("ja_jp.json")}
    print(z.read("pack.mcmeta").decode()); print({k: (len(v), list(v.items())[:40]) for k, v in n.items()}); return sum(map(len, n.values()))
print("訳の数:", pack(os.path.join(d, "resourcepacks", "CraftLink-ja.zip")))
def start():
    a("/start", {"force": False}); time.sleep(3); wait("起動", ready, 900)
start()
link = a("/invite-new", {"name": "CI", "days": 1, "max": 1, "keep": True}); link = link if isinstance(link, str) else link.get("link") or link.get("app")
j = App(join); j("/agree"); s = j("/add", {"link": link}); j("/play", {"server": s["added"]})
def done():
    s = j("/status")
    if s["error"]:
        print("Joinのエラー:", s["error"])
        for f in __import__("glob").glob(os.path.join(os.environ.get("APPDATA", os.path.expanduser("~/Library/Application Support")), "mcsync-launcher", "forge-install.log")): print(open(f, encoding="utf-8", errors="replace").read()[-6000:])
        os._exit(1)
    return "準備できました" in s["message"] and s, s
wait("友達側の準備", done, 900)
conf = os.environ["APPDATA"] if WIN else os.path.expanduser("~/Library/Application Support")
g = json.load(open(os.path.join(conf, "minecraft" if MAC else ".minecraft", "launcher_profiles.json"), encoding="utf-8"))["profiles"]["mcsync"]["gameDir"]
o = open(os.path.join(g, "options.txt"), encoding="utf-8").read(); print("友達のoptions.txt:", o); assert "lang:ja_jp" in o and "file/CraftLink-ja.zip" in o
fm = os.listdir(os.path.join(g, "mods")); print("友達のMod:", fm); assert all(x in fm for x in ls("client-mods")) and os.path.exists(os.path.join(g, "resourcepacks", "CraftLink-ja.zip"))
j("/quit")
print("アラート（重くないので出ない）:", a("/state")["load"] and a("/state")["load"]["alert"])
a("/restart"); wait("再起動で一度止まる", lambda: (lambda x: (not x["running"] or x["status"]["state"] != "running", x["status"]))(a("/state")), 120)
wait("保存して再起動", lambda: (lambda x: (x["status"]["state"] == "running" and not x["busy"], [x["status"], x["logs"][-10:]]))(a("/state")), 600)
a("/stop"); wait("停止", lambda: (lambda x: (not x["running"], x["logs"][-5:]))(a("/state")), 180)
def quiet(what, p, b):
    try: a(p, b)
    except SystemExit as e: print("できない", what, e); return
    time.sleep(1); wait(what, idle, 300)
for m in ("mouse-tweaks", "not-enough-animations", "entityculling", "controlling", "better-third-person", "ambientsounds") + (("create", "modernfix", "supplementaries", "immediatelyfast", "citadel", "alexs-mobs", "quark", "jei", "xaeros-minimap", "journeymap") if mc == "1.20.1" else ()): quiet("画面専用Mod " + m, "/mod-add", {"ID": m})
quiet("前提Mod", "/mod-add-missing", {})
for n in ls("client-mods"): a("/move", {"from": "client-mods", "name": n})
print("Aへ移した:", ls("mods")); print("チェック:", json.dumps(a("/check"), ensure_ascii=False)[:5000])
put, bad = ls("client-mods"), []
allc = [n for n in ls("mods")]
for n in range(7):
    a("/start", {"force": True}); time.sleep(3)
    wait("起動か失敗", lambda: (lambda x: (x["status"]["state"] == "running" or not x["running"] and not x["busy"], x["logs"][-5:]))(a("/state")), 400); time.sleep(20); s = a("/state")
    g = s["logs"]; g = g[max([i for i, x in enumerate(g) if "ModLauncher running" in x or "Loading Minecraft" in x] or [0]):]
    L = [x for x in g if "invalid dist" in x or "environment type SERVER" in x or "lwjgl" in x]; print("状態:", s["status"]["state"], "目印の行:", len(L), L[:4]); print("お知らせ:", s["notices"], json.dumps(s["screen"], ensure_ascii=False))
    if s["running"]:
        for i, x in enumerate(g):
            if "invalid dist" in x: print("前後", *g[max(0, i - 2):i + 6], sep="\n  ")
        if L: assert s["screen"] and (s["screen"]["items"] or s["screen"]["level"] == "ok")
        assert not [x for x in s["notices"] or [] if "画面専用" in x]; break
    cs = s["report"]["causes"]; print("原因:", json.dumps(cs, ensure_ascii=False)[:2500])
    mv = [x["file"] for c in cs for x in c.get("files") or []][:1]; print("外すMod:", mv)
    if not mv:
        k = [i for i, x in enumerate(s["logs"]) if "xception" in x]; print("名前なし", *s["logs"][max(0, (k or [0])[0] - 15):][:90], sep="\n"); break
    bad += mv
    for f in ls("client-mods"): # 前の構成に自動で戻っているので、原因のMod以外をもう一度 A へ
        if f not in bad: a("/move", {"from": "client-mods", "name": f})
    for f in bad:
        if f in ls("mods"): a("/move", {"from": "mods", "name": f})
if a("/state")["running"]: a("/stop"); wait("停止", lambda: (lambda x: (not x["running"], x["logs"][-5:]))(a("/state")), 180)
print("チェック2:", json.dumps(a("/check"), ensure_ascii=False)[:4000])
a("/quit"); time.sleep(3); print("すべてOK", loader or "forge", mc); os._exit(0)
