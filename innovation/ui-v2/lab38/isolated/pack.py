from pathlib import Path
import zipfile,hashlib,subprocess as sp,sys
def sha(f):
 with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
p=Path('kit')
name=Path('记一下-lab38-功能测试与专项复测包-DeepSeek.zip')
files=[f for f in sorted(p.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and 'evidence' not in f.parts and not f.name.startswith(('seed-','verify-')) and f.suffix not in ('.idsig','.log') and f.name not in ('UPDATE-ONLY.apk','AVD-ONLY-lab38.apk','SHA256SUMS.txt')]
assert [x.name for x in files if x.suffix=='.apk']==['Ji-Yi-Xia-lab38.apk']
assert not any(x.suffix in ('.img','.jks','.keystore','.qcow2') for x in files)
meta=p/'SHA256SUMS.txt'
meta.write_text(''.join(sha(f)+'  '+f.relative_to(p).as_posix()+'\n' for f in files),'utf8')
with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED) as z:
 for f in files+[meta]:
  z.write(f,f.relative_to(p).as_posix(),zipfile.ZIP_STORED if f.suffix=='.apk' else zipfile.ZIP_DEFLATED)
q=Path('verify-kit')
with zipfile.ZipFile(name) as z:
 assert z.testzip() is None
 z.extractall(q)
for cmd in ['check','init','progress']:sp.run([sys.executable,'-X','utf8','run.py',cmd],cwd=q,check=True)
for a,b in [('UPDATE-ONLY.apk','kit/UPDATE-ONLY.apk'),('AVD-ONLY-lab38.apk','kit/AVD-ONLY-lab38.apk'),('Ji-Yi-Xia-lab38.apk','../lab38/Ji-Yi-Xia-lab38.apk'),('Ji-Yi-Xia-lab30.apk','../lab30/Ji-Yi-Xia-lab30.apk'),('fixtures/same-key.apk','fixtures/same-key.apk'),('fixtures/other-key.apk','fixtures/other-key.apk')]:
 assert sha(q/a)==sha(Path(b)),a
print(sha(name),name.stat().st_size)
