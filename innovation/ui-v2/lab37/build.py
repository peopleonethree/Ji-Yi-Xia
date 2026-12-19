"""Rebuild only the lab36 native renderer handling and manifest. Run in a dedicated output directory."""
import sys, os, hashlib, zipfile, subprocess as sp
from pathlib import Path
ui=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ui))
from build_release_apk import update_manifest,rewrite_apk
base=Path(sys.argv[1])
if hashlib.sha256(base.read_bytes()).hexdigest()!='26276f65cfc48c9bbeb397e2e0328539a59a4617beb8ce9abe083bdc60dc54c3':
    raise ValueError('Expected signed lab36 code 110')
def replace(text, old, new, count=1):
    if text.count(old)!=count: raise ValueError(old)
    return text.replace(old,new)

def renderer_patch():
    # Decode only classes.dex. Resource IDs and all WebView assets are left intact.
    tool=Path.home()/'android-tools/apktool.jar'
    with zipfile.ZipFile(base) as apk,zipfile.ZipFile('code.apk','w') as out:
        out.writestr('classes.dex',apk.read('classes.dex'))
    sp.run(['java','-jar',tool,'d','-r','code.apk','-o','code'],check=True)
    src=Path('code/smali/com/todaytodo/app')
    client=src/'MainActivity$LocalAssetClient.smali'
    assert 'onRenderProcessGone' not in client.read_text('utf8')
    with client.open('a',encoding='utf8') as f:
        f.write("""
.method public onRenderProcessGone(Landroid/webkit/WebView;Landroid/webkit/RenderProcessGoneDetail;)Z
    .locals 1
    iget-object v0, p0, Lcom/todaytodo/app/MainActivity$LocalAssetClient;->this$0:Lcom/todaytodo/app/MainActivity;
    invoke-virtual {v0, p1}, Lcom/todaytodo/app/MainActivity;->handleLostWebView(Landroid/webkit/WebView;)V
    const/4 v0, 0x1
    return v0
.end method
""")
    activity=src/'MainActivity.smali'
    s=activity.read_text('utf8')
    s=replace(s,'# static fields','# static fields\n.field private static lastRendererRecovery:J')
    # Avoid restoring a dead renderer's empty bundle during activity recreation.
    s=replace(s,'    if-nez p1, :cond_4\n\n    .line 132','''    if-eqz p1, :lab_fresh
    const-string v0, "labRendererGone"
    invoke-virtual {p1, v0}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;)Z
    move-result v0
    if-eqz v0, :cond_4
    :lab_fresh
    .line 132''')
    i=s.index('.method protected onSaveInstanceState(')
    j=s.index('.end method',i)
    save=s[i:j]
    s=replace(s,save,save.replace('.locals 1','.locals 2').replace('    if-eqz v0, :cond_0','''    if-nez v0, :lab_save
    const-string v0, "labRendererGone"
    const/4 v1, 0x1
    invoke-virtual {p1, v0, v1}, Landroid/os/Bundle;->putBoolean(Ljava/lang/String;Z)V
    goto :cond_0
    :lab_save'''))
    s+="""
.method final handleLostWebView(Landroid/webkit/WebView;)V
    .locals 7
    iget-object v0, p0, Lcom/todaytodo/app/MainActivity;->web:Landroid/webkit/WebView;
    if-ne v0, p1, :lab_return
    const/4 v0, 0x0
    iput-object v0, p0, Lcom/todaytodo/app/MainActivity;->web:Landroid/webkit/WebView;
    invoke-virtual {p1}, Landroid/view/View;->getParent()Landroid/view/ViewParent;
    move-result-object v0
    instance-of v1, v0, Landroid/view/ViewGroup;
    if-eqz v1, :lab_destroy
    check-cast v0, Landroid/view/ViewGroup;
    invoke-virtual {v0, p1}, Landroid/view/ViewGroup;->removeView(Landroid/view/View;)V
    :lab_destroy
    invoke-virtual {p1}, Landroid/webkit/WebView;->destroy()V
    const-string v0, "JYXRenderer"
    const-string v1, "renderer gone; detached"
    invoke-static {v0, v1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I
    invoke-virtual {p0}, Landroid/app/Activity;->isFinishing()Z
    move-result v0
    if-nez v0, :lab_return
    invoke-virtual {p0}, Landroid/app/Activity;->isDestroyed()Z
    move-result v0
    if-nez v0, :lab_return
    invoke-static {}, Landroid/os/SystemClock;->elapsedRealtime()J
    move-result-wide v0
    sget-wide v2, Lcom/todaytodo/app/MainActivity;->lastRendererRecovery:J
    const-wide/16 v4, 0x0
    cmp-long v6, v2, v4
    if-eqz v6, :lab_recover
    sub-long v2, v0, v2
    const-wide/16 v4, 0x7530
    cmp-long v6, v2, v4
    if-gez v6, :lab_recover
    const-string v0, "页面多次中断，请稍后重新打开"
    const/4 v1, 0x1
    invoke-static {p0, v0, v1}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;
    move-result-object v0
    invoke-virtual {v0}, Landroid/widget/Toast;->show()V
    invoke-virtual {p0}, Landroid/app/Activity;->finish()V
    goto :lab_return
    :lab_recover
    sput-wide v0, Lcom/todaytodo/app/MainActivity;->lastRendererRecovery:J
    const-string v0, "正在恢复页面，请检查刚才未保存的内容"
    const/4 v1, 0x1
    invoke-static {p0, v0, v1}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;
    move-result-object v0
    invoke-virtual {v0}, Landroid/widget/Toast;->show()V
    invoke-virtual {p0}, Landroid/app/Activity;->recreate()V
    :lab_return
    return-void
.end method
"""
    activity.write_text(s,'utf8')
    sp.run(['java','-jar',tool,'b','code','-o','built.apk'],check=True)
    with zipfile.ZipFile('built.apk') as apk:return apk.read('classes.dex')

with zipfile.ZipFile(base) as z:
    changes={'classes.dex':renderer_patch(),
             'AndroidManifest.xml':update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab36',110,'1.0.68-lab37',112,'记一下 · 功能测试')}
    for n,b in changes.items():
        if n.endswith('.js'):
            p=Path(n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            sp.run(['node','--check',str(p)],check=True)
if '--prepare' in sys.argv:sys.exit(0)
bt=Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0'
apk=Path('Ji-Yi-Xia-lab37.apk')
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
