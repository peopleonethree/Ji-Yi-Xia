from pathlib import Path
if Path.cwd().resolve()!=Path('G:/About/output/lab33-isolated').resolve():
 raise RuntimeError('Run only from the isolated output folder described in README.md')
import concurrent.futures as cf, urllib.request as url,hashlib,zipfile,time
size=1563721130
n=8*1024*1024
Path('parts').mkdir(exist_ok=True)
def part(i):
 a=i*n;b=min(size,a+n)-1
 p=Path('parts')/str(i)
 if p.exists() and p.stat().st_size==b-a+1:return p
 for j in range(6):
  try:
   with url.urlopen(url.Request('https://dl.google.com/android/repository/sys-img/google_apis/x86_64-34_r14.zip',headers={'Range':f'bytes={a}-{b}'}),timeout=35) as f:
    assert f.headers.get('Content-Range','').startswith(f'bytes {a}-{b}/'),str(f.status)
    data=f.read();assert len(data)==b-a+1
    p.write_bytes(data);return p
  except Exception as e:
   if i==0: print(repr(e),flush=True)
   if j==5:raise
   time.sleep(1)
with cf.ThreadPoolExecutor(6) as pool,open('google34.zip','wb') as f:
 for p in pool.map(part,range((size+n-1)//n)):f.write(p.read_bytes())
with open('google34.zip','rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()=='e0f6c9a0691aa27bd597d0deb1bcfdc943ac8ca7'
with zipfile.ZipFile('google34.zip') as z:z.extractall('sdk/system-images/android-34/google_apis')
print('VERIFIED AND EXTRACTED')
