"""Read-only, isolated AVD only. Collect exit reasons even when WebView is gone."""
import sys,subprocess as sp,time,json,re
from pathlib import Path
from avd import guard,call,serial,tier,root
guard()
pkg='com.todaytodo.lab'
out=Path('evidence')/tier/str(time.time_ns())
out.mkdir(parents=True)
def read(*args):
 try:return call(*args,timeout=12)
 except sp.SubprocessError as e:return 'unavailable '+type(e).__name__
def save(name,body):
 (out/name).write_text(body,encoding='utf8')
save('state.txt',serial+'\n'+read('shell','pidof',pkg)+'\n'+read('shell','dumpsys','meminfo','--local',pkg))
save('exit.txt',read('shell','dumpsys','activity','exit-info',pkg))
save('webview.txt',read('shell','dumpsys','webviewupdate'))
log=read('logcat','-b','crash','-b','system','-b','events','-d','-t','3500')
save('events.log','\n'.join(line for line in log.splitlines() if re.search(r'com\.todaytodo\.lab|trichrome|webview|lmkd|lowmemory|Fatal signal|SIGSEGV|SIGTRAP|FontsProvider|ANR in',line,re.I)))
if tier!='update':
 try:
  r=sp.run(['node',root/'data.cjs','timing',tier],timeout=25,capture_output=True)
  save('timing.txt',r.stdout.decode('utf8','replace') if not r.returncode else 'CDP unavailable')
 except sp.TimeoutExpired:save('timing.txt','CDP timeout')
print(out)
