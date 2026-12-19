const {execFileSync}=require('node:child_process'),fs=require('node:fs'),ok=require('node:assert/strict');
const adb=(...args)=>execFileSync('D:/MovedData/AndroidSdk/platform-tools/adb.exe',['-s','emulator-'+({small:5674,medium:5676,large:5678,update:5680,fresh:5682,media:5684})[process.argv[3]||'small'],...args],{encoding:'utf8',timeout:20000}).trim();
async function fixture(mode,tier,round){
 if(mode==='ready'){
   const expected={small:75,medium:750,large:3750}[tier];
   if(!expected||AppAuth.currentUser()?.key!=='qa1214_'+tier)throw Error('wrong session');
   const start=performance.now();
   while(document.querySelectorAll('#todo-list .todo').length!==expected){
    if(performance.now()-start>30000)throw Error('pending mismatch');
    await new Promise(r=>setTimeout(r,80));
   }
   await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
   const btn=document.getElementById('todo-select');
   if(!btn||btn.disabled||!btn.getClientRects().length)throw Error('selection button hidden');
   return JSON.stringify({pageMs:Math.round(performance.now()),render:window.lab35Timing().filter(x=>x[0]==='todos')});
 }
 if(mode==='round'){
   const owner='qa1214_'+tier;
   if(AppAuth.currentUser()?.key!==owner)throw Error('wrong session');
   const [n,m,done]=({small:[100,50,25],medium:[1000,200,250],large:[5000,500,1250]})[tier];
   const id=k=>document.getElementById(k), click=k=>id(k).click();
   const frame=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
   const wait=async fn=>{const deadline=performance.now()+30000;while(!fn()){
    if(performance.now()>deadline)throw Error('assertion timeout');await new Promise(r=>setTimeout(r,60));
   }};
   const ok=(v,key)=>{if(!v)throw Error(key)};
   const input=(k,v)=>{const el=id(k);el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))};
   const steps={};
   const step=async(k,fn)=>{const start=performance.now();await fn();await frame();steps[k]=Math.round(performance.now()-start)};
   click('tab-todos');await frame();
   const rows=()=>id('todo-list').querySelectorAll('.todo');
   const pending=rows();ok(pending.length===n-done,'pending');
   const index=[0,Math.floor(pending.length/2),pending.length-1,(1214+round*17)%pending.length][(round-1)%4];
   const row=pending[index];ok(row.dataset.id.startsWith('QA1214-T-'),'wrong target');
   await step('scroll',async()=>{
     const el=document.scrollingElement;el.scrollTop=el.scrollHeight;await frame();
     ok(el.scrollTop>0,'bottom');el.scrollTop=0;await frame();ok(el.scrollTop===0,'top');
   });
   await step('archive',async()=>{
     click('tab-archive');await frame();
     ok(id('archive-list').querySelectorAll('.arc').length===done&&id('tab-archive').getAttribute('aria-selected')==='true','archive');
     click('tab-todos');ok(id('tab-todos').getAttribute('aria-selected')==='true','back');
   });
   await step('search',async()=>{
     click('tab-memos');await frame();
     for(const [text,count] of [['QA1214-M-00042',1],['QA1214-ABSENT',0],['',m]]){
      input('memo-search',text);await wait(()=>id('memo-list').children.length===count);
      if(count===1)ok(id('memo-list').textContent.includes(text),'search title');
      await frame();
     }
   });
   await step('selection',async()=>{
     click('tab-todos');await frame();click('todo-select');await frame();
     const chk=row.querySelector('.todo__check');chk.click();
     ok(row.isConnected&&id('todo-selection-count').textContent.includes('已选 1 项'),'select');
     chk.click();ok(id('todo-selection-count').textContent.includes('已选 0 项'),'unselect');
     click('todo-select');ok(!chk.checked&&rows().length===n-done,'cancel');
   });
   await step('edit',async()=>{
     click('tab-memos');await frame();
     const title='QA1214-M-'+String(m).padStart(5,'0');
     const find=()=>[...id('memo-list').children].find(x=>x.querySelector('.memo__title').textContent===title);
     const key=find().dataset.id,read=()=>MemoService.get(owner,key).body,initial=read();
     ok(initial.startsWith(title)&&!initial.includes('QA36-MARK'),'unexpected original');
     const mark=initial+' QA36-MARK';
     for(const [from,to] of [[initial,mark],[mark,initial]]){
       find().querySelector('.memo__main').click();await frame();
       ok(id('memo-body-input').value===from,'reopen');input('memo-body-input',to);
       await wait(()=>read()===to);click('memo-close');await frame();ok(read()===to,'save');
     }
   });
   await step('addRemove',async()=>{
     click('tab-todos');await frame();
     const tag='QA36-ROUND-'+round;
     const find=()=>[...id('todo-list').querySelectorAll('.todo__text')].find(x=>x.textContent===tag);
     ok(!find(),'existing marker');input('new-todo',tag);click('add-btn');await wait(find);
     find().closest('.todo').querySelector('.todo__delete').click();
     await wait(()=>!find());ok(rows().length===n-done,'count after remove');
   });
   return JSON.stringify({round,steps,index,internal:window.lab35Timing().slice(-18)});
 }

 if((mode==='probe'||mode==='watch')&&tier==='update'){
  AndroidHost.appUpdate('check');
  for(let i=0;i<160;i++){
   await new Promise(r=>setTimeout(r,600));
   const state=JSON.parse(AndroidHost.appUpdate('status'));
   if(mode==='watch' && ['checking','downloading','verifying'].includes(state.phase)){if(i%10===0)console.log(state);continue;} if(state.phase!=='checking')return state;
  }
  throw Error('timeout');
 }
 if(mode==='search'&&tier==='large'){
   const id=k=>document.getElementById(k),wait=async fn=>{
    let start=performance.now();while(!fn()){if(performance.now()-start>16000)throw Error('timeout');await new Promise(r=>setTimeout(r,30))}
   };
   id('tab-memos').click();
   const count=()=>id('memo-list').querySelectorAll('.memo').length;
   await wait(()=>count()===500);
   const results=[];
   for(let run=0;run<3;run++){
    const timings=[];
    for(const [q,n] of [['QA1214-M-00042',1],['QA1214-NO-SUCH-99999',0],['',500]]){
     const start=performance.now(),box=id('memo-search');
     box.value=q;box.dispatchEvent(new Event('input',{bubbles:true}));
     await wait(()=>count()===n);
     await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
     timings.push(Math.round(performance.now()-start));
    }
    results.push(timings);
   }
   id('tab-todos').click();
   return {results};
 }
 if(mode==='edit' && tier==='large'){
   if(AppAuth.currentUser()?.key!=='qa1214_large')throw Error('wrong user');
   const id=k=>document.getElementById(k), frames=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
   const key='qa1214_large',title='QA1214-M-00042';
   id('tab-memos').click();await frames();
   const list=MemoService.list(key);
   if(list.length!==500||list.filter(x=>x.title===title).length!==1)throw Error('wrong data');
   const note=list.find(x=>x.title===title),before=note.body;
   if(!before.startsWith(title)||before.includes('QA35-MARK'))throw Error('inspect earlier run');
   const read=()=>MemoService.get(key,note.id).body;
   const run=async(from,to)=>{
     const row=[...id('memo-list').children].find(x=>x.dataset.id===note.id);
     const start=performance.now();
     row.querySelector('.memo__main').click();await frames();
     const input=id('memo-body-input');
     if(input.value!==from)throw Error('reopen mismatch');
     const opened=performance.now();
     input.value=to;input.dispatchEvent(new Event('input',{bubbles:true}));
     const limit=opened+60000;
     while(read()!==to){
       if(performance.now()>limit)throw Error('save timeout');
       await new Promise(r=>setTimeout(r,100));
     }
     const saved=performance.now();
     id('memo-close').click();await frames();
     if(read()!==to)throw Error('readback');
     return [opened-start,saved-opened,performance.now()-saved].map(Math.round);
   };
   const changed=before+' QA35-MARK';
   const edit=await run(before,changed),restore=await run(changed,before);
   return JSON.stringify({edit,restore,restored:read()===before,internal:window.lab35Timing?.().slice(-12)});
 }
 if(mode==='timing')return JSON.stringify(window.lab35Timing?.()||[]);

 const auth=AppAuth,user=auth.currentUser()?.key,name='qa1214_'+tier,s=AppStorage;
 if(mode==='status')return {user:user?.startsWith('qa1214_')?user:!!user,ready:document.readyState,sqlite:SqlRepo.available()};
 const [nt,nm,nw]=({small:[100,50,100],medium:[1000,200,1000],large:[5000,500,2500]})[tier];
 const id=(c,i)=>'QA1214-'+c+'-'+String(i+1).padStart(5,'0');
 if(mode==='seed'){
  if(user||auth.userExists(name))throw Error('Fresh snapshot required');
  const r=await auth.register(name,'LabTest1214');
  if(!r.ok||r.user.key!==name)throw Error('Registration failed or orphan');
  const now=Date.now();
  const t=Array.from({length:nt},(_,i)=>({id:id('T',i),text:id('T',i),done:i%4===3,dueAt:null,people:[],place:'',createdAt:now-i,updatedAt:now-i,attachments:[],extraTimes:[],reminded:[],remindedExtra:[]}));
  const w=Array.from({length:nw},(_,i)=>({id:id('W',i),standard:id('W',i),spoken:'合成'+i,kind:['人名','地名','数字','时间','句子'][i%5],example:'样例',createdAt:now-i}));
  if(!s.write('todos:'+name,t)||!s.write('message-vocabulary:v1:'+name,w))throw Error('quota');
  for(let i=0;i<nm;i++){
   if(!MemoService.create(name,{title:id('M',i),body:id('M',i)+'合成笔记'.repeat([4,64,512][i%3])}))throw Error('note '+i);
   if(i%10===9)await new Promise(r=>setTimeout(r,30));
  }
 }else if(mode!=='verify'||user!==name)throw Error('Verify correct tier');
 const t=s.read('todos:'+name,[]),m=MemoService.list(name),w=s.read('message-vocabulary:v1:'+name,[]);
 const valid=(rows,k,c,n)=>rows.length===n&&new Set(rows.map(x=>x.id)).size===n&&rows.map(x=>x[k]).sort().every((x,i)=>x===id(c,i));
 return {tier,todos:t.length,notes:m.length,words:w.length,done:t.filter(x=>x.done).length,valid:valid(t,'text','T',nt)&&valid(m,'title','M',nm)&&valid(w,'standard','W',nw)&&t.filter(x=>x.done).length===nt/4&&!t.some(x=>x.dueAt)};
}
async function main(){
 const [mode='status',tier='small']=process.argv.slice(2);
 ok.equal(adb('emu','avd','name').split(/\s/)[0],'JYX_Lab36_'+tier);
 ok.equal(adb('shell','getprop','ro.kernel.qemu'),'1');
 const pid=adb('shell','pidof','com.todaytodo.lab');ok.match(pid,/^\d+$/);
 const port=adb('forward','tcp:0','localabstract:webview_devtools_remote_'+pid);
 let ws;
 try{
  const tabs=await (await fetch('http://127.0.0.1:'+port+'/json',{signal:AbortSignal.timeout(12000)})).json();
  const tab=tabs.find(x=>x.url.startsWith('https://today-todo.invalid/index.html'));
  ws=new WebSocket(tab.webSocketDebuggerUrl);
  const v=await new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>reject(Error('CDP timeout')),mode==='seed'?780000:150000);
   ws.addEventListener('close',()=>clearTimeout(timer));
   ws.onerror=reject;ws.onclose=()=>reject(Error('closed'));
   ws.onopen=()=>ws.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:'('+fixture.toString()+')(...'+JSON.stringify([mode,tier,Number(process.argv[4]||1)])+')',awaitPromise:true,returnByValue:true}}));
   ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id===1){
    if(m.error||m.result.exceptionDetails)return reject(Error(m.result?.exceptionDetails?.exception?.description||JSON.stringify(m.error)));
    resolve(m.result.result.value);
   }};
  });
  console.log(v);
  if(mode==='seed'||mode==='verify'){ok(v.valid);fs.writeFileSync(mode+'-'+tier+'.json',JSON.stringify(v))}
 }finally{ws?.close();adb('forward','--remove','tcp:'+port)}
}
main().catch(e=>{console.error(e);process.exitCode=1});
