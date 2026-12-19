<!-- Copyright (C) 2026 Saud Hamad Alsuwaileh (alswylhswd305-pixel)
     SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial -->
# ratchet-quest-for-booty

[![Watch 4K Showcase Video (60s — English Voiceover & Arabic Subtitles)](docs/showcase_thumb.jpg)](https://alswylhswd305-pixel.github.io/ratchet-quest-for-booty/)

**[▶ Watch the 60s 4K Showcase Video in your browser](https://alswylhswd305-pixel.github.io/ratchet-quest-for-booty/)** — plays directly in the browser, no download · English voiceover + Arabic subtitles, 60 s

[Download the MP4 (GitHub Release)](https://github.com/alswylhswd305-pixel/ratchet-quest-for-booty/releases/download/pass1.5b-showcase-20261217/ratchet_qfb_showcase_20261217.mp4) · [Release page](https://github.com/alswylhswd305-pixel/ratchet-quest-for-booty/releases/tag/pass1.5b-showcase-20261217)

> **No copyrighted game files or assets are included — you must provide your own legally owned copy of the game.**

## Function coverage — pass10r after resolve-yellow (2026-12-18)

Static function-map status of *Ratchet & Clank: Quest for Booty* (`BCES00301`), pass10r map after the
`resolve-yellow` run (2026-12-18). Counts were re-counted directly from the resulting side map.

| Status | Rows |
|---|---:|
| green (proven) | 26,953 |
| yellow (open) | 11 |
| red | 0 |
| guarded | 0 |
| interior_label | 0 |
| **Code functions (green + yellow + red)** | **26,964** |
| not_code (separate bucket, excluded from the total) | 5,012 |

- Function coverage: **26,953 / 26,964 = 99.96%** green. Before resolve-yellow: 26,626 green and 338 yellow.
- resolve-yellow changed 327 of the 338 yellow rows to green with the recorded proof rule
  `RY-INT1` (interior label reached only from inside its parent). The original inputs were unchanged
  (SHA-256 checked before and after), and 0 rows became green without a proof.
- The 11 remaining yellow rows are still open.

> **Function coverage % is NOT the % of the game that is playable.**

The earlier Pass 1.5b figure below (24,299 / 25,082, 96.88%) comes from the stricter Proofline v122
function list and is kept for history.

## Update 2026-12-17 — Pass 1.5b and the road to 60 FPS

### Verified status — Pass 1.5b (2026-12-17)

- Native Windows Direct3D 12 build of *Ratchet & Clank: Quest for Booty* (`BCES00301`) made by static
  recompilation — **no emulator**.
- Function verification: **24,299 / 25,082 functions verified (96.88%)**.
  Function coverage % is NOT the % of the game that is playable.
- Pass 1.5b = a hash-chain depth-slot lookup on top of all 5 Pass 1 RSX fixes (depth bias, 16-bit depth
  bias, 128-slot depth map pool, least-recently-used render-target replacement, blend fix for surfaces
  without an alpha channel).

**150-second ship-deck benchmark at 4K render resolution (3840x2160):**

| Build | FPS (96–150 s) | FPS (75–135 s) | 1% low (96–150 s) | Frames > 50 ms (96–150 s / 75–135 s) | Render step `rf_ms` |
|---|---|---|---|---|---|
| Base (`A2`) | 31.50 | 33.54 | 22.14 | 7 / 12 | 9.43 ms |
| Base (`A3`) | 31.24 | 33.58 | 23.97 | 0 / 4 | 9.59 ms |
| Pass 1 (`B`) | 27.88 | 29.76 | 19.92 | 15 / 12 | 13.96 ms |
| **Pass 1.5b** | **32.34** | **34.13** | **23.50** | **0 / 3** | **8.86 ms** |

- Depth-slot lookup cost cut from **4.0 ms to 0.44 ms per frame**, with **0 mismatches across
  34,623,378 live verification checks** (separate verify run that compares the fast lookup with the
  old lookup on every call).
- Pass 1.5b at 140 s: **0** depth-bias drops, **0** null depth SRVs, **0** NULL-stops.

### Frame profiler breakdown (Pass 1.5b, about 31.1 ms per frame on the ship deck)

| Part of the frame | Time per frame |
|---|---|
| `draw_record` (recording draw commands) | **16.1 ms** |
| `rsx_rf` (render step) | **9.0 ms** (includes 2.06 ms of fragment-shader work repeated every frame, 0.26 ms present, 0.1 ms GPU wait) |
| Vertex shaders | **0.7 ms** |
| FIFO / PPU / SPU and waits (everything else) | **~5.3 ms** |
| GPU busy time | **4.8 ms** |

**Takeaway:** one render thread accounts for about 26 of the 31 ms per frame, while the GPU is idle
most of the frame. The next speed-ups target that thread.

### Next steps toward 60 FPS (clean-room roadmap)

1. **Multi-threaded draw preparation and a dedicated D3D12 command-recording thread.** Split draw
   recording across 3 worker threads and submit commands on their own thread, targeting the
   16.1 ms `draw_record` + 9.0 ms `rsx_rf` bottleneck.
2. **Per-frame shader and texture state memoization.** Cache the repeated per-draw fragment-shader
   scans and texture-mask checks between draws, to remove most of the 2.06 ms per frame of repeated
   shader work.
3. **Pooled depth snapshots and small render targets.** Reuse depth snapshots and small render-target
   allocations from a shared pool instead of evicting and recreating them (44 + 44 evictions in 140 s,
   each of which waits for the GPU).
4. **Visual parity and full-playthrough stability.** Check water/floor rendering in the water areas and
   test the game end to end, stage by stage.

The full plan is also in [ROADMAP_60FPS.md](ROADMAP_60FPS.md).

### Contributing and ownership

Anyone interested in D3D12, RSX, SPU, reverse engineering, or testing is warmly welcome to contribute
and use the game recompilation scripts and specs. Note: the core SAUD tools are maintained by
**Saud Alsuwaileh** — please keep attribution and follow the repository's license if you reuse them.

All work is clean-room engineering — no GPL or RPCS3 code is copied.


Tools, test harness and BCES00301-only runtime additions used for a native Windows PC port of
**Ratchet & Clank: Quest for Booty** (PS3, title ID BCES00301), built on ps3recomp static recompilation (ps3recomp by Ned Heller / sp00nznet, MIT).

**No game files are included.** You must own the game and dump your own PS3 disc. No firmware, no
lifted game code and no RenderDoc captures are included either.

## Current state (honest, 2026-12-08)

- Only **level 1** has been tested. Nothing past level 1 has been tested.
- Speed is **about 30 fps** in level 1 (about 24-25 fps when a RenderDoc capture is attached).
- **Stretched geometry: fixed** in the side build `cl1k`. Cause: the shared runtime ignored the NV4097
  registers **0x1738 (vertex data base offset)** and **0x173C (vertex data base index)**. Quest for Booty
  puts each mesh's vertex-block address in 0x1738, so draws read vertices from the wrong place.
  The handling is in `cl1/src/saud_rsx_vbase.inc` (kill switch `SAUD_VBASE_OFF=1`).
  Measured proof: RenderDoc draw 43378 vs 43380, vertices matching the original level file went from
  0/42 to 42/42; a 150 s movement run showed no stretch in 14 screenshots.
- **Known defects still open:**
  - bright, blotchy floor (looks like water),
  - yellow glow with red/green blocks (seen around 136 s of the movement run),
  - dark red, noisy band under the storybook frames.
- Not done: start-to-credits play, saves, audio and controls have not been verified end to end.

## Layout

```
cl1/                      test harness, side-build linker, add-lists
cl1/tools/                memory/log/SPU/screenshot tools and their tests (see cl1/tools/README.md)
cl1/rdc/                  RenderDoc capture analysis tools and their tests (see cl1/rdc/README.md)
cl1/src/                  BCES00301-only hand-written includes (vertex-base fix, SPU piece table)
cl1/pad_scripts/          controller scripts for the harness (CL_PAD_SCRIPT)
hub/fcg_waterboundary.py  Water Boundary Mode of Part Switch
hub/fcg_partswitch.py     Part Switch (switches off one part of the port at a time; runs the water mode)
hub/test_partswitch.py    test of Part Switch
hub/test_waterboundary.py test of the water mode (invented data, no game)
hub/partswitch_profiles/  Ratchet Part Switch profile (BCES00301.json)
docs/RATCHET_PROGRESS.md  progress notes
```

## Tools

| File | What it does |
|---|---|
| `cl1/run_cl.py` | Test harness: starts one side exe in a sandbox, screenshots every 8 s, freeze watch, window watch, optional pad script. |
| `cl1/run_until_freeze.py` | Repeats `run_cl.py` until one run freezes or MAX runs are done. |
| `cl1/side_link.py` | Links a new-named BCES00301 side exe from an existing ninja build tree without touching that tree. |
| `cl1/build_side.bat` | Sets up the MSVC/clang-cl environment and calls `side_link.py`. |
| `cl1/PLAY_CL1K.bat` | Starts the cl1k side exe for playing, with its own play sandbox. |
| `cl1/cl1i_add.txt`, `cl1/cl1k_add.txt` | `--add-list` files for `side_link.py` (which extra sources go into cl1i / cl1k). |
| `cl1/src/saud_rsx_vbase.inc` | Vertex data base offset/index (0x1738/0x173C) handling: the stretched-geometry fix. |
| `cl1/src/saud_spu_pieces.inc` | BCES00301-only table for relocatable SPU code pieces of the PhysColl job. |
| `cl1/tools/guest_peek.py` | Reads guest (PS3) memory of a running port from outside the process, read-only. |
| `cl1/tools/sync_peek.py` | Prints held LV2 mutexes and conditions with waiters from the runtime tables. |
| `cl1/tools/smc_owner.py` | Names the SPU job module that owns each interpreter hand-off site in a boot log. |
| `cl1/tools/lift_one_jobmod.py` | Lifts one WWS SPU job module of the engine ELF by address (drives the ps3recomp lifter). |
| `cl1/tools/lift_reloc_pieces.py` | Lifts small relocatable SPU code pieces from the engine ELF (drives the ps3recomp lifter). |
| `cl1/tools/make_rsx_commands_copy.py` | Makes the BCES00301-only copy of the shared RSX command source with the vertex-base hooks. |
| `cl1/tools/make_spu_channels_copy.py` | Makes the BCES00301-only copy of the shared SPU runtime source with the piece-table hooks. |
| `cl1/tools/psarc_find.py` | Finds entries and byte patterns inside the game's PSARC archives (read-only). |
| `cl1/tools/vtx_format_tester.py` | Tries decode variants of one mesh's raw vertex bytes and ranks them by shape. |
| `cl1/tools/run_summary.py` | One line of measured facts per finished run (flips, freeze, hand-off sites, in-level fps). |
| `cl1/tools/contact_sheet.py` | Puts several screenshots side by side in one labelled picture. |
| `cl1/tools/annotate_shot.ps1` | Draws red boxes with English/Arabic labels on a copy of a screenshot and records them in a JSON. |
| `cl1/tools/test_saud_rsx_vbase.c` + `.bat` | Unit test of the vertex-base include, on and with `SAUD_VBASE_OFF=1`. |
| `cl1/rdc/rdc_run.py` | Starts a qrenderdoc worker script on a RenderDoc capture and waits for it. |
| `cl1/rdc/rdc_scan_worker.py` | One row of mesh measurements for every draw of a capture. |
| `cl1/rdc/rdc_dump_worker.py` | Full detail (state, vertices) of chosen draws of a capture. |
| `cl1/rdc/draw_wire.py` | Wireframe pictures of single draws, before/after comparison. |
| `cl1/rdc/meshmath.py` | Pure-Python mesh measurements ("stretched" numbers shared by the other tools). |
| `hub/fcg_waterboundary.py` | Water Boundary Mode: A -> B -> A test at two spots (inside/outside the ship), visible water vs. the game's water flag. |
| `hub/fcg_partswitch.py` | Part Switch: switch off one part of the port at a time (kill switches) and compare pictures; hosts the water mode. |
| `hub/test_partswitch.py`, `hub/test_waterboundary.py` | Tests of Part Switch and the water mode (invented data). |
| `hub/partswitch_profiles/BCES00301.json` | Ratchet profile for Part Switch: harness, side exe cl1k, kill switches (paths use portable placeholders such as `${SAUD_WORK_DIR}`). |

Each `test_*.py` / `test_*.ps1` file is the test of the tool with the same name. The tests use made-up data.

## Configuration / Portability

The tools contain no machine-specific paths. Every folder is found from an environment variable, or,
when it is not set, from the folder layout relative to the scripts. The expected layout is:

```
<WORK_ROOT>\                                  any folder on your PC (was the author's local work root)
  ps3recomp\                                   ps3recomp sources/lifter (not included)
  runtime_layer\src\                           shared SAUD runtime (not included)
  SAUD_Universal_Recomp\
    BCES00301\
      BCES00301\game\PS3_GAME\USRDIR\EBOOT.elf your own game dump (not included)
      BCES00301\build\SAUD_PS3_BCES00301_<tag>.exe   side exes (not included)
      inf2\wws1\bld\                           ninja build tree read by side_link.py (not included)
      ab_E_inf3\                               sandbox and per-run results (not included)
      cl1\                                     <- this folder in the repository
    GAME_LOCK.txt
  sfauto\tools\saud_hub\                       SAUD Hub (the hub\ files here are copies of its Part Switch / water files)
```

`<WORK_DIR>` = `<WORK_ROOT>\SAUD_Universal_Recomp`.

| Variable | Used by | Meaning / default when not set |
|---|---|---|
| `SAUD_WORK_DIR` | `cl1/run_cl.py`, `cl1/PLAY_CL1K.bat`, `hub/` profiles | `<WORK_DIR>`, the folder that contains `BCES00301\`. Default: the nearest folder at or above the script (or profile) that holds `BCES00301\BCES00301` or `BCES00301\cl1`; if there is none, the repository root. |
| `SAUD_SHOT_PS1` | `cl1/run_cl.py` | Screenshot script. Default: `<folder above SAUD_WORK_DIR>\sfauto\shot.ps1` (if it is missing, screenshots are skipped). |
| `SAUD_GAME_DIR` | `cl1/PLAY_CL1K.bat` | Folder with `game\` and `build\`. Default: `%SAUD_WORK_DIR%\BCES00301\BCES00301`. |
| `SAUD_PLAY_SANDBOX` | `cl1/PLAY_CL1K.bat` | Play sandbox folder. Default: `%SAUD_WORK_DIR%\BCES00301\ab_E_inf3\play_sandbox`. |
| `SAUD_VCVARS` | `cl1/build_side.bat`, `cl1/tools/test_saud_rsx_vbase.bat` | Full path of `vcvars64.bat`. Default: the Visual Studio 2022 Build Tools / Community / Professional / Enterprise location under `%ProgramFiles(x86)%`, or an already opened Developer Command Prompt. |
| `SAUD_LLVM_BIN` | same 2 build scripts | Folder that contains `clang-cl.exe`. Default: `clang-cl` already on `PATH`. |
| `SAUD_PYTHON_DIR` | `cl1/build_side.bat` | Folder that contains `python.exe`. Default: `python` already on `PATH`. |
| `RENDERDOC_QRENDERDOC` | `cl1/rdc/rdc_run.py` | Full path of `qrenderdoc.exe`. Default: `%ProgramFiles%\RenderDoc\qrenderdoc.exe`. |
| `SAUD_PS3RECOMP_DIR` | `hub/partswitch_profiles/BCES00301.json` | ps3recomp sources. Default: `<folder above SAUD_WORK_DIR>\ps3recomp`. |
| `SAUD_AUTOCONVERTER_DIR` | `hub/partswitch_profiles/BCES00301.json` | AutoConverter work folder (unused reference frames). Default: `<folder above SAUD_WORK_DIR>\SAUD_PS3_AutoConverter_work`. |

Example (PowerShell), when the repository is cloned somewhere else than the work folder:

```powershell
$env:SAUD_WORK_DIR = "<WORK_DIR>"
python cl1\run_cl.py cl1k_test 110 EXE_TAG=cl1k
```

The same names are listed in `config.example.json`. If a required file is missing, the scripts stop
with a message that names the variable to set.

## Licence

Dual-licensed: **AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial**. See `LICENSE`,
`COMMERCIAL-LICENSE.md` and `NOTICE`. Patches and files that modify or derive from ps3recomp keep
ps3recomp's own MIT license. Game trademarks belong to their owners.
