"""Build an unsigned app-updater APK for test or production."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
sys.path.insert(0, str(ROOT.parents[1] / 'lab1'))
from build_android_test import chunks, pack_pool, string_pool
from build_release_apk import rewrite_apk, update_manifest

BASE_SHA = 'd3e6ede66a0969208fe6fca260622a557e5ac77a6f46a99f35f6fb4f58b1ba83'
PRODUCTION_BASE_SHA = 'bbd31d0e2cc59f4a083146eda16e5a4bf5c511ede693c4d90b70bfc17e5c55f8'
LAB8_BASE_SHA = '143533dbe985e61428976aa505de7b338cd4eef4b7c470a0a961b6ac7c15e5b5'
OLD_PACKAGE = 'com.todaytodo.lab'
TEST_PACKAGE = 'com.todaytodo.updatelab'


def replace_once(value, old, new):
    if value.count(old) != 1:
        raise ValueError(f'Expected one match for {old!r}')
    return value.replace(old, new, 1)


def manifest(raw):
    _, _, offset, size = next(chunks(raw, 8))
    names = string_pool(raw, offset)
    for old, new in {
        OLD_PACKAGE: TEST_PACKAGE,
        OLD_PACKAGE + '.messageaudio': TEST_PACKAGE + '.messageaudio',
        '1.0.68-lab3': '1.0.68-ui11',
        '记一下 · 功能测试': '记一下 · 更新测试',
    }.items():
        if names.count(old) != 1:
            raise ValueError(f'Expected one manifest value for {old}')
        names[names.index(old)] = new
    data = bytearray(raw[:offset] + pack_pool(names) + raw[offset + size:])
    struct.pack_into('<I', data, 4, len(data))
    return data


def resources(raw):
    old, new = (s.encode('utf-16le').ljust(256, b'\0') for s in (OLD_PACKAGE, TEST_PACKAGE))
    data = bytearray(raw)
    matches = [offset for kind, header, offset, _ in chunks(data, 12)
               if kind == 0x0200 and header >= 284 and data[offset + 12:offset + 268] == old]
    if len(matches) != 1:
        raise ValueError('Expected one lab3 resources package')
    offset = matches[0]
    data[offset + 12:offset + 268] = new
    return data


def allow_package_installs(raw):
    parts = list(chunks(raw, 8))
    _, _, pool, size = parts[0]
    names = string_pool(raw, pool)
    permission = 'android.permission.REQUEST_INSTALL_PACKAGES'
    if permission in names:
        return raw
    internet = names.index('android.permission.INTERNET')
    for i, (kind, _, offset, length) in enumerate(parts):
        if kind != 0x0102 or names[struct.unpack_from('<I', raw, offset + 20)[0]] != 'uses-permission':
            continue
        start, width, count = struct.unpack_from('<HHH', raw, offset + 24)
        attr = offset + 16 + start
        if count != 1 or width != 20 or struct.unpack_from('<I', raw, attr + 16)[0] != internet:
            continue
        end_kind, _, end, end_length = parts[i + 1]
        if end_kind != 0x0103 or end != offset + length:
            raise ValueError('Unexpected permission node')
        node = bytearray(raw[offset:end + end_length])
        struct.pack_into('<I', node, attr - offset + 8, len(names))
        struct.pack_into('<I', node, attr - offset + 16, len(names))
        result = bytearray(raw[:pool] + pack_pool([*names, permission])
                           + raw[pool + size:offset] + node + raw[offset:])
        struct.pack_into('<I', result, 4, len(result))
        return result
    raise ValueError('Could not add package installation permission')


def settings(raw):
    html = raw.decode('utf-8')
    first_row = '      <div class="setrow">\n        <span class="setrow__main">\n          <span class="setrow__label">到点响铃'
    html = replace_once(html, first_row, (ROOT / 'settings.html').read_text(encoding='utf-8') + '\n\n' + first_row)
    html = replace_once(html, 'id="catalog-check">检查更新', 'id="catalog-check">刷新 AI 模型列表')
    html = replace_once(html, '</body>', '  <script src="js/app-updates.js"></script>\n</body>')
    return html.encode('utf-8')


def build(args):
    expected_hash = LAB8_BASE_SHA if args.experience_lab else PRODUCTION_BASE_SHA if args.production else BASE_SHA
    with args.base.open('rb') as handle:
        if file_digest(handle, 'sha256').hexdigest() != expected_hash:
            raise ValueError('Unexpected base APK for the selected channel')
    with TemporaryDirectory(prefix='jiyixia-updater-') as temporary, ZipFile(args.base) as base:
        stage = Path(temporary)
        decoded, compiled, dex = (stage / folder for folder in ('decoded', 'compiled', 'dex'))
        compiled.mkdir()
        dex.mkdir()
        java = args.java / 'bin' / 'java.exe'
        javac = args.java / 'bin' / 'javac.exe'
        tool = [java, '-jar', args.apktool]

        def assemble_bridge():
            minimal = stage / 'native-input.apk'
            with ZipFile(minimal, 'w') as archive, ZipFile(args.base) as source:
                for name in ('AndroidManifest.xml', 'resources.arsc', 'classes.dex'):
                    archive.writestr(name, source.read(name))
            subprocess.run([*tool, 'd', '-r', minimal, '-o', decoded], check=True)
            bridge = decoded / 'smali/com/todaytodo/app/NativeBridge.smali'
            with bridge.open('a', encoding='utf-8') as output:
                output.write((ROOT / 'native-bridge.smali.inc').read_text(encoding='utf-8'))
            rebuilt = stage / 'native-output.apk'
            subprocess.run([*tool, 'b', decoded, '-o', rebuilt], check=True)
            with ZipFile(rebuilt) as archive:
                (stage / 'bridge.dex').write_bytes(archive.read('classes.dex'))

        def compile_updater():
            import os
            classpath = os.pathsep.join(map(str, (args.android, args.json)))
            subprocess.run([javac, '--release', '8', '-encoding', 'UTF-8', '-cp', classpath, '-d', compiled,
                            ROOT / 'AppUpdates.java', ROOT / 'ReleaseInfo.java'], check=True)
            subprocess.run([args.build_tools / 'd8.bat', '--min-api', '26', '--lib', args.android, '--classpath', args.json,
                            '--output', dex, *sorted(compiled.rglob('*.class'))], check=True)

        with ThreadPoolExecutor(max_workers=2) as workers:
            jobs = [workers.submit(compile_updater)]
            if not args.experience_lab:
                jobs.append(workers.submit(assemble_bridge))
            for job in jobs:
                job.result()

        updater = {'classes5.dex': (dex / 'classes.dex').read_bytes(),
                   'assets/js/app-updates.js': (ROOT / 'settings.js').read_bytes()}
        raw_manifest = base.read('AndroidManifest.xml')
        if args.experience_lab:
            assets = ROOT.parent / 'assets'
            replacements = {
                'AndroidManifest.xml': allow_package_installs(update_manifest(
                    raw_manifest, '1.0.68-ui12', 78, '1.0.68-lab10', 80, '记一下 · 功能测试'
                )),
                'assets/index.html': settings((assets / 'index.html').read_bytes()),
                **{'assets/' + name: (assets / name).read_bytes()
                   for name in ('styles.css', 'js/app.js', 'js/guide-v2.js')},
            }
            rewrite_apk(args.base, args.output, replacements | updater, set())
            return
        replacements = {'classes.dex': (stage / 'bridge.dex').read_bytes(),
                        'assets/index.html': settings(base.read('assets/index.html'))}
        if args.production:
            replacements['AndroidManifest.xml'] = update_manifest(raw_manifest, '1.0.68-ui11-cover', 72, '1.0.68-ui12', 73)
        else:
            replacements['AndroidManifest.xml'] = manifest(raw_manifest)
            replacements['resources.arsc'] = resources(base.read('resources.arsc'))
        replacements['AndroidManifest.xml'] = allow_package_installs(replacements['AndroidManifest.xml'])
        rewrite_apk(args.base, args.output, replacements | updater, set(updater))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('base', 'output', 'java', 'apktool', 'android', 'json', 'build-tools'):
        parser.add_argument('--' + field, required=True, type=Path)
    channel = parser.add_mutually_exclusive_group()
    channel.add_argument('--production', action='store_true', help='Use the verified formal UI11 cover APK as the base')
    channel.add_argument('--experience-lab', action='store_true', help='Build the feature-test APK from the signed lab8 base')
    build(parser.parse_args())
