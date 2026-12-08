<!-- Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
     SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial -->
# BCES00301\cl1 — tools written by Claude on 2026-12-07 (freeze / SPU hand-off work)

All tools are own code (no RPCS3 code, no third-party code). All are read-only towards the game: nothing is written
into the game process, no original game file is touched, nothing is deleted. Python 3.12, standard library only.
Paths below are relative to `SAUD_Universal_Recomp\BCES00301\cl1\`.

| Tool | What it does | Command | Test |
|---|---|---|---|
| `run_cl.py` | Test harness. Starts one side exe in the `ab_E_inf3` sandbox, takes a screenshot every 8 s, samples the window every 2 s (`window.csv`), dumps guest memory of interest (`peek_periodic.txt`), and watches for a freeze: no `[sf-gputime] batches>0` line for 15 s -> two captures 12 s apart (`hoststack_N.txt`, `sync_freeze.txt`, `peek_freeze.txt`), then ends the run. Closes only the game it started. | `EXE_TAG=wws3 python run_cl.py TAG SECS [ENV=VALUE ...]` (add `CL_MAP=<link map>` when the exe is not wws3) | used for runs cl1a..cl1e (see `RATCHET_PROGRESS.md`) |
| `run_until_freeze.py` | Repeats `run_cl.py` up to MAX times with tags PREFIX1..N and stops at the first freeze or SPU stop. Prints one `RUN <tag>: flips=.. freeze_at=..` line per run. | `EXE_TAG=wws3 python run_until_freeze.py PREFIX SECS MAX [ENV=VALUE ...]` | used for cl1b, cl1c, cl1d, cl1e |
| `side_link.py` + `build_side.bat` | Makes a new-named side exe `BCES00301\BCES00301\build\SAUD_PS3_BCES00301_<TAG>.exe` from an existing ninja build tree without touching that tree: compiles the added sources with the flags of a named existing source, links the existing objects plus the new ones. An added object replaces the same symbols of `ps3recomp_runtime.lib` in that exe only. Refuses to overwrite an existing exe. | `build_side.bat TAG --add src\FILE.c@runtime\syscalls\sys_cond.c` (run it from PowerShell with its full path) | built `cl1d`; map `bld_cl1d\SAUD_PS3_BCES00301_cl1d.map` shows the replaced symbols |
| `tools\guest_peek.py` | Reads guest (PS3) memory of a running port from outside the process (finds `vm_base` through the link map). | `python tools\guest_peek.py PID --map EXE.map 0xD48D00:128` or `--deref 0x8437E0 --len 160` | `python tools\test_guest_peek.py` -> `ALL OK` |
| `tools\sync_peek.py` | Prints every held LV2 mutex (guest owner tid, lock count, waiters, host owning thread) and every condition with waiters, from the runtime tables `g_sys_mutexes` / `g_sys_conds`. | `python tools\sync_peek.py PID --map EXE.map [--all] [--out FILE]` | `python tools\test_sync_peek.py` -> `ALL OK` |
| `tools\smc_owner.py` | Names the WWS job module that owns each `[spu-smc] NEW site` (interpreter hand-off) line of a boot log, by matching the logged instruction word against every C0DEC0DE module in the ELF. | `python tools\smc_owner.py EBOOT.elf boot_TAG.log [--manifest jobmods_manifest.json]` | covered by `tools\test_sync_peek.py` |
| `tools\lift_one_jobmod.py` | Lifts ONE WWS SPU job module of the engine ELF by address, as an extra image id (for a module the standard lifter drops), and writes its registration file with a kill switch `SAUD_JOBMOD_EXTRA_OFF=1`. Drives the existing lifter in `ps3recomp\tools` (imported, not copied). | `python tools\lift_one_jobmod.py EBOOT.elf --ea 0x990A00 --size 0x82A0 --image 220 --out jobmod_extra [--dry]` | `python tools\test_lift_one_jobmod.py` -> `ALL OK` |
| `tools\lift_reloc_pieces.py` | Lifts small relocatable SPU code pieces (no job-module header; the game GETs them into local store at changing addresses) from the engine ELF, one image id each, with `spu_lifter.py --reloc`. Follows the code from offset 0 and through position-independent switch tables, refuses a piece that branches outside itself, and writes the registration file (expected bytes + kill switch `SAUD_PIECES_OFF=1`), a manifest and `side_add.txt` for `side_link.py`. | `python tools\lift_reloc_pieces.py EBOOT.elf --pieces physcoll_pieces.json --out physcoll_pieces [--dry]` | `python tools\test_lift_reloc_pieces.py` -> `ALL OK` |
| `tools\make_spu_channels_copy.py` | Writes the BCES00301-only copy `src\saud_spu_channels_bces00301.c` of the shared `runtime_layer\src\saud_spu_channels.c`: the shared text + a header line (source sha256) + 4 marked lines that hook `src\saud_spu_pieces.inc`. Stops if an anchor is missing or not unique. `--check` says whether the copy is out of date after the shared file changed. The shared file is only read. | `python tools\make_spu_channels_copy.py [--check]` | `python tools\test_make_spu_channels_copy.py` -> `ALL OK` |
| `tools\run_summary.py` | One line of measured facts per finished run: flips, freeze, interpreter hand-off sites (all / in the PhysColl piece area LS >= 0x19000), last power-of-two hand-off count, piece-table counters, in-level FPS (samples, average, min, max). Read-only. | `python tools\run_summary.py cl1g3 cl1i1 [--json]` | `python tools\test_run_summary.py` -> `ALL OK` |
| `tools\annotate_shot.ps1` | Draws red boxes with English + Arabic labels and a caption bar on a copy of a screenshot and records them in an annotations JSON. The input image is never modified. A box may carry `"label": "below"` to put its label under the box (use it when two labels would cover each other). | `powershell -NoProfile -ExecutionPolicy Bypass -File tools\annotate_shot.ps1 -Spec spec.json` (specs used so far are in `annot\`) | `powershell -NoProfile -ExecutionPolicy Bypass -File tools\test_annotate_shot.ps1` -> `ALL OK` |
| `tools\contact_sheet.py` | Puts several screenshots side by side in ONE new picture, each with a text label above it, to compare the same scene across runs with one look. Read-only for the inputs; refuses to write over an existing file. | `python tools\contact_sheet.py OUT.png --cols 4 --cell 480x270 "LIFTED cl1j1 88s=..\ab_E_inf3\cl1j1_shots\cl1j1_088s_client.png" "INTERP ...=..."` | `python tools\test_contact_sheet.py` -> `ALL OK` |
| `tools\make_rsx_commands_copy.py` | Writes the BCES00301-only copy `src\saud_rsx_commands_bces00301.c` of the shared `runtime_layer\src\saud_rsx_commands.c`: the shared text + a header line (source sha256) + 6 marked lines that hook `src\saud_rsx_vbase.inc` (vertex data base offset / base index, registers 0x1738 / 0x173C). Stops if an anchor is missing or not unique. `--check` says whether the copy is out of date after the shared file changed. The shared file is only read. | `python tools\make_rsx_commands_copy.py [--check]` | `python -W error tools\test_make_rsx_commands_copy.py` -> `ALL OK` |
| `tools\test_saud_rsx_vbase.bat` + `test_saud_rsx_vbase.c` | Unit test of `src\saud_rsx_vbase.inc` outside the game: builds a small exe in `bld_vbase_test\` and runs it twice (fix on, and `SAUD_VBASE_OFF=1`). Checks the address rule, the 28-bit wrap, the location bit, base index folding for indexed draws only, reset, and that with base 0 the stored offsets equal the game's values. | `tools\test_saud_rsx_vbase.bat` (from PowerShell, full path) | prints `ALL OK`, `ALL OK (off)`, `VBASE_TEST_OK` |
| `tools\psarc_find.py` | Finds a mesh's vertex bytes inside the game's PSARC archives (read-only), to tie a draw of a frame capture to the original asset by its data: give the first two vertices as big-endian s16; it prints archive, file, offset and stride of every place they occur. `--list` lists an archive. | `python tools\psarc_find.py <packed>\levels\prologue\level_cached.psarc --s16be 1015,-31,-336,-16511 --next 2601,-31,-336,-16511` | `python -W error tools\test_psarc_find.py` -> `ALL OK` |
| `tools\vtx_format_tester.py` | Vertex-format tester: reads ONE mesh's raw vertex bytes (a file, or an entry of a PSARC archive) in every combination of start address, position type (s16 / u16 / f32 / f16), byte order, stride and, for raw index bytes, index size, index byte order and restart index, measures each result with `rdc\meshmath.py` and prints the variants ranked by how normal the shape is (score = log10(longest/median edge) + 2 x share of degenerate triangles + 2 x median edge/box diagonal). A heuristic: the table prints the measures. | `python tools\vtx_format_tester.py --psarc <packed>\levels\prologue\level_cached.psarc --entry built/levels/prologue/vertices.dat --offset 0x351AD0,0x0 --indices-json runs\cl1k_rdc1\dump_a\draw_43380.json` | `python -W error tools\test_vtx_format_tester.py` -> `ALL OK` (5 made-up formats found again, address test, strip + restart) |
| `rdc\` (folder) | RenderDoc capture tools: per-draw scan, per-draw dump, wireframe picture, shared mesh measures. See `rdc\README.md`. | see `rdc\README.md` | `test_meshmath.py`, `test_rdc_run.py`, `test_draw_wire.py` -> `ALL OK` |

## Other folders here

- `src\sys_cond_bces00301.c` — BCES00301-only copy of `ps3recomp\runtime\syscalls\sys_cond.c` with ONE change
  (`[saud-condhandoff]`): `sys_cond_signal` waits until the woken waiter owns the mutex again when that mutex is free,
  which is what LV2 does. Kill switch: `SAUD_COND_HANDOFF_OFF=1`. The shared runtime file is not modified.
- `jobmod_extra\` — output of `lift_one_jobmod.py` for module idx 19 (EA 0x990A00): lifted C in
  `jobmod_de8b3563bf61_e7A70\`, registration `jobmod_extra_register_220.c`, facts `jobmod_extra_220.json`.
- `src\saud_spu_pieces.inc` — BCES00301-only piece table (`[saud-pieces]`): which relocatable code piece is loaded
  where in each SPU context, kept outside `spu_context` (the runtime's own table has 4 slots per SPU thread). Bytes
  are compared with the ELF bytes at every load before lifted code may run. Included by
  `src\saud_spu_channels_bces00301.c` (generated copy of the shared runtime source; do not edit it by hand).
- `physcoll_pieces.json` — the 20 PhysColl code pieces (EA, size, canonical LS address), input of
  `lift_reloc_pieces.py`; `physcoll_pieces\` — its output (lifted C per piece, `physpc_register.c`,
  `physpc_manifest.json`, `side_add.txt`, lifter logs). `cl1i_add.txt` — the `--add-list` of side exe cl1i.
- `src\saud_rsx_vbase.inc` — BCES00301-only handling of the RSX vertex data base offset (0x1738) and base index
  (0x173C) (`[saud-vbase]`), which the shared legacy RSX command path ignores. Address of vertex array i =
  location(i) : ((array offset(i) + base offset) mod 2^28); for indexed draws the base index is folded in as
  base index x stride. The result is stored in the field every backend reader already uses, so the backend is not
  changed. Kill switch: `SAUD_VBASE_OFF=1`. Included by `src\saud_rsx_commands_bces00301.c` (generated copy of the
  shared source; do not edit it by hand). `cl1k_add.txt` — the extra `--add-list` of side exe cl1k.
- `spudump_cl1h1\` — local-store captures of run cl1h1 (proof of which code the hand-off sites run).
- `bld_<TAG>\` — objects, link response file, logs and link map of each side build.
- `runs\<TAG>\` — per-run captures. `annot\` — annotation specs. `disasm\` — scratch disassembly notes.

## Limits (known, not hidden)

- `sync_peek.py` depends on the struct layout of the runtime build (88-byte mutex, 80-byte condition). It checks the
  layout and reports a mismatch instead of printing wrong data, but it must be updated if those structs change.
- `smc_owner.py` only knows code that is inside `EBOOT.elf`. Sites it reports as "no owner" are loaded from another file.
- `run_cl.py` detects a freeze from the log, so a freeze where the game keeps logging rendered batches is not detected.
- `side_link.py` reads ninja files of one specific build tree layout (CMake + clang-cl + lld-link).
- `src\saud_spu_channels_bces00301.c` is a copy: when Salem changes the shared `saud_spu_channels.c`, the copy does not
  follow by itself. `python tools\make_spu_channels_copy.py --check` tells; running it without `--check` remakes it.
- `src\saud_rsx_commands_bces00301.c` is a copy too: `python tools\make_rsx_commands_copy.py --check` tells when the
  shared `saud_rsx_commands.c` changed. The base index (0x173C) path is covered by the unit test only: Quest for
  Booty wrote that register 0 times in the test runs.
- `psarc_find.py` handles PSARC 1.x with zlib blocks only (what BCES00301 uses) and positions stored as 4 x s16.
- The piece table does not see a store by SPU code into a loaded piece (only MFC GETs), the same limit as the
  runtime's own verified regions.
- `lift_reloc_pieces.py` finds switch tables of one compiler pattern (`clgti` bound, `bi $rN`, table right after).
  A piece with another kind of computed jump still runs correctly (the jump target falls back to the interpreter)
  but keeps a hand-off site.
