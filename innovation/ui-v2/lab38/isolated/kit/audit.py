"""Audit a single 4h trace. No device access or joining retries."""
from pathlib import Path
import sys,json,statistics
def audit(path):
 def read(name):
  return [json.loads(x) for x in (path/(name+'.jsonl')).read_text('utf8').splitlines()]
 def check(condition,reason):
  if not condition:raise ValueError(reason)
 check(not (path/'failure.jsonl').exists(),'failed run')
 rows=read('memory')
 idle,=read('idle')
 check([x['point'] for x in rows]==list(range(49)),'sampling gaps')
 for k,x in enumerate(rows):
  check(abs(x['elapsedSec']-k*300)<30,'late sample')
  if k:check(x['cycles']>rows[k-1]['cycles'],'missing workload')
 check(rows[-1]['elapsedSec']>=14400 and idle['at']-rows[-1]['at']>=299,'too short')
 for x in rows+[idle]:
  check(x['method']=='--local' and x['appPid']==rows[0]['appPid'] and len(x['webviewKiB'])==1 and x['webviewKiB'].keys()==rows[0]['webviewKiB'].keys(),'PID or mode')
  v=x['verified']
  check(v['valid'] and [v[k] for k in ('todos','notes','words','done')]==[5000,500,2500,1250],'data')
 cycles=read('cycles')
 check(len(cycles)==rows[-1]['cycles'] and all(x['round']==i+1 and set(x['steps'])=={'scroll','archive','search','selection','edit','addRemove'} for i,x in enumerate(cycles)),'cycle sequence')
 totals=[sum(x['steps'].values()) for x in cycles]
 result=dict(cycles=len(cycles),p50=statistics.median(totals),p95=statistics.quantiles(totals,n=20,method='inclusive')[-1],maximum=max(totals))
 for key in ['appKiB','webviewKiB']:
  a=[x[key] if key=='appKiB' else next(iter(x[key].values())) for x in rows+[idle]]
  check(min(a)>0,'invalid PSS')
  result[key]=dict(start=a[0],peak=max(a),end=a[-2],idle=a[-1],hourly=a[:-1:12],risk=max(a)>1.2*a[0] or a[-1]>=a[-2] or all(a[i]>a[i-1] for i in range(44,49)))
 return result
if __name__=='__main__':print(json.dumps(audit(Path(sys.argv[1])),indent=2))
