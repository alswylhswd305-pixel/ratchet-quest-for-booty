<!-- Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
     SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial -->
# RATCHET_PROGRESS.md — Ratchet & Clank: Quest for Booty (BCES00301) PC port

Owner: Saud. Written by Claude (lead engineer session, 2026-12-07, Asia/Kuwait). Updated after every test run.
All paths are relative to `<WORK_DIR>\` (the `SAUD_Universal_Recomp` work folder, see "Configuration / Portability" in README.md) unless they start with a drive.
EBOOT sha256 starts `4D35A01D5154D2CA` (checked 2026-12-07 on `BCES00301\BCES00301\elf\EBOOT.elf`).

Rules followed: no file deleted; backups before editing existing files; original game files, install and main exe untouched;
shared runtime NOT modified (every change is in BCES00301-only side builds, so Strikeforce is untouched by construction);
no GitHub, no installs, nothing sent outside the PC; no RPCS3 code copied.

## Where things are

| What | Path |
|---|---|
| My work folder | `BCES00301\cl1\` (tools + README in `cl1\tools\`, per-run captures in `cl1\runs\<tag>\`) |
| Test harness | `BCES00301\cl1\run_cl.py`, `run_until_freeze.py` |
| Side builds | `BCES00301\cl1\build_side.bat` + `side_link.py` -> `BCES00301\BCES00301\build\SAUD_PS3_BCES00301_<tag>.exe` |
| Logs, results, screenshots | `BCES00301\ab_E_inf3\boot_<tag>.log`, `result_<tag>.json`, `<tag>_shots\` |
| Annotated screenshots | `BCES00301\ab_E_inf3\*_annotated_ar.png` + `claude_annotations_20261207.json` |
| Tools index | `TOOLS_INDEX.md` (generator and notes in `tools\`, README `tools\README.md`) |
| Local version history | git repositories in `SAUD_Universal_Recomp` and `..\sfauto\tools` (local only, see the last section) |

## Status of the four open issues

| # | Issue | Status | Evidence |
|---|---|---|---|
| 1 | Intermittent freeze | **Level-load freeze (class A): cause proven, fix tested: 0 freezes in 51 runs with the fix (10 on `cl1d`, 5 on `cl1g`, 4 on `cl1i`, 6 on `cl1j`, 26 on `cl1k`; of the 26, 22 are the launch series `cl1kf1`..`cl1kf22` made after the geometry fix: 0 freezes in 22 launches), freeze came back in run 2 with the fix switched off on the same exe.** Lives only in side exes `cl1d` / `cl1g` / `cl1i` / `cl1j` / `cl1k`. Class B (SPU NULL call at ~110 s, seen once by Salem) not seen in 59 runs; unknown. (The 2 interpreter runs `cl1j_spuoff1-2` also had no freeze; they are not counted in the 22 because at 2 FPS they are a different load.) | runs cl1b2, cl1c1, cl1d1-5, cl1e1-2, cl1f1-5, cl1g1-4, cl1h1, cl1i0-3, cl1j1-3, cl1j_dl1, cl1j_rdc1, cl1j_ml1, cl1k_rdc1, cl1k_off1, cl1kf1-22, cl1k_mv1, cl1k_cap1 |
| 2 | Missing SPU module 19 + hand-off sites | **Module 19 lifted and running as image 220 (side exe `cl1g`): its 14 hand-off sites are gone, in-level FPS 22.6 -> 29.7.** **The 20 PhysColl code pieces are lifted and running (side exes `cl1i`, `cl1j`): hand-off sites in their area 44 -> 0 in 6 of 6 runs, all sites 64 -> 22. In-level FPS did NOT change (30.1 against 29.9).** Still open: 22 sites (12 in image 216 beyond its lifted end, 2 in image 200, 7 in raw SPU1, 1 in the job manager's own code). New small item: in 7 of the 29 runs of the geometry work one piece load found the claim table full (`[saud-pieces] no free claim for EA 0x008DC380 at LS 0x1EAF0, left to the interpreter`); the piece then runs on the interpreter, so the result is right, but the table needs one more slot. | `cl1\jobmod_extra\`, `cl1\physcoll_pieces\`, `cl1\spudump_cl1h1\`, runs cl1i0-3, cl1j1-3 |
| 3 | Stretched geometry | **Cause found and fixed in side exe `cl1k` (2026-12-07 23:01).** The shared legacy RSX command path ignores the vertex data base offset register (0x1738), so every mesh read its vertices from the start of RSX memory. With the register honoured (BCES00301-only copy, 6 marked lines + one include file) the storybook intro and the first level draw with correct shapes: Geometry Radar verdict stretched -> clean, the paired mesh equals the original level file 42 of 42 vertices (0 of 42 before), same exe with the switch off shows the sheets again. **Not verified:** the bright floor pattern, one broken effect, anything beyond the first level. | section "Issue 3"; `ab_E_inf3\cl1k_off1_104s_before_annotated_ar_v2.png`, `cl1kf1_104s_after_annotated_ar_v2.png`, `cl1k_draw43378_vs_43380_wire_annotated_ar_v2.png`, `cl1k_mv1_116s_moving_annotated_ar.png`; runs cl1j_rdc1, cl1j_ml1, cl1k_rdc1, cl1k_off1, cl1kf1-22, cl1k_mv1 |
| 4 | Window shrinks to tiny size | Explained: the window is being MINIMIZED from outside the game. Caught 4 times in 59 runs (2 of them in the 22-launch series, at 98 s and 60 s); every time another program was in the foreground (3 times the Claude app, once TheFarmerWasReplaced). The harness restores it. Needs one answer from Saud (see Decisions). | `[cl-window]` lines in `boot_cl1d1.log`, `boot_cl1e1.log` |

## Issue 1 — the level-load freeze (class A)

### What the PPU is blocked on (proven)

Host stacks + the LV2 mutex table read from the frozen process (runs cl1b2, cl1c1 and cl1e2; all identical):

- Main PPU thread: `sys_mutex_lock` <- `func_004EFFA0` <- `func_004F0598` <- `func_0036F248` (`cl1\runs\cl1b2\hoststack_1.txt`, `cl1\runs\cl1e2\hoststack_1.txt`).
- `cl1\runs\cl1c1\sync_freeze.txt` and `cl1\runs\cl1e2\sync_freeze.txt`:
  `mutex 3 rec=0 guest_owner_tid=2 lock_count=1 waiters=1`, `mutex 1 ... guest_owner_tid=2 lock_count=1 waiters=0`, `cond 2 mutex=2 waiters=yes`.
- Guest thread 2 is `TIER::LoadThread()` (log: `sys_ppu_thread_create tid=2 name="TIER::LoadThread()" entry=0x00828F90`); its stack is in `sys_cond_wait` <- `func_004F0048`.
- Game code (lifted source `BCES00301\BCES00301\project\recompiled\ppu_recomp_002.cpp`):
  - Loader state S = `*(TOC+0x5C14)`. `func_004F02C0` creates mutex 1 = S[0x00] + cond 1 = S[0x10]; mutex 2 = S[0x1C] + cond 2 = S[0x20]; mutex 3 = S[0x14] + cond 3 = S[0x18].
  - `TIER::LoadThread` (`func_004F0048`) locks all three mutexes and only releases one while it waits on that mutex's condition.
  - Main thread, once per update (`func_004F0598`): `func_004EFED0` = `trylock(mutex 3)`; if it succeeds -> unlock -> `func_004EFFA0` = `lock(mutex 3); unlock; cond_signal(cond 3)`.
    The trylock is the game's test for "the loader is parked waiting on cond 3".
- Deadlock: the loader holds mutex 3 and waits on cond 2 (only the main thread can signal it, in `func_004EFFE8`); the main thread waits forever for mutex 3.

### Root cause

On a real PS3, `sys_cond_signal` hands a free mutex to the woken thread at once. In the runtime
(`ps3recomp\runtime\syscalls\sys_cond.c`) the woken thread takes the mutex back later, when Windows schedules it.
In that gap mutex 3 looks free, the game's trylock test says "loader is parked" when it is not, and the main thread then
blocks on mutex 3 while the loader has moved on to a wait that only the main thread can end.

### The fix candidate and its test

- Change (ONE): `BCES00301\cl1\src\sys_cond_bces00301.c` = copy of the shared `sys_cond.c` where `sys_cond_signal`, when the
  mutex is free, waits (short spin, then an event, 200 ms cap) until the woken waiter owns the mutex again. Log tag
  `[saud-condhandoff]`. Kill switch `SAUD_COND_HANDOFF_OFF=1`. The shared file is unchanged (sha256 starts `e9fd5039de2fcc2f`).
- Build: `SAUD_PS3_BCES00301_cl1d.exe` = Salem's wws3 objects + this one file (link map `cl1\bld_cl1d\...cl1d.map` shows
  `sys_cond_wait` / `sys_cond_signal` coming from `sys_cond_bces00301.c.obj`).

| Arm | Runs | Freezes | Runs |
|---|---|---|---|
| Fix ON (`cl1d` exe) | 10 | **0** | cl1d1-5, cl1f1-5 (105 s each, all reached the level, 7200-8400 flips) |
| Fix ON (`cl1g` exe = `cl1d` + module 19) | 5 | **0** | cl1g1-3, cl1h1 (105 s), cl1g4 (180 s) |
| Fix OFF, same `cl1d` exe (`SAUD_COND_HANDOFF_OFF=1`) | 2 | **1** | cl1e1 ok, cl1e2 froze at 77.1 s with the same mutex table |
| No fix (`wws3` exe), my runs | 4 | 2 | cl1a ok, cl1b1 ok, cl1b2 froze 73.2 s, cl1c1 froze 73.2 s |
| No fix (`wws3` exe), Salem's runs (from his notes) | 8 | 5 | — |

Chance of seeing 0 of 10 (`cl1d` only) by luck if the fix did nothing: 3.6 % from my own runs alone (3 freezes in 6 without the fix),
0.4 % when Salem's 8 runs are added (Fisher exact, one-sided). Counting the 5 `cl1g` runs too (0 of 15): 1.5 % and 0.07 %.
Counting the 7 `cl1i` / `cl1j` runs too (0 of 22, the fix is in those exes as well): 0.6 % and 0.01 %.
Key log lines with the fix ON:
`[saud-condhandoff] signals with a waiter=2048 waited=2 mutex-held=2030 timeouts=0 max_wait_us=46` (cl1f1) — about 18
signals per run arrive with the mutex free (the racy case), the longest wait was 79 microseconds (cl1d2), 0 timeouts in 10 runs.

**Verdict: fixed in side exe `cl1d` for the level-load freeze (class A), on the evidence above.** Not yet in the shared
runtime: that needs Saud's decision (see Decisions).

### Class B freeze

Seen once by Salem in wws3b at ~110 s (bucketer raw SPU0 branches to LS 0 through the handler table at LS 0x134AC,
`[spu-raw] spu0 stopped: halted=1 pc=0x00000 lr=0x11FE8`). Not seen in my 30 runs (longest 240 s). The harness dumps the SPU0
tables (LS 0x13480..0x135C0) and the job descriptor at every freeze capture, so the next occurrence will show whether the job
type (u16 at descriptor+0x18) was out of range or the table was overwritten. **Verdict: unknown.**

## Issue 2 — missing SPU module 19 and the interpreter hand-off sites

Run cl1a (wws3, 240 s): 64 distinct `[spu-smc] NEW site` lines, `[spu-smc] total hand-offs 2097152`.
Tool `cl1\tools\smc_owner.py`, output `cl1\runs\cl1a\smc_owner.txt`:

| Sites | Owner | Meaning |
|---|---|---|
| 14 | module idx 19, EA 0x990A00, entry LS 0xBA70 | Was not lifted: the lifter drops it because the header image size 0x28DC0 (code + BSS) runs past the ELF file data (0x8300 bytes in the file). |
| 10 | module idx 16, EA 0x988500 = image 216 | code at LS 0x6948..0x6E9C is beyond its lifted code_end 0x6824 (functions reached only by indirect branch). |
| 2 | module idx 0, EA 0x8E1340 = image 200 | inside the lifted range (indirect-only entry) |
| 31 | none of the 21 ELF job modules (LS 0x19FB0..0x1E6E0 under img 802016980, first seen right after workload `Wws_Job/PhysColl` is added) | Owner proven by run cl1h1, see "Owner of the LS 0x19FB0-0x1E6E0 sites" below. (My first note here said the bytes were not in EBOOT.elf. That was wrong: `smc_owner.py` only looks at job-module images.) |
| 7 | raw SPU1 program (img 812072032), EBOOT EA = 0x95F3A0 + LS | indirect-only entries not seeded when it was lifted |

### Module 19 lift (side exe `cl1g`)

- New tool `cl1\tools\lift_one_jobmod.py` (drives the existing lifter, imported not copied):
  `module jobmod_de8b3563bf61_e7A70: EA 0x990A00 size 0x82A0 entry LS 0xBA70 code_end LS 0xBB94 -> image 220`,
  `funcs=342 unsup=0`. All 14 hand-off entry addresses of module 19 exist as lifted functions.
- Registered as a verified region (EA 0x990A00 -> LS 0x4000, span 0x7B94 = code only). The runtime compares the code bytes
  before using the lifted code. Kill switch `SAUD_JOBMOD_EXTRA_OFF=1`.
- Build `SAUD_PS3_BCES00301_cl1g.exe` = `cl1d` + this module (ONE change against `cl1d`). 135,934,464 bytes.
- Run result (cl1g1-3 at 105 s, cl1g4 at 180 s, compared with the 10 `cl1d` runs):
  - log: `[saud-jobmod-extra] ON: image 220 = EA 0x00990A00 -> LS 0x4000 span 0x7B94 (code only)`; no `REJECTED`, no registry-full line.
  - hand-off sites owned by module 19: 14 in every `cl1d` run -> **0 in all 4 `cl1g` runs** (`cl1\runs\cl1g*\smc_owner.txt`).
  - in-level FPS (window title, samples after 88 s with more than 1000 draws): `cl1d`/`cl1f` 22.6 average (90 samples, per-run averages 22.0-23.2)
    -> `cl1g` 29.7 average (27 samples, per-run averages 28.9-31.1); cl1g4 29.8 (13 samples).
  - no freeze in 4 runs; cl1g4 ran 180 s (11700 flips), reached the mission screen, HUD prompt appeared at 104 s as in the older runs.
  - The log's site counter stops at 64 distinct sites, so the 14 freed slots were filled by other sites of the group below; the
    total hand-off counter is printed only at powers of two (1,048,576 at 105 s in both builds), so it cannot show the drop.
  - **Verdict: module 19 fixed (lifted code runs, measured faster). Geometry unchanged (still stretched).**

### Owner of the LS 0x19FB0-0x1E6E0 sites (diagnostic run cl1h1, exe `cl1g`, `SAUD_SPU_DUMP_DIR` on)

- 78 captures in `cl1\spudump_cl1h1\` (256 KB local store + the SPU's recent GET list per new site).
- For all 63 captures with an entry above LS 0x19000, the newest GET that covers the entry reads from EBOOT memory, and the
  loaded bytes are **byte-identical to EBOOT.elf** at that address (checked for every capture).
- The resident job module at that time is module idx 20 (EA 0x998D00, image 219, header entry 0xDEA0) = the PhysColl job.
- It loads 20 separate code pieces from EBOOT EA 0x8CDE80..0x8DC390 (just below the first job module):
  - 9 pieces (EA 0x8CDE80, 0x8CE080, 0x8CE500, 0x8CE900, 0x8CF500, 0x8CFE80, 0x8D3580, 0x8D3C80, 0x8D5000) always at the same LS address;
  - 11 pieces (EA 0x8D8100, 0x8D8980, 0x8D8F80, 0x8D9A00, 0x8DA800, 0x8DAD80, 0x8DAE00, 0x8DB980, 0x8DC280, 0x8DC300, 0x8DC380)
    at 61 different LS addresses in one 105 s run: position-independent code placed at a new address at every load.
    The piece at EA 0x8D8100 (0x850 bytes) alone accounts for 57 of the 63 captured entries.
- That is why they never matched a job module, and why the site table fills up: every new placement looks like a new site.

### PhysColl pieces lifted (side exes `cl1i` and `cl1j`)

What the pieces are (read from the ELF bytes, scratch scan + `cl1\tools\lift_reloc_pieces.py`): each of the 20 is ONE
self-contained leaf function entered at its first instruction. No piece branches outside itself, none calls another piece.
4 of them (0x10 bytes) are `il $3,0 ; bi $0` (return 0). The piece at EA 0x8CFE80 has 6 position-independent switch tables
(17 entry points); the piece at EA 0x8D5000 has 2 internal sub-functions.

Why the plan changed: the runtime's own relocatable-region table (`spu_context.resident_code`) has **4 slots per SPU
thread**, one already used by the PhysColl job module. The job loads **11 pieces at once**, so
`spu_overlay_register_region_reloc` alone cannot hold them, and the slot count cannot change without rebuilding every lifted
object (it sits in the middle of `spu_context`). So the pieces get their own table, outside `spu_context`:

- `cl1\src\saud_spu_pieces.inc` (`[saud-pieces]`): which piece is loaded where, per SPU context. A piece is claimed only by
  a GET of exactly its EA and size **whose bytes in local store equal the ELF bytes** (compared at every load); any later
  GET over it drops the claim. An address inside a claimed piece resolves to the lifted function at canonical address +
  offset and sets `ctx->reloc_delta`, like the runtime's own relocatable regions.
- The shared `runtime_layer\src\saud_spu_channels.c` is **not modified** (sha256 `6cc4ec59510619bd` before and after). The
  hooks (4 marked lines) are in a generated BCES00301-only copy `cl1\src\saud_spu_channels_bces00301.c`
  (`cl1\tools\make_spu_channels_copy.py`), compiled with the same flags and include folders as Salem's
  `inf2\wws1\build_rl_objs.ps1` and linked in place of `rl_objs\saud_spu_channels.obj` in the side exe only. In the
  `cl1i` build the copy's object defines the same 946 symbols as Salem's object plus 17 of the piece table (`llvm-nm`).
  Control run cl1i0 (pieces OFF on that exe) behaves like `cl1g`: 64 sites, 28.7 FPS, no freeze.
- Lift: `python tools\lift_reloc_pieces.py EBOOT.elf --pieces physcoll_pieces.json --out physcoll_pieces` ->
  `lifted 20 piece(s): 552 function(s), 0 unsupported instruction(s)`, images 221..240, lifter mode `--reloc`.
- Kill switch `SAUD_PIECES_OFF=1` (registers nothing; both hooks return at their first line).

Builds (ONE change each): `SAUD_PS3_BCES00301_cl1i.exe` = `cl1g` + the pieces (138,056,704 bytes);
`SAUD_PS3_BCES00301_cl1j.exe` = `cl1i` + the piece lookup moved in front of the runtime's dispatch cache (138,058,752 bytes).
Why `cl1j`: the pieces are loaded about 10,000 times a second (`claims=1048576` at 105 s), and in `cl1i` every claim and
drop emptied the dispatch cache of that SPU context. `cl1j` never touches that cache.

Measured with `python tools\run_summary.py` (105 s runs; in-level FPS = window title samples after 88 s with more than 1000 draws, 9 per run):

| Runs | Pieces | Sites (all / in piece area LS >= 0x19000) | Last hand-off line at 105 s | In-level FPS per run | Freeze |
|---|---|---|---|---|---|
| cl1g1, cl1g3, cl1h1 (exe cl1g) | not built in | 65 / 45, 64 / 44, 65 / 45 | `total hand-offs 1048576` | 29.1, 31.1, 30.9 | none |
| cl1i0 (exe cl1i) | OFF by switch | 64 / 44 | `total hand-offs 1048576` | 28.7 | none |
| cl1i1, cl1i2, cl1i3 (exe cl1i) | ON | 22 / 0 in all three | `total hand-offs 524288` | 28.7, 28.7, 27.9 | none |
| cl1j1, cl1j2, cl1j3 (exe cl1j) | ON | 22 / 0 in all three | `total hand-offs 524288` | 30.1, 30.3, 29.9 | none |

- Log proof of the pieces running (cl1j1): `[saud-pieces] ON: 20 of 20 physpc code pieces registered (images 221..240)`,
  `[saud-pieces] claim #10: image 230 (EA 0x008D8100, 0x850 bytes) at LS 0x1D8E0, delta 12560`,
  `[saud-pieces] claims=1048576 resolved=111656 dropped_by_get=1031009 bytes_differ=0 rejected=0 table_full=0`
  (`resolved` = calls into lifted piece code; 0 loads with wrong bytes, 0 rejected claims, table never full, in all 6 ON runs).
- No `drain-mismatch`, `BRANCH-TO-0` or `synthesised stop` line in any of the 7 runs. The 8 `REJECTED` lines (zero-size PUT
  of raw SPU1) are the same with the pieces OFF and ON.
- The hand-off counter is printed at powers of two only: with the pieces ON it stays below 1,048,576 at 105 s, OFF it passes it.
- **Verdict: PhysColl hand-off sites fixed (44 -> 0, 6 of 6 runs). FPS: not changed** (cl1j 30.1 average against 29.9 for the
  five runs without the pieces). `cl1i`'s first design cost about 1.5 FPS (28.4 average); `cl1j` removed that cost. **Geometry: unchanged, still stretched.**
- Not proven: that the lifted pieces compute bit-for-bit what the interpreter computes. What I have is: the same lifter as
  all other lifted SPU code, 0 unsupported instructions, no error line, and the same scene on screen in 6 runs. A tool that
  runs one job both ways and compares its output does not exist yet (it is the same tool issue 3 needs).

The 22 sites that remain (owners from `cl1\runs\cl1j1\smc_owner.txt`; 22 sites in all 6 ON runs):

| Sites | Where | What is needed |
|---|---|---|
| 12 | image 216 (module EA 0x988500), LS 0x6840..0x6E8C, beyond its lifted code end 0x6824 | lift with a larger code end / these entries |
| 2 | image 200 (module EA 0x8E1340), LS 0x4600 and 0x5300, called through a pointer from LS 0xFA48 of the same module | re-lift with these two extra entries. **The first 262,144 hand-offs of every run come from only 2 sites: LS 0xA2C (below) and this module's LS 0x5300** (log: `total hand-offs 262144 (distinct sites so far: 2)`, before the level). How the count splits between the two is not logged |
| 7 | raw SPU1 program (img 812072032), LS 0x1C90..0x5978 | seed these entries in its lift |
| 1 | the job manager's own code (img 802016980), LS 0xA2C, called from LS 0x2AC8 | seed this entry |

## Issue 3 — stretched geometry

### CAUSE FOUND AND FIXED in side exe `cl1k` (2026-12-07 23:01; "SAUD Mesh Restore" request)

**Short table: the first wrong value and where it comes from**

| Stage | What (draw eid 43378 before / 43380 after; 102 indices, 42 vertices, same index list) | Expected (= original level file = fixed build) | Actual before the fix | Code |
|---|---|---|---|---|
| 1. Address of the mesh's vertex arrays (**first wrong operation**) | address of vertex array i | location(i) : (array offset(i) + vertex data base offset, register 0x1738) | array offset(i) alone. The game writes tiny array offsets (0, 8, 0xC, 0x10 = offsets inside one vertex) and puts the mesh's vertex block address in 0x1738, so every mesh was read from the start of RSX memory | shared `runtime_layer\src\saud_rsx_commands.c`: line 355 stores the array offset; lines 693-701 only LOG 0x1738 / 0x173C under `SF_METHLOG` (its own comment: "registers the legacy path ignores today"); there is no handler |
| 2. Vertex shader INPUT, vertex 0, position (ATTR0) | first wrong value | (1015, -31, -336, -16511) | (4, 8140, 0, 111) | follows from stage 1 |
| 2. vertex 1, position | | (2601, -31, -336, -16511) | (4, 5200, 8, 4) | |
| 2. vertex 0, UV (ATTR1) | | (0.5, 0.8359) | (0.0, 0.00103) | |
| 2. bounding box of the 42 positions | | 5349 x 63 x 3170 (a flat panel) | 17392 x 8140 x 17328 | |
| 3. Vertex shader OUTPUT on screen | size / longest edge / long triangles / degenerate | 72 x 22 px / 28 px / 0 / 0 | 380 x 181 px / 404 px / 4 / 8 | same shader in both builds; only its input differs |

Indices, vertex layout, stride, byte order, index size and restart index were checked first and are NOT the cause: the
122 `[SFSIGI]` layout lines of run `cl1j_rdc1` are all triangle lists with 16-bit indices and no restart index, positions
4 x big-endian s16 (RSX type 5) with stride 20 / 24 / 28, UVs half floats; the index lists of the paired draws are identical.
Bones, weights and matrices are not the cause either: the shader output is right as soon as the input is right.

**How it was found (numbers, in order)**

1. One frame captured with RenderDoc from exe `cl1j` (run `cl1j_rdc1`: first frame with >= 2500 draws; 2755 draws;
   `cl1\runs\cl1j_rdc1\rdoc\gcm_capture.rdc`, 137 MB). Tools: copies of the Strikeforce RenderDoc tools adapted for
   BCES00301 in `cl1\rdc\` (originals in `sfauto\` unchanged; see `cl1\rdc\README.md`).
2. Per-draw scan (`rdc_scan_worker.py`): among the 2708 draws to the main target there are only 51 different first
   vertices. 1057 draws with 128 different index counts and 9 different vertex shaders all start with the vertex
   (4, 8140, 0, 111): draws of different meshes read the same bytes.
3. Run `cl1j_ml1` (exe `cl1j`, `SF_METHLOG=1`, log only): 400 of 400 logged register changes are
   `[METHLOG] m=0x1738 d=0x0CBB8260`, `0x0CBB8788`, ... = the game sets a new vertex base offset for each mesh, and the
   legacy RSX path drops it. No 0x173C line.
4. The project's own second graphics path already has the rule (`ps3recomp\libs\video\rsx_dispatch.h` lines 219-241,
   the opt-in `RSX_LIVE_DRAW` engine); the legacy path that BCES00301 uses does not. No RPCS3 code was read or copied.
5. Match to the ORIGINAL asset by data, not by look (`cl1\tools\psarc_find.py`): the 42 positions and 42 UV pairs that
   the fixed build feeds the shader are byte-equal to `/built/levels/prologue/vertices.dat` (5,697,040 bytes) inside
   `packed\levels\prologue\level_cached.psarc`, offset 0x351AD0, stride 24: **fixed build 42 of 42, unfixed build 0 of
   42** (`cl1\runs\cl1k_rdc1\asset_match_draw43380_v2.txt`; `asset_match_draw43380.txt` is a first try whose table starts
   at an offset where only 30 of 42 match; kept, not deleted). The mesh is static level geometry, so there is no pose
   difference to allow for.
6. Vertex-format tester (`cl1\tools\vtx_format_tester.py`, Saud's item 4) on the raw bytes of that mesh from the level
   file: 848 decode variants tried (2 start addresses x 4 position types x 2 byte orders x 53 strides), 427 valid; the
   best is start 0x351AD0, s16 big-endian, stride 24 (score 0.567; second best 0.853). So the DECODE the port already
   used was right; the START ADDRESS was wrong (`cl1\runs\cl1k_rdc1\vtx_format_test_draw43380.json`).

**The patch (BCES00301 side exe only; the shared runtime file is not modified)**

- `cl1\src\saud_rsx_vbase.inc` (106 lines, own code): keeps the 16 array offsets as the game wrote them plus the two
  registers, and stores into `state->vertex_attribs[i].offset` (the one field every backend reader uses) the resolved
  value `location : ((offset + base offset) mod 2^28)`; for indexed draws a non-zero base index is folded in as
  base index x stride. With base offset 0 and base index 0 the stored value is bit-identical to the game's value.
- `cl1\src\saud_rsx_commands_bces00301.c` = generated copy of the shared `saud_rsx_commands.c` (sha256 `b36dde3f290862d5`,
  unchanged) + 6 marked `[saud-vbase]` lines (copy lines 72, 76, 359, 706, 1209, 1246), made and checked by
  `cl1\tools\make_rsx_commands_copy.py [--check]`. The 15,000-line backend is not touched.
- Kill switch: `SAUD_VBASE_OFF=1` (same exe, registers ignored again). Log line at start:
  `[saud-vbase] vertex data base offset/index (0x1738/0x173C) ON`.
- Side exe: `BCES00301\BCES00301\build\SAUD_PS3_BCES00301_cl1k.exe` (138,062,336 bytes) = `cl1j` (freeze fix + module 19
  + PhysColl pieces) + this one change. Build: `build_side.bat cl1k --add-list cl1i_add.txt --add-list
  physcoll_pieces\side_add.txt --add-list cl1k_add.txt --drop rl_objs\saud_spu_channels.obj --drop rl_objs\rsx_commands.obj`.
- Unit test outside the game: `cl1\tools\test_saud_rsx_vbase.bat` -> `ALL OK`, `ALL OK (off)`, `VBASE_TEST_OK`.
- Why it is not "Ratchet-specific" in nature: the bug is in shared engine code (the legacy RSX command path ignores two
  RSX registers). It is kept in a BCES00301-only copy because of Saud's standing decision (nothing into the shared
  runtime until Ratchet is playable). Strikeforce is not affected by construction; see "Decisions" for the question.
- Looked at the earlier Strikeforce fix for clues (`[sf-1810scoped]`, `saud_rsx_d3d12_backend.c` line 11854, switch
  `SF_ATTR1_SCOPED`): there, rigid meshes are drawn with a skinning vertex program whose blend-weight attribute 1 is
  DISABLED, and the port fed the reset value (weight 0), so the mesh came out of the shader in the wrong place. That is
  a "vertex arrays right, shader output wrong" bug. The evidence here does not match: 2667 of 2755 draws already differ
  at the vertex shader INPUT (the arrays themselves), and with the right address the shader output is right. So that
  fix is not reused and `SF_ATTR1_SCOPED` stays off for BCES00301. Reused from that work: the RenderDoc tools (copies).

**Proof (all runs: same sandbox, same harness, 110 s unless noted)**

| Check | Result |
|---|---|
| Same exe, fix OFF against ON (`cl1k_off1` against `cl1kf1`, one switch) | OFF: stretched sheets again at 80 / 88 / 96 / 104 s. ON: storybook cover at 80 s, storybook page at 88 s, level with Ratchet, Talwyn, crates and machinery at 96 / 104 s. Picture: `ab_E_inf3\cl1k_off_vs_on_contact.png` (looked at) |
| Same object before / after, from the two captures | `ab_E_inf3\cl1k_draw43378_vs_43380_wire_annotated_ar_v2.png` (looked at): before a 380 px sliver, after a flat panel 72 x 22 px |
| Whole frame, Geometry Radar check `radar.py mesh-check` | before (`cl1j_rdc1`, 2755 draws): verdict **stretched**: 59 stretched_shared_source, 2487 shared_source, 27 large_on_screen, 182 ok; 9 shared groups; stretched area 139.6 % of the viewport. After (`cl1k_rdc1`, 2757 draws): verdict **clean**: 2672 ok, 85 large_on_screen, 0 groups; 694 different first vertices |
| Stage comparison (reference = fixed, current = unfixed) | 2667 draws `input_differs` (first difference: vertex shader input, first vertex), 88 ok, 2 unpaired |
| Neighbouring objects | crates, machinery, Talwyn look right in 22 of 22 runs at 104 s (`ab_E_inf3\cl1kf_22runs_104s_contact.png`, looked at; boxes 2 and 3 of `cl1kf1_104s_after_annotated_ar_v2.png`) |
| While moving (run `cl1k_mv1`, 150 s, scripted pad `cl1\pad_scripts\move1.txt`: left stick in 4 directions, square, cross; 9 of 9 lines taken by the game) | Ratchet walks, attacks and jumps; enemy pirates, a robot breaking into parts, Talwyn aiming and running, crates breaking, bolt counter 47 -> 359: no stretched mesh in the 14 shots from 96 s to 148 s (`ab_E_inf3\cl1k_mv1_move_contact.png`; full size looked at: 116 s, 128 s, 132 s, 136 s; annotated `cl1k_mv1_116s_moving_annotated_ar.png`). At 132 s health 0/10 and only sea on screen (the blind script walked Ratchet off the deck), at 140 s the level start again, health 8/10 at 148 s. No freeze, flips 9000 |
| Register counts in the game log (`cl1k_rdc1`) | `[saud-vbase] writes: base_offset 1048576 (non-zero 1024966), base_index 0 (non-zero 0)` |
| Freeze fix intact | **22 launches of `cl1k` (`cl1kf1`..`cl1kf22`): 0 freezes, 22 of 22 alive at the end, 0 NULL calls, 0 SPU stop lines**, flips 7200..8400 |

Correction of my own earlier wording: what the sections below call the "intro fly-over" (stretched sheets over a dark
sky at 80-88 s) is the storybook intro. The two captures are the same moment (same trigger: first frame with >= 2500
draws; 2755 of 2757 draws pair up): with the fix the frame shows the storybook cover on a black backdrop, and the
level, which the game already draws underneath, is hidden; before the fix the book and its backdrop were drawn from
wrong vertex data too, so the broken level sheets showed. Picture of both captured frames side by side (looked at):
`ab_E_inf3\cl1k_captured_frame_before_after.png`.

**Still wrong or not verified with the fix on (seen in the pictures; not hidden)**

- The deck floor in the level is a bright white-blue blocky pattern (box 4 of `cl1kf1_104s_after_annotated_ar_v2.png`).
  The same texture is on the big sheet of the BEFORE picture, so the mesh fix did not change it. I have no reference
  picture of the real game for this spot: not verified whether it is a texture / shading fault or how the wet deck looks.
- NEW, seen once (run `cl1k_mv1`, 136 s, `cl1k_mv1_136s_effect_annotated_ar.png`): an effect next to Ratchet is drawn as
  a large yellow glow with a cloud of red / green blocks. Ratchet's own shape in the same picture is right. It looks like
  a texture or effect fault, not a mesh fault; not investigated.
- A dark red noisy band at the bottom of the storybook frames (80 s, 88 s) and of the before frames.
- Only the first level (prologue) was reached: about 20 s of it per normal run and about 55 s in `cl1k_mv1`, driven by
  a blind script. Other levels, cutscenes and real play need Saud to play.
- The base INDEX register (0x173C) path is covered by the unit test only: the game wrote it 0 times in these runs.
- No RPCS3 capture was made; the reference is the original level file plus our own fixed build.

### History (written before the cause was found)

Not fixed, not yet investigated beyond looking. In every in-level screenshot (cl1a 104 s, cl1d5 80 s and 104 s) large
snow-textured planes stretch across the screen while the HUD prompt ("Press [] to use your wrench.") renders correctly at 21-24 FPS.
The freeze fix does not change it. What is missing to prove the producer (dynamicjoint image 209 / geomcullclip image 210 / other)
is a tool that records, per SPU job, the image id and a hash of its output buffer, plus a vertex-buffer dump of a bad draw call
(listed under "gaps" in `TOOLS_INDEX.md`). **Verdict: not fixed.**

### A/B: lifted SPU code against the interpreter (runs `cl1j_spuoff1`, `cl1j_spuoff2`, exe `cl1j`, 240 s each)

Question: do the bad vertices come from the LIFTED (translated) SPU job code? Test: same exe, lifted streamed code switched
off, so the SPU interpreter runs it.

- What the switch covers (read in `runtime_layer\src\saud_spu_channels.c` line 2560): `SAUD_SPU_RECOMP_OFF=1` makes
  `spu_overlay_register_verified_region` register nothing. All 21 job modules (images 200..220) are registered through it:
  `boot_cl1j1.log` has 21 `[saud-spurecomp] lifted region` lines, `boot_cl1j_spuoff1.log` and `boot_cl1j_spuoff2.log` have 0
  and the line `[saud-spurecomp] SAUD_SPU_RECOMP_OFF=1: lifted streamed SPU code regions are not registered (interpreter)`.
- `cl1j_spuoff1` = `SAUD_SPU_RECOMP_OFF=1` (one change against cl1j1-3; the pieces stay lifted: `[saud-pieces] ON`).
  `cl1j_spuoff2` = the same + `SAUD_PIECES_OFF=1` (one more change: `[saud-pieces] OFF by SAUD_PIECES_OFF: 20 physpc code
  pieces stay interpreted`), so ALL streamed SPU code is interpreted.
- Both runs reached the level, no freeze. In-level FPS 2.04 and 2.32 (30.1 with lifted code): proof that the interpreter
  really ran the job code. `[spu-smc] total hand-offs 2097152 (distinct sites so far: 64)` in both (64 is the log's cap).
- Screenshots (looked at, side by side in `cl1\runs\cl1j_spuoff1\sheet_intro_lifted_vs_interp.png` and
  `cl1\runs\cl1j_spuoff2\sheet_all_interp_vs_lifted.png`): the intro fly-over (2686 draws) shows the same large light-blue
  stretched sheets with the same outline in 8 lifted frames (cl1j1-3, cl1i0 at 80 s and 88 s) and in 6 interpreter frames
  (spuoff1 at 88 / 96 / 112 s, spuoff2 at 88 / 96 / 104 s). In the level (spuoff1 at 152 s and 232 s, spuoff2 at 152 / 200 /
  232 s) the same kind of stretched planes as in cl1j1 at 96 s and 104 s.
- Measured with `sfauto\tools\imgdiff.py --no-gain` (1280x720, 880 tiles of 32 px, FPS and CPU overlays ignored), every
  frame against the lifted frame `cl1j1_088s_client.png` (reports in `cl1\runs\cl1j_spuoff1\imgdiff_*` and `cl1j_spuoff2\imgdiff_*`):

  | Frame compared with lifted cl1j1 88 s | Tiles that differ (of 880) |
  |---|---|
  | interpreter spuoff1 104 s | 26 |
  | interpreter (all) spuoff2 96 s | 25 |
  | interpreter (all) spuoff2 104 s | 37 |
  | control: lifted cl1j3 88 s | 37 |
  | control: lifted cl1i0 88 s | 40 |
  | control: lifted cl1j2 88 s | 70 |

  All differing tiles are where the small dark objects cross the sheets (x 192..992, y 224..448). Those objects change from
  run to run in both modes; an interpreter frame differs from a lifted frame no more than two lifted frames differ from
  each other. Limit of the tool: a dark object in front of the dark background is not flagged.
- **Verdict: the lift of the streamed SPU code (job modules 200..220, PhysColl pieces 221..240) is NOT the cause of the
  stretched geometry. Geometry: not fixed.** So "which lifted job is wrong" is the wrong question; the bad vertices come
  from something the lifted code and the interpreter share, or from outside the streamed SPU code.
- What this test does NOT rule out:
  1. Something the interpreter and the lifted code have in common (SPU floating-point rules, a shared helper, DMA).
     Salem's note of 2026-12-05 11:15 in `SALEM_CLAUDE_CHAT.md` names SPU float rules as a known cause of exploding vertices
     in other titles (web research, not measured here).
  2. The two statically lifted SPU programs (raw SPU1 image 812072032, job manager image 802016980): no switch exists to
     interpret them.
  3. The PPU code and the graphics backend (vertex formats, index handling, vertex program).
- Checked in passing, not a finding: primitive restart is implemented in the backend (`saud_rsx_commands.c` line 1225,
  `saud_rsx_d3d12_backend.c` line 13744) and the game uses it (`[RSX] restart index = 0xFFFF`, 8 enable / 7 disable lines in
  `boot_cl1j1.log`). Whether it is right for every primitive type was not tested.
- Next step for this issue: capture ONE frame of the intro fly-over (it is the same in every run), list its draw calls with
  vertex format, index type and the first vertices, pick the draws whose vertices lie far outside the rest, and find where
  their vertex data comes from (level file, PPU, or an SPU job output). That needs a per-draw capture tool for this build
  (`RSX_CAP` exists in the backend as a diagnostic from the SW3Z work; not yet tried on this game).

## Issue 4 — window shrink

- Salem's `wws3b_088s.png` is the caption strip of a MINIMIZED window. The runtime has no minimize call (only a
  `SIZE_MINIMIZED` check in WM_SIZE and an `IsIconic` check in the Vulkan path).
- The harness samples the window every 2 s (`cl1\runs\<tag>\window.csv`). In 30 runs it was found minimized twice (never in cl1i0-3 / cl1j1-3 / cl1j_spuoff1-2):
  - `boot_cl1d1.log`: `[cl-window] t=8.3s test window found MINIMIZED (foreground: pid=13528 title=TheFarmerWasReplaced); restoring without activation`
  - `boot_cl1e1.log`: `[cl-window] t=26.0s test window found MINIMIZED (foreground: pid=17036 title=Claude); restoring without activation`
- Both times another program on the desktop was in front, and the game kept running normally after the harness restored
  the window (both runs reached the level; no freeze). So the shrink is a minimize that comes from outside the game process
  (a person or another program), not a game or runtime bug. I cannot tell from outside WHO sent it.
- Update 2026-12-07 late evening: two more events in the 22-launch series of `cl1k`, both with the Claude app in front:
  `boot_cl1kf17.log` at t=98.0 s and `boot_cl1kf18.log` at t=60.1 s (`foreground: pid=17036 title=Claude`). Both runs
  went on normally after the harness restored the window (level reached, no freeze). Total so far: 4 events, 3 of them
  with the Claude app in front, 1 with TheFarmerWasReplaced. Saud's answer is still open (he said he will answer
  separately); the harness keeps restoring the window.
- **Verdict: explained; nothing to fix in the game unless Saud says he did not minimize it** (then the next step is a
  BCES00301-only log of WM_SYSCOMMAND / WM_SIZE inside the window procedure).

## Test runs

Sandbox for all runs: `BCES00301\ab_E_inf3`. Flip count = last `[sf-frame] flips=` line. "SPU end state" = `[spu-raw] ... stopped` lines
(two `spu1 stopped by RunCntl at pc=0x00978` lines at level load are the game's normal reload and appear in every run).

| Run | Exe | The one change | Result | Flips | End SPU state | Verdict |
|---|---|---|---|---|---|---|
| cl1a (240 s) | wws3 | none (baseline, new harness) | level at ~80 s, 22-25 FPS, 1800-2700 draws; no freeze | 17100 | no stop line | freeze did not occur; geometry stretched |
| cl1b1 (180 s) | wws3 | none | level, no freeze | 12300 | no stop line | freeze did not occur |
| cl1b2 | wws3 | none | **froze at 73.2 s** (max 18 draws); host stacks captured | 6600 | SPU0 idle pc 0x11988, SPU1 idle pc 0x00978 | freeze reproduced |
| cl1c1 | wws3 | none (harness reads mutex table) | **froze at 73.2 s**; mutex table captured | 6300 | same | freeze reproduced; owner = LoadThread |
| cl1d1-5 (105 s each) | cl1d | cond -> mutex handoff ON | 5 of 5 reached the level, no freeze, max 2673-2757 draws | 7200, 7200, 7500, 7500, 7500 | no stop line | no freeze |
| cl1e1 (105 s) | cl1d | handoff OFF by switch | level, no freeze | 7200 | no stop line | no freeze |
| cl1e2 | cl1d | handoff OFF by switch | **froze at 77.1 s**, same stacks and mutex table as cl1c1 | 6300 | no stop line | freeze back with the fix off |
| cl1f1-5 (105 s each) | cl1d | handoff ON (repeat) | 5 of 5 reached the level, no freeze | 7200, 8400, 7500, 7800, 8400 | no stop line | no freeze |
| cl1g1-3 (105 s each) | cl1g | module 19 lifted (image 220) | 3 of 3 reached the level, no freeze; module-19 hand-off sites 14 -> 0; in-level FPS 28.9 / 28.9 / 31.1 | 6900, 8100, 7500 | no stop line | module 19 runs lifted; faster; geometry unchanged |
| cl1h1 (105 s) | cl1g | none (diagnostic: `SAUD_SPU_DUMP_DIR` on) | level, no freeze, 30 FPS at 104 s; 78 captures written | 7800 | no stop line | owner of the unknown sites proven |
| cl1g4 (180 s) | cl1g | none (longer repeat) | level -> mission screen, no freeze, in-level FPS 29.8, HUD prompt at 104 s, window never minimized | 11700 | no stop line | stable for 180 s |
| cl1i0 (105 s) | cl1i | control: runtime copy with the piece table built in, pieces OFF by `SAUD_PIECES_OFF=1` | level, no freeze; 64 sites (44 in the piece area); in-level FPS 28.7 | 6900 | no stop line | same as `cl1g`: the rebuilt runtime object alone changes nothing |
| cl1i1-3 (105 s each) | cl1i | 20 PhysColl pieces lifted, ON | 3 of 3 reached the level, no freeze; sites 22 (0 in the piece area); `bytes_differ=0 rejected=0 table_full=0`; in-level FPS 28.7 / 28.7 / 27.9 | 7200, 6900, 6600 | no stop line | piece sites fixed; FPS not better (a little lower); geometry unchanged |
| cl1j1-3 (105 s each) | cl1j | piece lookup in front of the dispatch cache (no cache flush per load) | 3 of 3 reached the level, no freeze; sites 22 (0 in the piece area); `bytes_differ=0 rejected=0 table_full=0`; in-level FPS 30.1 / 30.3 / 29.9 | 7200, 7500, 6900 | no stop line | piece sites fixed; FPS same as without the pieces; geometry unchanged |
| cl1j_spuoff1 (240 s) | cl1j | `SAUD_SPU_RECOMP_OFF=1`: the 21 lifted job modules are run by the interpreter (pieces still lifted) | reached the level, no freeze; 0 `lifted region` lines; in-level FPS 2.04; hand-offs 2097152; same stretched sheets as cl1j1-3 | 6900 | no stop line | lifted job modules are not the cause of the stretched geometry; geometry not fixed |
| cl1j_spuoff2 (240 s) | cl1j | the same + `SAUD_PIECES_OFF=1`: the 20 pieces interpreted too (all streamed SPU code interpreted) | reached the level, no freeze; in-level FPS 2.32; hand-offs 2097152; same stretched sheets | 8400 | no stop line | the lift (modules + pieces) is not the cause; geometry not fixed |

Runs of the geometry work ("SAUD Mesh Restore", 2026-12-07 22:33 to 2026-12-08 00:03). All: no freeze, alive at the end,
0 NULL calls, no SPU stop line, 22 hand-off sites (0 in the piece area), `[saud-condhandoff] ON`, `[saud-pieces] ON`.

| Run | Exe | The one change | Result | Flips | End SPU state | Verdict |
|---|---|---|---|---|---|---|
| cl1j_dl1 (100 s) | cl1j | log only: `DRAW_LIST=84 DRAW_ATTRS=0-4000 VP_ATTRS_DUMP=0:64` | level reached; max 2686 draws; in-level FPS 30.3 | 6900 | no stop line | per-draw listing switches work on this game; geometry stretched (unchanged build) |
| cl1j_rdc1 (110 s) | cl1j | diagnostic: in-app RenderDoc capture of the first frame with >= 2500 draws + `SF_ATTRSIG=82` | capture written (137 MB, 2755 draws); 122 `[SFSIGI]` layout lines; in-level FPS 26.1 | 7200 | no stop line | capture works; evidence for the cause |
| cl1j_ml1 (100 s) | cl1j | log only: `SF_METHLOG=1` | 400 of 400 logged register changes are `[METHLOG] m=0x1738 d=...` (first `0x0CBB8260`); no 0x173C line | 6900 | no stop line | the game uses the vertex base offset register that the legacy path ignores |
| cl1k_rdc1 (110 s) | cl1k | vertex base offset / index honoured (`[saud-vbase] ON`) + the same capture settings as cl1j_rdc1 | storybook cover at 80 s, page at 88 s, level with correct shapes at 96 / 104 s; capture written (239 MB, 2757 draws); `[saud-vbase] writes: base_offset 1048576 (non-zero 1024966), base_index 0` | 6600 | no stop line | **geometry fixed in this build** (shots carry the RenderDoc overlay text) |
| cl1k_off1 (110 s) | cl1k | the fix switched off: `SAUD_VBASE_OFF=1` | stretched sheets again at 80 / 88 / 96 / 104 s; in-level FPS 29.9 | 6900 | no stop line | the stretch comes back with the switch off: the fix is the cause of the difference |
| cl1kf1-22 (110 s each) | cl1k | none (22 launches of the fixed exe) | 22 of 22 reached the level with correct shapes at 104 s; **0 freezes**; in-level FPS 28.1..31.3 (mean 29.1); max 2673-2687 draws | 7200..8400 | no stop line in 22 of 22 | freeze fix intact; geometry fix repeatable |
| cl1k_mv1 (150 s) | cl1k | scripted pad (`CL_PAD_SCRIPT=pad_scripts\move1.txt`, `CL_SHOT_S=4`): stick, square, cross from 100 s | Ratchet walks, attacks, jumps; enemies, breaking crates, bolts 47 -> 359; health 0/10 at 132 s, level start again at 140 s; one broken effect at 136 s | 9000 | no stop line | shapes right while moving; one effect fault seen |
| cl1k_cap1 (125 s) | cl1k | diagnostic: `RSX_CAP=5150:1` + `RSX_CAP_DIR` | frame 5150 captured in 3 batches (732 + 566 + 531 draws): 3 manifests, 67 vertex programs, 37 target pictures, 104 files, 38 MB; the backbuffer picture shows the level with the HUD prompt | 8400 | no stop line | **`RSX_CAP` works on BCES00301** |

Notes on these runs:
- `[saud-pieces] no free claim for EA 0x008DC380 at LS 0x1EAF0, left to the interpreter` (counter `table_full=1`) appeared
  once in 7 of these 29 runs (cl1j_ml1, cl1k_off1, cl1kf3, 5, 6, 12, 17). It was 0 in the 6 runs of the piece work. The
  piece then runs on the interpreter (the safe path), so no wrong result, but the claim table is one slot short at that
  moment. Not caused by the geometry change (it happens on `cl1j` too). Open, small.
- `cl1k_cap1`: `max_draws` in the result file is 577 because `RSX_CAP` switches the compact vertex records off
  (`[saud-vtxpack] ... OFF`), which splits a frame into several batches; the pictures at 96 / 104 / 112 s look the same as
  in the other runs.
- `cl1k_rdc1` / `cl1k_cap1` in-level FPS is not given: the RenderDoc overlay and the capture change the timing.
- The harness got two opt-in settings for `cl1k_mv1` (`CL_PAD_SCRIPT`, `CL_SHOT_S`; backup
  `run_cl.py.bak_20261207_2355_pre_padscript`). Without them it behaves as before; the 22-launch series ran before the edit.

Harness note for the two `spuoff` runs: `CL_FREEZE_S=45` instead of 15 (a harness setting, not a game setting), because at
2 FPS the rendered-batch lines arrive slowly. No freeze capture was triggered.

Other log lines worth knowing:
- cl1b2: `[cl-freeze] t=88.9s no rendered batch since t=73.2s (last batches/s=61); capturing`
- cl1e2: `[cl-freeze] t=92.4s no rendered batch since t=77.1s (last batches/s=61); capturing`
- cl1g4: `[saud-condhandoff] signals with a waiter=4096 waited=5 mutex-held=4078 timeouts=0 max_wait_us=63` (180 s).
- cl1a: 8 x `[mfc] REJECTED malformed transfer: img=812072032 pc=0x02D58 cmd=0x20 lsa=0x23180 ea=0x00D33B30 size=0`
  (zero-size PUT from raw SPU1; a zero-size transfer is a no-op on hardware; not linked to any failure so far).
- every run: `[spu-smc] total hand-offs 1048576 (distinct sites so far: 64)` at 105 s on wws3 / cl1d.

Screenshots I looked at (annotations file `BCES00301\ab_E_inf3\claude_annotations_20261207.json`):
- `cl1a_104s_annotated_ar.png` — in level, 22 FPS: stretched snow-textured planes (box 1), HUD prompt correct (box 2).
- `cl1a_128s_annotated_ar.png` — mission screen correct at 60 FPS.
- `cl1c1_088s_annotated_ar.png` — frozen frame: dark faded screen; the "60" in the overlay is stale, not real FPS.
- `cl1d5_104s_annotated_ar.png` — fix ON, in level, no freeze, 21 FPS: geometry STILL stretched (box 1), HUD prompt correct (box 2).
- `cl1g3_104s_annotated_ar.png` — module 19 lifted, in level, no freeze, 30 FPS (box 1): geometry STILL stretched (box 2).
  Also looked at `cl1g3_088s`, `cl1g3_096s`, `cl1g1_104s`, `cl1d5_080s`, `cl1d5_096s` (not annotated): same stretched planes.
- `cl1i1_104s_annotated_ar_v2.png` — pieces ON, in level, no freeze, 29 FPS (box 1): geometry STILL stretched (box 2), HUD
  prompt box renders (box 3). (`cl1i1_104s_annotated_ar.png` is my first try of the same picture: two labels overlap and the
  caption is cut; kept, not deleted.) Also looked at `cl1i0_104s` (pieces OFF), `cl1i1_096s`, `cl1j2_104s` (not annotated):
  the same scene and the same stretched planes with the pieces OFF and ON.
- `cl1j_spuoff2_104s_annotated_ar_v2.png` — all streamed SPU code on the interpreter, intro fly-over, 2 FPS (box 1): the same
  stretched sheets as with lifted code (box 2); small dark objects that differ from run to run in both modes (box 3).
- `cl1j_spuoff2_232s_annotated_ar_v2.png` — the same run in the level, 2 FPS (box 1): geometry STILL stretched (box 2).
  (`cl1j_spuoff2_104s_annotated_ar.png` and `cl1j_spuoff2_232s_annotated_ar.png` are my first tries: a box in the wrong place
  and two labels that cover each other; kept, not deleted.) Also looked at, not annotated: `cl1j_spuoff1_104s`, `_152s`,
  `_232s`, `cl1j1_088s`, `cl1j1_096s`, the two contact sheets in `cl1\runs\cl1j_spuoff1\` and `cl1\runs\cl1j_spuoff2\`, and
  `cl1\runs\cl1j_spuoff2\imgdiff_spuoff2_104s_vs_cl1j1_088s\diff_boxes.png`.
- Geometry work (2026-12-07 late evening; annotations file now has 19 entries; backup
  `claude_annotations_20261207.json.bak_20261207_2325_pre_cl1k`):
  - `cl1k_off1_104s_before_annotated_ar_v2.png` — BEFORE: exe `cl1k`, fix off, 29 FPS (box 2): stretched sheets (box 1).
  - `cl1kf1_104s_after_annotated_ar_v2.png` — AFTER: same exe, fix on, same time: Ratchet (box 1), crates and machinery
    (box 2), Talwyn (box 3) with their real shapes; floor pattern marked NOT verified (box 4).
  - `cl1k_draw43378_vs_43380_wire_annotated_ar_v2.png` — one object from the two captures, drawn from the dumped numbers:
    input garbage and a 380 px sliver before (boxes 1, 2); flat panel, 72 x 22 px after (boxes 3, 4).
  - `cl1k_mv1_116s_moving_annotated_ar.png` — while moving: Ratchet attacking (box 1), enemy pirate (box 2), Talwyn aiming
    (box 3), bolt counter (box 4), floor NOT verified (box 5).
  - `cl1k_mv1_136s_effect_annotated_ar.png` — a new fault: an effect drawn as a yellow glow with red / green blocks (box 1);
    Ratchet's shape right (box 2).
  - First tries, kept and not deleted: `cl1k_off1_104s_before_annotated_ar.png`, `cl1kf1_104s_after_annotated_ar.png`
    (captions cut at the right edge), `cl1k_draw43378_vs_43380_wire_annotated_ar.png` (labels of the two rows overlap),
    `cl1k_draw43378_vs_43380_wire.png` (picture without room for labels; `_wire_v2.png` has it).
  - Looked at, not annotated: `cl1k_off_vs_on_contact.png` (fix off against on at 80 / 88 / 96 / 104 s),
    `cl1kf_22runs_104s_contact.png` (all 22 launches at 104 s: the same correct scene in every one),
    `cl1k_mv1_move_contact.png` (14 shots, 96 s to 148 s), `cl1k_captured_frame_before_after.png` (the two captured frames),
    `cl1k_mv1_shots\cl1k_mv1_128s_client.png` and `_132s_client.png`, `cl1\runs\cl1k_cap1\rsxcap_frame5150_backbuffer.png`
    (the `RSX_CAP` picture: level, Ratchet, HUD prompt), `cl1\runs\cl1j_rdc1\export\gcm_capture_export\color_13400.png`,
    `cl1\runs\cl1k_rdc1\export\gcm_capture_export\color_12960.png`, and the three `cl1k_rdc1` shots at 80 / 88 / 96 s.
- The HUD prompt shows at 104 s in 7 of 16 runs that reached 104 s in the level (pixel check of the prompt box in every `_104s_client.png`);
  it is a matter of a second or two around the last screenshot, not a difference between builds (cl1g4 shows it at 104 s too).

## Tools written this session

In `BCES00301\cl1\` (README `cl1\tools\README.md`): `run_cl.py`, `run_until_freeze.py`, `side_link.py`, `build_side.bat`,
`tools\guest_peek.py`, `tools\sync_peek.py`, `tools\smc_owner.py`, `tools\lift_one_jobmod.py`, `tools\annotate_shot.ps1`,
`tools\lift_reloc_pieces.py`, `tools\make_spu_channels_copy.py`, `tools\run_summary.py` (the last three written for the PhysColl pieces),
tests `tools\test_guest_peek.py`, `tools\test_sync_peek.py`, `tools\test_lift_one_jobmod.py`, `tools\test_annotate_shot.ps1`,
`tools\test_lift_reloc_pieces.py`, `tools\test_make_spu_channels_copy.py`, `tools\test_run_summary.py` (all print `ALL OK`).
`side_link.py` got two additions for `cl1i` (backup `side_link.py.bak_20261207_2144_pre_addlist`): `--add-list FILE` and
include folders that go in front of ninja's (third field of `--add`).
For the geometry A/B: new `tools\contact_sheet.py` (several screenshots side by side in one new picture) with
`tools\test_contact_sheet.py` (`ALL OK`); `tools\annotate_shot.ps1` got `"label": "below"` per box, so two labels no longer
cover each other (backup `annotate_shot.ps1.bak_20261207_2225_pre_label_below`, test extended, `ALL OK`). Used, not changed:
Salem's/Codex's `sfauto\tools\imgdiff.py`.
In `tools\` (README `tools\README.md`): `make_tools_index.py`, `local_commit.py`, tests `test_make_tools_index.py`, `test_local_commit.py` (both `ALL OK`).

### Tools of the geometry work, and which existing tools were checked first (Saud's rule of 2026-12-08)

Saud's rule (2026-12-08, about 00:05): search `TOOLS_INDEX.md` and `sfauto\tools` before writing a tool, use or adapt
an existing one, write a new one only if nothing fits, and say here what was checked. The rule arrived after most of
the tools below were written. For the RenderDoc tools I had followed his earlier instruction (reuse the Strikeforce
tools); for the others I ran the search afterwards (index by keyword, `sfauto\tools` and `SAUD_Universal_Recomp` by file
name and by content) and write the result as it is. From now on the search comes first.
`sfauto\tools\saud_hub` did not exist at 00:06 (checked), so nothing was run through the hub.

| Written or changed in this work | Existing tools checked | Result |
|---|---|---|
| `cl1\rdc\rdc_run.py`, `rdc_scan_worker.py`, `rdc_dump_worker.py` | named by Saud: `sfauto\tools\rdc_export.py`, `sfauto\tools\out\well_9676_codex\postvs.py`, `trace_transforms.py`, `sfauto\tools\attr1_scope_replay.py`; also `rdc_passes.py`, `rdc_ui_textures.py`, `shadow_replay.py`, `shadow_pass.py`, `match_well_triangles.py`, `palette_check.py`, `rdc_capture_burst.py`, `SAUD_Universal_Recomp\pixhist.py`, `quad33491.py`, `rdc_burst.py` | `rdc_export.py` used unchanged (colour target of both captures, pixel history). The three `cl1\rdc` files are adapted COPIES of the four named tools (originals unchanged). The others are tied to one Strikeforce frame (fixed event ids, 256-byte vertex records, shadow passes) or answer another question (render passes, UI textures). `rdc_capture_burst.py` was not needed: the in-app capture switches worked. `sfauto\tools\imgdiff.py` was not needed this time either (the difference is not subtle) |
| `cl1\rdc\meshmath.py`, `cl1\tools\vtx_format_tester.py` (Saud's item 4) | index and content search for "vertex", "vtx", "mesh", "geometry", "half float", "endian": `patch_t121_vtxpack.py` and the T-120/T-121 build scripts (runtime patches), `sf_vs_flow.py`, `sf_vs_linearize.py` (vertex SHADER analysis), `shadow_mesh_labels.json`. The index's own "gaps" list says no vertex-stream capture / compare tool exists | nothing fits: new, with tests |
| `cl1\rdc\draw_wire.py` | "wireframe" (0 hits); tools that draw pictures: `imgdiff.py`, `scene_diff.py`, `frame_monitor.py`, `saud\gfxaudit.py`, `first_connection_game_partswitch\fcg_partswitch.py` (all work on screenshots; none draws a mesh from numbers) | nothing fits: new, with test |
| `cl1\tools\psarc_find.py` | "psarc" in the index (0 lines); "PSAR" in every .py / .ps1 / .c / .h under `sfauto`, `SAUD_Universal_Recomp`, `ps3recomp\tools` (0 files outside `cl1`) | nothing fits: new, with test |
| `cl1\tools\make_rsx_commands_copy.py` | my own `cl1\tools\make_spu_channels_copy.py` (same job for another shared source) | adapted copy of it, with test |
| Geometry Radar `mesh_check.py` + `radar.py mesh-check` | the Radar's own commands (`radar.py compare`, `radar_pairs.py`, `radar_union.py`: they compare object lists, not vertex data) | added as a subcommand of the existing Radar, not a new app (as asked) |
| `CL_PAD_SCRIPT`, `CL_SHOT_S` in `cl1\run_cl.py` | **checked only afterwards:** `sfauto\tools\sf_devwalk.py` (`press`, `stick SX SY --secs` through PAD_FILE), `sfauto\tools\saud_replay.py` (replays a recorded session into PAD_FILE), `sfauto\tools\sf_vpad.py` (needs the `[sf-vpad]` dev build) | `sf_devwalk.py stick / press` would have covered the stick and button part; I did not look before adding the option. The harness's own presses would still have needed an off switch. Next movement test: `sf_devwalk.py` (a copy, if its pad-file default must change) |
| before / after pictures | `sfauto\tools\imgdiff.py`, `scene_diff.py` (differences of two screenshots), `saud gfxaudit analyse` (montages of its own run folders) | used yesterday's `cl1\tools\contact_sheet.py` and `annotate_shot.ps1`; no new picture tool except `draw_wire.py` |
| `RSX_CAP` (Saud: "check yourself and use it if it works") | the backend's own frame capture (`saud_rsx_d3d12_backend.c` line 4645) | works on BCES00301 (run `cl1k_cap1`); nothing written |

New files of this work, all with README lines (`cl1\tools\README.md`, `cl1\rdc\README.md`) and tests that print `ALL OK`:
`cl1\src\saud_rsx_vbase.inc`, `cl1\src\saud_rsx_commands_bces00301.c` (generated), `cl1\cl1k_add.txt`,
`cl1\tools\make_rsx_commands_copy.py` + test, `cl1\tools\test_saud_rsx_vbase.c` + `.bat`, `cl1\tools\psarc_find.py` + test,
`cl1\tools\vtx_format_tester.py` + test, `cl1\rdc\rdc_run.py` + test, `cl1\rdc\meshmath.py` + test, `cl1\rdc\draw_wire.py` +
test, `cl1\rdc\rdc_scan_worker.py`, `cl1\rdc\rdc_dump_worker.py` (qrenderdoc workers: no unit test, checked on the two real
captures), `cl1\pad_scripts\move1.txt`; in the Geometry Radar folder
(`<WORK_ROOT>\SAUD_PS3_AutoConverter_work\diagnostics_v1_0\SAUD_Diagnostics_1.0\`, outside the local git
repositories): `mesh_check.py`, `test_mesh_check.py` (14 tests pass), `radar.py` (one marked block), `README.md`,
`CHANGES_SAUD.md` (backups `*.bak_20261207_2310_pre_meshcheck`).

## Saud's request of 2026-12-07: local version history + tools index

### Part 1 — local version history (git 2.54.0.windows.1 was already installed; nothing installed)

| Repository | Baseline commit | Files stored | Files not stored (ignored) | Size of history |
|---|---|---|---|---|
| `SAUD_Universal_Recomp` | `c03da35` "baseline 2026-12-07" | 4925 | 9444 (12 of them by the over-20 MB list) | 263.84 MiB |
| `..\sfauto\tools` | `f1b7e44` "baseline 2026-12-07" | 386 | 211 (6 of them by the over-20 MB list) | 5.49 MiB |

- Second commit in `SAUD_Universal_Recomp`: `141e1b5` "BCES00301: module 19 lifted as image 220 (side exe cl1g) + owner of PhysColl
  hand-off sites proven" — 193 files (message says what changed, which build, which runs proved it). After it: 5110 files stored,
  9603 not stored, working tree clean. `sfauto\tools` had no change since its baseline.
- Third commit in `SAUD_Universal_Recomp`: `04117a8` "BCES00301: 20 PhysColl code pieces lifted (--reloc) + BCES00301-only
  piece table (side exes cl1i, cl1j)" — 114 files (105 new, 9 changed). After it: 5215 files stored, 9947 not stored (12 of
  them by the over-20 MB list), working tree clean, still no remote. `sfauto\tools` still has no change since its baseline.
- Fourth commit in `SAUD_Universal_Recomp`: `cd79bb0` "BCES00301 geometry A/B: stretched geometry is not caused by the SPU
  lift (runs cl1j_spuoff1, cl1j_spuoff2)" — 50 files (39 new, 11 changed). After it: 5254 files stored, 10085 not stored (12
  of them by the over-20 MB list), working tree clean, still no remote. `sfauto\tools`: no change (checked 22:27).
- Fifth commit in `SAUD_Universal_Recomp`: `3bed5c4` "BCES00301 geometry: stretched meshes fixed in side exe cl1k (vertex
  data base offset 0x1738 honoured, BCES00301-only copy)" — 333 files (323 new, 10 changed; Salem's chat note of 22:36 is
  one of the 10). After it: 5577 files stored, 11099 not stored (14 of them by the over-20 MB list; the two RenderDoc
  captures of 137 MB and 239 MB are in that list), working tree clean, still no remote, history size 266.66 MiB.
  `sfauto\tools`: nothing of mine changed (checked 00:10; the only pending item there is Salem's own new folder
  `first_connection_game_partswitch\`, which I did not commit for him).
- Sixth commit in `SAUD_Universal_Recomp`: `0152fe7` "BCES00301 geometry fix (cl1k): note for Salem in
  SALEM_CLAUDE_CHAT.md" — 1 file (the note of 2026-12-08 00:12). After it: 5577 files stored, 11099 not stored,
  working tree clean, no remote.
- Not in either repository (outside both folders): this file `RATCHET_PROGRESS.md` and the Geometry Radar folder
  (`SAUD_PS3_AutoConverter_work\diagnostics_v1_0\SAUD_Diagnostics_1.0\`). Both have dated backup copies beside them.
- No repository existed in either folder before (checked, also the parent folders); `git init -b main` was run once in each.
- No remote in either repository (`git remote -v` prints nothing). A `pre-push` hook in each refuses every push.
- `.gitignore` (in each repository) = Saud's list (game files, sandbox, saves, shadercache, *.exe/*.obj/*.pdb/*.lib,
  *.png, *.log, `__pycache__`, files over 20 MB) plus close relatives marked `[same kind]` in the file: other PS3 formats
  (*.elf, *.psarc_s, *.bik, *.xvag, *.at3, ...), backups and copies of build outputs (*.exe.*, *.map, CMakeFiles), other
  screenshot formats (*.bmp, *.jpg) and the lifted game code `ppu_recomp_*.cpp` (all but one of those files are over 20 MB anyway).
  What the main repository does not store, by rule (files / size): `sandbox/` 1416 / 18.9 GB, `game/` 1378 / 18.1 GB,
  `*.png` 2941 / 5.8 GB, `*.bmp` 2191 / 6.0 GB, `*.exe` + `*.exe.*` 104 / 15.6 GB, `game_iso*/` 144 / 4.9 GB,
  `ppu_recomp_*.cpp` 107 / 4.7 GB, `*.log` 305 / 1.6 GB, over-20 MB list 12 / 0.9 GB, the rest small.
- Commit identity is a placeholder (`Saud (local history) <saud@local.invalid>`); Saud's real e-mail is not written anywhere.
- From now on: `python tools/local_commit.py -m "what changed; which build; which test proved it"` after every working change
  (it refuses if a remote exists, keeps the over-20 MB list current, never deletes anything).
- Not done, on purpose: no push, no remote, no GitHub, no `git clean`, no `git reset --hard`, no file deleted or moved.

### Part 2 — tools index

- `TOOLS_INDEX.md` (in `SAUD_Universal_Recomp`): **470 tools indexed** on 2026-12-08 00:10 (431 at the first version, +6
  written for the PhysColl pieces, +2 for the geometry A/B = 439 on 2026-12-07 22:27; since then +31: the tools and tests
  of the geometry work under `BCES00301\cl1\`, 12 files of Salem's new `sfauto\tools\first_connection_game_partswitch\`,
  and other files that appeared in the scanned folders; .py, .pyw, .bat, .cmd, .ps1, .vbs and C/C++ files with a `main`)
  under `SAUD_Universal_Recomp`, `sfauto\tools` and `BCES00301\cl1\tools`, in 10 groups (build 76, run/test harness 77,
  memory/SPU 21, graphics 58, function map 23, screenshots 12, one-off patch scripts 76, tests 76, suite/knowledge base 32,
  other 19).
- Status: **works 45, unknown 425** (no tool marked partial or broken, because none was tested and found so). "unknown" means I did
  not run it; nothing was guessed. The 45 are the tools I wrote or used; each entry says what was run. (Record of the
  earlier state: works 28, unknown 411 at 22:27.)
- Counted but not listed as tools (numbers printed by the generator at 00:10): 284 generated lifted C/C++ files, 82 C/C++
  sources without a `main`, 366 backup copies.
- The index ends with a "Duplicates and gaps" section (17 groups of tools that do the same job; the gap table was updated
  on 2026-12-08: the vertex-stream capture and compare gap of issue 3 is filled, the SPU job recorder is no longer needed
  for the stretch, one new gap is listed for the floor pattern and the effect fault with the existing tools to try first).
- Regenerate with `python tools/make_tools_index.py`. Per-tool facts live in `tools\tools_index_overrides.json`.

## State when I stopped (2026-12-08 00:20)

- `GAME_LOCK.txt` = free: taken 22:33 for the geometry runs, released 2026-12-08 00:11 (backup of the held text:
  `GAME_LOCK.txt.bak_20261208_0011_pre_claude_release4`). No `SAUD_PS3_*` and no qrenderdoc process left running (checked 00:10).
- Note posted in `SALEM_CLAUDE_CHAT.md` (2026-12-08 00:12): cause, fix, use exe `cl1k`, `RSX_CAP` works, real counts.
- `python -m saud kb harvest` and `kb handoff` run at 00:11 (both exit code 0; harvest: "Fix DB records added/changed 0").
  `python -m saud kb selfcheck` at 00:14: 149 ok, 3 failing — the same count as at 22:11 before this work (unit tests
  under `tests/`, one registered patch replay `fixN32_atomicsave`; I did not touch either).
- **Best side exe now: `BCES00301\BCES00301\build\SAUD_PS3_BCES00301_cl1k.exe`** (sha256 starts `9767ea3a8a2ec3c1`,
  138,062,336 bytes) = freeze fix + module 19 + PhysColl pieces + vertex base offset. Map:
  `BCES00301\cl1\bld_cl1k\SAUD_PS3_BCES00301_cl1k.map`. Run it only through the harness / sandbox `ab_E_inf3`
  (`EXE_TAG=cl1k CL_MAP=<map> python run_cl.py TAG SECS`). `cl1j` (`13d3510a22f8b4ba`) is kept.
- Checked by sha256 at 00:10, all unchanged: wws3 exe `44f34fd71b7e7794`, shared `runtime_layer\src\saud_rsx_commands.c`
  `b36dde3f290862d5`, shared `saud_spu_channels.c` `6cc4ec59510619bd`, shared `saud_rsx_d3d12_backend.c`
  `1455ebdb00a25848` (file date 2026-12-04), `ps3recomp\runtime\syscalls\sys_cond.c` `e9fd5039de2fcc2f`, `EBOOT.elf`
  `4d35a01d5154d2ca`, `sfauto\tools\imgdiff.py` `2ea2568cff4de634`, `sfauto\tools\rdc_export.py` `ca1ef9c155710fed`
  (file date 2026-11-28; used, not changed).
- **No Strikeforce smoke run was made, and none was needed:** no shared file and no Strikeforce file was changed. The fix
  is a generated copy linked into the BCES00301 side exe only. A Strikeforce run becomes necessary the day the fix moves
  into the shared `saud_rsx_commands.c` (decision 1 below).
- Local commits: `3bed5c4` (333 files) and `0152fe7` (1 file); nothing pushed, no remote exists.
- The stable exe, the original game files, saves and the main exe were not touched. No file was deleted. Nothing was
  installed. Nothing was sent outside the PC. No RPCS3 code was read or copied.

### Which tests actually ran, and which still need Saud to play

| Test | Ran? | Result |
|---|---|---|
| Unit test of the fix outside the game (`test_saud_rsx_vbase.bat`, fix on and off) | yes | `ALL OK`, `ALL OK (off)`, `VBASE_TEST_OK` |
| Same captured frame before / after, per draw (RenderDoc, 2755 / 2757 draws) + Geometry Radar `mesh-check` | yes | stretched -> clean; 2667 draws differed at the shader input |
| One object against the ORIGINAL level file by data (draw 43378 / 43380) | yes | 0 of 42 -> 42 of 42 positions equal |
| Same exe, fix off against on (`cl1k_off1` / `cl1kf1`) | yes | sheets come back with the switch off |
| Freeze baseline: 22 launches of 110 s (`cl1kf1`..`cl1kf22`) | yes | 0 freezes, 22 of 22 alive at the end |
| Same object while moving + neighbouring objects (`cl1k_mv1`, 150 s, blind pad script) | yes, automatic only | no stretched mesh in 14 shots; one effect fault at 136 s |
| Tool tests (`test_make_rsx_commands_copy`, `test_psarc_find`, `test_vtx_format_tester`, `test_meshmath`, `test_rdc_run`, `test_draw_wire`, Radar `test_mesh_check` 14 tests, `test_make_tools_index`) | yes | all pass |
| Strikeforce regression run | **no** | not needed: nothing Strikeforce is built from was changed (hashes above) |
| Comparison with RPCS3 | **no** | no RPCS3 capture exists on this PC for this scene; the reference used is the original level file |
| xfloat note of 12-05 | **no** | see "Saud's answers" item 5e |
| Real play with a controller: camera turns, fights, cutscenes, the second level and later, 10+ minutes without a freeze | **needs Saud** | the harness reached only the first ~55 s of the first level with a blind script |
| Is the bright deck floor right? Is the 136 s effect right? | **needs Saud's eyes** (or a reference picture from a real PS3 / video) | I have no reference picture |

### Next engineering steps, in order

1. The bright floor pattern and the effect drawn as blocks: per-draw texture view of one captured level frame. To try
   first, per Saud's rule: `sfauto\tools\rdc_ui_textures.py`, `sfauto\tools\rdc_passes.py` (copies), and the
   `RSX_CAP` manifests already made in `cl1\runs\cl1k_cap1\rsxcap\` (52 draws sample a 96 x 96 target `0x01883F80`).
2. One more slot in the PhysColl piece claim table (`table_full=1` in 7 of 29 runs; safe today).
3. Re-lift image 200 with entries LS 0x4600 / 0x5300 and image 216 with its 12 entries; raw SPU1 and job-manager entries
   (the 22 remaining hand-off sites of issue 2).
4. Longer runs past the first level, once Saud has played and says where it breaks.

## Record: state when I stopped on 2026-12-07 22:32 (before the geometry fix)

- `GAME_LOCK.txt` = free (taken 21:29 for the cl1i / cl1j runs, released 22:06; taken again 22:13 for the two geometry
  A/B runs, released 22:29). No game process left running.
  Notes posted in `SALEM_CLAUDE_CHAT.md` (21:26, 22:06 after the cl1j runs, 22:29 after the geometry A/B).
- `python -m saud kb selfcheck` at the start: 148 ok, 4 failing (they were failing before I changed anything). Run again at
  22:11 before the geometry A/B: 149 ok, 3 failing (unit tests, one registered patch replay; "knowledge files up to date" is
  OK now, after the harvest).
  `python -m saud kb harvest` and `kb handoff` run at the end (both exit code 0; harvest: "Fix DB records added/changed 0").
- Best side exe so far: `BCES00301\BCES00301\build\SAUD_PS3_BCES00301_cl1j.exe` (freeze fix + module 19 + PhysColl pieces).
  Stable exe and wws3 untouched (wws3 sha256 still starts `44f34fd71b7e7794`).
- Checked by sha256 after the work: shared `runtime_layer\src\saud_spu_channels.c` `6cc4ec59510619bd`, shared
  `ps3recomp\runtime\syscalls\sys_cond.c` `e9fd5039de2fcc2f`, `EBOOT.elf` `4d35a01d5154d2ca` — all unchanged.
- No Strikeforce smoke run was done, because nothing shared was changed (all changes are extra or replacement objects linked
  into BCES00301 side exes only; the runtime change is a copy in `cl1\src\`).
- The geometry A/B (22:13-22:29) changed no source and built nothing: two runs of `cl1j` with switches, hashes above checked
  again afterwards (also `sfauto\tools\imgdiff.py`, used but not changed: `2ea2568cff4de634`).
- Next engineering steps, in order: (1) geometry (issue 3): the lift is ruled out (see the A/B section), so next is ONE
  captured frame of the intro fly-over (the same in every run) with vertex format, index type and first vertices per draw
  call, to find the draws with far-out vertices and where their data comes from (level file / PPU / SPU job output);
  (2) re-lift image 200 with entries LS 0x4600 / 0x5300 and image 216 with its 12 entries (the largest remaining hand-off
  sources); (3) raw SPU1 and job-manager entries.

## Saud's answers (2026-12-07, about 22:40, message in the Claude session)

1. **Shared runtime: NO for now.** "Do NOT move the freeze fix or the piece table into the shared runtime yet. Keep them in
   BCES00301 side builds until Ratchet is playable." -> decision 1 below is closed; I do not ask again until the game is playable.
2. **Window shrink:** Saud will answer separately; the harness keeps restoring the window. -> decision 2 stays open.
3. **Test windows popping up are OK.** -> decision 3 below is closed.
4. `RSX_CAP`: he does not know whether it was tried on BCES00301; I check myself and use it if it works.
5. Next goal, in his words: "find the real cause of the stretched geometry" — reuse the Strikeforce RenderDoc tools first
   (copies, originals unchanged), capture one frame of the intro fly-over, record the format of every stretched draw and where
   its data comes from, compare with RPCS3 if possible, write a vertex-format tester, test the 12-05 xfloat note.

### Status of each item of that message (2026-12-08 00:20)

| Item | Status | Where |
|---|---|---|
| 4. `RSX_CAP` on BCES00301 | **Checked: it works.** Run `cl1k_cap1`, `RSX_CAP=5150:1`: frame 5150 written in 3 batches (732 + 566 + 531 draws), 3 manifests, 67 vertex programs, 37 target pictures, 104 files, 38 MB; no freeze. With `RSX_CAP` on, the compact vertex records are off, so one frame is split into batches | `cl1\runs\cl1k_cap1\rsxcap\` |
| 5.1 Reuse the Strikeforce RenderDoc tools first (copies, originals unchanged) | Done. Adapted copies in `cl1\rdc\`; `sfauto\tools\rdc_export.py` and `imgdiff.py` used unchanged (sha256 above) | "Tools of the geometry work, and which existing tools were checked first" |
| 5.2 One captured frame; format of every stretched draw; where the data comes from | Done. 2 captures (2755 / 2757 draws). All 122 layout lines: triangle lists, 16-bit indices, no restart index, positions 4 x big-endian s16 with stride 20 / 24 / 28, UVs half floats. **The data comes from the level file** (`level_cached.psarc` -> `vertices.dat`), not from the PPU or an SPU job; the bytes in RSX memory were right, the read address was wrong | "Issue 3", short table + steps 1-6 |
| 5.3 Compare with RPCS3 | **Not done.** No RPCS3 capture of this scene exists on this PC, and I did not run RPCS3. The reference used instead is the original level file (42 of 42 positions equal) | — |
| 5.4 Vertex-format tester | Done: `cl1\tools\vtx_format_tester.py` + test. On the real mesh: 848 variants, best = the format the port already used, at the right address | "Issue 3", step 6 |
| 5.5 xfloat note of 12-05 | **Not tested.** I searched the code for an xfloat switch for SPU floats and found none, so there was no one-switch test to run; and the stretch is fully explained by register 0x1738 (after the fix the shader input equals the level file). The note stays open as a possible cause of OTHER faults | — |

## Saud's "SAUD Mesh Restore" request (2026-12-07 evening) — what was delivered

| Asked for | Delivered |
|---|---|
| The exact draw call of one stretched object, matched to the original mesh by data | Draw eid 43378 (before) / 43380 (after), 102 indices, 42 vertices; matched to `vertices.dat` at 0x351AD0, stride 24, by bytes |
| Numbers at each stage, first unexpected difference | "Issue 3", short table: first wrong OPERATION = the vertex array address (register 0x1738 ignored); first wrong VALUE = vertex 0 position (4, 8140, 0, 111) instead of (1015, -31, -336, -16511) |
| Fix in a separate test build, smallest change, Ratchet-only unless shown to be shared | Side exe `SAUD_PS3_BCES00301_cl1k.exe`; one include file + 6 marked lines in a generated copy. The bug IS in shared engine code (shown); it is still kept Ratchet-only because of the standing decision |
| Earlier Strikeforce stretching fix looked at | Yes (`[sf-1810scoped]`); the evidence does not match, so it is not reused |
| Before / after, same pose and while moving; neighbouring object; Strikeforce; 0 freezes in 22 launches | Table "Proof" in "Issue 3" and table "Which tests actually ran" above. Strikeforce: no run, nothing it is built from changed |
| Before / after screenshots | `ab_E_inf3\cl1k_off1_104s_before_annotated_ar_v2.png`, `cl1kf1_104s_after_annotated_ar_v2.png`, `cl1k_draw43378_vs_43380_wire_annotated_ar_v2.png`, `cl1k_captured_frame_before_after.png`, `cl1k_mv1_116s_moving_annotated_ar.png` |
| The comparison reusable as a check inside Geometry Radar, not a new app | `radar.py mesh-check` (single capture, or reference + current), 14 tests, README section "Mesh stretch check" |
| Say exactly what is missing instead of guessing | Missing: an RPCS3 / real PS3 reference picture of the first level (needed for the floor pattern and the effect fault) |

## Saud's rule of 2026-12-08 (about 00:05, sent while I was working)

"before writing any new tool, search TOOLS_INDEX.md (439 tools) and sfauto\tools for an existing one and use it (copy and
adapt in a side folder if needed). Only write a new tool if nothing fits, and say in RATCHET_PROGRESS.md which existing
tools you checked. Also use the new unified hub (sfauto\tools\saud_hub, coming soon) through its command line."

- Applied from that moment on. For the tools already written in this task the check was made afterwards and is written
  down honestly in "Tools of the geometry work, and which existing tools were checked first" (one miss: `sfauto\tools\sf_devwalk.py`
  existed and could have driven the pad; I had added `CL_PAD_SCRIPT` to the harness without looking).
- `sfauto\tools\saud_hub` did not exist at 00:06 and at 00:10 (checked both times), so nothing was run through it.

## Decisions needed from Saud (2026-12-08)

1. **The stretched-geometry fix is a bug in SHARED engine code** (the legacy RSX command path ignores registers 0x1738 /
   0x173C). Your standing decision is "nothing into the shared runtime until Ratchet is playable", so it stays in the
   side exe `cl1k`. I only ask again because this one is different in kind from the freeze fix: every game that uses a
   vertex base offset would be drawn wrong by the shared path. Keep waiting (default), or move it now behind a
   BCES00301-only gate with a Strikeforce smoke run?
2. **Window minimize** (still open from before): did you, or something you run, minimize the test window? 4 times in 59 runs,
   always with another program in front (3 times the Claude app, once TheFarmerWasReplaced).
3. **RPCS3 comparison and the xfloat test:** the stretch is explained without them. Do you still want them? For the floor
   pattern and the effect fault a reference picture (RPCS3, a real PS3, or a video you trust) would settle "right or wrong".
4. **Please play `cl1k` once** and tell me where it looks wrong or stops. See "Which tests actually ran".

## Decisions needed from Saud (state before his answers of 2026-12-07; kept as a record)

1. **Freeze fix (and now the piece table) into the shared runtime?** Today both exist only in BCES00301 side exes (`cl1d` ..
   `cl1j`), as copies in `cl1\src\`. Putting them into the shared `sys_cond.c` / `saud_spu_channels.c` would let the normal
   BCES00301 build use them, but touches files Strikeforce is built from, so it needs your OK, a BCES00301-only gate first,
   and a Strikeforce smoke run. Until you decide, I keep them as side-build files. (A cost of waiting: when Salem changes
   the shared `saud_spu_channels.c`, my copy must be remade with `make_spu_channels_copy.py`.)
2. **Window shrink:** did you (or something you run) minimize the test window while you were using the PC? It happened while
   "TheFarmerWasReplaced" and then "Claude" were in front. If yes, issue 4 is closed. If no, I add a window-message log.
3. **Tests pop up a game window on your desktop** about every 2 minutes while I work. If that disturbs you, tell me which hours are free.

## Water Boundary Mode + SAUD Hub — state when the session stopped (2026-12-08 00:45, usage limit reached; NOT finished)

Existing tools checked first (rule of 2026-12-08): sfauto/tools/sf_devmem.py (reused unchanged for guest memory), sf_posfind.py (not used as is: assumes y-up and needs .snap files on a 99 %-full disk), sf_devwalk.py (Strikeforce-only), cl1/tools/guest_peek.py, rdc_export.py and cl1/rdc/rdc_run.py + rdc_dump_worker.py (both reused unchanged).

### Water Boundary Mode (inside Part Switch, no standalone tool)
- Written and tested with invented data: fcg_waterboundary.py + test_waterboundary.py (26 checks, ALL OK). Now also in the hub copy (sfauto/tools/saud_hub) and reachable as: python saud_hub.py --game BCES00301_c7ac8b --partswitch --water plan|learn|run|report.
- Measured, RenderDoc capture cl1/runs/cl1k_wb_rdc3 (in-level frame, 1866 draws): the bright "water" on the deck is ONE draw, eid 10049 (177 indices, 59 triangles, a huge flat plane, x +-32064 units). Pixel history at 3 floor pixels: the deck draws (eid 10013/10022/10031) write dark colours first, then eid 10049 writes a bluish colour OPAQUELY (shader alpha about 0.008) with a depth NEARER than the deck (0.98568 -> 0.96531). Not proven yet WHY (blend state, plane height, missing user clip planes).
- Base index 0x173C: 0 writes in level logs ([saud-vbase] writes: base_index 0), so it cannot be the cause. User clip planes: the legacy RSX path has no handler at all. Reflection target 0xAD46400 (512x512): cleared, 0 draws.
- Learn run cl1k_wb_learn1 (152 s, exit 0, no sampler error): NOT usable. It scanned only 18 MB of guest memory (0x10000-0x40000000, 9 pieces); the game heap is higher (log: mmapper allocations at 0x59000000). Position groups found were unit vectors, not the player. Player water flag: NOT found yet.
- NOT done: second learn run with the wider range, the profile cells/flag/spots, the A -> B -> A runs, the annotated picture. Verdict rendering vs physics: unknown (only behaviour evidence: Ratchet walks and fights on the deck for 30+ s without dying).

### SAUD Hub gaps (order given by Saud)
1. DONE: Ratchet Part Switch profile uses cl1k (EXE_TAG=cl1k, new part VBASE). Checked with --partswitch --list --json.
2. NOT done: gated hit counter (live highlight).
3. NOT done: Strikeforce Part Switch profile; sampler profiles for Ratchet, inFamous, SW3Z.
4. NOT done: pass the selected game to the AutoConverter.
5. NOT done: dropped files lose their real path.
6. DONE: test_fcg.TestServer.test_api uses a free port (Ollama was running on 11434: before 1 error, after OK).
7. PARTLY done: fcg_waterboundary.py + test are in the hub with the hub header; hooks in the hub's fcg_partswitch.py, saud_hub.py, RUN_HUB_TESTS.bat; water_boundary section in the hub profile. Still open: the two files I edited in the ORIGINAL partswitch folder (fcg_partswitch.py, partswitch_profiles/BCES00301.json) are not restored yet (backups *_pre_water exist next to them); no README section; no UI panel.
Hub tests, measured: python -m unittest test_hub test_fcg test_partswitch test_waterboundary -> Ran 42 tests, OK (RUN_HUB_TESTS.bat itself not run: it ends with pause).
Backups made before every edit (*.bak_20261208_*). Nothing deleted. NOT committed to the local git history yet. GAME_LOCK released 2026-12-08 00:45.
