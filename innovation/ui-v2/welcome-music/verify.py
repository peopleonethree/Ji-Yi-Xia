"""Check a built welcome-music lab APK without a phone: python verify.py <apk> <wav>."""
from pathlib import Path
import sys,zipfile
apk=Path(sys.argv[1])
wav=Path(sys.argv[2])
with zipfile.ZipFile(apk) as z:
    assert z.read('assets/guizhou-v9/1.wav')==wav.read_bytes()
    main=z.read('classes.dex')
    assert b'WelcomeMusic' in main, 'smali hook missing in classes.dex'
    app=z.read('classes5.dex')
    assert b'WelcomeMusic' in app and b'welcome_music' in app
    assert b'expanded_assets' in app, 'update fallback missing in classes5.dex'
    html=z.read('assets/index.html').decode()
    assert '检查应用更新' in html and '立即安装' not in html
print('PASS:',apk.name)
