const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const { JSDOM } = require('jsdom');
for (const version of ['1.0.68-lab26','1.0.68-ui15']) test('one check, no stale install actions '+version, () => {
  const read = name => readFileSync(join(__dirname, '../update', name), 'utf8');
  const dom = new JSDOM('<div id="settings-layer">' + read('settings.html') + '</div>', {
    runScripts:'outside-only',pretendToBeVisual:true
  });
  const w=dom.window, doc=w.document, calls=[];
  let phase='current', refresh;
  w.setInterval=f=>{refresh=f};
  w.AndroidHost={appReleaseVersion:()=>version,appUpdate(action){
    calls.push(action);
    if(action==='check') phase='checking';
    return JSON.stringify({phase,message:phase,size:100,bytes:50});
  }};
  try {
    w.eval(read('settings.js'));
    const check=doc.querySelector('button');
    assert.equal(doc.querySelectorAll('button').length,1);
    assert.doesNotMatch(doc.body.textContent,/立即安装/);
    check.click();check.click();
    assert.equal(calls.filter(a=>a==='check').length,1);
    for(phase of ['downloading','verifying','installing','sent','current','error']){
      refresh();
      assert.equal(check.disabled,['downloading','verifying','installing'].includes(phase));
      assert.equal(doc.querySelector('progress').hidden,!['downloading','verifying'].includes(phase));
      assert.ok(doc.querySelector('#app-update-status').textContent.startsWith(phase));
    }
    doc.querySelector('#settings-layer').classList.add('is-hidden');
    const count=calls.length;
    refresh();
    assert.equal(calls.length,count);
    assert.ok(calls.every(a=>['check','status'].includes(a)));
  } finally {w.close();}
});
