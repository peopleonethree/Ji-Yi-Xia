"""Local test devices only. Never treat a retry as the first attempt."""
import json,re,subprocess as sp,sys,time,statistics as stats
from pathlib import Path
from avd import guard,call,root,tier
if tier not in ('small','medium','large'):raise SystemExit('performance tier required')
mode=sys.argv[1]
if mode not in ('groups','soak','sample'):raise SystemExit('groups | soak | sample')
if mode=='soak' and tier!='large':raise SystemExit('large only')
guard()
pkg='com.todaytodo.lab'
if 'versionName=1.0.68-lab36' not in call('shell','dumpsys','package',pkg):raise SystemExit('version')
out=root/'evidence'/tier/(mode+'-'+str(time.time_ns()))
out.mkdir(parents=True)
print(out,flush=True)
clock=time.monotonic
def ms(start):return round(1000*(clock()-start))
def save(name,obj):
 with (out/(name+'.jsonl')).open('a',encoding='utf8') as log:print(json.dumps(obj,ensure_ascii=False),file=log)
def node(action,n=1):
 run=sp.run(['node',root/'data.cjs',action,tier,str(n)],cwd=root,timeout=190,capture_output=True,encoding='utf8')
 if run.returncode:
  save('errors',dict(action=action,at=time.time(),reason=run.stderr[:350]))
  raise RuntimeError(action)
 if action=='verify':return json.loads((root/('verify-'+tier+'.json')).read_text())
 return json.loads(run.stdout)
def diagnose():
 sp.run([sys.executable,root/'diagnose.py','capture',tier],cwd=root,timeout=100,check=True)
def memory():
 def pss(proc):
  text=call('shell','dumpsys','meminfo',proc,timeout=20)
  m=re.search(r'TOTAL PSS:s*(d+)',text)
  return int(m[1]) if m else None
 ps=call('shell','ps','-A','-o','PID,NAME,ARGS')
 renderers={l.split()[0] for l in ps.splitlines() if 'sandboxed_process' in l and 'webview' in l.lower()}
 return dict(at=time.time(),appPid=call('shell','pidof',pkg),appKiB=pss(pkg),
    webviewKiB={pid:pss(pid) for pid in renderers if pid.isdigit()})
def group(index):
 guard();start=clock();diagnose()
 sample=node('round',index)
 save('before-restart',sample)
 # All diagnostics and the node process for the six steps have finished.
 guard();kill=clock();call('shell','am','force-stop',pkg);killMs=ms(kill)
 launch=clock()
 report=call('shell','am','start','-W','-n',pkg+'/com.todaytodo.app.MainActivity',timeout=80)
 waitMs=ms(launch)
 am=re.search(r'TotalTime:s*(d+)',report)
 if not am:raise RuntimeError('no Android TotalTime')
 # Connection and page start are different metrics. Retain early attach failures.
 for attempt in range(5):
  try:
   ready=node('ready');break
  except RuntimeError:
   if attempt==4:raise
   time.sleep(.4)
 readyMs=ms(launch)
 check=clock();v=node('verify');verifyMs=ms(check)
 sample.update(at=time.time(),forceStopMs=killMs,amTotalMs=int(am[1]),amWallMs=waitMs,
     ready=ready,launchToProbeMs=readyMs,attachRetries=attempt,verifyMs=verifyMs,verified=v,
     sixStepsMs=sum(sample['steps'].values()))
 diagnose();sample['wallWithToolsMs']=ms(start)
 save('groups',sample)
 print(index,sample['sixStepsMs'],readyMs,flush=True)
 return sample
try:
 node('verify')
 if mode=='groups':
  first,last=map(int,sys.argv[3:5]) if len(sys.argv)==5 else (1,20)
  if not 1<=first<=last<=20:raise ValueError('range')
  groups=[group(i) for i in range(first,last+1)]
  def summary(v):
   return dict(n=len(v),p50=stats.median(v),p95=stats.quantiles(v,n=20,method='inclusive')[-1] if len(v)>1 else None,max=max(v))
  agg={key:summary([g[key] for g in groups]) for key in ('sixStepsMs','launchToProbeMs','amTotalMs','verifyMs','wallWithToolsMs')}
  for key in groups[0]['steps']:agg[key]=summary([g['steps'][key] for g in groups])
  save('summary',agg)
 elif mode=='sample':save('memory',memory())
 else:
  node('round',1);zero=clock();cycles=0
  for point in range(25):
   if point:
    while clock()<zero+point*300-60:
     cycles+=1;save('cycles',node('round',cycles))
    time.sleep(max(0,zero+point*300-clock()))
   measurement=memory()
   measurement.update(point=point,elapsedSec=round(clock()-zero,2),cycles=cycles,verified=node('verify'))
   save('memory',measurement)
   print(point,cycles,flush=True)
  time.sleep(300);save('idle',memory());node('verify')
except BaseException as e:
 save('failure',dict(at=time.time(),kind=type(e).__name__))
 diagnose()
 raise
