const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('app.js','utf8');
const events=[];
let ok=true, allowed=false;
const empty=()=>{};
const todo={dueAt:null,reminded:[],extraTimes:[],remindedExtra:[]};
const env={global:{AndroidHost:{permissionGuide(type){events.push(type);return allowed}},
 TodoNative:{pickAttachment(kind){events.push('pick:'+kind);return true}}},
 saveTodos(){events.push('save');return ok},state:{todos:[]},renderList:empty,tick:empty,
 setAddHint:empty,closeAttachSource:empty,findTodo:()=>todo,fuzzySlot:()=>null,
 markPastOffsets:empty,toast:empty,prefs:{sort:{active:'normal'}},todoMode:'normal',syncItemTime:empty,
 dueTextOf:empty,scanNative:()=>({startScan(){events.push('scan')}}),
 memoSheetOpen:()=>true,memoVoice:{state:'idle'},el:{memoBodyInput:{}},memoDict:{active:false},voiceOwner:'',voiceState:'idle'};
for(const name of ['permissionFor','saveNewTodos','setDueAt','dispatchAttachSource','startScanFlow','startAudioRecord','startVoiceInput','memoVoiceToggle']){
 const i=source.indexOf('  function '+name+'(');assert.ok(i>=0);vm.runInNewContext(source.slice(i,source.indexOf('\n  }',i)+4),env);
}
let count=0;
function check(expected){assert.deepEqual(events.splice(0),expected);count++}
const time=Date.now()+60000;
env.saveNewTodos([{dueAt:null}],false);check(['save']);
env.saveNewTodos([{dueAt:time},{dueAt:time+5000}],false);check(['save','reminder']);
env.saveNewTodos([{dueAt:null,extraTimes:[time]}],false);check(['save','reminder']);
ok=false;env.saveNewTodos([{dueAt:time}],false);check(['save']);assert.equal(env.state.todos.length,4);
env.setDueAt('x',time);check(['save']);assert.equal(todo.dueAt,null);
ok=true;env.setDueAt('x',time);check(['save','reminder']);
env.setDueAt('x',null);check(['save']);
env.setDueAt('x',0);check([]);
env.dispatchAttachSource('camera');check(['camera']);
env.dispatchAttachSource('scan');check(['camera']);
env.dispatchAttachSource('gallery');check(['pick:gallery']);
env.dispatchAttachSource('file');check(['pick:file']);
env.dispatchAttachSource('audio');check(['mic']);
env.startVoiceInput();check(['mic']);env.memoVoiceToggle();check(['mic']);
allowed=true;env.dispatchAttachSource('camera');check(['camera','pick:camera']);
env.dispatchAttachSource('scan');check(['camera','scan']);
delete env.global.AndroidHost;assert.equal(env.permissionFor('camera'),true);
console.log(count+' JS feature paths passed, web fallback passed');
