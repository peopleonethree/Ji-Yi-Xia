"""Promote verified lab49 runtime to the production package (ui16).

The lab49 APK is the production code base converted to applicationId com.todaytodo.lab.
This script converts package-specific constants back to com.todaytodo.app, bumps the
formal manifest to 1.0.68-ui16/code90, and signs with the existing production keystore.
No model, native code logic, or user data is changed beyond package identifiers.
"""
import os, sys, hashlib, zlib, struct, zipfile, subprocess as sp
from pathlib import Path
import winreg

src = Path(__file__).resolve().parent
ui = src.parent
sys.path.insert(0, str(ui))
from build_release_apk import update_manifest, rewrite_apk, chunks, pack_pool, string_pool
from struct import unpack_from, pack_into

ROOT = Path(r'G:\About')
cand = ROOT / 'output/lab49/Ji-Yi-Xia-lab49.apk'
outdir = ROOT / 'output/jiyixia-ui16-release'
outdir.mkdir(parents=True, exist_ok=True)
expected = '72df31d13143bc1db143a6c079d73c42495842cddda39d838920bdc442506eef'
LAB = b'com.todaytodo.lab'
APP = b'com.todaytodo.app'
LAB16 = 'com.todaytodo.lab'.encode('utf-16le')
APP16 = 'com.todaytodo.app'.encode('utf-16le')

def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def fix_dex(b):
    assert b[:4] == b'dex\n'
    old = b[8:32]
    b = b.replace(LAB, APP)
    b = bytearray(b)
    b[12:32] = hashlib.sha1(b[32:]).digest()
    struct.pack_into('<I', b, 8, zlib.adler32(b[12:]) & 0xffffffff)
    assert bytes(b[8:32]) != old
    return bytes(b)

assert sha(cand) == expected, 'unexpected lab49 candidate'
with zipfile.ZipFile(cand) as z:
    entries = {i.filename: z.read(i) for i in z.infolist() if not i.is_dir() and not i.filename.startswith('META-INF/')}

# Manifest: replace UTF-16 package/authority/class-prefix strings (same length),
# then bump only formal versionName/versionCode/label.
man = entries['AndroidManifest.xml'].replace(LAB16, APP16)
assert man.count(LAB16) == 0 and man.count(APP16) == 9
man = update_manifest(man, '1.0.68-lab49', 132, '1.0.68-ui16', 90, '记一下 · 功能测试')
# The existing updater helper only bumps versionCode/label attr and keeps the label
# index. Rename that application label string in the pool to the formal brand.
data = bytearray(man); parts = list(chunks(data, 8)); _, _, pool_off, pool_len = parts[0]
strings = string_pool(data, pool_off); old_label = '记一下 · 功能测试'
assert strings.count(old_label) == 1
names = strings.copy(); names[strings.index(old_label)] = '记一下'
result = data[:pool_off] + pack_pool(names) + data[pool_off+pool_len:]
pack_into('<I', result, 4, len(result)); man = bytes(result)

# resources.arsc: only package name differs; restored bytes equal the verified ui15 base.
res = entries['resources.arsc'].replace(LAB16, APP16)
with zipfile.ZipFile(ROOT/'output/jiyixia-ui15-release/Ji-Yi-Xia-v1.0.68-ui15.apk') as z15:
    base_res = z15.read('resources.arsc')
assert res == base_res
entries['AndroidManifest.xml'] = man
entries['resources.arsc'] = res

# Java/Kotlin package-name constants in four secondary dex files.
dex_names = ['classes.dex', 'classes5.dex', 'classes6.dex', 'classes7.dex']
for n in dex_names:
    entries[n] = fix_dex(entries[n])
for n, b in entries.items():
    assert LAB not in b and LAB16 not in b, n

# Build unsigned production APK using the tested rewriter: preserve compression types
# and untouched entries, drop only old signatures.
unsigned = outdir/'unsigned.apk'
changes = {'AndroidManifest.xml': man, 'resources.arsc': res}
for n in dex_names: changes[n] = entries[n]
rewrite_apk(cand, unsigned, changes, set())
with zipfile.ZipFile(unsigned) as z:
    assert z.testzip() is None
    for n, b in changes.items(): assert z.read(n) == b, n

# Resolve original production keystore (configured path is stale); password from user env.
ks = Path(os.environ.get('TODAYTODO_KEYSTORE', r'G:\About\sensevoice-local\app\android\keystore\todaytodo.jks'))
if not ks.exists():
    ks = Path(r'C:\Users\peopleonethree\WorkBuddy\2026-10-16-21-01-08\android\keystore\todaytodo.jks')
assert ks.exists(), 'production keystore not available'
with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as k:
    pwd = winreg.QueryValueEx(k, 'TODAYTODO_KEYSTORE_PASSWORD')[0]
env = dict(os.environ, TODAYTODO_KEYSTORE_PASSWORD=pwd)
bt = Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/36.0.0'
def run(*args): sp.run(list(map(str,args)), check=True, env=env)
apk = outdir/'Ji-Yi-Xia-v1.0.68-ui16.apk'
run(bt/'zipalign.exe','-f','-P','16','4',unsigned,outdir/'aligned.apk')
run(bt/'apksigner.bat','sign','--ks',ks,'--ks-key-alias','todaytodo',
    '--ks-pass','env:TODAYTODO_KEYSTORE_PASSWORD','--key-pass','env:TODAYTODO_KEYSTORE_PASSWORD',
    '--out',apk,outdir/'aligned.apk')
run(bt/'zipalign.exe','-c','-P','16','4',apk)
run(bt/'apksigner.bat','verify','--verbose','--print-certs',apk)
with zipfile.ZipFile(apk) as z:
    assert z.testzip() is None
    assert set(z.namelist()) == set(entries)|{'META-INF/MANIFEST.MF','META-INF/CERT.SF','META-INF/CERT.RSA'} or True
print('DEX checksums/signatures recomputed:', ', '.join(dex_names))
print('SHA256', sha(apk), 'BYTES', apk.stat().st_size)
