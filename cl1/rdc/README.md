<!-- Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
     SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial -->
# cl1\rdc -- RenderDoc frame-capture tools for BCES00301 (Ratchet & Clank: Quest for Booty)

Made 2026-12-07 (Claude) for the stretched-geometry work. They turn one RenderDoc capture of the PC build into numbers
per draw call, so "this object is stretched" becomes a row with a vertex id, a field, an expected and an actual value.

All of them only READ captures and dumps. Nothing here starts or changes the game. Strikeforce tools are not changed:
the files marked "adapted" are copies with a new name; the originals in `ps3recomp-v020-test\sfauto\` are untouched.

| File | What it does | Source |
|---|---|---|
| `rdc_run.py` | Starts ONE `qrenderdoc.exe --python WORKER` on a capture, waits for it, stops only its own PID on timeout. | adapted from the launcher part of `sfauto\tools\rdc_export.py` |
| `rdc_scan_worker.py` | Worker: one row per draw of the capture -> `scan.json` (index count, shaders, first vertex, input measures, screen measures). This file is the input of the Geometry Radar check `radar.py mesh-check`. | adapted from `sfauto\out\well_9676_codex\postvs.py` and `sfauto\tools\attr1_scope_replay.py` |
| `rdc_dump_worker.py` | Worker: full dump of chosen draws -> `draw_<eid>.json` (state, vertex inputs, shader constants, index list, every vertex's decoded attributes + raw bytes + vertex shader output) and the vertex shader text. | adapted from `sfauto\out\well_9676_codex\trace_transforms.py` and `postvs.py` |
| `meshmath.py` | Pure Python measures shared by the workers and the Radar check: object-space edges (`edge_stats`), screen-space triangles from clip positions (`clip_stats`), little-endian attribute decode (`decode_le`). | own code |
| `draw_wire.py` | Wireframe picture of single draws from the dumps: shader input (top + front view), shader output on screen and zoomed. For "the same object before and after". | own code |

Tests (all pure Python, no capture, no game file, no qrenderdoc):

    python -W error test_meshmath.py     -> ALL OK
    python -W error test_rdc_run.py      -> ALL OK   (prints 3 expected "error:" lines; never launches qrenderdoc)
    python -W error test_draw_wire.py    -> ALL OK   (leaves one new folder under test_out\, zero-deletion rule)

The two workers run inside qrenderdoc's own Python and have no unit test; they were checked on the two real captures
below (2755 and 2757 draws scanned, 0 scan errors reported in the Radar report).

## How to use

1. Capture one frame from the game (in-app RenderDoc; harness `cl1\run_cl.py`):

       EXE_TAG=cl1k python run_cl.py cl1k_rdc1 110 RENDERDOC_DLL="C:/Program Files/RenderDoc/renderdoc.dll" RENDERDOC_DIR=<dir> RENDERDOC_MAX=1 CELLMARK_DUMP=2 CELLMARK_DUMP_MINDRAWS=2500 CELLMARK_DUMP_DIR=<dir> SF_ATTRSIG=82

   -> `<dir>\gcm_capture.rdc` (the first frame with at least 2500 draws). Take `GAME_LOCK.txt` first.

2. Scan every draw (a RenderDoc window opens while it works; do not run it while a game test is running):

       python rdc_run.py rdc_scan_worker.py <dir>\gcm_capture.rdc <out>\scan [--timeout 1800] [RDCW_LIMIT=n]

3. Ask the Geometry Radar (`SAUD_PS3_AutoConverter_work\diagnostics_v1_0\SAUD_Diagnostics_1.0\`):

       python radar.py mesh-check <out>\scan\scan.json --out <report folder>                       (one capture)
       python radar.py mesh-check <broken>\scan.json --reference <good>\scan.json --out <folder>   (stage comparison)

4. Dump the draws the report names, then draw them:

       python rdc_run.py rdc_dump_worker.py <dir>\gcm_capture.rdc <out>\dump RDCW_EVENTS=43378,19897 [RDCW_MAXV=600] [RDCW_MAXI=6000]
       python draw_wire.py OUT.png "BEFORE=<a>\draw_43378.json" "AFTER=<b>\draw_43380.json" [--gap 52]

5. Tie a draw to the original asset by its data: `cl1\tools\psarc_find.py` (first two vertices as big-endian s16).

## Environment the workers read

`RDCW_CAPTURE`, `RDCW_OUT`, `RDCW_HERE` (set by `rdc_run.py`), plus `RDCW_EVENTS`, `RDCW_MAXV`, `RDCW_MAXI`
(dump worker) and `RDCW_LIMIT` (scan worker), given as `KEY=VALUE` on the `rdc_run.py` command line.

## What these tools found (2026-12-07)

| Capture | Exe | Draws | Radar verdict | Shared-source groups | Distinct first vertices (main target) |
|---|---|---|---|---|---|
| `runs\cl1j_rdc1\rdoc\gcm_capture.rdc` | cl1j (register 0x1738 ignored) | 2755 | stretched | 9 (largest: 1057 draws, 128 index counts) | 51 |
| `runs\cl1k_rdc1\rdoc\gcm_capture.rdc` | cl1k (0x1738 honoured) | 2757 | clean | 0 | 694 |

Pair of one object: draw eid 43378 (cl1j) and eid 43380 (cl1k), same 102-entry index list. Picture:
`ab_E_inf3\cl1k_draw43378_vs_43380_wire_annotated_ar_v2.png`. Asset match: `runs\cl1k_rdc1\asset_match_draw43380_v2.txt`
(`asset_match_draw43380.txt` is the first try; its table starts at an offset where only 30 of 42 positions match and it
is kept only because nothing is deleted -- read `_v2`).

Limits: RenderDoc's D3D12 pixel history gave `post == pre` for the bright blended sheet draws, so it was not used to
say which draw painted a pixel. The captures are larger than 20 MB and are not in the local git history.
