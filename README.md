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
| `include/` | Library headers the sources include (cpprest, pplx) |
| `src/telemetry_off.cpp` | Stand-in for the telemetry service, which this build leaves off |
| `third_party/zlib_png.c` | The real zlib 1.1.3 and libpng 1.0.8 in one file, for the library functions the game uses |
| `project/build.json` | Compiler flags for each source (the original game's settings), link order and link inputs |
| `project/imports/*.def` | The functions the exe imports from the game's own DLLs (Steam, network, cpprest, Cell) |
| `build.py` | The build |

## What you need

To build and play you need:

- Windows 10 or 11, 64-bit.
- Python 3.11 or newer from python.org, with "Add python.exe to PATH" ticked. No packages.
- The VS 2015 compiler and the Windows 11 SDK. Install the free *Build Tools for Visual Studio 2022*, then in the
  Visual Studio Installer open **Individual components** and tick **MSVC v140 - VS 2015 C++ build tools (v14.00)**
  and **Windows 11 SDK (10.0.22621.0)**. Keep the default install locations.
- *Rise of Nations: Extended Edition*, installed through Steam.

## Your game files

This repository has only code. The art, sounds, maps, scenarios and campaigns come from your own Steam copy of the
game, so install *Rise of Nations: Extended Edition* through Steam first and let it finish downloading.

The build uses your game copy in two ways:

- **When building:** it reads the original `riseofnations.exe` for its icons, cursors and dialogs, and checks that
  it is the version this source matches. Nothing in the game folder is changed.
- **When installing:** `--install <folder>` copies the whole game folder (about 2.6 GB) to a separate play folder
  the first time, then puts the new exe in that copy. Your Steam install stays untouched and keeps working as normal.
  The build refuses to install into the Steam folder itself.

### Finding the game folder

`build.py` looks for the game in every Steam library on your PC, including libraries on other drives. To check
where it found it, run `python build.py --check`: the line `prerequisites ok (game folder ...)` names the folder.

If it is not found, or you want to use another copy, find the folder in Steam: right-click *Rise of Nations:
Extended Edition* in your library, choose **Manage > Browse local files**, and copy the path from the Explorer
window. Then either pass it on every run:

```powershell
python build.py --check --game "D:\SteamLibrary\steamapps\common\Rise of Nations"
```

or set it once for your user account:

```powershell
setx RON_GAME "D:\SteamLibrary\steamapps\common\Rise of Nations"
```

`setx` takes effect in PowerShell windows you open afterwards.

### "is not the build this source matches"

The source matches Steam build 14787288 of `riseofnations.exe`, either unchanged or with the common 4 GB
(large-address-aware) patch. You get this message when:

- the exe in that folder was replaced, for example by a mod, a patch or an earlier `--install` into that folder. In
  Steam, right-click the game, choose **Properties > Installed Files > Verify integrity of game files**, and Steam
  puts back the original exe.
- Steam has updated the game to a newer build. This source does not cover a newer exe; use a copy of the game made
  before the update.
- `--game` points at your play folder instead of the game. Point it at the Steam copy; the play folder's exe is the
  one you built.

## Build

Open PowerShell and run:

```powershell
git clone https://github.com/coaa1/ron-minimal.git ron
cd ron
python build.py --check
python build.py --install C:\RoN\play
```

`--check` reports anything missing (compiler, SDK, game folder) and stops. The second command builds the exe and
sets up the play folder `C:\RoN\play`; pick any folder outside the Steam install. Without `--install`, the exe is
only written to `out\riseofnations.exe`.

When you build again later, `--install` with the same folder only replaces the exe; the game files are not copied
again. The original exe is kept in the play folder as `riseofnations.original.exe`.

A first build takes a few minutes. After that only changed files are recompiled; `--clean` starts over. Compiler
errors and the link output are in `out\build.log` and `out\link.log`.

## Run

1. Start Steam and sign in with the account that owns the game.
2. Run `C:\RoN\play\riseofnations.exe` (double-click it, or `& C:\RoN\play\riseofnations.exe` in PowerShell).

Start it from the play folder, not from Steam's Play button: Steam's button starts the original game in the Steam
folder. The play folder has a `steam_appid.txt` file that lets the exe start outside Steam's launcher while still
signing in through the running Steam client.

To go back to the original game, use Steam's Play button as usual, or run `riseofnations.original.exe` in the play
folder.
