# 別々の場所のPCどうしを、本物のインターネットでつなぐ試験。 wan.py host|join 部品 合言葉
import hashlib,json,os,socket,subprocess as sp,sys,threading,time,tempfile
role,exe,seed=sys.argv[1:4]; h=lambda s:hashlib.sha256((seed+s).encode()).hexdigest()
tok=h("token")[:32]; d=tempfile.mkdtemp(); allow=os.path.join(d,"a.json"); t0=time.time(); ev=[]
def start(c,keep=True):
    p=sp.Popen([exe],stdin=sp.PIPE,stdout=sp.PIPE,text=True,encoding="utf-8"); p.stdin.write(json.dumps(c)+"\n"); p.stdin.flush()
    if not keep:
        j=json.loads(p.stdout.readline()); p.stdin.close(); return j
    def rd():
        for l in p.stdout:
            j=json.loads(l); ev.append((time.time()-t0,j)); 
            if j["event"]!="link": print(round(ev[-1][0],1),{k:(v if k not in("addr","addrs","id","device") else "…") for k,v in j.items()},flush=True)
    threading.Thread(target=rd,daemon=True).start(); return p
def find(e,t,f=lambda j:True):
    end=time.time()+t
    while time.time()<end:
        for x in ev:
            if x[1]["event"]==e and f(x[1]): return x
        time.sleep(.05)
if role=="host":
    s=socket.create_server(("127.0.0.1",25565))
    def echo(c):
        c.setsockopt(6,1,1)
        while b:=c.recv(65536): c.sendall(b)
    def run():
        while 1: threading.Thread(target=echo,args=(s.accept()[0],),daemon=True).start()
    threading.Thread(target=run,daemon=True).start()
    json.dump({"tokens":[{"token":tok}],"friends":[],"game":25565,"dist":25565,"udp":[],"relay":False},open(allow,"w"))
    start({"mode":"host","key":h("host"),"allow":allow,"port":30123}); print("host online",bool(find("online",60)))
    print("回線",find("nat",40)); end=find("unlink",900,lambda j:time.time()-t0>0 and os.path.exists(allow)); time.sleep(75); sys.exit(0)
me=start({"mode":"host","local":True,"key":h("host"),"allow":allow},False)["id"]
for i in range(40):
    ev.clear(); t0=time.time(); p=start({"mode":"join","key":h("join"),"id":me,"token":tok,"game":25599})
    if find("ready",45): break
    p.kill(); time.sleep(8)
r=find("ready",1); print("つながった",r and round(r[0],1)); q=find("route",40,lambda j:j["state"]=="direct"); print("直接まで",q and round(q[0],1),"秒")
if not q: sys.exit(1)
s=socket.create_connection(("127.0.0.1",25599)); s.setsockopt(6,1,1); s.settimeout(40); l=[]
for i in range(200):
    a=time.perf_counter(); s.sendall(b"x"*100); s.recv(999); l.append((time.perf_counter()-a)*1e3); time.sleep(.02)
l.sort(); print("遅延 中央 %.1fms 99%% %.1fms"%(l[100],l[198])); n=32<<20; a=time.perf_counter()
threading.Thread(target=lambda:s.sendall(b"z"*n),daemon=True).start(); m=0
while m<n: m+=len(s.recv(1<<20))
print("往復の速さ %.0fMbps"%(n*8/1e6/(time.perf_counter()-a))); print("link",[x[1] for x in ev if x[1]["event"]=="link"][-1].get("rtt")); print("すべてOK wan"); os._exit(0)
