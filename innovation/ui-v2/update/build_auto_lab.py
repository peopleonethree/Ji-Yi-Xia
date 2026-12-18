from pathlib import Path
import sys,subprocess as sp,os,zipfile,hashlib,tempfile
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parent))
from build_release_apk import update_manifest,rewrite_apk
java=Path(os.environ['JAVA_HOME'])/'bin'
sdk=Path(os.getenv('ANDROID_SDK_ROOT','D:/MovedData/AndroidSdk'))
bt=sdk/'build-tools/35.0.0'
android=sdk/'platforms/android-34/android.jar'
def run(*args):sp.run(list(map(str,args)),check=True)
base=Path(sys.argv[1])
if hashlib.sha256(base.read_bytes()).hexdigest()!='3140f2ae5ebc4194859dd081badb339cee7e8661af60374accbeb9b121e3a36a':raise ValueError('Expected lab24 only')
z=zipfile.ZipFile(base)
manifest=update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab24',95,'1.0.68-lab27',98,'记一下 · 功能测试')
def dex(*files):
    with tempfile.TemporaryDirectory(dir='.') as temp:
        t=Path(temp)
        run(java/'javac.exe','-encoding','UTF-8','--release','8','-cp',android,'-d',t,*files)
        run(bt/'d8.bat','--min-api','26','--lib',android,'--output',t/'update.zip',*sorted(t.rglob('*.class')))
        return zipfile.ZipFile(t/'update.zip').read('classes.dex')
rings=src.parent/'ring-lab'
html=z.read('assets/index.html').decode()
a=html.rindex('<section',0,html.index('id="app-update-title"'))
b=html.index('</section>',a)+10
html=html[:a]+(src/'settings.html').read_text('utf8').strip()+html[b:]
assert 'app-update-install' not in html and 'app-update-ready' not in html
guide=z.read('assets/js/guide-v2.js').decode().replace('从 GitHub 检查正式版，下载并校验后显示版本和大小。点「立即安装」进入 Android 安装界面。','点「检查应用更新」。已是最新时无需安装，有新版会自动下载、校验并打开系统安装界面。')
assert '立即安装' not in guide
music=Path(sys.argv[2]).read_bytes()
assert len(music)==52992044 and music[:4]==b'RIFF'
rewrite_apk(base,Path('unsigned.apk'),{'AndroidManifest.xml':manifest,'classes5.dex':dex(src/'AppUpdates.java',src/'ReleaseInfo.java'),'classes6.dex':dex(rings/'LabRings.java',rings/'RingHub.java'),'assets/index.html':html.encode(),'assets/js/app-updates.js':(src/'settings.js').read_bytes(),'assets/js/guide-v2.js':guide.encode(),'assets/guizhou-v9/1.wav':music},{'assets/guizhou-v9/1.wav'})
run(bt/'zipalign.exe','-f','-P','16','4','unsigned.apk','aligned.apk')
apk='Ji-Yi-Xia-lab27.apk'
run(bt/'apksigner.bat','sign','--ks',Path.home()/'.android/debug.keystore','--ks-pass','pass:android','--out',apk,'aligned.apk')
run(bt/'apksigner.bat','verify','--print-certs',apk)
assert zipfile.ZipFile(apk).read('assets/guizhou-v9/1.wav')==music
