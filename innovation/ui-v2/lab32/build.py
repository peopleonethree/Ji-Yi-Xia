"""Rebuild only the lab31 WebView code and manifest. Run in a dedicated output directory."""
import sys, os, hashlib, zipfile, subprocess as sp
from pathlib import Path
ui=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ui))
from build_release_apk import update_manifest,rewrite_apk
base=Path(sys.argv[1])
if hashlib.sha256(base.read_bytes()).hexdigest()!='36be3ba67f2d541036f9805902d4285d53a4b2429f45e696e7d2562e57b7ebd4':
    raise ValueError('Expected signed lab31 code 102')
def section(s,marker,first,last):
    pos=s.index(marker)
    start=s.rindex(first,0,pos+len(marker))
    end=s.index(last,pos)+len(last)
    return s[start:end]
def workbench(z):
    app=z.read('assets/js/app.js').decode().replace('\r\n','\n')
    orig=(ui/'orig/app.js').read_text('utf8')
    for name in ['voiceTodoContext','sendVoiceToTodoInput','spokenNumericClause']:
        fn='  function '+name+'('
        def body(s):
            i=s.index(fn)
            return s[i:s.index('\n  }',i)+4]
        assert app.count(fn)==orig.count(fn)==1
        app=app.replace(body(app),body(orig))
    for name,marker in [('voice-archive',"var KEY = 'voiceArchive';"),('voice-correction',"var HISTORY = 'voiceCorrectionHistory';")]:
        script=(ui/'patches'/(name+'.js')).read_text('utf8')
        args=(marker,'(function (global) {','})(window);')
        app=app.replace(section(app,*args),section(script,*args))
    return app.encode()
with zipfile.ZipFile(base) as z:
    changes={'assets/js/app.js':workbench(z),'assets/js/auth.js':(ui.parents[1]/'voice-session-fix-20261026/assets/js/auth.js').read_text('utf8').encode(),
             'AndroidManifest.xml':update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab31',102,'1.0.68-lab32',103,'记一下 · 功能测试')}
    for n,b in changes.items():
        if n.endswith('.js'):
            p=Path(n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            sp.run(['node','--check',str(p)],check=True)
if '--prepare' in sys.argv:sys.exit(0)
bt=Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0'
apk=Path('Ji-Yi-Xia-lab32.apk')
def run(*args):sp.run(list(map(str,args)),check=True)
rewrite_apk(base,Path('unsigned.apk'),changes,set())
run(bt/'zipalign.exe','-f','-P','16','4','unsigned.apk','aligned.apk')
run(bt/'apksigner.bat','sign','--ks',Path.home()/'.android/debug.keystore','--ks-pass','pass:android','--out',apk,'aligned.apk')
run(bt/'zipalign.exe','-c','-P','16','4',apk)
run(bt/'apksigner.bat','verify','--print-certs',apk)
with zipfile.ZipFile(base) as old,zipfile.ZipFile(apk) as new:
    assert set(old.namelist())==set(new.namelist())
    assert new.testzip() is None
    for n in new.namelist():
        if n in changes: assert new.read(n)==changes[n]
        elif not n.startswith('META-INF/'): assert old.getinfo(n).CRC==new.getinfo(n).CRC,n
print('SHA256',hashlib.sha256(apk.read_bytes()).hexdigest())
