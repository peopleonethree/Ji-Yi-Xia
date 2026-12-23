"""Build lab49 editable assets from the verified lab48 output assets.

Only JS/CSS user-facing safeguards/candidates change. No native/model change.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]          # G:/About
OUT48 = ROOT / 'output/lab48/assets'
WORK = Path(r'F:\codex\chatgpt\lab49-work/assets')

def replace_between(s, start, end, new):
    a = s.index(start)
    b = s.index(end, a)
    assert s.count(start) == 1, start
    return s[:a] + new + s[b:]

def patch_js(s):
    # 0) Allow explicit human-readable labels for non-substitution cleanup candidates.
    s = s.replace("    function offer(i, from, to) {\n      if (from !== to && list.length < 16 && !list.some(x => x.i === i && x.to === to))\n        list.push({i:i, from:from, to:to});\n    }",
                  "    function offer(i, from, to, label) {\n      if (from !== to && list.length < 16 && !list.some(x => x.i === i && x.to === to))\n        list.push({i:i, from:from, to:to, label:label||''});\n    }\n    /* 只清理明显口语填充，不猜语义；点选才生效，原文保留直到用户点击。 */\n    var lead = /^(?:嗯+|啊+|呃+|额+|唔+)[\\s，,。…]*/.exec(text);\n    if (lead && lead[0].length >= 2) offer(0, lead[0], '', '去掉开头“嗯嗯…”');\n    var trail = /(?:\\s+(?:你|啊|呀|吧|呢)|(?:啊|呀|吧|呢))[。.!！]?\\s*$/.exec(text);\n    if (trail && /(?:[七即既记集急寝挤祭]快递|寄快递|几块儿?地)\\s*$/.test(text.slice(0, trail.index))) offer(trail.index, trail[0], '', '去掉末尾语气词');")
    old_paint = "      var context = text.indexOf(c.from)!==text.lastIndexOf(c.from) ? text.slice(Math.max(0,c.i-2),c.i).trimEnd().slice(-1) : '';\n      button(context+c.from+' → '+c.to,function () {"
    new_paint = "      var context = text.indexOf(c.from)!==text.lastIndexOf(c.from) ? text.slice(Math.max(0,c.i-2),c.i).trimEnd().slice(-1) : '';\n      button(c.label || (context+c.from+' → '+c.to),function () {"
    assert s.count(old_paint) == 1, 'paint label'
    s = s.replace(old_paint, new_paint)
    # Toast with an action must not be clipped by the 3-line bottom snackbar.
    old_toast = "    el.toast.textContent = text;\n    el.toast.classList.add('is-show');\n    if (toastTimer) global.clearTimeout(toastTimer);\n    toastTimer = global.setTimeout(function () {\n      el.toast.classList.remove('is-show');\n    }, TOAST_DURATION);"
    new_toast = "    el.toast.textContent = text;\n    el.toast.classList.remove('has-action');\n    el.toast.classList.add('is-show');\n    if (toastTimer) global.clearTimeout(toastTimer);\n    toastTimer = global.setTimeout(function () {\n      el.toast.classList.remove('is-show');\n      el.toast.classList.remove('has-action');\n    }, TOAST_DURATION);"
    assert s.count(old_toast) == 1, 'toast base'
    s = s.replace(old_toast, new_toast)
    old_voice_undo = "    el.toast.appendChild(undo);\n    global.clearTimeout(toastTimer);\n    toastTimer = global.setTimeout(function () {\n      undo.remove();\n      el.toast.classList.remove('is-show');\n    }, 6500);\n  }\n\n  /** 把语音结果直接保存为待办"
    new_voice_undo = "    el.toast.appendChild(undo);\n    el.toast.classList.add('has-action');\n    global.clearTimeout(toastTimer);\n    toastTimer = global.setTimeout(function () {\n      undo.remove();\n      el.toast.classList.remove('is-show');\n      el.toast.classList.remove('has-action');\n    }, 6500);\n  }\n\n  /** 把语音结果直接保存为待办"
    assert s.count(old_voice_undo) == 1, 'voice undo'
    s = s.replace(old_voice_undo, new_voice_undo)
    # 1) Tighten ambiguous real-land action candidate; add observed ASR variants.
    old_action = "    for (var action of text.matchAll(/(?:[七即既记集急寝挤]快递|[即既]快地|几块地)(?=\\s*(?:给|[，。？！,!?]|另外|还有|$))/g)) {\n      var before=text.slice(Math.max(0,action.index-12),action.index);\n      if (action[0]==='几块地' && ((!/(?:给|帮)\\s*[一-鿿]{2,4}\\s*$/.test(before) && !/^\\s*给\\s*[一-鿿]{2,4}(?:[，。！？,!?]|$)/.test(text.slice(action.index+3))) ||\n          /(?:农田|土地|种植|承包|分配|耕地|合同)/.test(text))) continue;\n      offer(action.index,action[0],'寄快递');\n    }"
    new_action = "    for (var action of text.matchAll(/(?:[七即既记集急寝挤祭]快递|[即既]快地|几块地)(?=\\s*(?:给|你|啊|呀|吧|呢|[，。？！,!?]|另外|还有|$))/g)) {\n      var before=text.slice(Math.max(0,action.index-12),action.index);\n      /* 保留 lab46/lab48 已验收的“几块地→寄快递”手选能力与真实土地负例护栏；只扩已观察到的动作尾音。 */\n      if (action[0]==='几块地' && ((!/(?:给|帮)\\s*[一-鿿]{2,4}\\s*$/.test(before) && !/^\\s*给\\s*[一-鿿]{2,4}(?:[，。！？,!?]|$)/.test(text.slice(action.index+3))) ||\n          /(?:农田|土地|种植|承包|分配|耕地|合同)/.test(text))) continue;\n      offer(action.index,action[0],'寄快递');\n    }"
    assert s.count(old_action) == 1, 'action block'
    s = s.replace(old_action, new_action)
    # 2) Place: accept observed 打兴机场、大兴机杨 etc. and map safely to 大兴机场.
    old_place = "    for (var place of text.matchAll(/(?:去|到|在|前往)(清道西干|青岛西干|青岛西赣|清岛西站|清道西站|青岛交东国际机场|交东机场|大型机场)(?=接人|接机|送人|乘车|坐车|赶车|[，。]|$)/g)) {\n      var target = place[1].includes('西') ? '青岛西站' : place[1].replace('交东','胶东').replace('大型','大兴');"
    new_place = "    for (var place of text.matchAll(/(?:去|到|在|前往)(清道西干|青岛西干|青岛西赣|清岛西站|清道西站|青岛交东国际机场|交东机场|大型机场|打兴机场|大兴机杨|大兴机厂|青岛西干站)(?=接人|接机|送人|乘车|坐车|赶车|[，。]|$)/g)) {\n      var target = place[1].includes('西') ? '青岛西站' : place[1].replace('交东','胶东').replace('大型','大兴').replace('打兴','大兴').replace('机杨','机场').replace('机厂','机场');"
    assert s.count(old_place) == 1, 'place block'
    s = s.replace(old_place, new_place)
    # 3) Name lookahead: allow 几块儿地啊 / 祭快递 / trailing particles and observed aliases.
    old_look = "    for (var m of text.matchAll(/(?:跟|和|与|帮|给|联系|通知)\\s*([一-鿿]{2,4}?)(?=\\s*(?:开会|寄快递|(?:[七即既记集急寝挤]快递|[即既]快地|几块地)|打电话|[，。？！,!?]|还有|另外|$))/g)) {\n      var from = m[1];\n      if (!table[from[0]]) continue;\n      for (var n of names) {\n        if (similarName(from,n))\n          offer(m.index+m[0].length-from.length,from,n);\n      }\n    }"
    new_look = """    var aliasNames = {
      '李信':['李四','李思','李斯'], '礼四':['李四','李思','李斯'],
      '你司':['李思','李斯','李四'], '里司':['李思','李斯','李四'],
      '里斯':['李四','李思','李斯']
    };
    for (var m of text.matchAll(/(?:跟|和|与|帮|给|联系|通知)\\s*([一-鿿]{2,4}?)(?=\\s*(?:开会|寄快递|(?:[七即既记集急寝挤祭]快递|[即既]快地|几块儿?地(?:啊|呀|吧|呢)?)|打电话|[，。？！,!?]|还有|另外|你|$))/g)) {
      var from = m[1];
      var at = m.index+m[0].length-from.length;
      if (aliasNames[from]) {
        aliasNames[from].forEach(function(n){offer(at,from,n);});
        continue;
      }
      if (!table[from[0]]) continue;
      for (var n of names) {
        if (similarName(from,n)) offer(at,from,n);
      }
    }"""
    assert s.count(old_look) == 1, 'name lookahead'
    s = s.replace(old_look, new_look)
    # 4) Deletion safety: debounce repeated taps + short-lived undo (native sync reschedules future reminders).
    new_delete = """var lastTodoDeleteAt = 0;
  function offerTodoDeleteUndo(todo, user, index) {
    if (!el.toast) return;
    var undo = document.createElement('button');
    undo.type = 'button';
    undo.id = 'todo-delete-undo';
    undo.textContent = '撤销';
    undo.setAttribute('aria-label', '撤销删除');
    undo.addEventListener('click', function () {
      if (!state.user || state.user.key !== user || findTodo(todo.id)) return;
      var at = Math.max(0, Math.min(index, state.todos.length));
      state.todos.splice(at, 0, todo);
      if (!saveTodos()) {
        state.todos = state.todos.filter(function (x) { return x.id !== todo.id; });
        renderList();
        toast('撤销失败，请重试');
        return;
      }
      renderList();
      renderArchive();
      renderSummary();
      undo.remove();
      toast('已撤销删除');
    });
    el.toast.appendChild(undo);
    el.toast.classList.add('has-action');
    global.clearTimeout(toastTimer);
    toastTimer = global.setTimeout(function () {
      undo.remove();
      el.toast.classList.remove('is-show');
      el.toast.classList.remove('has-action');
    }, 6500);
  }

  function deleteTodo(id) {
    var now = Date.now();
    /* 列表重排时，上一击后的同坐标第二击可能落到下一条。700ms 内不连续删除不同条目。 */
    if (now - lastTodoDeleteAt < 700) return;
    var todo = findTodo(id);
    if (!todo) return;
    lastTodoDeleteAt = now;
    var user = state.user && state.user.key;
    var index = state.todos.indexOf(todo);
    var previous = state.todos.slice();
    state.todos = state.todos.filter(function (item) {
      return item.id !== id;
    });

    if (!saveTodos()) {
      state.todos = previous;
      renderList();
      toast('删除失败，请重试');
      return;
    }

    if (global.TodoNative && global.TodoNative.dismissDeletedReminders) global.TodoNative.dismissDeletedReminders([id]);
    var li = itemNode(todo);
    if (li) {
      if (!todo.done && el.todoList.contains(li)) {
        pendingCount = Math.max(0, pendingCount - 1);
        selectedTodos.delete(id);
        if (li.selectionInfo) li.selectionInfo.check.disabled = true;
        if (selectingTodos) paintTodoSelection();
      }
      li.classList.add('is-removing');
      global.setTimeout(renderList, 170);
      renderSummary();
    } else {
      renderList();
    }
    toast('已删除「' + truncate(todo.text, 14) + '」');
    offerTodoDeleteUndo(todo, user, index);
  }

  """
    s = replace_between(s, '  function deleteTodo(id) {', '  function setDueAt(id, dueAt, fuzzy) {', new_delete)
    return s

def patch_css(s):
    return s + """

/* lab49：带撤销的toast固定在顶部安全区，避开系统媒体条/键盘，且不再被3行裁切。
   待办误删和语音加待办的撤销共用此容器；两者仍是不同回调。 */
html:root body #toast.has-action {
  top: calc(var(--safe-top, 0px) + 92px);
  bottom: auto;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: auto;
  max-width: calc(100vw - 28px);
  min-height: 52px;
  box-sizing: border-box;
  padding: 6px 12px 6px 18px;
  overflow: visible;
  -webkit-line-clamp: unset;
  white-space: normal;
  z-index: 230;
}
html:root body #toast.has-action > button {
  pointer-events: auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  min-height: 40px;
  min-width: 48px;
  padding: 4px 10px;
  margin: 0;
  border: 0;
  border-radius: 10px;
  background: transparent;
  color: #fff;
  font: inherit;
  font-weight: 700;
  line-height: 1.45;
  text-decoration: underline;
  cursor: pointer;
  box-shadow: none;
}
html:root body #toast.has-action > button:focus-visible { outline: 2px solid currentColor; }
"""

if __name__ == '__main__':
    js = (OUT48/'js/app.js').read_text('utf8')
    patched = patch_js(js)
    css = (OUT48/'styles.css').read_text('utf8')
    newcss = patch_css(css)
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK/'js').mkdir(exist_ok=True)
    (WORK/'js/app.js').write_text(patched, encoding='utf8', newline='')
    (WORK/'styles.css').write_text(newcss, encoding='utf8', newline='')
    print('js', len(js), '->', len(patched), 'css', len(css), '->', len(newcss))
