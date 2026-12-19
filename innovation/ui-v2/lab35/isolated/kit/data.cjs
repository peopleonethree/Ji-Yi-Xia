const {execFileSync}=require('node:child_process'),fs=require('node:fs'),ok=require('node:assert/strict');
const adb=(...args)=>execFileSync('D:/MovedData/AndroidSdk/platform-tools/adb.exe',['-s','emulator-'+({small:5644,medium:5646,large:5648,update:5650,fresh:5652,media:5654})[process.argv[3]||'small'],...args],{encoding:'utf8',timeout:20000}).trim();
async function fixture(mode,tier){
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
 ok.equal(adb('emu','avd','name').split(/\s/)[0],'JYX_Lab35_'+tier);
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
   ws.onopen=()=>ws.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:'('+fixture.toString()+')(...'+JSON.stringify([mode,tier])+')',awaitPromise:true,returnByValue:true}}));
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
