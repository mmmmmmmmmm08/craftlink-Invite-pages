# cloudflared と通信部品の間に入って、やり取りを記録する。 nearcap.py 部品 cloudflared
import subprocess as sp,json,sys,tempfile,time,secrets,socket,threading,re
exe,cf=sys.argv[1:3]; d=tempfile.mkdtemp(); tok=secrets.token_hex(16); json.dump({"tokens":[{"token":tok}],"friends":[],"game":9,"dist":9,"udp":[],"near":True},open(d+"/a.json","w"))
hide=lambda b: re.sub(rb"\d+\.\d+\.\d+\.\d+",b"(ip)",b)
def st(c):
    p=sp.Popen([exe],stdin=sp.PIPE,stdout=sp.PIPE,text=True,encoding="utf-8"); p.stdin.write(json.dumps(c)+"\n"); p.stdin.flush(); return p
h=st({"mode":"host","local":True,"key":"11"*32,"allow":d+"/a.json"}); r=json.loads(h.stdout.readline())
j=st({"mode":"join","local":True,"only_near":True,"key":"22"*32,"id":r["id"],"direct":r["addrs"],"token":tok,"game":0})
def show(p,w):
    for l in p.stdout:
        e=json.loads(l)
        if e["event"] in("route","near-error"): print(w,e,flush=True)
threading.Thread(target=show,args=(j,"友達"),daemon=True).start()
while 1:
    e=json.loads(h.stdout.readline())
    if e["event"]=="near-want": break
port=e["port"]; print("番号",port,flush=True)
def raw(tag):
    s=socket.create_connection(("127.0.0.1",port)); s.settimeout(3); s.sendall(b"GET / HTTP/1.1\r\nHost: a\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-Websocket-Version: 13\r\nSec-Websocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n\r\n")
    try: print(tag,s.recv(300),flush=True)
    except Exception as x: print(tag,repr(x),flush=True)
raw("直接1"); raw("直接2")
l=socket.create_server(("127.0.0.1",0))
def pump(a,b,w):
    n=0
    while 1:
        try: x=a.recv(65536)
        except Exception as e: print(w,repr(e),flush=True); x=b""
        if n<4: print(w,len(x),hide(x[:700]),flush=True)
        n+=1
        if not x:
            try: b.shutdown(1)
            except OSError: pass
            return
        b.sendall(x)
def run():
    while 1:
        c,_=l.accept(); s=socket.create_connection(("127.0.0.1",port))
        threading.Thread(target=pump,args=(c,s,"→"),daemon=True).start(); threading.Thread(target=pump,args=(s,c,"←"),daemon=True).start()
threading.Thread(target=run,daemon=True).start(); open("n.yml","w").write("no-autoupdate: true\n")
p=sp.Popen([cf,"tunnel","--config","n.yml","--no-autoupdate","--url",f"http://127.0.0.1:{l.getsockname()[1]}"],stderr=sp.PIPE,text=True,encoding="utf-8"); u=None
def rd():
    global u
    for x in p.stderr:
        if " ERR " in x: print(hide(x.encode())[:300],flush=True)
        m=re.search(r"https://([a-z0-9-]+)\.trycloudflare\.com",x)
        if m and m[1]!="api": u=m[0]
        if "Registered" in x: h.stdin.write(json.dumps({"cmd":"near","url":u})+"\n"); h.stdin.flush(); print("登録",flush=True)
threading.Thread(target=rd,daemon=True).start(); time.sleep(28); raw("直接3"); p.kill(); h.kill(); j.kill()
