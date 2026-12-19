"""Observe Android installer vs settings on the dedicated update emulator only."""
import time,sys,re,json
from pathlib import Path
from avd import guard,call,tier
if tier!='update':raise SystemExit('python focus.py observe update')
guard()
f=Path('evidence/update')/(str(time.time_ns())+'.jsonl')
f.parent.mkdir(exist_ok=True,parents=True)
print(f,flush=True)
end=time.monotonic()+180
last=None
while time.monotonic()<end:
 s=call('shell','dumpsys','window','windows',timeout=10)
 m=re.search(r'mCurrentFocus=.*? ([\w.]+)/([\w.$]+)',s)
 if m is None:
  s=call('shell','dumpsys','activity','activities',timeout=10)
  m=re.search(r'(?:topResumedActivity|mResumedActivity).*? ([\w.]+)/([\w.$]+)',s)
 pkg,activity=m.groups() if m else ('unknown','')
 kind='settings' if pkg=='com.android.settings' else 'installer-candidate' if pkg in ('com.android.packageinstaller','com.google.android.packageinstaller') else 'other'
 if last!=(pkg,activity):
  last=(pkg,activity)
  line=json.dumps([time.time(),kind,pkg,activity])
  with f.open('a',encoding='utf8') as out:print(line,file=out)
  print(line,flush=True)
 time.sleep(.35)
