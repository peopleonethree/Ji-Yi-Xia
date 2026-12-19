from pathlib import Path
import subprocess as sp,time,sys
root=Path(__file__).resolve().parent
rev=['D:/MovedData/AndroidSdk/platform-tools/adb.exe','-s','emulator-5606','reverse']
sp.run([sys.executable,root/'source.py','same'],check=True)
if 'tcp:18737' in sp.check_output(rev+['--list']).decode():raise SystemExit('port in use')
server=sp.Popen([sys.executable,root/'source.py','serve','update'])
try:
 for i in range(45):
  if server.poll() is not None:raise SystemExit('source failed')
  if 'tcp:18737' in sp.check_output(rev+['--list']).decode():break
  time.sleep(1)
 else:raise SystemExit('no reverse')
 for scene in (sys.argv[1:] or ['same','fallback','older']):
  sp.run([sys.executable,root/'source.py',scene],check=True)
  sp.run(['node',root/'data.cjs','watch','update'],check=True,timeout=140)
finally:
 if server.poll() is None:
  server.terminate();server.wait();sp.run(rev+['--remove','tcp:18737'])
 sp.run([sys.executable,root/'source.py','same'])
