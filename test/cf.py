# 完成したアプリを実際に動かして、サーバーの導入から友達の参加準備までを確かめる。
# 使い方: python flow.py 管理アプリ Joinアプリ ローダー Minecraftの版
import json, os, re, socket, struct, subprocess, sys, time, urllib.request, urllib.error
sys.stdout.reconfigure(encoding="utf-8")
admin = sys.argv[1]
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
        r = urllib.request.Request(re.sub(r"/\?.*", "", s.u) + p, json.dumps(b).encode(), {"X-Token": s.t})
        try: return json.load(urllib.request.urlopen(r, timeout=120))
        except ConnectionResetError: return None  # 処理は済んでいる（本文を読まずに閉じるため、試験の道具だけで起きる）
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


import glob, pathlib
UA={"User-Agent":"CraftLink-test"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
def mod(slug,name,host):
    v=json.loads(get(f'https://api.modrinth.com/v2/project/{slug}/version?loaders=%5B%22forge%22%5D&game_versions=%5B%221.20.1%22%5D'))[0]
    p=os.path.join(os.path.expanduser("~"),"Downloads",name); open(p+".tmp","wb").write(get(v["files"][0]["url"]))
    if host: open(p+".tmp:Zone.Identifier","w").write("[ZoneTransfer]\r\nZoneId=3\r\nReferrerUrl=https://www.curseforge.com/\r\nHostUrl="+host+"\r\n")
    os.rename(p+".tmp",p); print("保存:",name,v["files"][0]["filename"],flush=True)
def site():
    t=subprocess.run(["powershell","-NoProfile","-Command","Get-CimInstance Win32_Process | % { $_.CommandLine }"],capture_output=True).stdout.decode("utf-8","replace")
    return [l for l in t.splitlines() if "--app=https://www.curseforge.com" in l]
a=App(admin); print("版:",a("/update-state")["version"])
a("/server-new",{"name":"test","minecraft":"1.20.1","loader":"","forge":"47.3.0","memory_mb":2048,"game_port":25566}); a("/server-use",{"name":"test"}); a("/agree")
print("開き方:",a("/curse-site",{"query":"レシピ"})); time.sleep(6); s=site(); print("窓:",len(s),s[0][:260] if s else "")
assert s
root=os.path.join(os.path.dirname(os.path.abspath(admin)),"サーバーデータ")
def files(d): return sorted(os.path.basename(x) for x in glob.glob(os.path.join(glob.escape(root),"**",d,"*.jar"),recursive=True) if "server"+os.sep not in x[len(root)+20:])
cdn="https://mediafilez.forgecdn.net/files/1/2/x.jar"
mod("supplementaries","supp.jar",cdn); mod("embeddium","emb.jar",cdn); mod("jei","jei.jar","https://forgecdn.net.example.com/x.jar")
def done():
    s=a("/curse-state"); return len(s["adds"])>=2 and s, s
s=wait("自動で追加",done,90); print(json.dumps(s,ensure_ascii=False)); print("A",files("mods")); print("B",files("client-mods"))
r=next(x for x in s["adds"] if x["name"]=="supp.jar"); assert "moonlight" in r["deps"] and not r["missing"]
assert "supp.jar" in files("mods") and "emb.jar" in files("client-mods") and "jei.jar" not in files("mods")
a("/curse-add",{"name":"jei.jar"}); assert "jei.jar" in files("mods")
a("/curse-undo",{"id":r["id"]}); print("取り消し後 A",files("mods"),"B",files("client-mods")); assert files("mods")==["jei.jar"] and files("client-mods")==["emb.jar"]
time.sleep(5); assert files("mods")==["jei.jar"]
try: a("/quit")
except Exception as e: print(e)
time.sleep(4); print("終了後の窓:",len(site())); assert not site()
print("全部OK")
