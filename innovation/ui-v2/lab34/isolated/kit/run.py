from pathlib import Path
import subprocess as sp,sys,csv,hashlib,collections,os,shutil
root=Path(__file__).resolve().parent
os.chdir(root)
def run(*a):sp.run(a,check=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def validate():
 for line in Path('SHA256SUMS.txt').read_text('utf8').splitlines():
  h,n=line.split('  ',1)
  if sha(Path(n))!=h:raise ValueError(n)
def progress():
 data=list(csv.DictReader(Path('151项执行记录.csv').open(encoding='utf-8-sig')))
 assert len(data)==151 and len(set(r['用例编号'] for r in data))==151
 for r in data:
  key=r['本轮结果']
  if key not in ('通过','失败','受阻','未测'):raise ValueError(r['用例编号'])
  if key!='未测' and not all(r[k].strip() for k in ['构建及设备','时间','实际表现','证据路径']):print('缺证据',r['用例编号'])
  if key in ['受阻','失败'] and not r['问题或剩余条件'].strip():print('缺原因',r['用例编号'])
 print(collections.Counter(r['本轮结果'] for r in data))
if __name__=='__main__':
 args=sys.argv[1:] or ['check']
 if args==['check']:
  validate();progress()
  for file in ['G:/About/output/lab33-isolated/sdk/system-images/android-34/google_apis/x86_64/system.img','D:/MovedData/AndroidSdk/emulator/emulator.exe','D:/MovedData/AndroidSdk/platform-tools/adb.exe']:
   if not Path(file).is_file():raise FileNotFoundError(file)
  for exe in ('pwsh','node'):
   if not shutil.which(exe):raise FileNotFoundError(exe)
  print('OK')
 elif args==['init']:
  validate();run(sys.executable,'recover.py')
 elif args==['progress']:progress()
 elif args==['browser']:
  exe=Path(os.environ['LOCALAPPDATA'])/'ms-playwright/chromium-1247/chrome-win64/chrome.exe'
  if not exe.exists():raise FileNotFoundError(exe)
  os.environ['CHROME_EXE']=str(exe)
  run('node','browser/tools/test-voice-archive-ui.mjs')
 elif len(args)==2 and args[0]=='start':
  tier=args[1]
  assert tier in ('small','medium','large','fresh','media','update')
  run('pwsh','-NoProfile','-File',str(root/'start.ps1'),tier)
  run(sys.executable,'avd.py','status',tier)
 elif args==['materials']:
  sys.argv=['avd.py','status','media']
  import avd
  avd.guard()
  for f in Path('素材').iterdir():
   if f.is_file():print(avd.call('push',str(f),'/sdcard/Download/'+f.name))
 else:raise SystemExit('check | init | progress | browser | start TIER | materials')
