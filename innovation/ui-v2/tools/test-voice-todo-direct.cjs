const assert = require('node:assert/strict');
const path = require('node:path');
const { test } = require('node:test');

process.env.APP_ASSETS_DIR ||= path.join(__dirname, '../assets');
const { make } = require('../../lab1/tests/app-env.cjs');

function recognize(app, text) {
  app.$('voice-btn').click();
  app.$('voice-stop').click();
  app.w.VoiceHost.result(text);
}

function stored(app) {
  return app.w.AppStorage.read('todos:' + app.user, []);
}

const splitBoundaries = [
  ['recognizes a cleaning action after a full stop', '整理桌面。清理客厅', ['整理桌面', '清理客厅']],
  ['splits an independent action after alternative clocks', '下午三点或四点开会，另外寄快递', ['下午三点或四点开会', '寄快递']],
  ['keeps pickup with its destination', '去青岛西站，接张三', ['去青岛西站，接张三']],
  ['keeps parcel retrieval with its destination', '到快递柜，取快递', ['到快递柜，取快递']],
  ['keeps the purpose of contacting a person', '联系张三，确认明天的开会时间', ['联系张三，确认明天的开会时间']],
  ['splits a timed visit starting with 到 from a second trip', '明天下午三点到张三的家吃饭，另外周五去青岛西站接人',
    ['到张三的家吃饭', '去青岛西站接人'], true],
  ['keeps an explicit second action after a trip', '去青岛西站，另外接张三', ['去青岛西站', '接张三']],
  ['keeps an explicit second action after a call', '联系张三，然后确认明天的开会时间', ['联系', '确认明天的开会时间']],
  ['preserves a clock range without scheduling a reminder', '下午三点到四点开会，另外寄快递', ['下午三点到四点开会', '寄快递']],
  ['leaves the end of a four-digit time range unscheduled', '在1530时到四点开会', ['在1530时到四点开会']]
];

for (const tail of ['周五即快递给李四', '周五给李四即快递', '周五把快递寄给李四']) {
  test('splits a parcel task and keeps its original voice text: ' + tail, async t => {
    const app = await make(t);
    app.w.Date.now = () => +new Date(2026, 11, 7, 9);
    recognize(app, '今天下午六点去青岛西站接人，另外' + tail);
    app.$('voice-to-todo').click();
    const rows = stored(app);
    assert.deepEqual(Array.from(rows, row => row.text), ['去青岛西站接人', '寄快递']);
    assert.equal(rows[0].dueAt, +new Date(2026, 11, 7, 18));
    assert.equal(rows[0].place, '青岛西站');
    assert.equal(rows[1].plannedDay, +new Date(2026, 11, 11));
    assert.equal(rows[1].dueAt, null);
    assert.deepEqual(Array.from(rows[1].people), ['李四']);
    assert.equal(rows[1].sourceText, tail);
  });
}

test('keeps the first exact reminder when the other dated clause lacks an action', async t => {
  const app = await make(t);
  app.w.Date.now = () => +new Date(2026, 11, 7, 9);
  const text = '今天下午六点去青岛西站接人，另外周五李四的快递';
  recognize(app, text);
  app.$('voice-to-todo').click();
  const rows = stored(app);
  assert.deepEqual(Array.from(rows, row => row.text), [text]);
  assert.equal(rows[0].dueAt, +new Date(2026, 11, 7, 18));
});

for (const [name, input, titles, timed] of splitBoundaries) {
  test(name, async (t) => {
    const app = await make(t);
    app.w.Date.now = () => +new Date(2026, 11, 7, 11);
    recognize(app, input);
    app.$('voice-to-todo').click();
    const rows = stored(app);
    assert.deepEqual(Array.from(rows, row => row.text), titles);
    assert.equal(rows[0].dueAt, timed ? +new Date(2026, 11, 8, 15) : null);
    if (timed) {
      assert.deepEqual(Array.from(rows, row => row.place), ['张三的家', '青岛西站']);
      assert.equal(rows[1].plannedDay, +new Date(2026, 11, 11));
    }
  });
}

test('one click stores a timed task, preserves the separate draft and can undo the alarm', async (t) => {
  const app = await make(t);
  const { $, w } = app;
  w.Date.now = () => +new Date(2026, 11, 6, 11);
  w.AppStorage.write(app.w.VoiceArchive.key, { settings: { auto: false }, entries: [
    { id: 'place1', kind: 'place', correct: '青岛', wrong: ['清岛'], enabled: true }
  ] });
  const synced = [];
  w.TodoNative.sync = rows => synced.push(rows.map(row => row.id));
  $('new-todo').value = '独立手动草稿';
  recognize(app, '明天下午三点去青岛开会');
  $('voice-to-todo').click();
  $('voice-to-todo').click();
  assert.equal(stored(app).length, 1);
  const [todo] = stored(app);
  assert.equal(todo.dueAt, +new Date(2026, 11, 7, 15));
  assert.equal(todo.place, '青岛');
  assert.equal($('new-todo').value, '独立手动草稿');
  const card = $('todo-list').querySelector('.todo');
  assert.equal(card.querySelector('.todo__place').textContent.trim(), '青岛');
  assert.equal(card.querySelector('.timefield').getAttribute('data-has-reminder'), 'true');
  card.querySelector('.timechip').click();
  assert.equal($('time-pop-layer').classList.contains('is-hidden'), false);
  w.__onNativeBack();
  $('voice-todo-undo').click();
  assert.equal(stored(app).length, 0);
  assert.ok(synced.some(ids => ids.includes(todo.id)));
  assert.equal(synced.at(-1).length, 0);
});

test('date-only, vague, invalid or multiple times never schedule a guessed alarm', async (t) => {
  const app = await make(t);
  app.w.Date.now = () => +new Date(2026, 11, 6, 11);
  for (const task of ['买牛奶', '明天交报告', '明天下午取资料', '三点参加会议',
    '在2460时做记录', '下午三点或四点买票', '明天下午三点左右开会', '15点前交报告']) {
    recognize(app, task);
    app.$('voice-to-todo').click();
  }
  assert.equal(stored(app).length, 8);
  assert.ok(stored(app).every(todo => todo.dueAt === null));
  assert.equal(app.$('todo-list').querySelector('.todo__place'), null);
});

test('voice accepts explicit four-digit times and keeps the task title', async (t) => {
  const app = await make(t);
  app.w.Date.now = () => +new Date(2026, 11, 6, 11);
  recognize(app, '在0000时登记今天的结果');
  app.$('voice-to-todo').click();
  const [todo] = stored(app);
  assert.equal(todo.text, '登记今天的结果');
  assert.equal(todo.dueAt, +new Date(2026, 11, 7, 0, 0));
});

test('stores a builtin place without creating a personal glossary term', async (t) => {
  const app = await make(t);
  recognize(app, '去伦敦开会');
  app.$('voice-to-todo').click();
  assert.equal(stored(app)[0].place, '伦敦');
  assert.equal(app.$('todo-list').querySelector('.todo__place').textContent.trim(), '伦敦');
});

test('a private address label and a pickup destination stay with their own local tasks', async (t) => {
  const app = await make(t);
  app.w.Date.now = () => +new Date(2026, 11, 6, 11);
  recognize(app, '去张三的家吃饭');
  app.$('voice-to-todo').click();
  recognize(app, '明天下午三点去七橙菜鸟驿站拿快递');
  app.$('voice-to-todo').click();
  const [home, pickup] = stored(app);
  assert.equal(home.place, '张三的家');
  assert.equal(home.dueAt, null);
  assert.equal(pickup.place, '七橙菜鸟驿站');
  assert.equal(pickup.dueAt, +new Date(2026, 11, 7, 15));
  assert.equal(app.w.VoiceArchive.load().entries.length, 0);
  assert.equal(app.w.VoiceCorrection.shared().rules.length, 0);
});

test('stores an offline transport label with the original sentence and reminder', async (t) => {
  const app = await make(t);
  app.w.Date.now = () => +new Date(2026, 11, 6, 11);
  const text = '明天下午三点去五四广场站换乘';
  recognize(app, text);
  app.$('voice-to-todo').click();
  const [todo] = stored(app);
  assert.equal(todo.text, text);
  assert.equal(todo.place, '五四广场站');
  assert.equal(todo.dueAt, +new Date(2026, 11, 7, 15));
  assert.equal(app.$('todo-list').querySelector('.todo__place').textContent.trim(), '五四广场站');
});

test('one voice submission splits independent actions, keeps their people and distinguishes a date from an alarm', async (t) => {
  const app = await make(t);
  const { $, w } = app;
  w.Date.now = () => +new Date(2026, 11, 7, 11);
  const nativePlans = [];
  w.TodoNative.sync = rows => nativePlans.push(rows.map(row => row.id));
  $('new-todo').value = '现有手动草稿';
  recognize(app, '明天下午三点和张三开会讨论项目进度，另外周五要寄快递给李四');
  $('voice-to-todo').click();
  $('voice-to-todo').click();
  const rows = stored(app);
  assert.equal(rows.length, 2);
  const [meeting, parcel] = rows;
  assert.equal(meeting.text, '开会讨论项目进度');
  assert.equal(meeting.dueAt, +new Date(2026, 11, 8, 15));
  assert.deepEqual(Array.from(meeting.people), ['张三']);
  assert.equal(parcel.text, '寄快递');
  assert.equal(parcel.dueAt, null);
  assert.equal(parcel.plannedDay, +new Date(2026, 11, 11));
  assert.deepEqual(Array.from(parcel.people), ['李四']);
  assert.equal(parcel.sourceText, '周五要寄快递给李四');
  assert.equal($('new-todo').value, '现有手动草稿');
  assert.equal(nativePlans.length, 1);
  assert.equal($('todo-list').querySelector('.todo__date').textContent, '本周五');
  $('voice-todo-undo').click();
  assert.equal(stored(app).length, 0);
  assert.equal(nativePlans.at(-1).length, 0);
});

test('splits two clearly timed tasks even when dictation has no punctuation, with separate places', async (t) => {
  const app = await make(t);
  app.w.Date.now = () => +new Date(2026, 11, 7, 11);
  recognize(app, '明天下午三点去青岛西站接人明天下午四点去大兴机场接机');
  app.$('voice-to-todo').click();
  const rows = stored(app);
  assert.deepEqual(Array.from(rows, row => row.place), ['青岛西站', '大兴机场']);
  assert.deepEqual(Array.from(rows, row => row.dueAt), [
    +new Date(2026, 11, 8, 15), +new Date(2026, 11, 8, 16)
  ]);
});

test('finds the named person when the clause also starts with a destination', async (t) => {
  const app = await make(t);
  app.w.Date.now = () => +new Date(2026, 11, 7, 11);
  recognize(app, '明天下午三点在青岛和张三开会，另外周五和李四在北京寄快递');
  app.$('voice-to-todo').click();
  const rows = stored(app);
  assert.deepEqual(Array.from(rows, row => row.place), ['青岛', '北京']);
  assert.deepEqual(Array.from(rows, row => row.people.join('、')), ['张三', '李四']);
});

test('keeps a single objective and alternative venues together', async (t) => {
  const app = await make(t);
  for (const text of ['开会，讨论项目进度', '买苹果和香蕉', '下午三点或四点去北京开会', '去北京或上海开会']) {
    recognize(app, text);
    app.$('voice-to-todo').click();
  }
  const titles = Array.from(stored(app), row => row.text);
  assert.deepEqual(titles, ['开会，讨论项目进度', '买苹果和香蕉', '下午三点或四点去北京开会', '去北京或上海开会']);
});

test('a multi-task write failure leaves the entire input available and persists neither row', async (t) => {
  const app = await make(t);
  const write = app.w.AppStorage.write;
  const text = '买牛奶，另外去菜鸟驿站取快递';
  app.w.AppStorage.write = (key, value) => !key.startsWith('todos:') && write(key, value);
  recognize(app, text);
  app.$('voice-to-todo').click();
  assert.equal(stored(app).length, 0);
  assert.equal(app.$('voice-edit').value, text);
  app.w.AppStorage.write = write;
  app.$('voice-to-todo').click();
  assert.equal(stored(app).length, 2);
});

test('number candidates can be adopted and restored before saving', async (t) => {
  const app = await make(t);
  const { $, w } = app;
  recognize(app, '动一二三四五六七八沟');
  assert.ok(!$('add-digit-fix').classList.contains('is-hidden'));
  assert.ok($('voice-layer').contains($('add-digit-fix')));
  const original = $('voice-edit').value;
  $('add-digit-adopt').click();
  assert.equal($('voice-edit').value, '0123456789');
  $('add-digit-undo').click();
  assert.equal($('voice-edit').value, original);
  $('add-digit-adopt').click();
  $('voice-edit').value = '手工修改';
  $('voice-edit').dispatchEvent(new w.Event('input', { bubbles: true }));
  assert.ok($('add-digit-fix').classList.contains('is-hidden'));
  $('voice-to-todo').click();
  assert.equal(stored(app)[0].text, '手工修改');
});

test('save failure keeps the voice input available and retry stores one item', async (t) => {
  const app = await make(t);
  const write = app.w.AppStorage.write;
  app.w.AppStorage.write = (key, value) => !key.startsWith('todos:') && write(key, value);
  recognize(app, '现在检查设备');
  app.$('voice-to-todo').click();
  assert.equal(stored(app).length, 0);
  assert.equal(app.$('voice-edit').value, '现在检查设备');
  app.w.AppStorage.write = write;
  app.$('voice-to-todo').click();
  assert.equal(stored(app).length, 1);
});
