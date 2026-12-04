#!/usr/bin/env python3
"""Rebuild the Snapdragon renderer while retaining the pinned upstream dual AOT runtime."""
import argparse
import hashlib
import io
import re
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

from stage_dual_release import tar_members
from validate_apk import validate_payload

ROOT = Path(__file__).resolve().parents[3]
SOURCE_APK_SHA = '69d5bbcbdc41663a98ecfb5cc0dc081742f1a26263fad6692ce0a51d666bea2a'
GPU = 'gow3port/arm64/lib/libgow3gpu.so'
JNI = ('libbbrecomp.so', 'libgow3present.so', 'libgow3present_mali.so')
LAUNCH = 'gow3port/scripts/launch_env.py'
RUNNER = 'gow3port/run-bionic.sh'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def payload(apk, prefix):
    data = apk.read('assets/' + prefix + '.payload')
    expected = apk.read('assets/' + prefix + '.sha256').decode()
    validate_payload(data, expected, native_only=True, application_id=(
        'com.gow3.android.bionic' if prefix == 'runtime' else 'com.gow3.android.bionic.malitest'
    ))
    return data


def check_renderer(source, renderer, llvm_bin):
    def cmd(tool, *args):
        return subprocess.check_output([str(llvm_bin / tool), *map(str, args)], text=True)

    def names(path, option):
        return {line.split()[0] for line in cmd('llvm-nm', '-D', '--format=posix', option, path)
                .splitlines() if line.strip()}

    def needed(path):
        return set(re.findall(r'\(NEEDED\).*?\[([^\]]+)\]', cmd('llvm-readelf', '-d', path)))

    with tempfile.TemporaryDirectory() as temp, tarfile.open(fileobj=io.BytesIO(source), mode='r:gz') as tar:
        work = Path(temp)
        old = work / 'original.so'
        old.write_bytes(tar.extractfile(GPU).read())
        if 'AArch64' not in cmd('llvm-readelf', '-h', renderer):
            raise ValueError('Renderer is not Android ARM64')
        if needed(renderer) - needed(old):
            raise ValueError(f'Unexpected renderer dependencies: {sorted(needed(renderer) - needed(old))}')
        original_exports = names(old, '--defined-only')
        required = set()
        for name in ('bin/gow3-probe', 'lib/libgow3cpu.so', 'lib/libgow3present.so'):
            binary = work / Path(name).name
            binary.write_bytes(tar.extractfile('gow3port/arm64/' + name).read())
            required |= original_exports & names(binary, '--undefined-only')
        missing = required - names(renderer, '--defined-only')
        if missing:
            raise ValueError(f'Rebuilt renderer lost required symbols: {sorted(missing)}')


def rewrite(source, replacements):
    output = io.BytesIO()
    seen = set()
    with tarfile.open(fileobj=io.BytesIO(source), mode='r:gz') as old, \
         tarfile.open(fileobj=output, mode='w:gz', compresslevel=4) as new:
        for member in old:
            original = old.extractfile(member) if member.isfile() else None
            if member.name in replacements:
                if original is None or member.name in seen:
                    raise ValueError('Invalid replacement: ' + member.name)
                seen.add(member.name)
                data = replacements[member.name]
                member.size = len(data)
                new.addfile(member, io.BytesIO(data))
            else:
                new.addfile(member, original)
    if seen != set(replacements):
        raise ValueError(f'Missing runtime entries: {set(replacements) - seen}')
    result = output.getvalue()
    before, after = tar_members(source), tar_members(result)
    for name, meta in before.items():
        if name in replacements:
            before[name] = (*meta[:3], digest(replacements[name]))
    if before != after:
        raise ValueError('Non-allowlisted runtime member changed')
    return result


def stage(baseline, renderer, llvm_bin):
    with baseline.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != SOURCE_APK_SHA:
            raise ValueError('Official APK checksum mismatch')
    assets = ROOT / 'out/android-release/assets'
    jni = ROOT / 'out/bionic/apk-jni/arm64-v8a'
    assets.mkdir(parents=True, exist_ok=True)
    jni.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(baseline) as apk:
        for name in JNI:
            (jni / name).write_bytes(apk.read('lib/arm64-v8a/' + name))
        for name in apk.namelist():
            if name.endswith('/') or not name.startswith(('assets/drivers/', 'assets/release-notices/')):
                continue
            relative = Path(name).relative_to('assets')
            if '..' in relative.parts:
                raise ValueError('Invalid upstream asset path')
            target = assets / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(apk.read(name))
        for prefix, launch in (('runtime', ROOT / 'scripts/launch_env.py'),
                               ('runtime.mali', ROOT / 'tools/android/bionic/release_mali/launch_env.py')):
            original = payload(apk, prefix)
            changes = {LAUNCH: launch.read_bytes()}
            if prefix == 'runtime':
                check_renderer(original, renderer, llvm_bin)
                changes[GPU] = renderer.read_bytes()
                changes[RUNNER] = (ROOT / 'tools/android/bionic/run-bionic.sh').read_bytes()
            updated = rewrite(original, changes)
            with tarfile.open(fileobj=io.BytesIO(updated), mode='r:gz') as tar:
                jni_name = 'libgow3present.so' if prefix == 'runtime' else 'libgow3present_mali.so'
                if tar.extractfile('gow3port/arm64/lib/libgow3present.so').read() != (jni / jni_name).read_bytes():
                    raise ValueError('Mismatched presenter for ' + prefix)
            (assets / (prefix + '.payload')).write_bytes(updated)
            (assets / (prefix + '.sha256')).write_text(digest(updated) + '\n')
            print(f'{prefix}: pinned upstream AOT preserved, changed only {sorted(changes)}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('baseline', 'renderer', 'llvm_bin'):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    stage(args.baseline, args.renderer, args.llvm_bin)
