from pathlib import Path
if Path.cwd().resolve()!=Path('G:/About/output/lab36-isolated').resolve():
 raise RuntimeError('Run only from the isolated output folder described in README.md')
from build import *
import tempfile
u=Path('G:/About/Today-Work/innovation/ui-v2/update')
sdk=Path('D:/MovedData/AndroidSdk')
bt=sdk/'build-tools/35.0.0'
android=sdk/'platforms/android-34/android.jar'
avd=zipfile.ZipFile('kit/AVD-ONLY-lab36.apk')
s=(u/'ReleaseInfo.java').read_text('utf8')
s=s.replace('new URL(url).openConnection()', 'new URL("http://127.0.0.1:18736"+new URL(url).getFile()).openConnection()')
Path('ReleaseInfo.java').write_text(s,'utf8')
s=(u/'AppUpdates.java').read_text('utf8').replace('Uri.parse(release.downloadUrl())','Uri.parse("http://127.0.0.1:18736"+Uri.parse(release.downloadUrl()).getPath())')
Path('AppUpdates.java').write_text(s,'utf8')
with tempfile.TemporaryDirectory(dir='.') as td:
 t=Path(td)
 run('javac','-encoding','UTF-8','--release','8','-cp',android,'-d',t,'AppUpdates.java','ReleaseInfo.java',u.parent/'welcome-music/WelcomeMusic.java')
 run(bt/'d8.bat','--min-api','26','--lib',android,'--output',t/'update.zip',*sorted(t.rglob('*.class')))
 dex=zipfile.ZipFile(t/'update.zip').read('classes.dex')
 assert b'127.0.0.1:18736' in dex and b'WelcomeMusic;' in dex
 make('kit/UPDATE-ONLY.apk',{'classes.dex':avd.read('classes.dex'),'classes5.dex':dex})
 Path('fixtures').mkdir(exist_ok=True)
 manifest=update_manifest(avd.read('AndroidManifest.xml'),'1.0.68-lab36',110,'1.0.68-lab37',111,'记一下 · 功能测试')
 make('fixtures/same-key.apk',{'AndroidManifest.xml':manifest})
 run('keytool','-genkeypair','-alias','fixture','-keystore',t/'fixture.jks','-storepass','android','-keypass','android','-keyalg','RSA','-keysize','2048','-validity','30','-dname','CN=QA Fixture')
 make('fixtures/other-key.apk',{'AndroidManifest.xml':manifest},t/'fixture.jks')

with Path('kit/apk.txt').open('w',encoding='ascii') as hashes:
 for name in ('AVD-ONLY-lab36.apk','UPDATE-ONLY.apk'):
  with (Path('kit')/name).open('rb') as f:
   print(hashlib.file_digest(f,'sha256').hexdigest(),file=hashes)
Path('kit/case.txt').write_text('same','ascii')
kit=Path('kit')
with (kit/'SHA256SUMS.txt').open('w',encoding='utf8') as sums:
 for f in sorted(kit.rglob('*')):
  if f.is_file() and f.name!='SHA256SUMS.txt' and '__pycache__' not in f.parts:
   with f.open('rb') as stream:
    print(hashlib.file_digest(stream,'sha256').hexdigest(),f.relative_to(kit).as_posix(),sep='  ',file=sums)
