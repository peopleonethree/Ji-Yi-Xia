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

test('search restores only unchanged cards and releases rows on tab change',async t=>{
 const {w,$,db}=await setup(t);
 $('tab-memos').click();
 const list=$('memo-list'), input=$('memo-search');
 const at=id=>list.querySelector('[data-id="'+id+'"]');
 const a=at('n2'),b=at('n3');
 assert.ok(list.classList.contains('long-list'));
 const search=async value=>{
   input.value=value;input.dispatchEvent(new w.Event('input'));await sleep(450);
 };
 await search('ABSENT-NO-MATCH');
 assert.equal(list.children.length,0);
 assert.ok(!list.classList.contains('long-list'));
 db.prepare("UPDATE memo SET title='新标题' WHERE id='n3'").run();
 await search('');
 assert.equal(at('n2'),a);
 assert.notEqual(at('n3'),b);assert.match(at('n3').textContent,/新标题/);
 await search('ABSENT-NO-MATCH');$('tab-todos').click();$('tab-memos').click();await search('');
 assert.notEqual(at('n2'),a);
});
test('large list: materialize full reminder controls and clear without losing the task',async t=>{
 const env=await make(t);
 env.w.AppStorage.write('todos:'+env.user,Array.from({length:450},(_,i)=>({id:'r'+i,text:'事项'+i,createdAt:i+1,done:false})));
 const {$}=await make(t,{store:env.backing});
 const row=()=>$('todo-list').querySelector('[data-id="r2"]');
 assert.ok($('todo-list').classList.contains('long-list'));
 assert.equal(row().querySelector('.timefield__clear'),null);
 row().querySelector('.timechip').click();
 $('time-pop-presets').querySelector('[data-minutes="30"]').click();
 if(!$('time-pop-layer').classList.contains('is-hidden'))$('time-pop-ok').click();
 assert.equal(row().querySelector('.timefield').dataset.hasReminder,'true');
 row().querySelector('.timefield__clear').click();
 assert.equal(row().querySelector('.timefield').dataset.hasReminder,'false');
 assert.equal($('todo-list').querySelectorAll('.todo').length,450);
});

test('block boundaries keep row identities, order and selection after insertion',async t=>{
 const env=await make(t);
 const all=Array.from({length:513},(_,i)=>({id:'t'+i,text:'记录'+i,createdAt:i+1,done:false}));
 env.w.AppStorage.write('todos:'+env.user,all);
 const {$,w}=await make(t,{store:env.backing});
 const rows=()=>Array.from($('todo-list').querySelectorAll('.todo'));
 const before=rows();
 assert.ok($('todo-list').querySelectorAll('.todo-block').length>=17);
 $('todo-select').click();
 for(const i of [0,31,32,511,512])before[i].querySelector('.todo__check').click();
 assert.match($('todo-selection-count').textContent,/已选 5 项/);
 $('todo-select').click();
 assert.ok(rows().every(r=>!r.querySelector('.todo__check').checked));
 $('new-todo').value='新事项';$('new-todo').dispatchEvent(new w.Event('input'));$('add-btn').click();
 const after=rows();
 assert.equal(after.length,514);
 const original=after.filter(r=>r.querySelector('.todo__text').textContent!=='新事项');
 assert.ok(original.every((r,i)=>r===before[i]));
 assert.equal(new Set(after.map(r=>r.dataset.id)).size,514);
});
