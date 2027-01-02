# PSU 360 Beta Private Server

A private server for the Xbox 360 beta (demo) of Phantasy Star Universe, played through the Xenia emulator (Xenia PSU Private EMU), with the tools made for it. Published on Melty: https://melty.gg/m/psu-360-beta-private-server

**Players:** the guide to everything in the game is the [player wiki](https://phantasystartuniversema.miraheze.org/wiki/Main_Page).

**Version 0.6.500** (2027-01-01). It is a fan project, not connected to or approved by SEGA. The newest features have passed the tests in `tools/`, but not all of them have been seen in the real game yet. The wiki's [Known Gaps](https://phantasystartuniversema.miraheze.org/wiki/Known_Gaps) says which. A backup of the wiki is on the branch [wiki-backup](https://github.com/NexGenProjects/psu-360-beta-private-server/tree/wiki-backup); it holds many pictures, so clone with `--single-branch` if you only want the code.

This repository holds source code only. No game files: every tool reads the game from the player's own copy.

## What you need

To play or host:

- **The Xbox 360 demo of Phantasy Star Universe.**
- **xenia_canary**, version Experimental@308d350ea (Oct 27 2026), the netplay build (`xenia_canary_netplay.exe`).
- **The PSP demo and the PSPI (Phantasy Star Portable 2 Infinity) high-res project files.** The DLC Importer brings their maps, models, motions and missions in. The roll uses PSPI's motions.
- **MongoDB**, to host a server (on Windows, or on Linux with [linuxserver/](linuxserver/README.txt)). Without it the server falls back to JSON files, but the databases won't work, and missions and inventories may break.

To build: see [Building](#building).

## How it all works

```
 Game Launcher.exe ──starts──> PSUPrivateServer.exe ──reads/writes──> MongoDB (or JSON files)
        │                           ▲  ports 36000 / 11200 / 12020 / 12061
        └──starts──> Xenia (xenia_canary_netplay) + patches/534507E9 - *.patch.toml
                            │
                            └── the PSU beta, which thinks it is talking to Sega's servers
```

1. **The Game Launcher** (`Game Launcher.exe`, in the game folder) is what players open. It starts the server, then the emulator. It can also join another player's server by IP. It holds the display, graphics, sound, system and controller settings. It writes the emulator's config and patch files, and the controller remap (`xinput1_4.dll`, built from `gamelauncher/xinput/`).
2. **Xenia patches** (`patches/534507E9 - PSU Private Server.patch.toml`) change the beta's own code where the server alone can't. Examples: the roll, button bindings, menu fixes. They are generated from `sheets/game_patch.json`. The launcher adds a second file of its own (`534507E9 - Roll Button.patch.toml`). Xenia applies these files in order of their names.
3. **The server** (`PSUPrivateServer.exe`, in `psu-private-server/`) answers everything the beta asks Sega's servers for:
   - **36000**, the Xenia netplay web service (`XeniaApiServer`): the "Xbox Live" sign-in, and the list that tells the beta where its login server is.
   - **11200**, the patch check (`PatchServer`): always "nothing to update".
   - **12020 / 12061**, login and game (`GameProtocolServer`, `Lobby`, `Party`, `BossFight`): the PSU game protocol. Every message is listed in `sheets/packets.json`, with its offsets and the client code that handles it.
4. **The server builds the game's world files as players need them** (`server/Data/ZoneFiles.cs`). The beta loads each lobby, room and mission block from archives the server sends: the place, its doors, shops, NPCs, enemies, boxes, teleporters, dressing rooms and so on. The map art itself is always read from the player's own game files.
5. **Saves.** Characters, bags, storage, mags and missions go to MongoDB when it answers at `mongo_uri`, and to JSON files otherwise (`server/Data/Storage.cs`, `Saves.cs`).
   - The data folder is `%LOCALAPPDATA%\PSUPrivateServer`. It holds `server.ini`, `dev.ini` (overrides on a dev PC), `server.log`, and earlier logs in `logs/`.
   - `server.ini` keys: `max_players`, `mongo_uri` (default `mongodb://localhost:27017`), `mongo_db`, `mongo_collection`, `motd`, `save_threads`, `planet_select`.
   - A save goes to its JSON file at once, on a thread of its own, and to MongoDB beside that (`server/Data/SavesTwo.cs`). `save_threads = 1` brings the old order back.
6. **Missions** made with the Level Editor are saved into MongoDB (`<db>-Missions`), and the server reads them at start.

### The sheets: the source of truth

Every game system is a JSON sheet in `sheets/`: zones, doors, spawns, enemies, drops, items, shops, missions, music, packets, the game patch, launcher settings, the roll, dressing rooms, and more.

- `tools/preflight.py` checks every sheet's rows.
- `tools/gen.py` turns the sheets into C# (`server/Generated/*.g.cs`, `gamelauncher/Generated/`, `dlcimporter/Generated/`).
- To change a number, change the sheet, never the generated code.
- `sheets/damage_rules.json` holds the combat rules and their switches. Setting one to 0, then running `gen.py` and building, brings the earlier behaviour back.
- Many sheets are written by a tool of their own from the game's files (their `about` line says which). Run that tool instead of editing them by hand.

### Main features (see MODLOG.md for every version)

The aim is to match SEGA's finished game, Ambition of the Illuminus, wherever the beta's client allows it.

**The world**

- **Four cities and their field lobbies:** the Guardians Colony, Parum, Neudaiz and Moatoob, with shops, townspeople, a casino and the spaceports' planet select screen (`sheets/planet_select.json`).
- **Clad 6**, the end-game area of Phantasy Star Portable 2 Infinity, with its own mission counter, missions, creatures and music. Its random disc missions are built by the server (`sheets/infinity_discs.json`).
- **My Room:** storage, dressing room, jukebox, a bigger room, player shops and visits.

**Missions**

- **Party missions** for up to six, with keys, switches, laser fences, traps, healing pads, boxes, drops and boss arenas.
- **All ten stories** in two parts each, with scenes and partners.
- **Ratings and rewards from SEGA's quest files:** each mission's own time (`sheets/mission_times.json`), Meseta and class points for each result (`rank_rewards.json`), and items for an S (`clear_items.json`).
- **Rare missions:** a mission can turn into another one by luck (`sheets/rare_missions.json`). Unsafe Passage does, one time in ten; its drops then come from Infinity's own files (`rare_drops.json`). `rare_mission_percent` in `server.ini` changes the chance.
- **Weekly job:** Emun Ohka in Dagora City asks for 100 rocks a week (`weekly_jobs.json`).
- **Vehicles:** the hoverboard race Panther Blitz, the land bike, and shooting from the hoverboard (`rider_gun.json`).
- **The Level Editor** makes new missions, and **Mission Explorer Online** shares them between players.

**Combat**

- **SEGA's own sums** for weapons, photon arts, technics, bullets, healing, line shields, units, elements and status effects. They were read from the client's program and are tested against it (`tools/ppc_emu.py`).
- **Creatures** with their own attacks, body parts, status effects and drops. Some carry a weapon or a shield, as in SEGA's missions (`enemy_marks.json`), and most have an element of their own (`spawn_fields.json`, `enemy_forms.json`).
- **Guns and line shields with an element** drop in the Infinity missions (`element_drops.json`).
- **Bosses with SEGA's own elements** (`bosses.json`).
- **Timed hits** (`timed_hits.json`) and the **whips' lash** (`whip_lash.json`).
- **SUV weapons** for CASTs and the **nanoblast** for beasts.
- **Partners and mags** that fight, heal, fall and get up again.
- **The roll** (RT), with motions from Infinity. Settings are in `sheets/roll.json`; the patch is `tools/roll_patch.py`.

**Characters**

- **15 classes**, level 300, and photon arts without a limit.
- **Items** of the beta, Ambition of the Illuminus and the PSP games: weapons, line shields, units, clothes, CAST parts, room goods and photon arts. 228 more weapons of Ambition of the Illuminus came with 0.6.487.
- **Gawik Vopa's arms shop**, where parts are traded for weapons (`arms_shop.json`).
- **Synthesis, grinding and mags** that grow and fight.
- **The Player Account Manager** shows levels, stats and items of every character, and gives or takes items.

**Other games' files.** The DLC Importer brings maps, models, motions and missions of the PSP games into folders of their own under `DATA`. It never writes over the game's own files.

## What is here

| Folder | What it is |
| --- | --- |
| `server/` | The server (C#, .NET Framework 4.8). `Servers/`: the network side (API, patch, login/game, lobby, party, bosses). `Data/`: storage, bags, combat, loot, world files, missions, clothes. `Generated/` is written from the sheets. |
| `sheets/` | The source of truth: one JSON sheet per game system. |
| `tools/` | Python: `preflight.py`, `gen.py`, `package.sh` (build and zip a release), the game-patch writers (`roll_*.py` and others), `nbl.py` (reads and dumps the game's NBL archives, textures included), the practice players (`*bot.py`), and the reverse-engineering helpers. `psuteam/test*/` holds the test suites, most with a `run.sh` that starts a server of its own. |
| `linuxserver/` | The server alone for a Linux machine without a screen, run with Mono (`README.txt`; packed by `tools/linux_package.py`). |
| `gamelauncher/` | Game Launcher.exe. `xinput/` is the controller remap module (C). |
| `missionimporter/` | Level Editor.exe (File and Server menus): builds missions from the game's maps (sky view, doors, boxes, enemies, drops, rewards, music, counters) into MongoDB, and edits the lobbies. |
| `mapviewer/` | Map Viewer.exe: walk or fly through every map in your game, PC and PSP maps included. **Open folder...** / **Open file...** open map archives from anywhere; picked folders are remembered in `dev/MapFolders.json`. |
| `viewer/` | NPC Model Viewer.exe, plus the archive, model and render code the other tools share. |
| `dlcimporter/` | DLC Importer.exe: imports another Phantasy Star game's files (PSP, PSPI) into their own folder under `DATA`, in the 360's package form, without writing over the game's own files (`sheets/dlc_import.json`). |
| `itemmanager/` | Item Manager.exe: every item of the game with its number, the photon arts, and the PSP's items. |
| `musicviewer/` | Music Inspector.exe: plays the game's music, jingles and sounds, with each track's number. |
| `texturedumper/` | Texture Dumper.exe: dumps the game's textures from your own copy into `dev/textures/` (`sheets/texture_dump.json`). |
| `memoryprofiler/` | Memory Profiler.exe: every game object, live from the running emulator. |
| `accountmanager/` | Player Account Manager.exe: deletes a character or a whole account on the server's PC. |
| `DNS/` | DNS.exe: answers an Xbox 360's lookups (Xbox Live, Sega) with this PC's address (`dns.ini`). |
| `flowchart/` | The project's flow chart (`Open Flow Chart.cmd`). |
| `MODLOG.md` | The version history: what changed in each version, and what was learned. |

## Building

You need:

- **Windows**, with the **.NET SDK** (any recent one; it builds the .NET Framework 4.8 projects, so the .NET Framework 4.8 developer pack must be installed too).
- **Python 3**, on the PATH as `python`.
- **Git Bash**, for `tools/package.sh`.
- **MSVC (Visual Studio Build Tools)**, only for the controller module.

### Everything at once

From the repository root, in Git Bash:

```bash
# 1. set the version in server/Program.cs (the "PSU Private Server 0.6.x" line), then:
bash tools/package.sh 0.6.500
```

`package.sh` runs these steps and stops at the first error:

1. `python -I tools/preflight.py` checks every sheet.
2. `python -I tools/gen.py` writes the generated code.
3. `dotnet build -c Release` builds the server and each tool.
4. `gamelauncher/xinput/build.cmd` builds the controller module.
5. The output is staged in `dist/pkg/` and zipped into `dist/psu-360-beta-private-server-<version>.zip`.

### One part at a time

```bash
python -I tools/preflight.py                 # check the sheets
python -I tools/gen.py                       # sheets -> server/Generated/*.g.cs (and the launcher's, the DLC Importer's)
(cd server && dotnet build -c Release)       # server/bin/Release/net48/PSUPrivateServer.exe
(cd mapviewer && dotnet build -c Release)    # likewise for any tool folder: viewer, missionimporter, dlcimporter, ...
gamelauncher/xinput/build.cmd                # xinput1_4.dll (MSVC)
```

Run `preflight.py` and `gen.py` again after changing any sheet, before building.

### Testing

The practice players are bots that log in like a real game and check every answer. Most suites live in `tools/psuteam/test*/`. The first lines of each `run.sh` say how to call it. Many of them expect folders and practice accounts of the original development PC (`E:/psu-work`), so set your own paths first. Use a throwaway database, never the one with your players' characters.

### Installing a build

The zip's layout is the game folder's (Xenia PSU Private EMU):

| In the zip | Goes to |
| --- | --- |
| `PSUPrivateServer.exe`, `.config` | `<game folder>/psu-private-server/` |
| `patches/` | `<game folder>/patches/` |
| `dev/` (the tools) | `<game folder>/dev/` |
| `gamelauncher/` (Game Launcher.exe, xinput1_4.dll) | `<game folder>/` |

Close the game, the server and the Game Launcher before copying. The launcher rewrites its settings files when it closes. Then start everything with **Game Launcher.exe**, not the server exe directly. Melty installs it the same way with one click.

### If something goes wrong

- **"Connect failed" in game:** make sure nothing else listens on 127.0.0.1:36000 (`netstat -ano`).
- **Errors:** read `%LOCALAPPDATA%\PSUPrivateServer\server.log`. Messages the server doesn't know yet are logged with a hex dump.

## Contributors
- **Mams**: Prompting, optimizing ai code to ensure it worked correctly when generated and to conserve tokens, figured out the encryption and understanding the file system of how sega organized there files in the game. Fun fact, all hex code is is folders and file types hidden in the 0fksen0123 files. 
- **KurayamiAkari**: the Map Viewer's rendering (textures, blend modes, filters, resolution scale, dark theme), and Level Editor work (door models, gizmos, XYZ locks, the Aero ribbon theme).
- **johnathanhawn**: previous-field login and remote weapon equips.
