# 窓を閉じた直後に新しいアプリを開いても、画面が出るか（更新のときと同じ動き）を繰り返し試す
import os, re, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8"); exe = os.path.abspath(sys.argv[1]); N = 9
def ps():
    t = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | % { \"$($_.ProcessId) $($_.CommandLine)\" }"], capture_output=True).stdout.decode("utf-8", "replace")
    return {m[1]: int(m[0]) for m in re.findall(r"^(\d+) .*?--app=(http://127\.0\.0\.1:\d+/\?k=[0-9a-f]+)", t, re.M)}
def wait(old, sec):
    t = time.time()
    while time.time() - t < sec:
        n = {k: v for k, v in ps().items() if k not in old}
        if n: return n, time.time() - t
        time.sleep(.3)
    return {}, sec
seen = set(); p = subprocess.Popen([exe], cwd=os.path.dirname(exe)); n, t = wait(seen, 40); assert n, "最初の画面が出ない"; bad = 0; time.sleep(3)
for i in range(N):
    seen |= set(n)
    for pid in n.values(): subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
    p.kill(); p.wait(); p = subprocess.Popen([exe], cwd=os.path.dirname(exe))
    time.sleep(i % 3); n, t = wait(seen, 22)
    if n: time.sleep(2); n = {k: v for k, v in ps().items() if k not in seen}
    print(i, "出た %.1f秒" % t if n else "出ない", flush=True)
    if not n:
        bad += 1; subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], capture_output=True); p.kill(); p.wait(); time.sleep(3)
        p = subprocess.Popen([exe], cwd=os.path.dirname(exe)); n, _ = wait(seen, 30); time.sleep(2)
print("結果", sys.argv[1], "出なかった回数", bad, "/", N, flush=True); os._exit(0)
