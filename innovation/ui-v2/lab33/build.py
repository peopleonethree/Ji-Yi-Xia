"""Rebuild only the lab32 WebView code and manifest. Run in a dedicated output directory."""
import sys, os, hashlib, zipfile, subprocess as sp
from pathlib import Path
ui=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ui))
from build_release_apk import update_manifest,rewrite_apk
base=Path(sys.argv[1])
if hashlib.sha256(base.read_bytes()).hexdigest()!='1a6e20c810393db308b8b18bdb9ec97b3ae02549bd92c33cefe8383a7804cede':
    raise ValueError('Expected signed lab32 code 103')
def replace(text, old, new, count=1):
    if text.count(old)!=count: raise ValueError(old)
    return text.replace(old,new)

def workbench(z):
    s=z.read('assets/js/message-workbench.js').decode()
    s=replace(s,"var owner = '', audio", """var generation = 0;
    global.addEventListener('today-account-change', function(event) {
      if (!owner || (event.detail && event.detail !== owner)) return;
      generation++;
      owner = '';
      close();
      endCapture();
      words = [];
      directory = {contacts:[], launches:[], imported:[]};
      draftText.value = draftRecipient.value = '';
      audio = '';
      showAudio();
      $('message-queue').textContent = $('word-list').textContent = '';
      status('');
      wordStatus('');
    });
    var owner = '', audio""")
    s=replace(s,'var accountAtRead = owner,','var readGeneration = generation, accountAtRead = owner,')
    s=replace(s,'if (api.userKey() !== accountAtRead)', 'if (readGeneration !== generation || api.userKey() !== accountAtRead)')
    s=replace(s,'var recordingOwner = owner','var captureGeneration = generation, recordingOwner = owner',2)
    s=replace(s,'api.userKey() !== recordingOwner','captureGeneration !== generation || api.userKey() !== recordingOwner',4)
    return s.encode()

def app(z):
    s=z.read('assets/js/app.js').decode()
    s=replace(s,'<li>设置过的头像</li>', '<li>笔记、搜索索引及笔记分析结果</li><li>本账号的常用词、纠错历史、联系人、通话记录和录音草稿</li><li>设置过的头像</li>')
    s=replace(s,"memoVoiceCancel(true);\n    memoUi.id = '';", """memoVoiceCancel(true);
    if (el.memoTitleInput) el.memoTitleInput.value = '';
    if (el.memoBodyInput) el.memoBodyInput.value = '';
    memoUi.id = '';""")
    return s.encode()

with zipfile.ZipFile(base) as z:
    changes={'assets/js/app.js':app(z),'assets/js/message-workbench.js':workbench(z),'assets/js/auth.js':(ui.parents[1]/'voice-session-fix-20261026/assets/js/auth.js').read_text('utf8').encode(),
             'AndroidManifest.xml':update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab32',103,'1.0.68-lab33',104,'记一下 · 功能测试')}
    for n,b in changes.items():
        if n.endswith('.js'):
            p=Path(n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            sp.run(['node','--check',str(p)],check=True)
if '--prepare' in sys.argv:sys.exit(0)
bt=Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0'
apk=Path('Ji-Yi-Xia-lab33.apk')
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
