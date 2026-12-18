const assert=require('node:assert/strict');
const {test}=require('node:test');
const path=require('node:path');
process.env.APP_ASSETS_DIR=path.resolve('assets');
const {make,sleep}=require('../../lab1/tests/app-env.cjs');
const fixtures=()=>[{kind:'place',correct:'蓝宇站',wrong:['蓝雨站'],note:'甲专属'}];
test('A to B to guest to A: private archive, history and debounce stay scoped; shared rules available',async t=>{
 const {w,$,user}=await make(t);
 const {AppAuth:auth,VoiceArchive:a,VoiceCorrection:c,AppStorage:store}=w;
 assert.equal(a.key,'voiceArchive:'+user);
 assert.equal(a.mergeEntries(fixtures()).added,1);
 c.syncPublic({schemaVersion:1,rules:[{kind:'place',correct:'北京',wrong:['北经']}]},'test');
 assert.equal(c.receive('蓝雨站北经','voice','voice-realtime'),'蓝宇站北京');
 $('open-voice-archive').click();
 $('va-dialog-search').value='甲的查询';
 assert.equal((await auth.register('guest_test_b','abc12345')).ok,true);
 w.VoiceHost.result('蓝雨站');
 auth.logout();
 assert.equal(a.load().entries.length,0);
 assert.equal(a.exportText(),'');
 assert.equal($('va-dialog-search').value,'');
 assert.equal(c.pending.voice.length,0);
 assert.equal((await auth.login('guest_test_b','abc12345')).ok,true);
 assert.equal(c.history(user).length,0);
 assert.equal(a.load().entries.length,0);
 assert.equal(c.receive('蓝雨站北经','voice','voice-realtime'),'蓝雨站北京');
 await sleep(490);
 assert.equal(a.load().entries.length,0);
 assert.equal(a.mergeEntries([{correct:'乙专属',wrong:[]}]).added,1);
 auth.logout();
 assert.ok(auth.startGuest().ok);
 assert.equal(a.load().entries.length,0);
 auth.logout();
 assert.equal((await auth.login(user,'abc12345')).ok,true);
 assert.equal(a.load().entries[0].correct,'蓝宇站');
 assert.equal(a.load().entries.length,1);
 assert.ok(c.history(user).length);
 assert.ok(!a.exportText().includes('乙专属'));
});
test('unowned archive is preserved but invisible to current session',async t=>{
 const {w}=await make(t);
 const old={entries:fixtures()};
 w.AppStorage.write('voiceArchive',old);
 assert.equal(w.VoiceArchive.exportText(),'');
 assert.equal(w.VoiceCorrection.receive('蓝雨站','voice','voice-realtime'),'蓝雨站');
 assert.equal(w.AppStorage.read('voiceArchive').entries[0].note,'甲专属');
});

function voice(app,text) {
  app.$('voice-btn').click();app.$('voice-stop').click();app.w.VoiceHost.result(text);
}
function save(app,text) {
  voice(app,text);app.$('voice-to-todo').click();
  return app.w.AppStorage.read('todos:'+app.user,[]);
}
for(const mode of ['local','shared','both']) test('C07/08/13/14/15/36/27-29 '+mode,async t=>{
 const app=await make(t),{w,$}=app;
 w.Date.now=()=>+new Date(2026,11,14,10);
 w.VoiceCorrection.setRuleSource(mode);
 const mon=+new Date(2026,11,15),fri=+new Date(2026,11,18);
 for(const [text,person,day,count] of [
  ['周五给李四寄快递','李四',fri,1],['明天整理资料','',mon,1],
  ['去青岛西站，接张三','张三',null,1],['联系张三，确认明天的开会时间','张三',null,1],
  ['去青岛西站，另外接张三','张三',null,2],['明天去云占检查设备','',mon,1]
 ]){
   const before=w.AppStorage.read('todos:'+app.user,[]).length;
   const rows=save(app,text);
   assert.equal(rows.length,before+count,text);
   const row=rows.at(-1);
   assert.deepEqual(Array.from(row.people),person?[person]:[],text);
   assert.equal(row.plannedDay,day,text);
   assert.equal(row.dueAt,null,text);
   if(count===2)assert.equal(rows.at(-2).people.length,0);
 }
 for(const [word,n] of [['两千','2000'],['两百二十二','222'],['两万两千二百二十二','22222']]){
  voice(app,'记录数量'+word);
  assert.ok(!$('add-digit-fix').classList.contains('is-hidden'),word);
  $('add-digit-adopt').click();assert.equal($('voice-edit').value,'记录数量'+n);
  $('add-digit-undo').click();assert.equal($('voice-edit').value,'记录数量'+word);
  $('add-digit-adopt').click();$('voice-to-todo').click();
  assert.equal(w.AppStorage.read('todos:'+app.user,[]).at(-1).text,'记录数量'+n);
 }
});
test('negative cases, pickup without comma, ordinary speech',async t=>{
 const app=await make(t);
 for(const text of ['接电话','去取快递','接包裹','去青岛西站接人','千万要记得','两三件事']){
  const row=save(app,text).at(-1);assert.equal(row.text,text);assert.equal(row.people.length,0);
 }
 const row=save(app,'去青岛西站接张三').at(-1);assert.equal(row.place,'青岛西站');assert.equal(row.people[0],'张三');
});
test('archive metadata roundtrip including no aliases, old two columns and deduplication',async t=>{
 const {w}=await make(t), a=w.VoiceArchive;
 const original='蓝宇站 | 蓝雨站、兰宇站 | 场景：出行 | 口音：前后鼻音 | 备注：青岛、胶州，周五';
 const data=a.splitBulk(original+'\n第二条 | 备注：只有备注\n1. 欧阳明宇｜欧阳明雨、欧阳明语');
 assert.equal(a.mergeEntries(data).added,3);
 assert.equal(a.exportText().split('\n')[0],original);
 const back=a.splitBulk(a.exportText());
 assert.deepEqual(Array.from(back[0].wrong),['蓝雨站','兰宇站']);
 assert.equal(back[0].scene,'出行');assert.equal(back[0].accent,'前后鼻音');
 assert.equal(back[0].note,'青岛、胶州，周五');assert.equal(back[1].wrong.length,0);
 assert.equal(back[2].wrong.length,2);assert.equal(a.mergeEntries(back).added,0);
});
test('deleting a disposable account never exposes its rules or history on re-registration',async t=>{
 const {w,user}=await make(t);
 w.VoiceArchive.mergeEntries(fixtures());
 w.VoiceCorrection.receive('蓝雨站','voice','voice-realtime');
 assert.ok(w.AppAuth.deleteAccount(user).ok);
 assert.ok((await w.AppAuth.register(user,'abc12345')).ok);
 assert.ok((await w.AppAuth.login(user,'abc12345')).ok);
 assert.equal(w.VoiceArchive.load().entries.length,0);
 assert.equal(w.VoiceCorrection.history(user).length,0);
});
test('precise time and escort, date-only pair and number strings stay separate',async t=>{
 const app=await make(t);
 app.w.Date.now=()=>+new Date(2026,11,14,10);
 const row=save(app,'明天下午三点陪王五去青岛西站').at(-1);
 assert.equal(row.dueAt,+new Date(2026,11,15,15));
 assert.equal(row.people[0],'王五');assert.equal(row.place,'青岛西站');
 const [a,b]=save(app,'周五给李四寄快递，另外明天整理资料').slice(-2);
 assert.equal(a.people[0],'李四');assert.equal(b.people.length,0);
 assert.equal(a.plannedDay,+new Date(2026,11,18));assert.equal(b.plannedDay,+new Date(2026,11,15));
 assert.equal(a.dueAt,null);assert.equal(b.dueAt,null);
 assert.equal(save(app,'记录号码洞幺两三四五六拐八勾').at(-1).text,'记录号码0123456789');
});
