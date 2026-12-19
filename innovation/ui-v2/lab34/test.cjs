const assert=require('node:assert/strict');
const {test}=require('node:test');
const {DatabaseSync}=require('node:sqlite');
process.env.APP_ASSETS_DIR=require('node:path').resolve('assets');
const {make,sleep}=require('../../lab1/tests/app-env.cjs');
test('500 notes: search reset, bounded reads, ignored late result',async t=>{
 const db=new DatabaseSync(':memory:');t.after(()=>db.close());
 const {w,user,$}=await make(t,{database:db});
 for(let i=0;i<500;i++)db.prepare('INSERT INTO memo (id,userId,title) VALUES(?,?,?)').run('n'+i,user,'NOTE'+i);
 db.prepare('INSERT INTO derived(userId,memoId,kind,payload) VALUES(?,?,?,?)').run(user,'n3','tags',JSON.stringify({tags:['保留标签']}));
 let calls=0;const query=w.Db.query;
 w.Db.query=(sql,p)=>{if(/FROM derived/i.test(sql))calls++;return query(sql,p)};
 $('tab-memos').click();
 const count=()=>$('memo-list').children.length;
 assert.equal(count(),500);assert.match($('memo-list').textContent,/保留标签/);
 console.log('derived queries per 500:',calls);
 assert.ok(calls<6);
 const change=q=>{$('memo-search').value=q;$('memo-search').dispatchEvent(new w.Event('input'));};
 let late;w.SearchService.hybrid=(owner,q,callback)=>{late=callback;callback({items:[],final:false})};
 for(let i=0;i<3;i++){
  change('no-hit');await sleep(200);assert.equal(count(),0);
  change('');assert.equal(count(),500);late({items:[],final:true});assert.equal(count(),500);
 }
});
test('large todo row identity, selection, reordering and completion',async t=>{
 const {w,user,backing}=await make(t);
 const all=Array.from({length:120},(_,i)=>({id:'test'+i,text:'test'+i,createdAt:Date.now()+i,done:false}));
 w.AppStorage.write('todos:'+user,all);
 const next=await make(t,{store:backing}),$=next.$;
 $('todo-mode-list').click();
 const list=$('todo-list'),rows=()=>list.querySelectorAll('.todo');
 assert.equal(rows().length,120);
 const first=rows()[0],second=rows()[1];
 $('todo-select').click();
 assert.equal(rows()[0],first);first.querySelector('input').click();
 assert.ok(first.classList.contains('is-selected'));
 $('todo-select').click();assert.equal(first.querySelector('input').checked,false);
 first.querySelector('input').click();$('confirm-ok').click();await sleep(300);
 assert.equal(rows().length,119);assert.equal(rows()[0],second);
 $('todo-mode-journal').click();assert.equal(rows().length,119);
 assert.ok(list.querySelector('.todo-group-heading'));
});
test('name and TSV controls survive cleanup, deduplication and persistence',async t=>{
 const {w,user,$}=await make(t);$('open-message-workbench').click();$('workbench-library-tab').click();
 $('word-names-text').value='蓝小沐、青星河、蓝小沐';$('word-import-names').click();
 const data=()=>w.AppStorage.read('message-vocabulary:v1:'+user,[]);
 assert.equal(data().length,2);
 async function file(id,text){
 const el=$(id);Object.defineProperty(el,'files',{value:[new w.File([text],'test.txt')],configurable:true});
 el.dispatchEvent(new w.Event('change'));await sleep(100);
 }
 await file('word-names-file','蓝小沐、江云舟');assert.equal(data().length,3);
 await file('word-calls-file','2026-12-18 12:30\t蓝小沐\t微信\t测试');
 assert.equal(w.AppStorage.read('message-directory:v1:'+user,{}).imported.length,1);
});
test('2500 entries: atomic name rejection',async t=>{
 const {w,user,$}=await make(t),key='message-vocabulary:v1:'+user;
 w.AppStorage.write(key,Array.from({length:2500},(_,i)=>({id:''+i,kind:'人名',standard:'测试'+i})));
 $('open-message-workbench').click();$('word-names-text').value='江云舟';$('word-import-names').click();
 assert.match($('word-status').textContent,/容量/);assert.equal(w.AppStorage.read(key,[]).length,2500);
});
test('recovery requires supplied entries and owner confirmation; never reads foreign terms into account',async t=>{
 const {w,$}=await make(t);const a=w.VoiceArchive;
 w.AppStorage.write('voiceArchive',{entries:[{correct:'旧账号私有',wrong:[]}]});
 $('open-voice-archive').click();
 const btn=w.document.querySelector('[data-recover]');assert.ok(btn);
 w.prompt=()=> '蓝宇站 | 蓝雨站';w.confirm=()=>false;btn.click();assert.equal(a.load().entries.length,0);
 w.confirm=()=>true;btn.click();btn.click();
 assert.equal(a.load().entries.length,1);assert.equal(a.load().entries[0].correct,'蓝宇站');
 assert.equal(w.AppStorage.read('voiceArchive',{}).entries[0].correct,'旧账号私有');
});
