const {test}=require('node:test');
const assert=require('node:assert/strict');
const {DatabaseSync}=require('node:sqlite');
process.env.APP_ASSETS_DIR=require('node:path').resolve('assets');
const {make,sleep}=require('../../lab1/tests/app-env.cjs');
async function setup(t){
 const db=new DatabaseSync(':memory:');t.after(()=>db.close());
 const env=await make(t,{database:db});
 const put=db.prepare('INSERT INTO memo (id,userId,title,body,updatedAt) VALUES(?,?,?,?,?)');
 for(let i=0;i<500;i++)put.run('n'+i,env.user,'共同测试'+i,'共同测试记录',i+1);
 return {...env,db};
}
test('500 notes: related after 200, scoped batch and no per-row tags',async t=>{
 const {w,user,db}=await setup(t);
 db.prepare("UPDATE memo SET updatedAt=? WHERE id='n498'").run(Date.now());
 const ids=Array.from({length:501},(_,i)=>'n'+i);
 w.IndexStore={tokenize:()=>["共同"],available:()=>true,query:()=>ids.map(memoId=>({memoId,term:'共同',field:'body'}))};
 const query=w.Db.query;let queries=0;
 w.Db.query=(sql,p)=>{queries++;return query(sql,p)};
 const out=w.LinkService.related(user,'n0',500);
 console.log('SQL',queries,'related',out.length);
 assert.ok(out.some(v=>v.memo.id==='n498'));
 assert.ok(out.every(v=>v.memo.userId===user));
 assert.ok(queries<15);
});
test('saving a note preserves unaffected rows and refreshes edited preview',async t=>{
 const {w,$,user}=await setup(t);
 $('tab-memos').click();
 const row=i=>$('memo-list').querySelector('[data-id="n'+i+'"]');
 const stable=row(2);
 row(8).querySelector('.memo__main').click();
 $('memo-body-input').value='新正文';$('memo-body-input').dispatchEvent(new w.Event('input'));
 $('memo-close').click();
 assert.equal(w.MemoService.get(user,'n8').body,'新正文');
 assert.match(row(8).textContent,/新正文/);
 assert.ok(stable && stable===row(2));
});

test('related notes with shared tags exclude foreign and deleted candidates',async t=>{
 const {db,w,user}=await setup(t);
 db.prepare("UPDATE memo SET userId='other' WHERE id='n1'").run();
 db.prepare("UPDATE memo SET deletedAt=1 WHERE id='n2'").run();
 for(const id of ['n0','n1','n2','n490']) db.prepare('INSERT INTO derived(userId,memoId,kind,payload) VALUES(?,?,?,?)').run(user,id,'tags',JSON.stringify({tags:['共同标签']}));
 w.IndexStore={available:()=>true,tokenize:()=>['共同'],query:()=>['n1','n2','n490'].map(memoId=>({memoId,term:'共同',field:'body'}))};
 const out=w.LinkService.related(user,'n0',3);
 assert.equal(out.length,1);assert.equal(out[0].memo.id,'n490');assert.equal(out[0].shared[0],'共同标签');
});
test('tag appearance and removal refresh cached rows, timings omit text',async t=>{
 const {db,w,user,$}=await setup(t);
 const open=()=>$('tab-memos').click();
 open();
 db.prepare('INSERT INTO derived(userId,memoId,kind,payload) VALUES(?,?,?,?)').run(user,'n3','tags',JSON.stringify({tags:['私有文字']}));
 open();assert.match($('memo-list').textContent,/私有文字/);
 db.prepare("DELETE FROM derived WHERE memoId='n3'").run();
 open();assert.doesNotMatch($('memo-list').textContent,/私有文字/);
 const log=w.lab35Timing();assert.ok(log.length>0);assert.doesNotMatch(JSON.stringify(log),/私有文字|共同测试/);
 log[0][0]='changed';assert.notEqual(w.lab35Timing()[0][0],'changed');
});
