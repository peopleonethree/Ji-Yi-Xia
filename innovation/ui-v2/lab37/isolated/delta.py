from pathlib import Path
import shutil,sys
sys.path.insert(0,'kit')
import recover
for f in ['kit/AVD-ONLY-lab37.apk','kit/UPDATE-ONLY.apk','fixtures/same-key.apk','fixtures/other-key.apk','../lab30/Ji-Yi-Xia-lab30.apk']:
 print(f,flush=True);recover.write(Path(f))
