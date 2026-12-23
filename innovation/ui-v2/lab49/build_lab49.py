"""Build lab49 test APK from the verified lab48 APK, replacing JS/CSS/manifest.

No model/native code changes in lab49. Native idle-handle release and notification
ownership fixes already present in lab48 are preserved byte-for-byte.
"""
import sys, os, hashlib, zipfile, subprocess as sp
from pathlib import Path

src = Path(__file__).resolve().parent
ui = src.parent
sys.path.insert(0, str(ui))
from build_release_apk import update_manifest, rewrite_apk

ROOT = Path(r'G:\About')
base = ROOT / 'output/lab48/Ji-Yi-Xia-lab48.apk'
work = Path(r'F:\codex\chatgpt\lab49-work/assets')
outdir = ROOT / 'output/lab49'
outdir.mkdir(parents=True, exist_ok=True)
expected = 'ddcdea8529f13d8533f880f0c8397c2ea3a5b86acab2f9bea3e2597115cea9a8'
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
assert sha(base) == expected, 'unexpected lab48 base'
app_old = (ROOT/'output/lab48/assets/js/app.js').read_bytes()
app_new = (work/'js/app.js').read_bytes()
css_old = (ROOT/'output/lab48/assets/styles.css').read_bytes()
css_new = (work/'styles.css').read_bytes()
with zipfile.ZipFile(base) as z:
    assert z.read('assets/js/app.js') == app_old
    assert z.read('assets/styles.css') == css_old
    manifest = update_manifest(z.read('AndroidManifest.xml'), '1.0.68-lab48', 131,
                               '1.0.68-lab49', 132, '记一下 · 功能测试')
os.chdir(outdir)
changes = {'AndroidManifest.xml': manifest, 'assets/js/app.js': app_new, 'assets/styles.css': css_new}
rewrite_apk(base, outdir/'unsigned.apk', changes, set())
# Installed local SDK has 34.0.0/36.0.0 only; task's 35.0.0 is absent.
# zipalign -P requires newer than 34, so use 36.0.0 (and 34 cross-check via apksigner previously).
bt = Path(os.environ.get('ANDROID_SDK_ROOT', str(Path.home()/'AppData/Local/Android'))) / 'build-tools/36.0.0'
def run(*args): sp.run(list(map(str,args)), check=True)
run(bt/'zipalign.exe','-f','-P','16','4',outdir/'unsigned.apk',outdir/'aligned.apk')
apk = outdir/'Ji-Yi-Xia-lab49.apk'
run(bt/'apksigner.bat','sign','--ks',Path.home()/'.android/debug.keystore','--ks-pass','pass:android','--out',apk,outdir/'aligned.apk')
run(bt/'zipalign.exe','-c','-P','16','4',apk)
run(bt/'apksigner.bat','verify','--print-certs',apk)
with zipfile.ZipFile(base) as old, zipfile.ZipFile(apk) as new:
    assert set(old.namelist()) == set(new.namelist())
    assert new.testzip() is None
    for n in new.namelist():
        if n in changes: assert new.read(n) == changes[n]
        elif not n.startswith('META-INF/'): assert old.getinfo(n).CRC == new.getinfo(n).CRC, n
print('SHA256', sha(apk), 'BYTES', apk.stat().st_size)
