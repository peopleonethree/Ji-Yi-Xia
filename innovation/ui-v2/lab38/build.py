"""Rebuild only the lab37 WebView code and manifest. Run in a dedicated output directory."""
import sys, os, hashlib, zipfile, subprocess as sp
from pathlib import Path
ui=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ui))
from build_release_apk import update_manifest,rewrite_apk
base=Path(sys.argv[1])
if hashlib.sha256(base.read_bytes()).hexdigest()!='6060d3242215e35754a1e6a6c7a07c31c0618d51a4482f870f830aef38c62fc5':
    raise ValueError('Expected signed lab37 code 112')
def replace(text, old, new, count=1):
    if text.count(old)!=count: raise ValueError(old)
    return text.replace(old,new)

def app(z):
    js=z.read('assets/js/app.js').decode().replace('\r\n','\n')
    def patch(old,new):
        nonlocal js
        js=replace(js,old,new)
    patch('hit.node.parentNode !== el.todoList','!el.todoList.contains(hit.node)')
    patch('hit.li.parentNode === el.todoList','el.todoList.contains(hit.li)')
    patch('for (var row=el.todoList.firstElementChild;row;row=row.nextElementSibling) {',
          "for (var row of el.todoList.querySelectorAll('.todo')) {")
    # Plain cards only need a clear button and absolute date once scheduled.
    patch("  function reconcileRows(parent, rows) {", """  function reconcileRows(parent, rows) {
    parent.classList.toggle('long-list', rows.length >= 100);
    // One visibility boundary per 32 rows, not thousands of independent observers.
    if (parent === el.todoList && rows.length >= 256) {
      var blocks = [];
      for (var i = 0; i < rows.length; i += 32) {
        var block = parent.children[blocks.length];
        if (!block || !block.classList.contains('todo-block')) {
          block = document.createElement('li');
          block.className = 'todo-block';
          block.setAttribute('role', 'presentation');
          var list = document.createElement('ul');
          list.setAttribute('role', 'presentation');
          block.appendChild(list);
        }
        var slice = rows.slice(i, i + 32);
        block.style.setProperty('--row-count', String(slice.length));
        reconcileRows(block.firstChild, slice);
        blocks.push(block);
      }
      rows = blocks;
    }""")
    patch("      blankTodoRow = createItemElement({id:'', text:'', done:false}).cloneNode(true);",
          """      blankTodoRow = createItemElement({id:'', text:'', done:false}).cloneNode(true);
      blankTodoRow.querySelector('.timefield__clear').remove();
      blankTodoRow.querySelector('.timechip__when').remove();""")
    patch("var chip = li.querySelector('.timechip'), clear = li.querySelector('.timefield__clear');",
          "var chip = li.querySelector('.timechip');")
    patch("    clear.addEventListener('click', function () { setDueAt(todo.id, null); });\n    return li;", "    return li;")
    patch("    var clear = li.querySelector('.timefield__clear');", """    var clear = li.querySelector('.timefield__clear');
    if (!clear) {
      if (!todo.dueAt) return;
      var compact = li.querySelector('.timefield--item');
      var full = buildTimeField(todo);
      compact.replaceWith(full);
      resetCountdownCache();
      paintCountdown(todo, Date.now());
      return;
    }""")
    # Only borrow unchanged untagged nodes during one search. Never retain a memo body.
    patch("  function paintMemoList(list, query, via, final) {", """  var searchRows = new Map();
  function paintMemoList(list, query, via, final) {""")
    patch("    if (kinds) Array.prototype.forEach.call(el.memoList.children, function(node) {", """    if (currentPanel === 'memos' && query.trim() && !searchRows.size && el.memoList.children.length >= 100) {
      for (var item of el.memoList.children) {
        if (item.memoStamp) searchRows.set(item.dataset.id, item);
        if (searchRows.size >= 500) break;
      }
    }
    if (kinds) Array.prototype.forEach.call(el.memoList.children, function(node) {""")
    patch("var prior = previous.get(memo.id);","var prior = previous.get(memo.id) || searchRows.get(memo.id);")
    patch("    reconcileRows(el.memoList, rows);","    reconcileRows(el.memoList, rows);\n    if (!query.trim()) searchRows.clear();")
    patch("    currentPanel = view;", "    currentPanel = view;\n    if (view !== 'memos' && searchRows) searchRows.clear();")
    return js.encode()

with zipfile.ZipFile(base) as z:
    css='assets/todo-workflow-bright.css'
    changes={css:z.read(css)+Path(__file__).with_name('large.css').read_bytes(),'assets/js/app.js':app(z),
             'AndroidManifest.xml':update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab37',112,'1.0.68-lab38',114,'记一下 · 功能测试')}
    z.extractall(members=[n for n in z.namelist() if n.startswith('assets/')])
    Path(css).write_bytes(changes[css])
    for n,b in changes.items():
        if n.endswith('.js'):
            p=Path(n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            sp.run(['node','--check',str(p)],check=True)
if '--prepare' in sys.argv:sys.exit(0)
bt=Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0'
apk=Path('Ji-Yi-Xia-lab38.apk')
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
