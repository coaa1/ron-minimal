"""Build the 64-bit game from this repository: riseofnations.exe and the DLLs it loads.

    python build_x64.py --check                   check the compilers, the SDKs, your game copy and steam_api64.dll
    python build_x64.py                           build everything into out/x64/bin
    python build_x64.py --install C:\\RoN\\play64   also set up a separate 64-bit play folder
    python build_x64.py --clean                   throw away every compiled 64-bit object first

The shipped game is 32-bit, and a 64-bit exe cannot load 32-bit DLLs. So this also builds the game's own DLLs (d3dgl,
xasl, CrossplayNetLib, CrossplayProxy) and Microsoft's cpprest from source, and takes the three closed-source ones
(PartyWin, PlayFabMultiplayerWin, steam_api64) as their makers ship them.

The first run downloads the libraries listed in project/build-x64.json into deps/ and checks each one's SHA-256.
steam_api64.dll has no public download: it is taken from another game or tool in your Steam libraries (it must carry
Valve's signature), or pass --steam-api.
The 32-bit build (build.py) is not touched: 64-bit objects and binaries are in out/x64.
"""
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

import build as b

ROOT, KITS, VC = b.ROOT, b.KITS, b.VC
OUT = b.OUT / 'x64'
BIN = OUT / 'bin'
DEPS = ROOT / 'deps'
PROJECT = json.loads((ROOT / 'project/build-x64.json').read_text(encoding='utf-8'))
X86_ONLY = ('/arch:', '/Oy', '/Gd', '/Gz', '/Gr', '/Gv')       # switches of the 32-bit compiler only
VS2022_SDK = '10.0.26100.0'
AMD64 = 0x8664


class Toolset:
    """A 64-bit compiler, linker and librarian with their environment."""

    def __init__(self, bin_dir, vc, lib_dir, sdk):
        inc, lib = KITS / 'Include' / sdk, KITS / 'Lib' / sdk
        self.cl, self.link, self.lib = bin_dir / 'cl.exe', bin_dir / 'link.exe', bin_dir / 'lib.exe'
        self.vc_lib, self.ucrt, self.um = vc / lib_dir, lib / 'ucrt/x64', lib / 'um/x64'
        self.env = dict(os.environ)
        self.env['INCLUDE'] = ';'.join(map(str, (vc / 'include', vc / 'atlmfc/include', inc / 'ucrt', inc / 'shared',
                                                 inc / 'um', inc / 'winrt')))
        self.env['LIB'] = ';'.join(map(str, (self.vc_lib, self.ucrt, self.um)))
        self.env['PATH'] = f'{bin_dir};{self.env.get("PATH", "")}'


def find_vs2022():
    """The newest MSVC 14.4x of any Visual Studio 2022 edition (Build Tools included)."""
    found = []
    for base in (Path(r'C:\Program Files\Microsoft Visual Studio\2022'),
                 Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022')):
        found += [p for p in base.glob('*/VC/Tools/MSVC/14.4*') if (p / 'bin/Hostx64/x64/cl.exe').exists()]
    return max(found, key=lambda p: [int(x) for x in p.name.split('.')], default=None)


VS2022 = find_vs2022()
TOOLSETS = {'vs2015': Toolset(VC / 'bin/amd64', VC, 'lib/amd64', b.SDK)}
if VS2022:
    TOOLSETS['vs2022'] = Toolset(VS2022 / 'bin/Hostx64/x64', VS2022, 'lib/x64', VS2022_SDK)


# ---------------------------------------------------------------------------------------------------------- checks
def pe_machine(path):
    with path.open('rb') as f:
        d = f.read(4096)
    if d[:2] != b'MZ':
        return 0
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    return struct.unpack_from('<H', d, pe + 4)[0] if pe + 6 <= len(d) else 0


def steam_functions():
    """What the game imports from the Steam API: the names in project/imports/steam_api.def."""
    return (ROOT / 'project/imports/steam_api.def').read_text(encoding='utf-8').split('EXPORTS')[1].split()


def signed_by_valve(path):
    script = '$s = Get-AuthenticodeSignature -LiteralPath $env:RON_FILE; "$($s.Status)|$($s.SignerCertificate.Subject)"'
    r = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script], capture_output=True,
                       text=True, env={**os.environ, 'RON_FILE': str(path)}, stdin=subprocess.DEVNULL,
                       creationflags=b.HIDDEN)
    status, _, subject = r.stdout.strip().partition('|')
    return status == 'Valid' and 'Valve' in subject


def steam_api_problem(path):
    if not path.is_file():
        return 'no such file'
    if pe_machine(path) != AMD64:
        return 'not a 64-bit DLL'
    missing = sorted(set(steam_functions()) - set(dll_exports(path)))
    if missing:
        return f'does not export {", ".join(missing[:3])}'
    return None if signed_by_valve(path) else "does not carry Valve's signature"


def find_steam_api(arg):
    """-> (path, None) or (None, why not). Without --steam-api: the copy of an earlier run, then the first usable one
    below steamapps/common of your Steam libraries."""
    given = arg or os.environ.get('RON_STEAM_API64')
    if given:
        why = steam_api_problem(Path(given))
        return (None, f'{given}: {why}') if why else (Path(given), None)
    kept = DEPS / 'steam_api64.dll'
    if kept.exists() and not steam_api_problem(kept):
        return kept, None
    for common in dict.fromkeys(d.parent for d in b.steam_game_dirs()):
        for folder, dirs, files in os.walk(common):
            if len(Path(folder).relative_to(common).parts) >= 7:
                dirs.clear()
            name = next((f for f in files if f.lower() == 'steam_api64.dll'), None)
            if name and not steam_api_problem(Path(folder) / name):
                return Path(folder) / name, None
    return None, ('steam_api64.dll not found in your Steam libraries: install any 64-bit Steam game that ships it, or '
                  'pass --steam-api PATH (see README)')


def check(game, steam_error):
    bad = b.check(game)
    for p, what in ((TOOLSETS['vs2015'].cl, 'MSVC v140 - VS 2015 C++ build tools (v14.00), x64 compiler'),
                    (KITS / 'Include' / VS2022_SDK / 'um/windows.h', f'Windows 11 SDK ({VS2022_SDK})')):
        if not p.exists():
            bad.append(f'{p} missing: install {what}')
    if not VS2022:
        bad.append('Visual Studio 2022 C++ compiler missing: install MSVC v143 - VS 2022 C++ x64/x86 build tools (Latest)')
    if steam_error:
        bad.append(steam_error)
    return bad


# ------------------------------------------------------------------------------------------------------- downloads
def sha256(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def unpack(archive, dest, strip):
    """Files of a .zip/.nupkg/.tar.gz into dest, without the first `strip` folders of each path."""
    if archive.name.endswith('.tar.gz'):
        with tarfile.open(archive) as t:
            entries = [(m.name, t.extractfile(m).read()) for m in t if m.isfile()]
    else:
        with zipfile.ZipFile(archive) as z:
            entries = [(i.filename, z.read(i)) for i in z.infolist() if not i.is_dir()]
    for name, data in entries:
        parts = name.split('/')[strip:]
        if not parts:
            continue
        p = dest.joinpath(*parts).resolve()
        if not p.is_relative_to(dest.resolve()):
            raise SystemExit(f'{archive}: entry outside its folder: {name}')
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)


def fetch():
    """Every library of project/build-x64.json into deps/<name>. An archive already in deps/archives is used as it
    is when its SHA-256 is right."""
    archives = DEPS / 'archives'
    archives.mkdir(parents=True, exist_ok=True)
    for name, d in PROJECT['downloads'].items():
        dest, stamp = DEPS / name, DEPS / f'{name}.sha256'
        if dest.is_dir() and stamp.exists() and stamp.read_text().strip() == d['sha256']:
            continue
        archive = archives / d['file']
        if not archive.exists():
            b.log(f'  downloading {d["url"]}')
            part = archive.with_name(archive.name + '.part')
            try:
                with urllib.request.urlopen(d['url'], timeout=60) as r, part.open('wb') as f:
                    shutil.copyfileobj(r, f)
            except OSError as e:
                raise SystemExit(f'{name}: download failed ({e}). Download {d["url"]} yourself and save it as {archive}')
            part.replace(archive)
        if sha256(archive) != d['sha256']:
            raise SystemExit(f'{archive}: wrong SHA-256 (expected {d["sha256"]}). Delete the file and run again.')
        shutil.rmtree(dest, ignore_errors=True)
        unpack(archive, dest, d['strip'])
        stamp.write_text(d['sha256'] + '\n')


# ---------------------------------------------------------------------------------------------------- build helpers
def tool(ts, cmd, what, log_file=None):
    r = b.run(cmd, ts.env)
    out = r.stdout + r.stderr
    if log_file:
        log_file.write_text(out, encoding='utf-8')
    if r.returncode:
        errors = '\n'.join(x for x in out.splitlines() if ' error ' in x) or out
        raise SystemExit(f'{what} failed (exit {r.returncode}){f", see {log_file}" if log_file else ""}:\n{errors[-3000:]}')


def response_file(path, items):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(f'"{i}"' if isinstance(i, Path) else i for i in items) + '\n', encoding='utf-8')
    return f'@{path}'


def up_to_date(target, inputs):
    return target.exists() and all(p.stat().st_mtime <= target.stat().st_mtime for p in inputs)


def import_lib(ts, name, dll, exports):
    d = OUT / 'implib'
    d.mkdir(parents=True, exist_ok=True)
    (d / f'{name}.def').write_text(f'LIBRARY "{dll}"\nEXPORTS\n' + ''.join(f'    {n}\n' for n in exports),
                                   encoding='utf-8')
    tool(ts, [ts.lib, '/nologo', '/machine:x64', f'/def:{d / name}.def', f'/out:{d / name}.lib'], f'{name}.lib')


def dll_exports(path):
    """Names a 64-bit DLL exports."""
    d = path.read_bytes()
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    n, opt = struct.unpack_from('<H', d, pe + 6)[0], struct.unpack_from('<H', d, pe + 20)[0]
    secs = [struct.unpack_from('<IIII', d, pe + 24 + opt + 40 * i + 8) for i in range(n)]

    def off(rva):
        return next(raw + rva - va for vsize, va, size, raw in secs if va <= rva < va + max(vsize, size))
    table = off(struct.unpack_from('<I', d, pe + 24 + 112)[0])
    count, names = struct.unpack_from('<I', d, table + 24)[0], off(struct.unpack_from('<I', d, table + 32)[0])
    out = []
    for i in range(count):
        p = off(struct.unpack_from('<I', d, names + 4 * i)[0])
        out.append(d[p:d.index(0, p)].decode('ascii'))
    return out


# ------------------------------------------------------------------------------------------------------------ units
def unit(ts, group, src, flags):
    return src, flags, b.obj_path(src, OUT / 'obj' / group), ts.cl, ts.env


def library_units():
    """The downloaded libraries: {name: [unit]}."""
    out = {}
    for name, l in PROJECT['libraries'].items():
        srcs = list(l['sources'])
        for pattern in l.get('globs', []):
            srcs += sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern)
                           if not any(s in p.name for s in l['skip']))
        out[name] = [unit(TOOLSETS[l['toolset']], name, s, l['flags']) for s in srcs]
    return out


def dll_units():
    return {name: [unit(TOOLSETS[d['toolset']], name, u['src'], PROJECT['flag_sets'][u['flags']]) for u in d['units']]
            for name, d in PROJECT['dlls'].items()}


def game_units():
    return [unit(TOOLSETS['vs2015'], 'game', src, [f for f in flags if not f.startswith(X86_ONLY)] + ['/DRON_X64'])
            for src, flags in b.game_units()]


# ------------------------------------------------------------------------------------------------------------ links
def build_library(name, objs):
    """cpprest140_2_9.dll (it exports C++ classes, so it is built with the game's own compiler) or one of the static
    libraries CrossplayProxy links. -> the .lib to link"""
    l = PROJECT['libraries'][name]
    ts, w = TOOLSETS[l['toolset']], OUT / 'lib'
    if 'dll' not in l:
        lib = w / f'{name}.lib'
        if not up_to_date(lib, objs):
            tool(ts, [ts.lib, '/nologo', f'/OUT:{lib}', response_file(w / f'{name}.rsp', objs)], lib.name)
        return lib
    dll = BIN / l['dll']
    lib = w / f'{dll.stem}.lib'
    if not (up_to_date(dll, objs) and lib.exists()):
        tool(ts, [ts.link, '/nologo', '/DLL', '/MACHINE:X64', '/OPT:REF', '/OPT:ICF', f'/OUT:{dll}', f'/IMPLIB:{lib}',
                  response_file(w / f'{name}.rsp', [*objs, *l['sdk_libs']])], f'link {dll.name}', w / f'{name}.link.log')
        b.log(f'  linked {dll.name}')
    return lib


def build_dll(name, units, libs, steam_lib):
    """One of the game's own DLLs. Units marked "lib" go in as libraries, as in the original link, so only what the
    DLL uses of the shared engine code ends up in it. -> its import library"""
    d = PROJECT['dlls'][name]
    ts, w = TOOLSETS[d['toolset']], OUT / 'link' / name
    own, shared = [], {}
    for u, (_, _, obj, _, _) in zip(d['units'], units):
        (shared.setdefault(u['lib'], []) if 'lib' in u else own).append(obj)
    extra = [libs[x] if x in libs else ROOT / x for x in d.get('link_with', [])] + ([steam_lib] if shared else [])
    dll, implib = BIN / f'{name}.dll', w / f'{name}.lib'
    if up_to_date(dll, [u[2] for u in units] + extra) and implib.exists():
        return implib
    w.mkdir(parents=True, exist_ok=True)
    archives = []
    for lib, objs in sorted(shared.items()):
        archives.append(w / f'shared_{lib}.lib')
        archives[-1].unlink(missing_ok=True)
        tool(ts, [ts.lib, '/nologo', '/machine:x64', f'/OUT:{archives[-1]}', response_file(w / f'{lib}.rsp', objs)],
             f'{name}: {lib}.lib')
    system = [ts.vc_lib / n for n in PROJECT['dll_vc_libs']] + [ts.ucrt / 'ucrt.lib'] + \
             [ts.um / n for n in (*PROJECT['dll_sdk_libs'], *d['sdk_libs'])]
    rsp = response_file(w / 'link.rsp', [*PROJECT['dll_link_flags'], *(f'/EXPORT:{e}' for e in d['exports']), *own,
                                         *archives, *system, *extra])
    tool(ts, [ts.link, f'/OUT:{dll}', f'/IMPLIB:{implib}', f'/MAP:{w / name}.map', rsp], f'link {dll.name}', w / 'link.log')
    b.log(f'  linked {dll.name}')
    return implib


def build_exe(objs, res, implibs):
    L, ts = b.PROJECT['link'], TOOLSETS['vs2015']
    flags = [f for f in L['flags'] if f not in ('/MACHINE:X86', '/SAFESEH:NO', '/LARGEADDRESSAWARE')] + ['/MACHINE:X64']
    libs = [ts.vc_lib / n for n in L['vc_libs']] + [ts.ucrt / n for n in L['ucrt_libs']] + \
           [ts.um / n for n in L['sdk_libs'] if n != 'unicows.lib'] + implibs        # unicows: Windows 9x only, no x64
    w, exe = OUT / 'link/riseofnations', BIN / 'riseofnations.exe'
    # no /ALTERNATENAME: the x64 sources define both functions themselves (PathFinder.cpp, Roads.cpp)
    rsp = response_file(w / 'link.rsp', [*flags, *(f'/DELAYLOAD:{d}' for d in L['delayload']), *objs, res, *libs])
    tool(ts, [ts.link, f'/OUT:{exe}', f'/IMPLIB:{w / "riseofnations.lib"}', f'/MAP:{w / "riseofnations.map"}', rsp],
         'link riseofnations.exe', w / 'link.log')
    return exe


def install(game, dest):
    """A 64-bit play folder: the game's data without its 32-bit programs, plus out/x64/bin."""
    if dest.resolve() == game.resolve():
        raise SystemExit(f'--install {dest} is your game copy itself; install into a separate folder (see README)')
    exe = dest / 'riseofnations.exe'
    if exe.exists() and pe_machine(exe) != AMD64:
        raise SystemExit(f'{dest} holds the 32-bit game; the 64-bit game needs a folder of its own')
    if not exe.exists():
        b.log(f'copying the game data of {game} to {dest} (first time only)')
        shutil.copytree(game, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns('*.dll', '*.exe'))
    for p in sorted(BIN.iterdir()):
        if p.suffix in ('.dll', '.exe'):
            shutil.copy2(p, dest / p.name)
    appid = dest / 'steam_appid.txt'
    if not appid.exists():
        appid.write_text('287450', encoding='ascii')       # lets the exe start outside Steam's launcher
    b.log(f'installed into {dest}; start {exe} with Steam running')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--game', help='your game folder (default: RON_GAME, else found in your Steam libraries)')
    ap.add_argument('--steam-api', help='steam_api64.dll to use (default: RON_STEAM_API64, else found in your Steam '
                                        'libraries)')
    ap.add_argument('--install', type=Path, help='64-bit play folder to set up or update')
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--clean', action='store_true')
    a = ap.parse_args()
    game = b.game_dir(a.game)
    steam_api, steam_error = find_steam_api(a.steam_api)
    bad = check(game, steam_error)
    for x in bad:
        print('MISSING:', x)
    if bad:
        return 1
    print(f'prerequisites ok (game folder {game}; {steam_api})')
    if a.check:
        return 0
    if a.clean:
        shutil.rmtree(OUT, ignore_errors=True)
    for d in (BIN, OUT / 'lib', DEPS):
        d.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    fetch()
    if steam_api != DEPS / 'steam_api64.dll':
        shutil.copy2(steam_api, DEPS / 'steam_api64.dll')
    libraries, dlls, game_us = library_units(), dll_units(), game_units()
    b.compile_units([u for group in (*libraries.values(), *dlls.values(), game_us) for u in group], max(1, a.jobs))

    for src in PROJECT['redistributables']:
        shutil.copy2(ROOT / src, BIN / Path(src).name)
    steam_lib, party_lib = OUT / 'implib/steam_api64.lib', OUT / 'implib/PartyWin.lib'
    if not up_to_date(steam_lib, [ROOT / 'project/imports/steam_api.def']):
        import_lib(TOOLSETS['vs2015'], 'steam_api64', 'steam_api64.dll', steam_functions())
    if not party_lib.exists():                              # Party ships without an import library
        import_lib(TOOLSETS['vs2022'], 'PartyWin', 'PartyWin.dll', dll_exports(BIN / 'PartyWin.dll'))
    libs = {name: build_library(name, [u[2] for u in us]) for name, us in libraries.items()}
    libs['party'] = party_lib
    implibs = {name: build_dll(name, us, libs, steam_lib) for name, us in dlls.items()}
    exe = build_exe([u[2] for u in game_us], b.resources(game / 'riseofnations.exe'),
                    [steam_lib, implibs['CrossplayProxy'], implibs['CrossplayNetLib'], libs['cpprest']])
    for p in BIN.iterdir():
        if p.suffix in ('.dll', '.exe') and pe_machine(p) != AMD64:
            raise SystemExit(f'{p} is not a 64-bit image')
    b.log(f'built {exe} ({exe.stat().st_size:,} bytes) and {len(list(BIN.glob("*.dll")))} DLLs in '
          f'{(time.time() - t0) / 60:.1f} min')
    if a.install:
        install(game, a.install)
    return 0


if __name__ == '__main__':
    sys.exit(main())
