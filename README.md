# Rise of Nations: Extended Edition, recovered source

This repository holds C++ source for `riseofnations.exe` (*Rise of Nations: Extended Edition*, Steam build 14787288),
recovered from the shipped game, and a one-file build that compiles and links it into a working exe.

This branch (`x64`) also builds the game as a 64-bit program: see [The 64-bit build](#the-64-bit-build). The 32-bit
build below works here as it does on `main`.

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
| `build.py` | The 32-bit build |
| `d3dgl/`, `xasl/` | The game's Direct3D 11 graphics DLL and its XAudio2 sound DLL (64-bit build) |
| `CrossplayNetLib/`, `CrossplayProxy/` | The game's two multiplayer DLLs (64-bit build) |
| `third_party/freetype-2.7.0`, `third_party/zlib_unity` | FreeType and zlib as those DLLs use them |
| `project/build-x64.json` | Sources and flags of the DLLs, and the libraries the 64-bit build downloads |
| `build_x64.py` | The 64-bit build |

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

## The 64-bit build

The game shipped as a 32-bit program. `build_x64.py` builds the same source as a 64-bit one. A 64-bit exe cannot load
the game's 32-bit DLLs, so it also builds those the game came with, and sets up a play folder of its own.

### What you need as well

On top of the 32-bit build's requirements, in the Visual Studio Installer under **Individual components**:

- **MSVC v143 - VS 2022 C++ x64/x86 build tools (Latest)**: `CrossplayProxy.dll` was made with Visual Studio 2022.
- **Windows 11 SDK (10.0.26100.0)**, beside 10.0.22621.0.

And two things the script finds or fetches itself:

- **Libraries.** The first run downloads Microsoft's C++ REST SDK, PlayFab Party, PlayFab Multiplayer and XPlatCppSdk,
  plus jsoncpp and {fmt}, from GitHub and nuget.org into `deps\` (about 13 MB) and checks each file's SHA-256. The
  addresses are in `project/build-x64.json`. On a PC without internet access, put the files in `deps\archives` yourself.
- **`steam_api64.dll`.** Valve has no public download for it, but most 64-bit Steam games ship it. The script takes one
  from your Steam libraries, and only accepts a copy with Valve's signature that has every function the game uses.
  If it finds none, pass one: `python build_x64.py --steam-api "D:\path\to\steam_api64.dll"`.

### Build and run

```powershell
git clone -b x64 https://github.com/coaa1/ron-minimal.git ron
cd ron
python build_x64.py --check
python build_x64.py --install C:\RoN\play64
```

The exe and the DLLs are written to `out\x64\bin`. `--install` copies your game's data (not its 32-bit programs) to the
play folder the first time, then puts the 64-bit files in. Use a different folder from the 32-bit one; the script refuses
to mix them. Then start Steam and run `C:\RoN\play64\riseofnations.exe`.

`--jobs N` sets how many files compile at once (default 3). Each program's link output is under `out\x64\link`.

### Differences from the 32-bit game

- Sound uses the XAudio2 DLL (`xasl.dll`). The default `dssl.dll` needs DirectMusic, which Windows has only as 32-bit.
- **Do not mix saved games, replays or multiplayer games between the 32-bit and 64-bit builds.** Some files and network
  messages still contain structures whose size differs between the two.
- `CrossplayProxy.dll` (online multiplayer through PlayFab) is complete but less tested than the rest.

### How the source supports both

One set of sources builds both. Where the two differ, the code uses types that are the same on 32-bit (`size_t`,
`intptr_t`), or has the 64-bit version under `#if defined(_WIN64)` with the original in the `#else`.
