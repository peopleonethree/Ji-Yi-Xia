const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const code=fs.readFileSync('checked.js','utf8');
class Item {
  constructor(){this.children=[];this.attrs={};this.classList={toggle:()=>{}}}
  set textContent(s){this.title=s;this.children=[]}
  setAttribute(k,v){this.attrs[k]=v}
  getAttribute(k){return this.attrs[k]}
  appendChild(n){this.children.push(n)}
  insertBefore(n,b){this.children.splice(this.children.indexOf(b),0,n)}
  addEventListener(k,v){this[k]=v}
  querySelectorAll(s){return this.children.flatMap(n=>[...(n.className?.split(' ').includes(s.slice(1))?[n]:[]),...n.querySelectorAll(s)])}
  querySelector(s){return this.querySelectorAll(s)[0]}
}
let current='',saves=0,plays=[],fail=false;
const seasons=['晨鸠轻唤', '杜鹃四声', '布谷报春', '夜莺小调', '冬林鸟语', '草间弹弦', '篱下秋声', '盛夏蝉歌', '蟪蛄晚唱', '雨后蛙鼓', '叶上雨珠', '秋叶随风', '树影沙沙', '浪花拍岸', '檐下听雨', '风过麦浪', '松涛入谷', '清溪绕石', '林间细雨', '流水轻吟'];
const rows=['晴窗','轻敲','露珠','星铃',...seasons,'自定义'].map((name,i)=>({name,type:i<4?'记一下 · 清脆':i<24?'听见四季':'我的铃声',uri:i===24?'file:///custom-rings/example.audio':i<4?'file:///rings20/'+(i+1)+'.wav':'file:///seasons-v5/'+(i-3)+'.wav'}));
const api={ringtone:()=>current,ringtones:()=>rows,setRingtone(uri){if(!fail){saves++;current=uri}},previewRingtone(uri){plays.push(uri)}};
function boot(){
 const box=new Item(),env={nativeRingApi:()=>api,el:{ringList:box},document:{createElement:()=>new Item()},toast(){},syncSettingsRows(){}};
 vm.runInNewContext(code.slice(code.indexOf('  function renderRingList()'),code.indexOf('  function syncNativeRingPreference()'))+'\nrenderRingList()',env);
 return box;
}
function verify(box){
 const active=box.querySelectorAll('.ring-item').filter(n=>n.getAttribute('aria-checked')==='true');
 assert.equal(active.length,1);assert.equal(active[0].attrs['data-uri'],current);
 assert.deepEqual(box.querySelectorAll('.ring-current').filter(n=>!n.hidden),[active[0].querySelector('.ring-current')])
}
current=rows[0].uri;let box=boot();verify(box);
assert.deepEqual(box.querySelectorAll('.ring-heading').map(n=>n.title),['记一下 · 清脆','听见四季','我的铃声']);
assert.deepEqual(box.querySelectorAll('.ring-item__name').slice(4,24).map(n=>n.title),seasons);
for(let i=0;i<rows.length;i++){
 const prev=current;
 box.querySelectorAll('.ring-listen')[i].click();
 assert.equal(current,prev);assert.equal(saves,i);assert.equal(plays[i],rows[i].uri);
 box.querySelectorAll('.ring-item')[i].click();assert.equal(plays.length,i+1);
 assert.equal(current,rows[i].uri);verify(box);box=boot();verify(box);
}
fail=true;box.querySelectorAll('.ring-item')[1].click();verify(box);
fail=false;box.querySelectorAll('.ring-item')[0].click();verify(box);assert.equal(current,rows[0].uri);
console.log('PASS: 24 bundled + custom, preview isolation, one selection, reopen, write failure, default');


