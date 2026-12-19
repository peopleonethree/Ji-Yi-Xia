'use strict';
const assert = require('node:assert/strict');
const {test} = require('node:test');
const {DatabaseSync} = require('node:sqlite');
const fs = require('node:fs');
const path = require('node:path');
process.env.APP_ASSETS_DIR ||= path.resolve('assets');
delete process.env.APP_SOURCE_FILE;
const {make,sleep} = require(fs.existsSync(path.join(__dirname,'app-env.cjs'))?'./app-env.cjs':'../../lab1/tests/app-env.cjs');
const keys = ['memo:', 'derived:', 'message-vocabulary:v1:', 'message-directory:v1:',
  'message-recording-draft:v1:', 'todos:', 'avatar:', 'voiceArchive:', 'voiceCorrectionHistory:'];
const pass='Synthetic42';
const register=async (w,name)=>{
  const result=await w.AppAuth.register(name,pass);
  assert.ok(result.ok,result.error);
  return result.user.key;
};
const checkEmpty=(w,key)=>keys.forEach(k=>assert.equal(w.AppStorage.read(k+key,null),null,k));
function database(t){
  const db=new DatabaseSync(':memory:');
  t.after(()=>db.close());
  return db;
}
function seed(db,key,id,deleted=0){
  db.prepare('INSERT INTO memo(id,userId,title,deletedAt) VALUES(?,?,?,?)').run(id,key,'private',deleted);
  db.prepare('INSERT INTO derived(userId,memoId,kind) VALUES(?,?,?)').run(key,id,'tags');
  db.prepare('INSERT INTO memo_index(term,memoId,field) VALUES(?,?,?)').run('private',id,'title');
}
test('R7-A09 local deletion, same-name registration, restart, prefix neighbour and global archive',async t=>{
  const {w,user,backing}=await make(t);
  const s=w.AppStorage;
  const b=await register(w,user+'2');
  s.write('voiceArchive',{legacy:true});
  for(const k of keys){s.write(k+user,['keep']);s.write(k+b,['remove']);}
  assert.ok(w.AppAuth.deleteAccount(b.toUpperCase()).ok);
  checkEmpty(w,b);
  assert.equal(w.AppAuth.currentUser(),null);
  assert.equal(s.read('lastName',null),null);
  assert.equal(await register(w,b),b);
  await sleep(350);
  const next=await make(t,{store:backing});
  checkEmpty(next.w,b);
  for(const k of keys)assert.equal(next.w.AppStorage.read(k+user,[])[0],'keep');
  assert.ok(next.w.AppStorage.read('voiceArchive',{}).legacy);
});
test('SQLite active and soft-deleted memos, index, derived, local backup and another account',async t=>{
  const db=database(t);
  const {w,user}=await make(t,{database:db});
  const b=await register(w,'sql_B');
  seed(db,user,'keep');seed(db,b,'one');seed(db,b,'two',1);
  w.AppStorage.write('memo:'+b,['backup']);
  assert.ok(w.AppAuth.deleteAccount('SQL_b').ok);
  for(const table of ['memo','derived','memo_index']){
    const rows=db.prepare('SELECT * FROM '+table).all();
    assert.equal(rows.length,1);assert.equal(rows[0].memoId||rows[0].id,'keep');
  }
  checkEmpty(w,b);
  assert.equal(await register(w,'Sql_b'),b);
  assert.equal(w.MemoService.list(b).length,0);
  assert.equal(w.MemoService.list(user).length,1);
});
test('workbench invalidates visible and cached data without reload',async t=>{
  const {w,$,user}=await make(t);
  w.AppStorage.write('message-vocabulary:v1:'+user,[{id:'x',kind:'人名',standard:'甲某某'}]);
  w.AppStorage.write('message-recording-draft:v1:'+user,'data:audio/wav;base64,UklGRg==');
  $('open-message-workbench').click();
  assert.match($('word-list').textContent,/甲某某/);
  assert.ok($('message-audio').hasAttribute('src'));
  $('message-text').value='old';
  assert.ok(w.AppAuth.deleteAccount(user).ok);
  await register(w,user);
  $('open-message-workbench').click();
  assert.doesNotMatch($('word-list').textContent,/甲某某/);
  assert.equal($('message-audio').hasAttribute('src'),false);
  assert.equal($('message-text').value,'');
});
test('inactive account deletion preserves active session',async t=>{
  const {w,user}=await make(t);
  const b=await register(w,'KeepB');
  assert.ok(w.AppAuth.deleteAccount(user).ok);
  assert.equal(w.AppAuth.currentUser().key,b);
  assert.equal(w.AppStorage.read('lastName',''),'KeepB');
  assert.equal(w.AppAuth.deleteAccount(user).ok,false);
});
for(const sqlite of [false,true])test('lab32 orphan isolated, login and delete work, sqlite='+sqlite,async t=>{
  const db=sqlite?database(t):null;
  const {w}=await make(t,{database:db});
  if(db)seed(db,'olduser','orphan');
  else w.AppStorage.write('message-directory:v1:olduser',{contacts:['old']});
  const key=await register(w,'OldUser');
  assert.notEqual(key,'olduser');checkEmpty(w,key);
  assert.equal(w.MemoService.list(key).length,0);
  assert.equal((await w.AppAuth.register('OLDUSER',pass)).ok,false);
  w.AppAuth.logout();
  assert.equal((await w.AppAuth.login('olduser',pass)).user.key,key);
  assert.ok(w.AppAuth.deleteAccount('olduser').ok);
  if(db)assert.equal(w.MemoService.list('olduser').length,1);
  else assert.equal(w.AppStorage.read('message-directory:v1:olduser',{}).contacts[0],'old');
});
test('unavailable DB and rejected DELETE keep identity reserved, retry succeeds',async t=>{
  const db=database(t);const {w}=await make(t,{database:db});
  const b=await register(w,'dbfail');seed(db,b,'tmp');
  w.AndroidHost.dbReady=()=>false;
  assert.equal(w.AppAuth.deleteAccount('dbfail').ok,false);
  w.AndroidHost.dbReady=()=>true;
  db.exec("CREATE TRIGGER reject BEFORE DELETE ON memo BEGIN SELECT RAISE(ABORT,'test'); END");
  assert.equal(w.AppAuth.deleteAccount('dbfail').ok,false);
  assert.equal((await w.AppAuth.register('dbfail',pass)).ok,false);
  db.exec('DROP TRIGGER reject');
  assert.ok(w.AppAuth.deleteAccount('dbfail').ok);
});
test('storage failure never reports success, removal can be retried',async t=>{
  const {w,user}=await make(t);
  w.AppStorage.write('memo:'+user,['data']);
  const remove=w.localStorage.removeItem;
  w.localStorage.removeItem=()=>{};
  assert.equal(w.AppAuth.deleteAccount(user).ok,false);
  assert.ok(w.AppAuth.userExists(user));
  w.localStorage.removeItem=remove;
  assert.ok(w.AppAuth.deleteAccount(user).ok);
  checkEmpty(w,user);
});
test('late microphone permission cannot resume a deleted account recording after re-register',async t=>{
  const {w,$,user}=await make(t);
  let grant,stopped=0;
  let constructed=0; w.MediaRecorder=class {static isTypeSupported(){return true;} constructor(){constructed++;throw Error("stale");}};
  Object.defineProperty(w.navigator,'mediaDevices',{value:{getUserMedia:()=>new Promise(resolve=>{grant=resolve;})}});
  $('open-message-workbench').click();
  $('message-record').click();
  assert.equal(typeof grant,'function');
  assert.ok(w.AppAuth.deleteAccount(user).ok);
  await register(w,user);
  $('open-message-workbench').click();
  grant({getTracks:()=>[{stop(){stopped++;}}]});
  await sleep(40);
  assert.equal(stopped,1);assert.equal(constructed,0);
  assert.equal($('message-audio').hasAttribute('src'),false);
  assert.equal(w.AppStorage.read('message-recording-draft:v1:'+user,null),null);
});
test('account table write failure preserves registration and retry clears it',async t=>{
  const {w,user}=await make(t);
  const save=w.localStorage.setItem;
  w.localStorage.setItem=(key,value)=>{if(key.endsWith(':users'))throw Error('quota');save(key,value);};
  assert.equal(w.AppAuth.deleteAccount(user).ok,false);
  assert.ok(w.AppAuth.userExists(user));
  assert.equal((await w.AppAuth.register(user,pass)).ok,false);
  w.localStorage.setItem=save;
  assert.ok(w.AppAuth.deleteAccount(user).ok);
  assert.equal(w.AppAuth.userExists(user),false);
});
