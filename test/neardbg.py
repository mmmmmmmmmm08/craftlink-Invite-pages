# 近くの中継の道を、いろいろな方法で確かめる。 neardbg.py cloudflared
import subprocess as sp,sys,re,socket,ssl,time,threading,base64,os
srv=socket.create_server(("127.0.0.1",0)); port=srv.getsockname()[1]
def run():
    while 1:
        c,_=srv.accept()
        def h(c=c):
            d=c.recv(9999); print("届いた\n",re.sub(rb"(?i)(cf-connecting-ip|x-forwarded-for|cf-ipcountry): .*",rb"\1: (hidden)",d).decode("latin1"),flush=True)
            k=re.search(rb"(?i)sec-websocket-key: (\S+)",d)
            if k:
                import hashlib; a=base64.b64encode(hashlib.sha1(k[1]+b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
                c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: "+a+b"\r\n\r\n"); time.sleep(5)
            else: c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK")
            c.close()
        threading.Thread(target=h,daemon=True).start()
threading.Thread(target=run,daemon=True).start()
open("n.yml","w").write("no-autoupdate: true\n")
p=sp.Popen([sys.argv[1],"tunnel","--config","n.yml","--no-autoupdate","--url",f"http://127.0.0.1:{port}"],stderr=sp.PIPE,text=True,encoding="utf-8"); url=None; ok=threading.Event()
def rd():
    global url
    for l in p.stderr:
        if " ERR " in l or " WRN " in l or "ersion" in l or "Registered" in l or "rotocol" in l: print(re.sub(r"\d+\.\d+\.\d+\.\d+","(ip)",l.strip())[:250],flush=True)
        m=re.search(r"https://([a-z0-9-]+\.trycloudflare\.com)",l)
        if m and not m[1].startswith("api."): url=m[1]
        if "Registered" in l: ok.set()
threading.Thread(target=rd,daemon=True).start(); ok.wait(60); t0=time.time()
for n in range(6):
    for via in ("api.trycloudflare.com",url):
        for ws in (0,1):
            try:
                s=ssl.create_default_context().wrap_socket(socket.create_connection((via,443),8),server_hostname=url); s.settimeout(8)
                s.sendall((f"GET / HTTP/1.1\r\nHost: {url}\r\n"+("Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n" if ws else "Connection: close\r\n")+"\r\n").encode())
                r=s.recv(3000).decode("latin1").split("\r\n")[0]
            except Exception as e: r=repr(e)
            print(round(time.time()-t0,1),"api" if via!=url else "本来","WS" if ws else "GET",r,flush=True)
    time.sleep(6)
p.kill()
