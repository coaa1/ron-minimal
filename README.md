# Rise of Nations: Extended Edition, recovered source

This repository holds C++ source for `riseofnations.exe` (*Rise of Nations: Extended Edition*, Steam build 14787288),
recovered from the shipped game, and a one-file build that compiles and links it into a working exe.

No game data is included. You need your own copy of the game from Steam. The build reads only the exe's resource
section (icons, cursors, dialogs) and checks that you have the build this source matches. The game needs its data
files (art, sounds, scenarios) to run.

## Layout

| Path | What it is |
|---|---|
| `main/basic` | Engine base: strings, files, memory, Steam, lobby, networking glue |
| `main/bighuge` | UI, rendering, sound, windows |
| `main/game` | The game: units, AI, map, scenarios, campaigns, editor |
| `main/types` | Class, struct and enum declarations, with their inline and template member bodies |
| `main/globals` | One header per source file: the globals and functions it defines that other files use |
| `main/zlib`, `main/pnglib` | The game's copies of zlib and libpng |
| `include/` | Library headers the sources include (cpprest, pplx, rapidjson, project headers) |
| `src/telemetry_off.cpp` | Stand-in for the telemetry service, which this build leaves off |
| `third_party/zlib_png.c` | The real zlib 1.1.3 and libpng 1.0.8 in one file, for the library functions the game uses |
| `project/build.json` | Compiler flags for each source (the original game's settings), link order and link inputs |
| `project/imports/*.def` | The functions the exe imports from the game's own DLLs (Steam, network, cpprest, Cell) |
| `build.py` | The build |

## Build

You need:

- Windows 10 or 11, 64-bit.
- Python 3.11 or newer from python.org, with "Add python.exe to PATH" ticked. No packages.
- The VS 2015 compiler and the Windows 11 SDK. Install the free *Build Tools for Visual Studio 2022*, then in the
  Visual Studio Installer open **Individual components** and tick **MSVC v140 - VS 2015 C++ build tools (v14.00)**
  and **Windows 11 SDK (10.0.22621.0)**. Keep the default install locations.
- *Rise of Nations: Extended Edition*, installed through Steam.

Then, in PowerShell:

```powershell
git clone <this repository> ron
cd ron
python build.py --check
python build.py --install C:\RoN\play
```

`--check` reports anything missing. The build looks for the game in `RON_GAME`, then in
`C:\Program Files (x86)\Steam\steamapps\common\Rise of Nations`; pass `--game <folder>` for another place. It only
reads the game folder.

`--install C:\RoN\play` copies your game folder there the first time (about 2.6 GB) and puts the new exe in it.
The original exe is kept beside it as `riseofnations.original.exe`. Without `--install`, the exe is
`out\riseofnations.exe`.

A first build takes a few minutes. After that only changed files are recompiled; `--clean` starts over. Compiler
errors and the link output are in `out\build.log` and `out\link.log`.

## Run

Start Steam, sign in with the account that owns the game, and run `C:\RoN\play\riseofnations.exe`.
