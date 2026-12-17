<!-- Copyright (C) 2026 Saud Alsuwaileh (alswylhswd305-pixel)
     SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial -->
# Roadmap to 60 FPS — Ratchet & Clank: Quest for Booty (BCES00301)

[← Back to README](README.md)

## Showcase video

[![Watch 4K Showcase Video (60s — English Voiceover & Arabic Subtitles)](docs/showcase_thumb.jpg)](https://alswylhswd305-pixel.github.io/ratchet-quest-for-booty/)

**[▶ Watch the 60s 4K Showcase Video in your browser](https://alswylhswd305-pixel.github.io/ratchet-quest-for-booty/)** — plays directly in the browser, no download · English voiceover + Arabic subtitles, 60 s

[Download the MP4 (GitHub Release)](https://github.com/alswylhswd305-pixel/ratchet-quest-for-booty/releases/download/pass1.5b-showcase-20261217/ratchet_qfb_showcase_20261217.mp4) · [Release page](https://github.com/alswylhswd305-pixel/ratchet-quest-for-booty/releases/tag/pass1.5b-showcase-20261217)

> **No copyrighted game files or assets are included — you must provide your own legally owned copy of the game.**

## Verified status — Pass 1.5b (2026-12-17)

- Native Windows Direct3D 12 build of *Ratchet & Clank: Quest for Booty* (`BCES00301`) made by static
  recompilation — **no emulator**.
- Function verification: **24,299 / 25,082 functions verified (96.88%)**.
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

## Frame profiler breakdown (Pass 1.5b, about 31.1 ms per frame on the ship deck)

| Part of the frame | Time per frame |
|---|---|
| `draw_record` (recording draw commands) | **16.1 ms** |
| `rsx_rf` (render step) | **9.0 ms** (includes 2.06 ms of fragment-shader work repeated every frame, 0.26 ms present, 0.1 ms GPU wait) |
| Vertex shaders | **0.7 ms** |
| FIFO / PPU / SPU and waits (everything else) | **~5.3 ms** |
| GPU busy time | **4.8 ms** |

**Takeaway:** one render thread accounts for about 26 of the 31 ms per frame, while the GPU is idle
most of the frame. The next speed-ups target that thread.

## Next steps toward 60 FPS (clean-room roadmap)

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

## Contributing and ownership

Anyone interested in D3D12, RSX, SPU, reverse engineering, or testing is warmly welcome to contribute
and use the game recompilation scripts and specs. Note: the core SAUD tools are maintained by
**Saud Alsuwaileh** — please keep attribution and follow the repository's license if you reuse them.

All work is clean-room engineering — no GPL or RPCS3 code is copied.
