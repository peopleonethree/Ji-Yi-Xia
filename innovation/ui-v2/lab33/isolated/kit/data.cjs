const {execFileSync}=require('node:child_process'),fs=require('node:fs'),ok=require('node:assert/strict');
const adb=(...args)=>execFileSync('D:/MovedData/AndroidSdk/platform-tools/adb.exe',['-s','emulator-'+({small:5584,medium:5586,large:5588,update:5590,fresh:5592,media:5594})[process.argv[3]||'small'],...args],{encoding:'utf8',timeout:20000}).trim();
async function fixture(mode,tier){
 if(mode==='probe'&&tier==='update'){
  AndroidHost.appUpdate('check');
  for(let i=0;i<40;i++){
   await new Promise(r=>setTimeout(r,600));
   const state=JSON.parse(AndroidHost.appUpdate('status'));
   if(state.phase!=='checking')return {phase:state.phase,message:state.message};
  }
  throw Error('timeout');
 }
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
 ok.equal(adb('emu','avd','name').split(/\s/)[0],'JYX_Lab33_'+tier);
 ok.equal(adb('shell','getprop','ro.kernel.qemu'),'1');
 const pid=adb('shell','pidof','com.todaytodo.lab');ok.match(pid,/^\d+$/);
 const port=adb('forward','tcp:0','localabstract:webview_devtools_remote_'+pid);
 let ws;
 try{
  const tabs=await (await fetch('http://127.0.0.1:'+port+'/json')).json();
  const tab=tabs.find(x=>x.url.startsWith('https://today-todo.invalid/index.html'));
  ws=new WebSocket(tab.webSocketDebuggerUrl);
  const v=await new Promise((resolve,reject)=>{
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
