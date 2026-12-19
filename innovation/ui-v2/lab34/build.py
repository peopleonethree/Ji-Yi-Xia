"""Rebuild only the lab33 WebView code and manifest. Run in a dedicated output directory."""
import sys, os, hashlib, zipfile, subprocess as sp
from pathlib import Path
ui=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ui))
from build_release_apk import update_manifest,rewrite_apk
base=Path(sys.argv[1])
if hashlib.sha256(base.read_bytes()).hexdigest()!='5fe716a382a4f3615aa01c6447158fd78f594541a5c73db2fd91fe7b01bc89f9':
    raise ValueError('Expected signed lab33 code 104')
def replace(text, old, new, count=1):
    if text.count(old)!=count: raise ValueError(old)
    return text.replace(old,new)

def app(z):
    s=z.read('assets/js/app.js').decode().replace('\r\n','\n')
    # Retain the workbench's original scoped import handlers.
    begin=s.index('    /* 二、词库面板：批量导入人名')
    s=s[:begin]+s[s.index('    /* 三、联系人与通话记录块',begin):]
    s=replace(s,"  function renderList() {\n    el.todoList.textContent = '';","""
  // Only plain rows are reusable. Timed rows must recompute their labels.
  var plainRows = new WeakMap();
  function pendingRow(todo) {
    if (state.todos.length < 100 || todo.dueAt || todo.plannedDay || todo.place ||
        (todo.people || []).length || (todo.attachments || []).length ||
        (todo.extraTimes || []).length || todo.messagePlan) return createItemElement(todo);
    var hit = plainRows.get(todo);
    if (!hit || hit.text !== todo.text || hit.mode !== todoMode ||
        hit.owner !== state.user || hit.node.parentNode !== el.todoList) {
      var node = createItemElement(todo);
      hit = {node:node, owner:state.user, text:todo.text, mode:todoMode,
        check:node.querySelector('.todo__check'), selecting:selectingTodos};
      plainRows.set(todo, hit);
    }
    var selected = selectedTodos.has(todo.id);
    if (hit.check.checked !== selected) hit.check.checked = selected;
    hit.node.classList.toggle('is-selected', selected);
    if (hit.selecting !== selectingTodos) {
      hit.selecting = selectingTodos;
      hit.check.setAttribute('aria-label', selectingTodos ? '选择「' + truncate(todo.text, 20) + '」' : '确认完成');
    }
    return hit.node;
  }

  function reconcileRows(parent, rows) {
    var live = new Set(rows);
    for (var child = parent.firstChild, next; child; child = next) {
      next = child.nextSibling;
      if (!live.has(child)) parent.removeChild(child);
    }
    var cursor = parent.firstChild;
    var tail = document.createDocumentFragment();
    rows.forEach(function (node) {
      if (!cursor) tail.appendChild(node);
      else if (cursor === node) cursor = cursor.nextSibling;
      else parent.insertBefore(node, cursor);
    });
    if (tail.firstChild) parent.appendChild(tail);
  }

  function renderList() {
    if (!state.todos.length) el.todoList.textContent = '';""")
    s=replace(s,"if (pending.length === 0) {\n      var doneCount","if (pending.length === 0) {\n      el.todoList.textContent = '';\n      var doneCount")
    i=s.index('      var fragment = document.createDocumentFragment();',s.index('  function renderList() {'))
    j=s.index('      el.todoList.appendChild(fragment);',i)+len('      el.todoList.appendChild(fragment);')
    s=s[:i]+"""      var rows = [];
      if (todoMode === 'journal') renderTodoJournal({ appendChild:function(node){ rows.push(node); } }, pending);
      else rows = pending.map(pendingRow);
      reconcileRows(el.todoList, rows);"""+s[j:]
    s=replace(s,'var node = createItemElement(row.todo);','var node = pendingRow(row.todo);')
    # A single indexed metadata query replaces two bridge round trips per bare note.
    s=replace(s,'  function memoItemNode(memo) {',"""  function memoKindsForList(count) {
    if (count < 8 || !global.SqlRepo || !global.SqlRepo.available()) return null;
    var result = global.Db.query("SELECT memoId,kind FROM derived WHERE userId=? AND kind IN ('summary','tags')", [memoUser()]);
    if (!result || !Array.isArray(result.rows)) return null;
    return new Set(result.rows.map(function(row){return row[0] + ':' + row[1];}));
  }

  function memoItemNode(memo, kinds) {""")
    s=replace(s,'var adopted = adoptedTagsOf(memo);',"var adopted = kinds && !kinds.has(memo.id + ':tags') ? [] : adoptedTagsOf(memo);")
    s=replace(s,'var tag = memoTagOf(memo);',"var tag = kinds && !kinds.has(memo.id + ':summary') ? null : memoTagOf(memo);")
    s=replace(s,"""    el.memoList.textContent = '';
    for (var i = 0; i < list.length; i++) {
      el.memoList.appendChild(memoItemNode(list[i]));
    }""","""    var fragment = document.createDocumentFragment();
    var kinds = memoKindsForList(list.length);
    for (var i = 0; i < list.length; i++) {
      fragment.appendChild(memoItemNode(list[i], kinds));
    }
    el.memoList.replaceChildren(fragment);""")
    s=replace(s,"""        if (memoUi.searchTimer) global.clearTimeout(memoUi.searchTimer);
        memoUi.searchTimer = global.setTimeout""","""        if (memoUi.searchTimer) global.clearTimeout(memoUi.searchTimer);
        if (!el.memoSearch.value.trim()) {
          memoUi.searchTimer = 0;
          renderMemoList();
          return;
        }
        memoUi.searchTimer = global.setTimeout""")
    s=replace(s,"      '  <button type=\"button\" data-bulk>批量粘贴</button>',","""      '  <button type="button" data-bulk>批量粘贴</button>',
      '  <button type="button" data-recover>从旧备份迁入</button>',""")
    s=replace(s,"      else if (btn.hasAttribute('data-bulk')) {","""      else if (btn.hasAttribute('data-recover')) {
        var account = global.AppAuth.currentUser();
        if (!account || account.guest) return tip('请先登录自己的本机账号');
        var backup = global.prompt('请粘贴本人旧档案导出的文本。仅迁入粘贴的条目，不读取未认领的旧档案。');
        if (!backup || !backup.trim()) return;
        var imports = splitBulk(backup);
        var current = load().entries;
        var known = new Set(current.map(function(e){return e.correct;}));
        var incoming = imports.filter(function(e){
          if (known.has(e.correct)) return false;
          known.add(e.correct);
          return true;
        });
        if (!incoming.length) return tip('没有可新增的词条');
        if (current.length + incoming.length > MAX_ENTRIES) return tip('容量不足，请分批迁入，原档案未修改');
        if (!global.confirm('确认将 ' + incoming.length + ' 条备份词条迁入「' + account.name + '」？已有条目不覆盖，旧档案保留。')) return;
        if (archiveKey() !== KEY + ':' + account.key) return;
        var outcome = mergeEntries(incoming);
        if (outcome.failed) return tip('迁入未保存，请检查存储后重试');
        renderList(); syncCount(); tip('已迁入 ' + outcome.added + ' 条');
      }
      else if (btn.hasAttribute('data-bulk')) {""")
    return s.encode()
with zipfile.ZipFile(base) as z:
    changes={'assets/js/app.js':app(z),
             'AndroidManifest.xml':update_manifest(z.read('AndroidManifest.xml'),'1.0.68-lab33',104,'1.0.68-lab34',106,'记一下 · 功能测试')}
    for n,b in changes.items():
        if n.endswith('.js'):
            p=Path(n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            sp.run(['node','--check',str(p)],check=True)
if '--prepare' in sys.argv:sys.exit(0)
bt=Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0'
apk=Path('Ji-Yi-Xia-lab34.apk')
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
