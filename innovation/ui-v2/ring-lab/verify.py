"""Check the signed lab23 artifact without a phone. Run with --online to verify the public catalog too."""
from pathlib import Path
import zipfile,sys,hashlib,json,subprocess,wave,io
from urllib.request import urlopen
src=Path(__file__).resolve().parent
with zipfile.ZipFile('Ji-Yi-Xia-lab23.apk') as z:
    wavs=[x for x in z.namelist() if x.startswith(('assets/rings20/','assets/seasons-v5/')) and x.endswith('.wav')]
    assert len(wavs)==len(set(wavs))==24
    assert z.read('assets/seasons-v5/credits.txt')==(src/'seasons-v5'/'来源与许可.txt').read_bytes()
    assert '听见四季 · 来源与许可' in z.read('assets/index.html').decode()
    js=z.read('assets/js/app.js')
    assert js==Path('checked.js').read_bytes().replace(b'\r\n',b'\n') or js==Path('checked.js').read_bytes()
    assert '跟随系统默认' not in js.decode()
    assert b'lab_early_quiet' in z.read('classes.dex')
    for group,path,count in [('rings20',src,4),('seasons-v5',src/'seasons-v5',20)]:
        for idx in range(1,count+1):
            p,=path.glob(f'{idx:02}-*.wav')
            blob=z.read(f'assets/{group}/{idx}.wav')
            assert blob==p.read_bytes() and p.stem[3:].encode() in z.read('classes6.dex')
            with wave.open(io.BytesIO(blob)) as w:
                assert w.getnframes()/w.getframerate()<3.5
                if group=='seasons-v5':
                    assert len(p.stem[3:])==4
                    assert (w.getframerate(),w.getsampwidth(),w.getnchannels())==(48000,3,2)
    subprocess.run(['node',str(src/'test.cjs')],check=True)
    print('PASS: 24 source files, PCM compatibility, labels, credits, library UI')
if '--online' in sys.argv:
    url='https://raw.githubusercontent.com/peopleonethree/Ji-Yi-Xia-Ringtones/main/'
    entries=json.load(urlopen(url+'catalog.json',timeout=15))
    assert entries
    for item in entries:
        import re
        assert re.fullmatch('[a-zA-Z0-9_-]+[.](wav|mp3|m4a|ogg)',item['file'])
        with urlopen(url+item['file'],timeout=15) as req:data=req.read(5242881)
        assert len(data)<=5242880 and hashlib.sha256(data).hexdigest()==item['sha256']
    print('PASS: public downloads',len(entries))
