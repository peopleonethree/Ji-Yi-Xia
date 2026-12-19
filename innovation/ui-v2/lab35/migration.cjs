const {test}=require('node:test'), assert=require('node:assert/strict'),path=require('node:path');
function host(dir) {
 process.env.APP_ASSETS_DIR=path.resolve(dir);
 const key=require.resolve('../../lab1/tests/app-env.cjs');
 delete require.cache[key]; return require(key).make;
}
test('lab30 real archive writer to lab35 with B first, unowned data preserved',async t=>{
 const store={};
 const old=await host('old/assets')(t,{store});
 old.w.VoiceArchive.learn({from:'旧误识别',to:'旧版云站'});
 const raw=old.w.AppStorage.read('voiceArchive',null);
 assert.equal(raw.entries[0].correct,'旧版云站');
 const auth=old.w.AppAuth;
 assert.ok((await auth.register('qa35_b','lab35_tests')).ok);
 assert.ok((await auth.login('qa35_b','lab35_tests')).ok);
 old.w.close();
 const next=await host('assets')(t,{store});
 assert.equal(next.user,'qa35_b');
 const {w,$}=next;
 assert.equal(w.VoiceArchive.load().entries.length,0);
 $('open-voice-archive').click();
 const button=w.document.querySelector('[data-recover]');
 w.prompt=()=> '本人备份 | 本人别名';w.confirm=()=>false;button.click();
 assert.equal(w.VoiceArchive.load().entries.length,0);
 w.confirm=()=>true;button.click();button.click();
 assert.equal(w.VoiceArchive.load().entries.length,1);
 assert.equal(w.VoiceArchive.load().entries[0].correct,'本人备份');
 assert.equal(JSON.stringify(w.AppStorage.read('voiceArchive',null)),JSON.stringify(raw));
});
