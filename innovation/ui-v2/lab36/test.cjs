const {test}=require('node:test'),assert=require('node:assert/strict');
process.env.APP_ASSETS_DIR=require('node:path').resolve('assets');
const {make,sleep}=require('../../lab1/tests/app-env.cjs');
async function setup(t,n=180){
 const {w,user,backing}=await make(t);
 const all=Array.from({length:n},(_,i)=>({id:'qa'+i,text:'合成'+i,createdAt:100000+i,done:i%3===0,completedAt:i%3===0?200000+i:null}));
 all[1].place='青岛西站'; all[2].people=['张三'];
 w.AppStorage.write('todos:'+user,all);
 return make(t,{store:backing});
}
test('batch selection preserves structured rows and does not re-render list',async t=>{
 const {w,$}=await setup(t);
 const item=()=>$('todo-list').querySelector('[data-id="qa1"]');
 const before=item(),count=w.lab35Timing().filter(x=>x[0]==='todos').length;
 $('todo-select').click();$('todo-all').click();
 assert.equal($('todo-selection-count').textContent,'已选 120 项');
 assert.ok(before===item());assert.ok(before.querySelector('input').checked);
 $('todo-select').click();assert.ok(!item().querySelector('input').checked);
 assert.equal(item().querySelector('input').getAttribute('aria-label'),'确认完成');
 assert.equal(w.lab35Timing().filter(x=>x[0]==='todos').length,count);
});
test('archive reuses unchanged rows and preserves selection, restore removes exactly one',async t=>{
 const {$}=await setup(t);
 $('tab-archive').click();
 const rows=()=>$('archive-list').querySelectorAll('.arc');
 const row=rows()[0];assert.equal(rows().length,60);
 row.querySelector('.arc__box').click();
 $('tab-todos').click();$('tab-archive').click();
 assert.ok(row===rows()[0]);assert.ok(row.querySelector('.arc__box').checked);
 row.querySelector('.arc__restore').click();await sleep(60);
 assert.equal(rows().length,59);assert.ok(!row.isConnected);
});
test('plain rows preserve text, clock, expand and delete controls',async t=>{
 const {$}=await setup(t);
 const row=$('todo-list').querySelector('[data-id="qa4"]');
 const text=row.querySelector('.todo__text');
 assert.equal(text.textContent,'合成4');text.click();assert.ok(text.classList.contains('is-expanded'));
 assert.match(row.querySelector('.todo__delete').getAttribute('aria-label'),/合成4/);
 row.querySelector('.timechip').click();assert.ok(!$('time-pop-layer').classList.contains('is-hidden'));assert.equal(row.querySelector('.timechip').getAttribute('aria-haspopup'),'dialog');
});
