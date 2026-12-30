import os, re, shutil, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8"); exe = os.path.abspath(sys.argv[1]); want = sys.argv[2]
real = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"; assert os.path.exists(real)
fake = os.path.abspath("fake"); os.makedirs(fake + r"\Microsoft\Edge\Application", exist_ok=True); shutil.copy("test/stub.exe", fake + r"\Microsoft\Edge\Application\msedge.exe")
mark = os.path.abspath("mark"); p = subprocess.Popen([exe], cwd=os.path.dirname(exe), env={**os.environ, "ProgramFiles(x86)": fake, "STUB_MARK": mark, "REAL_EDGE": real}); t = time.time(); ok = False
while time.time() - t < 30 and not ok:
    o = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process msedge -ErrorAction SilentlyContinue | % { $_.MainWindowTitle }"], capture_output=True).stdout.decode("utf-8", "replace"); ok = "CraftLink" in o; time.sleep(.5)
assert os.path.exists(mark); print(sys.argv[1], "窓が出た %.0f秒" % (time.time() - t) if ok else "窓が出ないまま", flush=True); assert ok == (want == "yes"); print("OK 復帰の試験", want, flush=True); os._exit(0)
