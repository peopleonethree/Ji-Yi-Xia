import sys, subprocess as sp,time,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
adb='D:/MovedData/AndroidSdk/platform-tools/adb.exe'
ports=dict(small=5600,medium=5602,large=5604,update=5606,fresh=5608,media=5610)
tier=sys.argv[2]
serial='emulator-'+str(ports[tier])
def call(*cmd,timeout=240):
 return sp.check_output([adb,'-s',serial,*cmd],timeout=timeout,encoding='utf8',errors='replace',stderr=sp.STDOUT).strip()
def guard():
 if call('emu','avd','name').split()[0]!='JYX_Lab37_'+tier or call('shell','getprop','ro.kernel.qemu')!='1':raise RuntimeError('Wrong AVD')
def boot():
 for i in range(80):
  try:
   if call('shell','getprop','sys.boot_completed',timeout=6)=='1':guard();return
  except sp.SubprocessError:pass
  time.sleep(3)
 raise RuntimeError('Start the matching AVD first')
def launch():
 guard()
 call('shell','am','force-stop','com.todaytodo.lab')
 time.sleep(1)
 print(call('shell','am','start','-W','-n','com.todaytodo.lab/com.todaytodo.app.MainActivity'),flush=True)
 time.sleep(12)
 try:
  if not call('shell','pidof','com.todaytodo.lab').isdigit():raise RuntimeError('startup')
 except (RuntimeError,sp.SubprocessError):
  sp.run([sys.executable,root/'diagnose.py','capture',tier],timeout=120)
  raise
def data(action):sp.run(['node',root/'data.cjs',action,tier],check=True,timeout=900)
def install():
 guard()
 if 'package:' in call('shell','pm','list','packages','com.todaytodo.lab'):raise RuntimeError('already installed, use restart / verify')
 apk=root/('UPDATE-ONLY.apk' if tier=='update' else 'AVD-ONLY-lab37.apk')
 with apk.open('rb') as f:dig=hashlib.file_digest(f,'sha256').hexdigest()
 if dig not in (root/'apk.txt').read_text():raise RuntimeError('APK check')
 print(call('install','--no-incremental','-r',str(apk)),flush=True)
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='stop':
  guard();print(call('emu','kill'));sys.exit()
 boot()
 if mode=='status':print(serial,call('shell','pm','list','packages','com.todaytodo'))
 elif mode=='restart':launch()
 elif mode=='install':install();launch()
 elif mode in ['prepare','verify','seed'] and tier in ['small','medium','large']:
  if mode=='prepare':install();launch()
  if mode!='verify':data('seed');time.sleep(4)
  launch();data('verify')
 else:raise ValueError('status / restart / install / prepare / seed / verify / stop + tier')
