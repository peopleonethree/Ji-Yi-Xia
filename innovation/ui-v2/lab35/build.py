"""Rebuild only the lab34 WebView code and manifest. Run in a dedicated output directory."""
import sys, os, hashlib, zipfile, subprocess as sp
from pathlib import Path
ui=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ui))
from build_release_apk import update_manifest,rewrite_apk
base=Path(sys.argv[1])
if hashlib.sha256(base.read_bytes()).hexdigest()!='6741c7722a51f009d678e7ccf5f1a49f289f2f81b74e8e0441334ead7a26fa85':
    raise ValueError('Expected signed lab34 code 106')
def replace(text, old, new, count=1):
    if text.count(old)!=count: raise ValueError(old)
    return text.replace(old,new)

def links(z):
    js=z.read('assets/js/domain/links.js').decode().replace('\r\n','\n')
    # No shared tags are possible without source tags. tagIndexOf already loads the user's tags.
    js=replace(js,'var tagMap = tagIndexOf(user);','var tagMap = srcTags.length ? tagIndexOf(user) : null;')
    js=replace(js,'tagMap[cid] || adoptedTags(user, cid)','tagMap[cid] || []')
    js=replace(js,'memos = repo.memosByIds(user, order);','''memos = [];
      // SqlRepo.memosByIds caps each call at 200, even when there are more candidates.
      for (var start = 0; start < order.length; start += 200) {
        memos = memos.concat(repo.memosByIds(user, order.slice(start, start + 200)) || []);
      }''')
    return js.encode()

def app(z):
    js=z.read('assets/js/app.js').decode().replace('\r\n','\n')
    js=replace(js,'''    resetArchiveView();
    renderMemoList();''','''    resetArchiveView();
    // Hidden memo panel is populated on tab activation. Never keep the last user's rows.
    var memoCount = global.SqlRepo && global.SqlRepo.available() &&
      typeof global.SqlRepo.countMemos === 'function' ? global.SqlRepo.countMemos(memoUser()) : -1;
    if (memoCount >= 100 && el.memoList && currentPanel !== 'memos') {
      memoUi.searchSeq = (memoUi.searchSeq || 0) + 1;
      el.memoList.replaceChildren();
      renderMemoBadge(memoCount);
    } else renderMemoList();''')
    js=replace(js,'''    var fragment = document.createDocumentFragment();
    var kinds = memoKindsForList(list.length);
    for (var i = 0; i < list.length; i++) {
      fragment.appendChild(memoItemNode(list[i], kinds));
    }
    el.memoList.replaceChildren(fragment);''','''    var kinds = memoKindsForList(list.length);
    var previous = new Map(), owner = memoUser();
    if (kinds) Array.prototype.forEach.call(el.memoList.children, function(node) {
      previous.set(node.dataset.id, node);
    });
    var rows = list.map(function(memo) {
      // AI tags and summaries may change without a memo revision. Repaint those rows.
      var reusable = kinds && !kinds.has(memo.id + ':tags') && !kinds.has(memo.id + ':summary');
      var stamp = reusable && JSON.stringify([owner, memo.title, memo.rev, memo.updatedAt,
        memoStampOf(memo.updatedAt), (memo.body || '').length, global.MemoService.previewOf(memo, 64)]);
      var prior = previous.get(memo.id);
      if (stamp && prior && prior.memoStamp === stamp) return prior;
      var row = memoItemNode(memo, kinds);
      if (stamp) row.memoStamp = stamp;
      return row;
    });
    reconcileRows(el.memoList, rows);''')
    # Lab-only, in memory. Record duration and outcome, never content or stack traces.
    js=js.replace('  function renderList() {',"""  var labSamples = [];
  global.lab35Timing = function () { return labSamples.map(function(x){return x.slice();}); };
  function labMeasure(name, fn) {
    return function () {
      var start = performance.now(), ok = false;
      try { var value = fn.apply(this, arguments); ok = true; return value; }
      finally {
        if (labSamples.length >= 80) labSamples.shift();
        labSamples.push([name, Math.round(performance.now() - start), ok]);
      }
    };
  }
  renderList = labMeasure('todos', renderList);
  paintMemoList = labMeasure('memo-list', paintMemoList);
  renderMemoRelated = labMeasure('related', renderMemoRelated);
  openMemoSheet = labMeasure('open', openMemoSheet);
  memoSaveNow = labMeasure('save', memoSaveNow);
  function renderList() {""",1)
    return js.encode()

with zipfile.ZipFile(base) as z:
    changes={'assets/js/app.js':app(z),'assets/js/domain/links.js':links(z),
             'AndroidManifest.xml':update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab34',106,'1.0.68-lab35',108,'记一下 · 功能测试')}
    for n,b in changes.items():
        if n.endswith('.js'):
            p=Path(n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            sp.run(['node','--check',str(p)],check=True)
if '--prepare' in sys.argv:sys.exit(0)
bt=Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0'
apk=Path('Ji-Yi-Xia-lab35.apk')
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
