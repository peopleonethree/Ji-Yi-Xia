const fs=require('node:fs'),path=require('node:path'),test=require('node:test'),assert=require('node:assert/strict');
process.env.APP_ASSETS_DIR=path.resolve('assets');
process.env.APP_SOURCE_FILE=path.resolve('qa-review49.js');
const anchor='function splitVoiceTodo(text, now, known) {';
const src=fs.readFileSync('assets/js/app.js','utf8');
assert.ok(src.includes(anchor));
fs.writeFileSync(process.env.APP_SOURCE_FILE,src.replace(anchor,'window.qa49={enterVoiceReview,reviewOptions,el,state,deleteTodo,removeTodosByIds};'+anchor));
const {make,sleep}=require(path.resolve(process.env.LAB49_APP_ENV || path.join(__dirname,'../../lab1/tests/app-env.cjs')));
async function setup(t){
 const {w}=await make(t); w.eval(fs.readFileSync('assets/js/name-pinyin.js','utf8'));
 const q=w.qa49;
 function buttons(){return [...w.document.querySelectorAll('#lab46-options button')];}
 function pick(name){const b=buttons().find(x=>x.textContent===name);assert.ok(b,'candidate '+name+' in '+buttons().map(x=>x.textContent).join('|'));b.click();}
 return {q,pick,w,buttons};
}
test('lab49 实际误听候选覆盖：S1/S3/S4/S5观察形态可手选修复',async t=>{
 const {q,pick,w}=await setup(t);
 // S1-1: 第一处合理司 + 动作 + 末尾你司，分别按位置手选，不自动改。
 let raw='嗯嗯嗯嗯嗯嗯明天下午三点合理司开会另外周五即快递给你司';q.enterVoiceReview(raw);assert.equal(q.el.voiceEdit.value,raw);
 assert.ok(q.reviewOptions(raw).some(x=>x.from==='你司'&&x.to==='李思'));pick('去掉开头“嗯嗯…”');pick('合理司 → 和李斯');pick('即快递 → 寄快递');pick('你司 → 李思');
 assert.equal(q.el.voiceEdit.value,'明天下午三点和李斯开会另外周五寄快递给李思');
 // S3-2自然：礼四祭快递，动作和姓名均给手选候选，原文不自动变。
 raw='今天早上六点去青岛西站接人另外周五给礼四祭快递';q.enterVoiceReview(raw);assert.equal(q.el.voiceEdit.value,raw);
 pick('祭快递 → 寄快递');pick('礼四 → 李四');assert.equal(q.el.voiceEdit.value,'今天早上六点去青岛西站接人另外周五给李四寄快递');
 // S4-2自然：儿化土地+语气词，里斯给三位姓名候选；保持几块儿地原文。
 raw='今天早上六点去青岛西站接人 另外周五给里斯几块儿地啊';q.enterVoiceReview(raw);assert.ok(q.reviewOptions(raw).some(x=>x.from==='里斯'&&x.to==='李四'));pick('里斯 → 李四');
 assert.equal(q.el.voiceEdit.value,'今天早上六点去青岛西站接人 另外周五给李四几块儿地啊');
 // S4-1正常：李信为观察到的误听，给三位候选；同一轮仍保留手工几块地候选（lab46既有约定），不自动改。
 raw='今天早上六点去青岛西站接人，另外周五给李信几块地';q.enterVoiceReview(raw);assert.equal(q.el.voiceEdit.value,raw);pick('李信 → 李四');assert.equal(q.el.voiceEdit.value,'今天早上六点去青岛西站接人，另外周五给李四几块地');
 // S5-1：打兴机场 + 张三挤快递 + 尾音你，地点/动作候选均在；点了才改，尾音不自动消失。
 raw='明天下午两点去青岛西站接人，另外明天下午四点去打兴机场接机还有周五给张三挤快递 你';q.enterVoiceReview(raw);assert.equal(q.el.voiceEdit.value,raw);
 assert.ok(q.reviewOptions(raw).some(x=>x.from==='打兴机场'&&x.to==='大兴机场'));assert.ok(q.reviewOptions(raw).some(x=>x.from==='挤快递'&&x.to==='寄快递'));pick('打兴机场 → 大兴机场');pick('挤快递 → 寄快递');pick('去掉末尾语气词');
 assert.equal(q.el.voiceEdit.value,'明天下午两点去青岛西站接人，另外明天下午四点去大兴机场接机还有周五给张三寄快递');
});
test('lab49 负例/旧候选保持：不自动改字或误给动作候选',async t=>{
 const {q}=await setup(t);
 for(const s of ['明天下午三点和里斯开会，另外周五即快递给里斯','周五给李思 即快递','周五帮张三寝快递','挤快递给李思','即快地给李思','既快地给李思','几块地给李师']){
  q.enterVoiceReview(s);assert.equal(q.el.voiceEdit.value,s,'preview must remain raw');assert.ok(q.reviewOptions(s).length>0);
 }
 for(const s of ['农田里分配几块地给李师','给李四几块地种植','几块地','联合开会']){
  assert.ok(!q.reviewOptions(s).some(x=>x.to==='寄快递'&&x.from!=='李斯'&&x.from!=='李思'&&x.from!=='李四'),s);
 }
 assert.ok(!q.reviewOptions('联合开会').some(x=>['和李四','和李思','和李斯'].includes(x.to)));
});
test('lab49 误删保护：同坐标快速二击被防抖，单删6.5秒可Undo并重排提醒',async t=>{
 const {q,w}=await setup(t),cleared=[],syncs=[];
 w.TodoNative.dismissDeletedReminders=ids=>cleared.push([...ids]);
 w.TodoNative.sync=todos=>syncs.push(todos.map(x=>x.id));
 q.enterVoiceReview('明天下午三点和李斯开会另外周五寄快递给李思');q.el.voiceToTodo.click();
 const [a,b]=q.state.todos;assert.equal(q.state.todos.length,2);
 const ids=()=>Array.from(q.state.todos,x=>x.id);
 const beforeIds=ids();
 // 第一次点击删除 A，按钮出现；紧接同坐标第二次点击此刻若落到B，被700ms防抖拒绝。
 q.deleteTodo(a.id);
 assert.deepEqual(ids(),[b.id]);assert.deepEqual(cleared,[[a.id]]);
 const undo=w.document.getElementById('todo-delete-undo');assert.ok(undo);assert.equal(undo.textContent,'撤销');assert.match(q.el.toast.textContent,/已删除/);
 assert.ok(q.el.toast.classList.contains('has-action'),'action toast escapes clipped bottom snackbar');
 q.deleteTodo(b.id);
 assert.deepEqual(ids(),[b.id],'rapid adjacent delete ignored');assert.equal(cleared.length,1);
 undo.click();
 assert.deepEqual(ids(),beforeIds,'undo restores original order');assert.deepEqual(Array.from(syncs.at(-1)),beforeIds,'native sync re-arms restored record');assert.equal(q.el.toast.textContent,'已撤销删除');assert.ok(!q.el.toast.classList.contains('has-action'),'normal toast restored to bottom style');
 // 750ms后用户有意删B正常生效，再撤销恢复。
 await sleep(760);q.deleteTodo(b.id);assert.deepEqual(ids(),[a.id]);const u2=w.document.getElementById('todo-delete-undo');assert.ok(u2);u2.click();assert.deepEqual(ids(),beforeIds);
});
test('lab49 候选修复后解析：S5三件正确带人物地点，S1不再变成一大条',async t=>{
 const {q,pick}=await setup(t);
 q.enterVoiceReview('明天下午两点去青岛西站接人，另外明天下午四点去打兴机场接机还有周五给张三挤快递 你');
 for(const f of ['打兴机场 → 大兴机场','挤快递 → 寄快递','去掉末尾语气词'])pick(f);
 q.el.voiceToTodo.click();
 assert.equal(q.state.todos.length,3);
 assert.deepEqual(Array.from(q.state.todos,t=>({text:t.text,people:Array.from(t.people),place:t.place})) ,[
  {text:'去青岛西站接人',people:[],place:'青岛西站'},{text:'去大兴机场接机',people:[],place:'大兴机场'},{text:'寄快递',people:['张三'],place:''}
 ]);
 assert.ok(q.state.todos[0].dueAt&&q.state.todos[1].dueAt&&q.state.todos[0].dueAt<q.state.todos[1].dueAt);
 assert.deepEqual(Array.from(q.state.todos[2].people),['张三']);
 q.enterVoiceReview('嗯嗯嗯嗯嗯嗯明天下午三点合理司开会另外周五即快递给你司');
 for(const f of ['去掉开头“嗯嗯…”','合理司 → 和李斯','即快递 → 寄快递','你司 → 李思'])pick(f);
 q.el.voiceToTodo.click();assert.equal(q.state.todos.length,5);
 assert.deepEqual(Array.from(q.state.todos.slice(3),t=>({text:t.text,people:Array.from(t.people)})),[{text:'开会',people:['李斯']},{text:'寄快递',people:['李思']}]);
});
