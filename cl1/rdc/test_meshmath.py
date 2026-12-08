# Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
# SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
"""Test of meshmath.py (pure Python; no capture, no game file, nothing written)."""
import math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshmath as m


def near(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def main():
    assert m.median([]) == 0.0 and m.median([3.0]) == 3.0 and m.median([4.0, 1.0, 3.0]) == 3.0
    assert m.median([4.0, 1.0, 3.0, 2.0]) == 2.5
    src = [5.0, 1.0]; m.median(src); assert src == [5.0, 1.0]                     # sorts a copy

    # --- edge_stats: 10 unit right triangles in a strip + one triangle with a far corner
    pts = []
    idx = []
    for i in range(10):
        b = len(pts)
        pts += [(i, 0.0, 0.0), (i + 1.0, 0.0, 0.0), (i, 1.0, 0.0)]
        idx += [b, b + 1, b + 2]
    r = m.edge_stats(pts, idx)
    assert (r["tris"], r["degenerate"], r["bad_index"], r["nonfinite"], r["long_tris"]) == (10, 0, 0, 0, 0)
    assert near(r["max_edge"], math.sqrt(2.0)) and near(r["median_edge"], math.sqrt(2.0)) and near(r["edge_ratio"], 1.0)
    assert r["bbox"] == [[0.0, 10.0], [0.0, 1.0], [0.0, 0.0]]
    b = len(pts); pts += [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 500.0)]; idx += [b, b + 1, b + 2]
    r = m.edge_stats(pts, idx)
    assert r["long_tris"] == 1 and r["long_tri_ids"] == [10] and r["bbox"][2] == [0.0, 500.0]
    assert near(r["edge_ratio"], math.sqrt(500.0 ** 2 + 1.0) / math.sqrt(2.0))
    assert m.edge_stats(pts, idx, long_factor=1000.0)["long_tris"] == 0
    # degenerate, bad index, non-finite are counted and kept out of the edge numbers
    pts2 = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (float("nan"), 0.0, 0.0), (9.0, 9.0, 9.0)]
    r = m.edge_stats(pts2, [0, 1, 2, 0, 0, 1, 0, 1, 7, 0, 1, 3])
    assert (r["tris"], r["degenerate"], r["bad_index"], r["nonfinite"]) == (4, 1, 1, 1)
    assert near(r["max_edge"], math.sqrt(2.0)) and r["bbox"] == [[0.0, 1.0], [0.0, 1.0], [0.0, 0.0]]   # vertex 4 unused
    r = m.edge_stats([], [])
    assert r["tris"] == 0 and r["bbox"] is None and r["edge_ratio"] == 0.0
    # 4-component points: only x, y, z count
    assert near(m.edge_stats([(0, 0, 0, 5), (3, 0, 0, 99), (0, 4, 0, -7)], [0, 1, 2])["max_edge"], 5.0)

    # --- clip_stats: viewport 800x600; D3D clip space, y up in clip = up on screen
    vp = (0, 0, 800, 600)
    tri = [(-0.5, -0.5, 0.5, 1.0), (0.5, -0.5, 0.5, 1.0), (-0.5, 0.5, 0.5, 1.0)]
    r = m.clip_stats(tri, [0, 1, 2], vp)
    assert (r["visible"], r["clipped_out"], r["near_cross"], r["long_tris"]) == (1, 0, 0, 1)
    assert r["bounds_px"] == [[200.0, 600.0], [150.0, 450.0]], r["bounds_px"]
    assert near(r["max_edge_px"], 500.0) and near(r["area_px"], 0.5 * 400.0 * 300.0) and near(r["long_area_px"], r["area_px"])
    assert r["w_range"] == [1.0, 1.0] and r["z_over_w_range"] == [0.5, 0.5]
    assert m.clip_stats(tri, [0, 1, 2], vp, long_px=501.0)["long_tris"] == 0
    # perspective divide: the same triangle at w = 2 is half as large on screen
    r2 = m.clip_stats([(x, y, z, 2.0) for x, y, z, _w in tri], [0, 1, 2], vp)
    assert near(r2["max_edge_px"], 250.0) and near(r2["area_px"], r["area_px"] / 4.0)
    # viewport offset moves the bounds
    assert m.clip_stats(tri, [0, 1, 2], (10, 20, 800, 600))["bounds_px"] == [[210.0, 610.0], [170.0, 470.0]]
    # fully left of the screen -> clipped_out; one corner behind the camera -> near_cross; both leave the pixel numbers alone
    left = [(-3.0, 0.0, 0.5, 1.0), (-2.0, 0.0, 0.5, 1.0), (-2.5, 0.5, 0.5, 1.0)]
    behind = [(0.0, 0.0, 0.5, 1.0), (0.5, 0.0, 0.5, 1.0), (0.0, 0.5, -0.5, -1.0)]
    r = m.clip_stats(tri + left + behind, [0, 1, 2, 3, 4, 5, 6, 7, 8, 0, 1, 99], vp)
    assert (r["tris"], r["visible"], r["clipped_out"], r["near_cross"], r["bad_index"]) == (4, 1, 1, 1, 1)
    assert r["bounds_px"] == [[200.0, 600.0], [150.0, 450.0]]
    r = m.clip_stats([(float("inf"), 0, 0, 1)] * 3, [0, 1, 2], vp)
    assert r["nonfinite"] == 1 and r["visible"] == 0 and r["bounds_px"] is None and r["scr_edge_ratio"] == 0.0

    # --- decode_le
    buf = struct.pack("<4f", 1.0, -2.5, 3.0, 4.0) + struct.pack("<2e", 0.5, 0.8359375) + bytes([0, 255, 128]) + struct.pack("<h", -32768)
    assert m.decode_le(buf, 0, "f32", 4) == (1.0, -2.5, 3.0, 4.0)
    assert m.decode_le(buf, 16, "f16", 2) == (0.5, 0.8359375)
    assert m.decode_le(buf, 20, "u8", 3) == (0.0, 255.0, 128.0)
    u = m.decode_le(buf, 20, "u8n", 3); assert u[0] == 0.0 and u[1] == 1.0 and near(u[2], 128.0 / 255.0)
    assert m.decode_le(buf, 23, "s16n", 1) == (-1.0,)                             # -32768 is clamped to -1
    assert m.decode_le(buf, 23, "s16", 1) == (-32768.0,)
    assert m.decode_le(buf, len(buf) - 1, "s16", 1) is None and m.decode_le(buf, -1, "u8", 1) is None
    assert m.kind_size("f32") == 4 and m.kind_size("f16") == 2 and m.kind_size("u8n") == 1
    print("ALL OK")


if __name__ == "__main__":
    main()
