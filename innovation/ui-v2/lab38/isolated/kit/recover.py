from pathlib import Path
import zipfile,hashlib,json,shutil,sys
p=Path(__file__).resolve().parent
base=p/'Ji-Yi-Xia-lab38.apk'
def digest(f):
 with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def write(dest):
 z=zipfile.ZipFile(base)
 with base.open('rb') as src,dest.open('rb') as raw,(p/(dest.stem+'.bin')).open('wb') as out:
  parts=[]
  def extra(a,b):
   if b>a:
    raw.seek(a);out.write(raw.read(b-a));parts.append([-1,b-a])
  pos=0
  for f in zipfile.ZipFile(dest).infolist():
   g=z.getinfo(f.filename) if f.filename in z.namelist() else None
   if g and f.compress_size>=16384 and f.CRC==g.CRC and g.compress_size==f.compress_size:
    a=f.header_offset;b=g.header_offset
    raw.seek(a);src.seek(b)
    if raw.read(f.compress_size)==src.read(g.compress_size):
     extra(pos,a);parts.append([b,f.compress_size]);pos=a+f.compress_size
  extra(pos,dest.stat().st_size)
 (p/(dest.stem+'.json')).write_text(json.dumps([digest(dest),parts]))
def unpack(name):
 dest=p/('fixtures/'+name+'.apk' if name in ('same-key','other-key') else name+'.apk')
 dest.parent.mkdir(exist_ok=True)
 hashcode,parts=json.loads((p/(name+'.json')).read_text())
 if not dest.exists():
  temp=dest.with_suffix('.part')
  with base.open('rb') as src,(p/(name+'.bin')).open('rb') as add,temp.open('wb') as out:
   for offset,n in parts:
    if offset>=0:src.seek(offset)
    inp=src if offset>=0 else add
    while n:
     buf=inp.read(min(n,1024**2))
     if not buf:raise ValueError('short input')
     out.write(buf);n-=len(buf)
  if digest(temp)!=hashcode:raise ValueError('checksum mismatch')
  temp.rename(dest)
 if digest(dest)!=hashcode:raise ValueError('existing file mismatch')
 print(name,hashcode)
if __name__=='__main__':
 for name in ['AVD-ONLY-lab38','UPDATE-ONLY','same-key','other-key','Ji-Yi-Xia-lab30']:unpack(name)
