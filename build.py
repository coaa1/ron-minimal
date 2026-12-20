"""Build riseofnations.exe from this repository.

    python build.py --check                 check the compiler, the SDK and your game copy
    python build.py                         build out/riseofnations.exe
    python build.py --install C:\\RoN\\play  also copy your game folder there (first time only) and put the exe in it
    python build.py --clean                 throw away every compiled object first

The game copy (your Steam install, or a copy of it) is read for two things only: the icons/cursors/dialogs of the
exe's resource section, and a hash check that it is the build this source matches. It is found in your Steam
libraries; set RON_GAME or pass --game to use another folder.
Needs Python 3.11+ (no packages), the VS 2015 C++ toolset (v140) and the Windows 11 SDK 10.0.22621.0.
This is the 32-bit build, as the game shipped. build_x64.py makes the 64-bit one.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'out'
PROJECT = json.loads((ROOT / 'project/build.json').read_text(encoding='utf-8'))

VC = Path(r'C:\Program Files (x86)\Microsoft Visual Studio 14.0\VC')
KITS = Path(r'C:\Program Files (x86)\Windows Kits\10')
SDK = '10.0.22621.0'
CL, LINK, LIB = VC / 'bin/cl.exe', VC / 'bin/amd64_x86/link.exe', VC / 'bin/lib.exe'
STEAM_DEFAULT = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Rise of Nations')
HIDDEN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def env():
    inc, lib = KITS / 'Include' / SDK, KITS / 'Lib' / SDK
    e = dict(os.environ)
    e['INCLUDE'] = ';'.join(map(str, (VC / 'include', VC / 'atlmfc/include', inc / 'ucrt', inc / 'shared', inc / 'um',
                                      inc / 'winrt')))
    e['LIB'] = ';'.join(map(str, (VC / 'lib', lib / 'ucrt/x86', lib / 'um/x86')))
    e['PATH'] = f'{VC / "bin/amd64"};{VC / "bin"};{e.get("PATH", "")}'   # link.exe (amd64_x86) needs the amd64 DLLs
    return e


def run(cmd, env=None, **kw):
    return subprocess.run([str(c) for c in cmd], cwd=ROOT, env=env or ENV, capture_output=True, text=True,
                          errors='replace', stdin=subprocess.DEVNULL, creationflags=HIDDEN, **kw)


def log(*a):
    line = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a)
    print(line, flush=True)
    with (OUT / 'build.log').open('a', encoding='utf-8') as f:
        f.write(line + '\n')


# ---------------------------------------------------------------------------------------------------------- checks
def steam_game_dirs():
    """Rise of Nations folders in every Steam library: Steam's install path from the registry, then the libraries
    listed in its steamapps/libraryfolders.vdf (other drives)."""
    roots = [STEAM_DEFAULT.parents[2]]
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam') as k:
            roots.insert(0, Path(winreg.QueryValueEx(k, 'SteamPath')[0]))
    except OSError:
        pass
    libs = []
    for r in roots:
        libs.append(r)
        vdf = r / 'steamapps/libraryfolders.vdf'
        if vdf.exists():
            libs += [Path(p.replace('\\\\', '\\'))
                     for p in re.findall(r'"path"\s+"([^"]+)"', vdf.read_text(encoding='utf-8', errors='replace'))]
    return list(dict.fromkeys(lib / 'steamapps/common/Rise of Nations' for lib in libs))


def game_dir(arg):
    if arg or os.environ.get('RON_GAME'):
        return Path(arg or os.environ['RON_GAME'])
    return next((d for d in steam_game_dirs() if (d / 'riseofnations.exe').exists()), STEAM_DEFAULT)


def check(game):
    bad = []
    for p, what in ((CL, 'MSVC v140 - VS 2015 C++ build tools (v14.00), Visual Studio Installer > Individual components'),
                    (LINK, 'the same v140 build tools (amd64_x86 link.exe)'),
                    (KITS / 'Include' / SDK / 'um/windows.h', f'Windows 11 SDK ({SDK})'),
                    (game / 'riseofnations.exe', f'your game copy at {game} (set RON_GAME or pass --game)')):
        if not p.exists():
            bad.append(f'{p} missing: install {what}')
    exe = game / 'riseofnations.exe'
    if exe.exists() and hashlib.sha256(exe.read_bytes()).hexdigest() not in PROJECT['game_sha256']:
        bad.append(f'{exe} is not the build this source matches (Steam build 14787288; see README)')
    return bad


# ------------------------------------------------------------------------------------------------ import libraries
def import_libs():
    """project/imports/*.def -> out/implib/*.lib. lib.exe gives every .def entry the 'no prefix' name type, so a
    stdcall _Name@4 would be imported as Name@4; those members get IMPORT_NAME_UNDECORATE so the loader sees Name."""
    d = OUT / 'implib'
    d.mkdir(parents=True, exist_ok=True)
    libs = []
    for df in sorted((ROOT / 'project/imports').glob('*.def')):
        lib = d / (df.stem + '.lib')
        libs.append(lib)
        if lib.exists() and lib.stat().st_mtime >= df.stat().st_mtime:
            continue
        r = run([LIB, '/nologo', '/machine:x86', f'/def:{df}', f'/out:{lib}'])
        if r.returncode:
            raise SystemExit(f'lib /def {df.name}: {r.stdout}{r.stderr}')
        data = bytearray(lib.read_bytes())
        sig, at = b'\x00\x00\xff\xff\x00\x00\x4c\x01', 0
        at = data.find(sig)
        while at >= 0:
            kind = struct.unpack_from('<H', data, at + 18)[0]
            name = bytes(data[at + 20:data.index(0, at + 20)]).decode('latin-1')
            if (kind >> 2) & 7 == 2 and re.fullmatch(r'_[^?@]\S*@\d+', name):
                struct.pack_into('<H', data, at + 18, (kind & ~0x1c) | (3 << 2))
            at = data.find(sig, at + 20)
        lib.write_bytes(bytes(data))
        (d / (df.stem + '.exp')).unlink(missing_ok=True)
    return libs


# ------------------------------------------------------------------------------------------------------- resources
def resources(exe):
    """Copy the game exe's resource section (icons, cursors, dialogs, version, manifest) into out/res/game.res:
    every entry is copied as it is, with its type, name and language."""
    d = OUT / 'res'
    res = d / 'game.res'
    if res.exists():
        return res
    d.mkdir(parents=True, exist_ok=True)
    b = exe.read_bytes()
    pe = struct.unpack_from('<I', b, 0x3c)[0]
    nsec, opt = struct.unpack_from('<H', b, pe + 6)[0], struct.unpack_from('<H', b, pe + 20)[0]
    rsrc_rva = struct.unpack_from('<I', b, pe + 24 + 96 + 2 * 8)[0]
    secs = [struct.unpack_from('<8sIIII', b, pe + 24 + opt + 40 * i) for i in range(nsec)]

    def off(rva):
        for _, vsize, va, rsize, raw in secs:
            if va <= rva < va + max(vsize, rsize):
                return raw + rva - va
        raise ValueError(f'rva {rva:x}')
    base = off(rsrc_rva)


    def walk(p, path):
        n_named, n_id = struct.unpack_from('<HH', b, p + 12)
        for i in range(n_named + n_id):
            nm, target = struct.unpack_from('<II', b, p + 16 + 8 * i)
            if target & 0x80000000:
                yield from walk(base + (target & 0x7fffffff), path + [nm])
            else:
                rva, size = struct.unpack_from('<II', b, base + target)
                yield path + [nm], b[off(rva):off(rva) + size]
    def ident(entry):                                   # a .res name or type: 0xFFFF + id, or a UTF-16 string
        if entry & 0x80000000:
            p = base + (entry & 0x7fffffff)
            n = struct.unpack_from('<H', b, p)[0]
            return b[p + 2:p + 2 + 2 * n] + b'\0\0'
        return struct.pack('<HH', 0xffff, entry)

    def pad(x):
        return x + b'\0' * (-len(x) % 4)
    out = bytearray(struct.pack('<II', 0, 32) + struct.pack('<HHHH', 0xffff, 0, 0xffff, 0) + bytes(16))
    for (typ, nm, lang), data in walk(base, []):
        head = pad(ident(typ) + ident(nm)) + struct.pack('<IHHII', 0, 0x1030, lang, 0, 0)
        out += struct.pack('<II', len(data), 8 + len(head)) + head + pad(data)
    res.write_bytes(bytes(out))
    return res


# --------------------------------------------------------------------------------------------------------- compile
def obj_path(src, folder=OUT / 'obj'):
    return folder / (src.replace('/', '__').rsplit('.', 1)[0] + '.obj')


def up_to_date(src, flags, obj):
    dep = obj.with_suffix('.dep')
    if not obj.exists() or not dep.exists():
        return False
    try:
        d = json.loads(dep.read_text(encoding='utf-8'))
    except ValueError:
        return False
    if d['flags'] != flags:
        return False
    t = obj.stat().st_mtime
    return all(Path(p).exists() and Path(p).stat().st_mtime <= t for p in [str(ROOT / src), *d['headers']])


def compile_one(src, flags, obj, cl, env):
    if up_to_date(src, flags, obj):
        return src, 'cached', ''
    t0 = time.time()
    # relative path: __FILE__ (sync logs, random-number call sites) is then the same wherever the repo is cloned
    r = run([cl, *flags, '/showIncludes', f'/Fo{obj}', str(Path(src))], env)
    headers, text = [], []
    for line in (r.stdout + r.stderr).splitlines():
        m = re.match(r'Note: including file:\s*(.+)', line)
        if m:
            headers.append(str((ROOT / m.group(1).strip()).resolve()))
        elif line.strip() and line.strip() != Path(src).name:
            text.append(line)
    if r.returncode:
        obj.unlink(missing_ok=True)
        return src, 'error', '\n'.join(text)
    obj.with_suffix('.dep').write_text(json.dumps({'flags': flags, 'headers': sorted(set(headers))}), encoding='utf-8')
    return src, f'compiled ({time.time() - t0:.0f} s)', ''


def game_units():
    """The exe's sources and their flags, in link order."""
    return [(u['src'], PROJECT['flag_sets'][u['flags']] + u.get('extra', [])) for u in PROJECT['compile']]


def compile_units(units, jobs):
    """units: (source, flags, object, cl.exe, environment) each. -> the objects"""
    for folder in {u[2].parent for u in units}:
        folder.mkdir(parents=True, exist_ok=True)
    errors = []
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        for src, state, text in pool.map(lambda u: compile_one(*u), units):
            if state != 'cached':
                log(f'  {state:14} {src}')
            if state == 'error':
                errors.append((src, text))
    for src, text in errors:
        log(f'compile error in {src}:\n{text[-3000:]}')
    if errors:
        raise SystemExit(f'{len(errors)} file(s) did not compile (see out/build.log)')
    return [u[2] for u in units]


# ------------------------------------------------------------------------------------------------------------ link
def link(objs, res, implibs):
    L = PROJECT['link']
    sdk_lib = KITS / 'Lib' / SDK
    libs = [VC / 'lib' / n for n in L['vc_libs']] + [sdk_lib / 'ucrt/x86' / n for n in L['ucrt_libs']] + \
           [sdk_lib / 'um/x86' / n for n in L['sdk_libs']] + implibs
    exe = OUT / 'riseofnations.exe'
    rsp = OUT / 'link.rsp'
    rsp.write_text('\n'.join([*(f'"{p}"' for p in [*objs, res, *libs]),
                              *(f'/ALTERNATENAME:{a}={b}' for a, b in sorted(L['alternatename'].items()))]) + '\n',
                   encoding='utf-8')
    exe.unlink(missing_ok=True)
    r = run([LINK, *L['flags'], *(f'/DELAYLOAD:{d}' for d in L['delayload']), f'/OUT:{exe}',
             f'/MAP:{OUT / "riseofnations.map"}', f'@{rsp}'])
    (OUT / 'link.log').write_text(r.stdout + r.stderr, encoding='utf-8')
    if r.returncode or not exe.exists():
        raise SystemExit(f'link failed (exit {r.returncode}), see out/link.log:\n{(r.stdout + r.stderr)[-3000:]}')
    return exe


def install(exe, game, dest):
    if dest.resolve() == game.resolve():
        raise SystemExit(f'--install {dest} is your game copy itself; install into a separate folder (see README)')
    if not (dest / 'riseofnations.exe').exists():
        log(f'copying {game} to {dest} (first time only)')
        shutil.copytree(game, dest, dirs_exist_ok=True)
    keep = dest / 'riseofnations.original.exe'
    if not keep.exists():
        shutil.copy2(dest / 'riseofnations.exe', keep)
    shutil.copy2(exe, dest / 'riseofnations.exe')
    appid = dest / 'steam_appid.txt'
    if not appid.exists():
        appid.write_text('287450', encoding='ascii')       # lets the exe start outside Steam's launcher
    log(f'installed {dest / "riseofnations.exe"} (original kept as {keep.name}); start it with Steam running')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--game', help='your game folder (default: RON_GAME, else found in your Steam libraries)')
    ap.add_argument('--install', type=Path, help='game folder to put the new exe in')
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--clean', action='store_true')
    a = ap.parse_args()
    game = game_dir(a.game)
    bad = check(game)
    for b in bad:
        print('MISSING:', b)
    if bad:
        return 1
    print(f'prerequisites ok (game folder {game})')
    if a.check:
        return 0
    if a.clean and OUT.exists():
        for p in OUT.iterdir():
            if p.name != 'x64':  # build_x64.py's
                shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink()
    OUT.mkdir(exist_ok=True)
    t0 = time.time()
    implibs = import_libs()
    res = resources(game / 'riseofnations.exe')
    objs = compile_units([(src, flags, obj_path(src), CL, ENV) for src, flags in game_units()], max(1, a.jobs))
    exe = link(objs, res, implibs)
    log(f'built {exe} ({exe.stat().st_size:,} bytes) in {(time.time() - t0) / 60:.1f} min')
    if a.install:
        install(exe, game, a.install)
    return 0


ENV = env()
if __name__ == '__main__':
    sys.exit(main())
