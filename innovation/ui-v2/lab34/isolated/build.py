from pathlib import Path
if Path.cwd().resolve()!=Path('G:/About/output/lab34-isolated').resolve():
 raise RuntimeError('Run only from the isolated output folder described in README.md')
import subprocess as sp,re,sys,zipfile,hashlib,os
base=Path('../lab34/Ji-Yi-Xia-lab34.apk')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='6741c7722a51f009d678e7ccf5f1a49f289f2f81b74e8e0441334ead7a26fa85'
sys.path.insert(0,'G:/About/Today-Work/innovation/ui-v2')
from build_release_apk import rewrite_apk,update_manifest
def run(*argv):sp.run(list(map(str,argv)),check=True)
def make(name,changes,store=Path.home()/'.android/debug.keystore'):
 rewrite_apk(base,Path('tmp.apk'),changes,set())
 run('zipalign.exe','-f','-P','16','4','tmp.apk','aligned.apk')
 run('apksigner.bat','sign','--ks',store,'--ks-pass','pass:android','--out',name,'aligned.apk')
 run('apksigner.bat','verify','--print-certs',name)
 with zipfile.ZipFile(base) as z, zipfile.ZipFile(name) as v:
  assert all(v.getinfo(n).CRC==z.getinfo(n).CRC for n in z.namelist() if not n.startswith('META-INF/') and n not in changes)
if __name__=='__main__':
 if not Path('code').exists():
  with zipfile.ZipFile(base) as original,zipfile.ZipFile('code.apk','w') as code:
   code.writestr('classes.dex',original.read('classes.dex'))
  run('java','-jar',Path.home()/'android-tools/apktool.jar','d','-r','code.apk','-o','code')
 p=Path('code/smali/com/todaytodo/app/MainActivity.smali')
 s=p.read_text('utf8')
 s,k=re.subn(r'(?ms)^([.]method (?:private )?prewarm(?:AsrModel|LocalAsr)\(\)V).*?^\.end method',r'\1\n    .locals 0\n    return-void\n.end method',s)
 assert k==2
 p.write_text(s,'utf8')
 run('java','-jar',Path.home()/'android-tools/apktool.jar','b','code','-o','built.apk')
 make('kit/AVD-ONLY-lab34.apk',{'classes.dex':zipfile.ZipFile('built.apk').read('classes.dex')})
