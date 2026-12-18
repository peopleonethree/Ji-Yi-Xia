from pathlib import Path
import sys,subprocess as sp,os,zipfile,hashlib
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parent))
from build_release_apk import update_manifest,rewrite_apk
java=Path(os.environ['JAVA_HOME'])/'bin'
sdk=Path('D:/MovedData/AndroidSdk')
bt=sdk/'build-tools/35.0.0'
android=sdk/'platforms/android-34/android.jar'
tool=Path.home()/'android-tools/apktool.jar'
def run(*args):sp.run(list(map(str,args)),check=True)
def sub(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
base=Path(sys.argv[1])
with base.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()=='8b264c37052a7ef72c28259c71f6ec352a94538063c14af6387597dd69b7c9aa'
z=zipfile.ZipFile(base)
manifest=update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab23',94,'1.0.68-lab24',95,'记一下 · 功能测试')
with zipfile.ZipFile('bridge.apk','w') as out: out.writestr('classes.dex',z.read('classes.dex'))
run(java/'java.exe','-jar',tool,'d','-r','-f','bridge.apk','-o','bridge')
root=Path('bridge/smali/com/todaytodo/app')
p=root/'MainActivity$LocalAssetClient.smali'
s=p.read_text(encoding='utf8')
a=s.index('    .line 279',s.index('.method public onPageFinished'))
b=s.index('    return-void',a)
p.write_text(s[:a]+"""    iget-object p1, p0, Lcom/todaytodo/app/MainActivity$LocalAssetClient;->this$0:Lcom/todaytodo/app/MainActivity;
    invoke-static {p1}, Lcom/todaytodo/app/PermissionGuide;->first(Landroid/app/Activity;)V

"""+s[b:],encoding='utf8')
p=root/'MainActivity.smali'
s=p.read_text(encoding='utf8')
for marker,extra in [
 ('    invoke-super {p0}, Landroid/app/Activity;->onResume()V','    invoke-static {p0}, Lcom/todaytodo/app/PermissionGuide;->refresh(Landroid/app/Activity;)V'),
 ('    invoke-super {p0, p1, p2, p3}, Landroid/app/Activity;->onRequestPermissionsResult(I[Ljava/lang/String;[I)V','    invoke-static {p0, p1, p3}, Lcom/todaytodo/app/PermissionGuide;->result(Landroid/app/Activity;I[I)V')]:
    s=sub(s,marker,marker+'\n'+extra)
p.write_text(s,encoding='utf8')
p=root/'MainActivity$1.smali'
assert 'onPermissionRequest(' not in p.read_text(encoding='utf8')
with p.open('a',encoding='utf8') as out:out.write("""
.method public onPermissionRequest(Landroid/webkit/PermissionRequest;)V
    .locals 1
    iget-object v0, p0, Lcom/todaytodo/app/MainActivity$1;->this$0:Lcom/todaytodo/app/MainActivity;
    invoke-static {v0, p1}, Lcom/todaytodo/app/MessageMicPermission;->respond(Landroid/app/Activity;Landroid/webkit/PermissionRequest;)V
    return-void
.end method
""")
p=root/'NativeBridge.smali'
with p.open('a',encoding='utf8') as out:out.write("""
.method public permissionGuide(Ljava/lang/String;)Z
    .locals 1
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    iget-object v0, p0, Lcom/todaytodo/app/NativeBridge;->activity:Lcom/todaytodo/app/MainActivity;
    invoke-static {v0, p1}, Lcom/todaytodo/app/PermissionGuide;->action(Landroid/app/Activity;Ljava/lang/String;)Z
    move-result v0
    return v0
.end method
""")
run(java/'java.exe','-jar',tool,'b','bridge','-o','rebuilt.apk')
run(java/'javac.exe','-encoding','UTF-8','--release','8','-cp',android,'-d','classes',src/'PermissionGuide.java')
run(bt/'d8.bat','--min-api','26','--lib',android,'--output','guide.zip','classes/com/todaytodo/app/PermissionGuide.class')
def read(name):return z.read('assets/'+name).decode().replace('\r\n','\n')
js=read('js/app.js')
js=sub(js,'  function openSettings() {',"""  function permissionFor(feature) {
    var host = global.AndroidHost;
    if (!host || typeof host.permissionGuide !== 'function') return true;
    try { return host.permissionGuide(feature); } catch (e) { return false; }
  }

  function openSettings() {
    var access = document.getElementById('permission-center');
    if (access) access.onclick = function () { permissionFor('center'); };""")
for marker,gate in [
 ("    /* 录音转写不依赖系统识别器", "mic"),
 ("    /* 按「笔记语音输入」设置分路","mic"),
 ("    discardVoiceUndo();\n    /* 录音转写模式下","mic"),
 ("    var getUserMedia = global.navigator.mediaDevices &&","mic"),
 ("    native.startScan();","camera"),
 ("      if (global.TodoNative && typeof global.TodoNative.pickAttachment === 'function') {\n        if (global.TodoNative.pickAttachment('camera'))","camera")]:
    js=sub(js,marker,"    if (!permissionFor('"+gate+"')) return;\n"+marker)
js=sub(js,"    setAddHint('');\n    /* 助手代劳", """    if (todos.some(function (t) { return t.dueAt > Date.now() || t.extraTimes && t.extraTimes.length; })) permissionFor('reminder');
    setAddHint('');
    /* 助手代劳""")
js=sub(js,"    toast(dueAt === null\n      ? '已清除提醒时间'", """    if (dueAt > Date.now()) permissionFor('reminder');
    toast(dueAt === null
      ? '已清除提醒时间'""")
msg=read('js/message-workbench.js')
msg=sub(msg,"        recordNative(host); return;", """        if (typeof host.permissionGuide === 'function' && !host.permissionGuide('mic')) {
          status('允许麦克风后，请再点一次录制语音。'); return;
        }
        recordNative(host); return;""")
native=read('js/native.js')
a=native.index("    invoke('requestNotificationPermission');")
b=native.index('\n  }',a)
native=native[:a]+"""    invoke('permissionGuide', 'notify');"""+native[b:]
html=read('index.html')
anchor='      <section class="llmupd" aria-labelledby="app-update-title">'
html=sub(html,anchor,"""      <button type="button" class="setrow setrow--tap" id="permission-center">
        <span class="setrow__main"><span class="setrow__label">权限管理</span>
        <span class="setrow__desc">提醒、麦克风、相机和通讯录</span></span>
        <span aria-hidden="true">›</span>
      </button>
"""+anchor)
guide=read('js/guide-v2.js').replace('挑选和试听系统铃声','试听内置铃声、导入自己的音频或从 GitHub 下载')
guide=sub(guide,'手机版按顶部提示允许通知和精确闹钟，并可发送测试提醒。','首次打开可直接跳过权限说明。在设置 → 权限管理检查通知和精确闹钟。录音、拍照扫描、导入联系人时再分别授权，拒绝不影响打字。')
assets={'index.html':html,'js/app.js':js,'js/native.js':native,'js/message-workbench.js':msg,'js/guide-v2.js':guide}
for name,txt in assets.items():
    if name.endswith('.js'):
        Path(Path(name).name).write_bytes(txt.encode())
        run('node','--check',Path(name).name)
extra={'classes7.dex':zipfile.ZipFile('guide.zip').read('classes.dex')}
rewrite_apk(base,Path('unsigned.apk'),{'AndroidManifest.xml':manifest,'classes.dex':zipfile.ZipFile('rebuilt.apk').read('classes.dex'),**{'assets/'+k:v.encode() for k,v in assets.items()},**extra},set(extra))
run(bt/'zipalign.exe','-f','-P','16','4','unsigned.apk','aligned.apk')
apk='Ji-Yi-Xia-lab24.apk'
run(bt/'apksigner.bat','sign','--ks',Path.home()/'.android/debug.keystore','--ks-pass','pass:android','--out',apk,'aligned.apk')
run(bt/'apksigner.bat','verify','--print-certs',apk)
