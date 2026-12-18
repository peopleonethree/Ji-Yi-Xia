from pathlib import Path
import sys,subprocess as sp,os,zipfile,hashlib,tempfile
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parent))
from build_release_apk import update_manifest,rewrite_apk
java=Path(os.environ['JAVA_HOME'])/'bin'
sdk=Path(os.getenv('ANDROID_SDK_ROOT','D:/MovedData/AndroidSdk'))
bt=sdk/'build-tools/35.0.0'
android=sdk/'platforms/android-34/android.jar'
tool=Path.home()/'android-tools/apktool.jar'
def run(*args):sp.run(list(map(str,args)),check=True)
def sub(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
base=Path(sys.argv[1])
version=sys.argv[3] if len(sys.argv)>3 else '1.0.68-lab28'
code=int(sys.argv[4]) if len(sys.argv)>4 else 99
if hashlib.sha256(base.read_bytes()).hexdigest()!='3140f2ae5ebc4194859dd081badb339cee7e8661af60374accbeb9b121e3a36a':raise ValueError('Expected lab24 only')
z=zipfile.ZipFile(base)
manifest=update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab24',95,version,code,'记一下 · 功能测试')
with zipfile.ZipFile('bridge.apk','w') as out: out.writestr('classes.dex',z.read('classes.dex'))
run(java/'java.exe','-jar',tool,'d','-r','-f','bridge.apk','-o','bridge')
root=Path('bridge/smali/com/todaytodo/app')
p=root/'MainActivity$LocalAssetClient.smali'
s=p.read_text(encoding='utf8')
marker='    invoke-static {p1}, Lcom/todaytodo/app/PermissionGuide;->first(Landroid/app/Activity;)V\n'
s=sub(s,marker,marker+'\n    invoke-static {p1}, Lcom/todaytodo/app/WelcomeMusic;->first(Landroid/app/Activity;)V\n')
p.write_text(s,encoding='utf8')
p=root/'MainActivity.smali'
s=p.read_text(encoding='utf8')
marker='.method protected onStop()V\n    .locals 2\n'
s=sub(s,marker,marker+'\n    invoke-static {p0}, Lcom/todaytodo/app/WelcomeMusic;->leave(Landroid/app/Activity;)V\n')
p.write_text(s,encoding='utf8')
run(java/'java.exe','-jar',tool,'b','bridge','-o','rebuilt.apk')
def dex(*files):
    with tempfile.TemporaryDirectory(dir='.') as temp:
        t=Path(temp)
        run(java/'javac.exe','-encoding','UTF-8','--release','8','-cp',android,'-d',t,*files)
        run(bt/'d8.bat','--min-api','26','--lib',android,'--output',t/'update.zip',*sorted(t.rglob('*.class')))
        return zipfile.ZipFile(t/'update.zip').read('classes.dex')
update=src.parent/'update'
rings=src.parent/'ring-lab'
html=z.read('assets/index.html').decode()
a=html.rindex('<section',0,html.index('id="app-update-title"'))
b=html.index('</section>',a)+10
html=html[:a]+(update/'settings.html').read_text('utf8').strip()+html[b:]
assert 'app-update-install' not in html and 'app-update-ready' not in html
guide=z.read('assets/js/guide-v2.js').decode().replace('从 GitHub 检查正式版，下载并校验后显示版本和大小。点「立即安装」进入 Android 安装界面。','点「检查应用更新」。已是最新时无需安装，有新版会自动下载、校验并打开系统安装界面。')
assert '立即安装' not in guide
music=Path(sys.argv[2]).read_bytes()
assert len(music)==52992044 and music[:4]==b'RIFF'
# The lab24 base still carries optional import controls removed by cleanup-legacy.js.
# Keep this variant's desktop audio and imported call history intact.
workbench=z.read('assets/js/message-workbench.js').decode().replace('\r\n','\n')
workbench=sub(workbench,"        owner = key;\n","")
workbench=sub(workbench,"'message-recording-draft:v1:' + owner, ''","'message-recording-draft:v1:' + key, ''")
workbench=sub(workbench,"'word-search', 'word-names-text'","'word-search'")
workbench=sub(workbench,"        words = readWords(api.store, owner);","""        var paste = $('word-names-text');
        if (paste) paste.value = '';
        words = readWords(api.store, key);""")
workbench=sub(workbench,"api.store.read(directoryKey(), {})","api.store.read('message-directory:v1:' + key, {})")
workbench=sub(workbench,"        showAudio();\n      }\n      return true;", "        showAudio();\n        owner = key;\n      }\n      return true;")
workbench=sub(workbench,"      $(id).addEventListener('change', function(event) {","      if (!$(id)) return;\n      $(id).addEventListener('change', function(event) {")
workbench=sub(workbench,"    $('word-import-names').addEventListener", "    if ($('word-import-names') && $('word-names-text')) $('word-import-names').addEventListener")
workbench=sub(workbench,"      $('word-names-text').value = '';", "      if ($('word-names-text')) $('word-names-text').value = '';")
app_dex=dex(update/'AppUpdates.java',update/'ReleaseInfo.java',src/'WelcomeMusic.java')
assert b'WelcomeMusic' in app_dex
rewrite_apk(base,Path('unsigned.apk'),{'AndroidManifest.xml':manifest,'classes.dex':zipfile.ZipFile('rebuilt.apk').read('classes.dex'),'classes5.dex':app_dex,'classes6.dex':dex(rings/'LabRings.java',rings/'RingHub.java'),'assets/index.html':html.encode(),'assets/js/message-workbench.js':workbench.encode(),'assets/js/app-updates.js':(update/'settings.js').read_bytes(),'assets/js/guide-v2.js':guide.encode(),'assets/guizhou-v9/1.wav':music},{'assets/guizhou-v9/1.wav'})
run(bt/'zipalign.exe','-f','-P','16','4','unsigned.apk','aligned.apk')
apk='Ji-Yi-Xia-'+version.split('-',1)[1]+'.apk'
run(bt/'apksigner.bat','sign','--ks',Path.home()/'.android/debug.keystore','--ks-pass','pass:android','--out',apk,'aligned.apk')
run(bt/'apksigner.bat','verify','--print-certs',apk)
assert zipfile.ZipFile(apk).read('assets/guizhou-v9/1.wav')==music
print('built',apk,Path(apk).stat().st_size)
