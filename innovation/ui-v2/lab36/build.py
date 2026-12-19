"""Rebuild only the lab35 WebView code and manifest. Run in a dedicated output directory."""
import sys, os, hashlib, zipfile, subprocess as sp
from pathlib import Path
ui=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ui))
from build_release_apk import update_manifest,rewrite_apk
base=Path(sys.argv[1])
if hashlib.sha256(base.read_bytes()).hexdigest()!='d16222a1d98beb3e6e661de82d2ebfc146f9dc41542726f55d845382c51ccfab':
    raise ValueError('Expected signed lab35 code 108')
def replace(text, old, new, count=1):
    if text.count(old)!=count: raise ValueError(old)
    return text.replace(old,new)

def app(z):
    js=z.read('assets/js/app.js').decode().replace('\r\n','\n')
    def patch(old,new):
        nonlocal js
        js=replace(js,old,new)
    # Bind the original handlers to an inert clone. No account data in the template.
    def handler(start):
        i=js.index(start)
        return js[i:js.index('\n    });',i)+8]
    handlers=[handler("    check.addEventListener('change'"),handler("    text.addEventListener('click'")]
    for key in ['remove','chip','clear']:
        i=js.index("    "+key+".addEventListener('click'",js.index('  function buildTimeField('))
        handlers.append(js[i:js.index('});',i)+3])
    patch('  var plainRows = new WeakMap();',"""  var plainRows = new WeakMap();
  var blankTodoRow;
  function newPlainRow(todo) {
    if (!blankTodoRow) {
      blankTodoRow = createItemElement({id:'', text:'', done:false}).cloneNode(true);
    }
    var li = blankTodoRow.cloneNode(true);
    li.dataset.id = todo.id;
    var text = li.querySelector('.todo__text'), check = li.querySelector('.todo__check');
    var remove = li.querySelector('.todo__delete');
    var chip = li.querySelector('.timechip'), clear = li.querySelector('.timefield__clear');
    text.textContent = todo.text;
    remove.setAttribute('aria-label','删除「' + truncate(todo.text,20) + '」');
    check.setAttribute('aria-label',selectingTodos ? '选择「' + truncate(todo.text,20) + '」' : '确认完成');
""" + '\n'.join(handlers) + """
    return li;
  }""")
    patch('var node = createItemElement(todo);','var node = newPlainRow(todo);')
    patch('todo.messagePlan) return createItemElement(todo);',"""todo.messagePlan) {
      plainRows.delete(todo);
      return createItemElement(todo);
    }""")
    patch('if (!state.todos[i].done) pending.push(state.todos[i]);',"""if (!state.todos[i].done) pending.push(state.todos[i]);
      else plainRows.delete(state.todos[i]);""")
    patch("    li.appendChild(check);\n    li.appendChild(body);","""    li.selectionInfo={check:check, todo:todo, selecting:selectingTodos};
    li.appendChild(check);
    li.appendChild(body);""")
    patch("    var text = li.querySelector('.todo__text'), check = li.querySelector('.todo__check');","""    var text = li.querySelector('.todo__text'), check = li.querySelector('.todo__check');
    li.selectionInfo={check:check, todo:todo, selecting:selectingTodos};""")
    patch("if (hit.selecting !== selectingTodos) {","if (hit.node.selectionInfo.selecting !== selectingTodos) {")
    patch("hit.selecting = selectingTodos;","hit.node.selectionInfo.selecting = selectingTodos;")
    patch("  function paintTodoSelection() {","""  function syncSelectionRows() {
    for (var row=el.todoList.firstElementChild;row;row=row.nextElementSibling) {
      var info=row.selectionInfo;
      if (!info) continue; // journal heading
      var check=info.check, selected=selectedTodos.has(info.todo.id);
      if (check.checked !== selected) {
        check.checked=selected;
        row.classList.toggle('is-selected',selected);
      }
      if (info.selecting !== selectingTodos) {
        info.selecting=selectingTodos;
        check.setAttribute('aria-label', selectingTodos ? '选择「' + truncate(info.todo.text,20) + '」' : '确认完成');
      }
    }
    paintTodoSelection();
  }

  function paintTodoSelection() {""")
    i=js.index("    $('todo-select').addEventListener(")
    j=js.index("    $('todo-selection-complete').addEventListener(",i)
    patch(js[i:j],replace(js[i:j],'renderList();','syncSelectionRows();',2))
    i=js.index("    el.archiveList.textContent = '';",js.index('  function renderArchive()'))
    j=js.index('    show(el.archiveEmpty',i)
    patch(js[i:j],"""    // Only retain nodes still in this list, with unchanged owner and displayed content.
    var previous = new Map();
    Array.prototype.forEach.call(el.archiveList.children, function(row) {
      previous.set(row.dataset.id,row);
    });
    var rows=items.map(function(todo) {
      var stamp=JSON.stringify([todo.text,formatArchiveTime(todo.completedAt),
        todo.dueAt ? (todo.dueFuzzy ? dueTextOf(todo) : formatArchiveTime(todo.dueAt)) : null]);
      var row=previous.get(todo.id);
      if (!row || row.archiveOwner !== state.user || row.archiveTodo !== todo || row.archiveStamp !== stamp) {
        row=createArchiveItem(todo);
        row.archiveOwner=state.user;
        row.archiveTodo=todo;
        row.archiveStamp=stamp;
      } else {
        var selected=!!archiveSelection[todo.id], box=row.querySelector('.arc__box');
        if (box.checked !== selected) box.checked=selected;
        if (row.classList.contains('is-selected') !== selected) row.classList.toggle('is-selected',selected);
      }
      return row;
    });
    reconcileRows(el.archiveList,rows);

""")
    patch("  renderList = labMeasure('todos', renderList);","""  renderList = labMeasure('todos', renderList);
  renderArchive = labMeasure('archive',renderArchive);
  syncSelectionRows = labMeasure('selection',syncSelectionRows);""")
    return js.encode()

with zipfile.ZipFile(base) as z:
    changes={'assets/js/app.js':app(z),
             'AndroidManifest.xml':update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab35',108,'1.0.68-lab36',110,'记一下 · 功能测试')}
    for n,b in changes.items():
        if n.endswith('.js'):
            p=Path(n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            sp.run(['node','--check',str(p)],check=True)
if '--prepare' in sys.argv:sys.exit(0)
bt=Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0'
apk=Path('Ji-Yi-Xia-lab36.apk')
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
