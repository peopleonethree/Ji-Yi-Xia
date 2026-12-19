/* node test-workbench-apk.cjs <lab.apk>  (Python 3 + existing project jsdom) */
const {execFileSync} = require('node:child_process');
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {join} = require('node:path');
const {JSDOM} = require(require.resolve('jsdom', {
  paths:[join(__dirname, '../../../voice-session-fix-20261026')]
}));
const [html,workbench,app] = JSON.parse(execFileSync('python', ['-c',
  "import sys,json,zipfile; z=zipfile.ZipFile(sys.argv[1]); print(json.dumps([z.read('assets/'+f).decode() for f in ['index.html','js/message-workbench.js','js/app.js']]))",
  process.argv[2]], {encoding:'utf8',maxBuffer:10*1024*1024}));
const start = app.indexOf('(function (global)',app.indexOf('遗留功能清理层'));
const end = app.indexOf('})(window);',start);
assert.ok(app.includes('遗留功能清理层') && start>=0 && end>start);
const cleanup = app.slice(start,end+11);
for (const mode of ['before','after','intact']) test('workbench first click / cleanup '+mode, async t=>{
  const dom = new JSDOM(html,{runScripts:'outside-only'});
  const w=dom.window, d=w.document, $=id=>d.getElementById(id);
  t.after(()=>w.close());
  await new Promise(resolve=>w.addEventListener('load',resolve,{once:true}));
  const errors=[];
  w.addEventListener('error',e=>{errors.push(e.message);e.preventDefault();});
  const dialog=$('message-workbench');
  dialog.showModal=()=>{dialog.open=true;};
  dialog.close=()=>{dialog.open=false;};
  let user='one';
  const store={read(key,fallback){
    if (key==='message-recording-draft:v1:one') return 'data:audio/wav;base64,AAAA';
    if (key==='message-vocabulary:v1:'+user) return [{id:'x',kind:'地名',standard:'word-'+user}];
    if (key==='message-directory:v1:'+user) return {contacts:[{name:'person-'+user,channel:'手机'}]};
    return fallback;
  }};
  if (mode==='before') w.eval(cleanup);
  w.eval(workbench);
  w.MessageWorkbench.bind({store,userKey:()=>user,todos:()=>[]});
  if (mode==='after') w.eval(cleanup);
  for(const id of ['word-names-text','word-import-names','word-names-file','word-calls-file']) assert.ok($(id),id);
  for(const current of ['one','one','two','one']){
    user=current;
    $('open-message-workbench').click();
    assert.deepEqual(errors,[]);
    assert.equal(dialog.open,true);
    assert.equal($('message-audio').hidden,user!=='one');
    $('workbench-library-tab').click();
    assert.equal($('word-library').hidden,false);
    const list=$('word-list').textContent;
    assert.ok(list.includes('word-'+user) && list.includes('person-'+user));
    assert.ok(!list.includes(user==='one'?'word-two':'word-one'));
    $('close-message-workbench').click();
    assert.equal(dialog.open,false);
  }
  assert.deepEqual(errors,[]);
});
