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
def run(*args):
    sp.run(list(map(str,args)),check=True)
def sub(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
base=Path('lab19.apk')
with base.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()=='b843e506fda6ef7ca3b084db897072e7b2ea2575726de5a18ce9b745f97a8672'
z=zipfile.ZipFile(base)
manifest=update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab19',90,'1.0.68-lab23',94,'记一下 · 功能测试')
with zipfile.ZipFile('bridge.apk','w') as out: out.writestr('classes.dex',z.read('classes.dex'))
run(java/'java.exe','-jar',tool,'d','-r','-f','bridge.apk','-o','bridge')
p=Path('bridge/smali/com/todaytodo/app/NativeBridge.smali')
s=p.read_text(encoding='utf8')
idx=s.index('.method public listRingtones()')
pos=s.index('    const/4 v1, 0x4',idx)
s=s[:pos]+"""    iget-object v1, p0, Lcom/todaytodo/app/NativeBridge;->activity:Lcom/todaytodo/app/MainActivity;
    invoke-static {v1, v0}, Lcom/todaytodo/app/LabRings;->append(Landroid/content/Context;Lorg/json/JSONArray;)V

    invoke-virtual {v0}, Lorg/json/JSONArray;->toString()Ljava/lang/String;
    move-result-object v0
    return-object v0
.end method

.method public ringHub(Ljava/lang/String;)V
    .locals 1
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    iget-object v0, p0, Lcom/todaytodo/app/NativeBridge;->activity:Lcom/todaytodo/app/MainActivity;
    invoke-virtual {v0, p1}, Lcom/todaytodo/app/MainActivity;->ringAction(Ljava/lang/String;)V
    return-void
"""+s[s.index('.end method',pos):]
main=p.with_name('MainActivity.smali')
m=main.read_text(encoding='utf8')
for marker,code in [
 ('    invoke-super {p0, p1}, Landroid/app/Activity;->onCreate(Landroid/os/Bundle;)V',"""
    invoke-static {p0}, Lcom/todaytodo/app/RingHub;->init(Landroid/content/Context;)V"""),
 ('    invoke-super {p0, p1, p2, p3}, Landroid/app/Activity;->onActivityResult(IILandroid/content/Intent;)V',"""
    iget-object v0, p0, Lcom/todaytodo/app/MainActivity;->web:Landroid/webkit/WebView;
    invoke-static {p0, p1, p2, p3, v0}, Lcom/todaytodo/app/RingHub;->result(Landroid/app/Activity;IILandroid/content/Intent;Landroid/webkit/WebView;)Z
    move-result v0
    if-eqz v0, :not_ring_import
    return-void
    :not_ring_import""")]:
    m=sub(m,marker,marker+code)
main.write_text(m+"""
.method public ringAction(Ljava/lang/String;)V
    .locals 1
    iget-object v0, p0, Lcom/todaytodo/app/MainActivity;->web:Landroid/webkit/WebView;
    invoke-static {p0, v0, p1}, Lcom/todaytodo/app/RingHub;->action(Landroid/app/Activity;Landroid/webkit/WebView;Ljava/lang/String;)V
    return-void
.end method
""",encoding='utf8')
a=s.index('.method private playUri(')
b=s.index('    const/4 p1, 0x1',a)
assert b<s.index('.end method',a)
s=s[:b]+"""    invoke-static {p1}, Lcom/todaytodo/app/LabRings;->loop(Landroid/net/Uri;)Z
    move-result p1
"""+s[b+len('    const/4 p1, 0x1'):]
p.write_text(s.replace('"todo_reminder"','"lab_early_quiet"'),encoding='utf8')
receiver=p.with_name('ReminderReceiver.smali')
receiver.write_text(sub(receiver.read_text(encoding='utf8'),'"todo_reminder"','"lab_early_quiet"'),encoding='utf8')
channel=p.with_name('AppRingtoneChannel.smali')
ch=channel.read_text(encoding='utf8')
a=ch.index('    const-string v2, "todo_reminder"')
b=ch.index('    const-string v2, "todo_due_app_playback"',a)
ch=ch[:a]+"""    const/4 v3, 0x1
    const/4 v4, 0x4
    invoke-static {v1}, Lcom/todaytodo/app/RingHub;->early(Landroid/app/NotificationManager;)V
    :cond_1
"""+ch[b:]
channel.write_text(ch,encoding='utf8')
listener=p.with_name('NativeBridge$2.smali')
start='    invoke-virtual {p1}, Landroid/media/MediaPlayer;->start()V'
listener.write_text(sub(listener.read_text(encoding='utf8'),start,start+"""
    const-string v0, "LabRings"
    const-string p1, "player started"
    invoke-static {v0, p1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I"""),encoding='utf8')
run(java/'java.exe','-jar',tool,'b','bridge','-o','rebuilt.apk')
run(java/'javac.exe','-encoding','UTF-8','--release','8','-cp',android,'-d','classes',src/'LabRings.java',src/'RingHub.java')
run(bt/'d8.bat','--min-api','26','--lib',android,'--output','rings.zip','classes/com/todaytodo/app/LabRings.class','classes/com/todaytodo/app/RingHub.class')
js=z.read('assets/js/app.js').decode().replace('\r\n','\n')
js=sub(js,"    return item;\n  }\n\n  function chooseRingtone(row)", """    var badge = document.createElement('small');
    badge.textContent = '当前';
    badge.hidden = !active;
    badge.className = 'ring-current';
    item.insertBefore(badge, dot);
    if (!row.uri) return item;
    var line = document.createElement('div');
    line.className = 'ring-choice';
    var preview = document.createElement('button');
    preview.type = 'button';
    preview.className = 'ring-listen';
    preview.textContent = '试听';
    preview.setAttribute('aria-label', '试听' + row.name);
    preview.addEventListener('click', function () {
      nativeRingApi().previewRingtone(row.uri);
    });
    line.appendChild(item);
    line.appendChild(preview);
    return line;
  }

  function chooseRingtone(row)""")
js=sub(js,"      if (row.uri) api.previewRingtone(row.uri);","      if (String(api.ringtone() || '') !== (row.uri || '')) throw new Error('ringtone');")
js=sub(js,'      /* 桥接失败就当没选 */',"      toast('铃声未保存，请重试');\n      return;")
js=sub(js,"        var active = items[i].getAttribute('data-uri') === (row.uri || '');","""        var active = items[i].getAttribute('data-uri') === (row.uri || '');
        items[i].querySelector('.ring-current').hidden = !active;""")
js=sub(js,"    var rows = [{ name: '跟随系统默认', uri: '', hint: '用系统当前的默认闹钟铃声' }];","    var rows = [];")
js=sub(js,"      box.appendChild(buildRingRow(rows[r], current));","""      if (!r || rows[r-1].hint !== rows[r].hint) {
        var title = document.createElement('h3');
        title.className = 'ring-heading';
        title.textContent = rows[r].hint;
        box.appendChild(title);
      }
      box.appendChild(buildRingRow(rows[r], current));""")
first=js.index('    if (row.hint) {',js.index('  function buildRingRow'))
js=js[:first]+js[js.index('    var dot = document.createElement',first):]
js=sub(js,'  function openRingSheet() {',"""  global.refreshRingLibrary = function () {
    if (el.ringList) { renderRingList(); el.ringList.scrollTop = 0; }
  };
  function openRingSheet() {
    document.querySelectorAll('[data-ring-mode]').forEach(function (button) {
      button.onclick = function () { global.AndroidHost.ringHub(button.getAttribute('data-ring-mode')); };
    });""")
js=js.replace('跟随系统默认','晴窗').replace('已跟随系统默认铃声','已选择晴窗')
import html as markup
seasons=src/'seasons-v5'
credits=(seasons/'来源与许可.txt').read_bytes()
html=z.read('assets/index.html').decode()
anchor='<div class="ring-list" id="ring-list"></div>'
html=sub(html,anchor,'<div class="ring-tools"><button type="button" data-ring-mode="import">导入音频</button><button type="button" data-ring-mode="download">GitHub 铃声库</button><button type="button" data-ring-mode="upload">上传投稿</button></div><details class="ring-license"><summary>听见四季 · 来源与许可</summary><pre>'+markup.escape(credits.decode('utf-8-sig'))+'</pre></details>'+anchor)
html=sub(html,'点一下试听，选中的铃声用于「到点了」提醒。','点名称切换到点铃声，点「试听」只播放、不切换。')
html=sub(html,'铃声取自手机系统自带的铃声，改这里不影响系统设置。','可选内置铃声、导入本地音频或从 GitHub 下载。')
html=html.replace('跟随系统默认','晴窗')
html=sub(html,'</head>',"""<style>
.ring-tools{display:flex;gap:6px;flex:none}
.ring-tools button{font:inherit;font-size:13px;min-height:44px;flex:auto;color:var(--text);border-radius:14px;border:1px solid var(--line);background:transparent}
.ring-heading{font-size:15px;margin:16px 0 6px;color:var(--text)}
.ring-license{font-size:13px;color:var(--text);flex:none}
.ring-license summary{cursor:pointer;padding:10px 0}
.ring-license pre{max-height:23vh;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;user-select:text}
.ring-choice{display:flex;align-items:center;gap:8px;border-top:1px solid var(--line)}
.ring-choice .ring-item{flex:1;min-width:0}
.ring-current{font-weight:bold;white-space:nowrap}
.ring-listen{background:transparent;color:var(--text);border:1px solid var(--line);border-radius:18px;font-size:14px;min-width:62px;min-height:48px}
.ring-listen:active{opacity:.65}
</style></head>""")
Path('checked.js').write_text(js,encoding='utf8')
run('node','--check','checked.js')
extra={'classes6.dex':zipfile.ZipFile('rings.zip').read('classes.dex')}
for i,name in enumerate(['晴窗','轻敲','露珠','星铃'],1):
    extra[f'assets/rings20/{i}.wav']=(src/f'0{i}-{name}.wav').read_bytes()
extra['assets/seasons-v5/credits.txt']=credits
for i in range(1,21):
    wav,=seasons.glob(f'{i:02}-????.wav')
    assert wav.stem[3:] in (src/'LabRings.java').read_text(encoding='utf8')
    extra[f'assets/seasons-v5/{i}.wav']=wav.read_bytes()
rewrite_apk(base,Path('unsigned.apk'),{'AndroidManifest.xml':manifest,'classes.dex':zipfile.ZipFile('rebuilt.apk').read('classes.dex'),'assets/index.html':html.encode(),'assets/js/app.js':js.encode(),**extra},set(extra))
run(bt/'zipalign.exe','-f','-P','16','4','unsigned.apk','aligned.apk')
apk='Ji-Yi-Xia-lab23.apk'
run(bt/'apksigner.bat','sign','--ks',Path.home()/'.android/debug.keystore','--ks-pass','pass:android','--out',apk,'aligned.apk')
run(bt/'apksigner.bat','verify','--print-certs',apk)
with zipfile.ZipFile(apk) as check:
    for n,data in extra.items(): assert check.read(n)==data

