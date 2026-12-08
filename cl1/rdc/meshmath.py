# Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
# SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
"""meshmath.py -- pure-Python mesh measurements for BCES00301 geometry work.

No RenderDoc, no numpy.  Imported by the qrenderdoc workers in this folder (rdc_scan_worker.py,
rdc_dump_worker.py), by the vertex-format tester and by the Geometry Radar stretch check, so that all of
them measure "stretched" with the same numbers.

A triangle list is `points` (list of tuples) plus `indices` (flat list, 3 per triangle).

Measures:
  edge_stats(points, indices)        object-space edges: max, median, ratio max/median, bounding box,
                                     and how many triangles have an edge longer than `long_factor` x median.
  clip_stats(xyzw, indices, vp)      D3D clip-space positions -> screen pixels: visible triangles, bounds,
                                     longest edge, covered area, triangles longer than `long_px`.
  decode_le(buf, off, kind, count)   one host (little-endian) vertex attribute as floats.
"""
import math
import struct


def median(values):
    """Median of a list (0.0 for an empty list).  Sorts a copy."""
    if not values:
        return 0.0
    s = sorted(values)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def _dist(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(min(len(a), len(b), 3))))


def edge_stats(points, indices, long_factor=8.0):
    """Edge lengths of a triangle list in the space `points` are given in (first 3 components used).

    Returns a dict:
      tris            triangles looked at
      degenerate      triangles with two equal corners (zero-length edge)
      bad_index       triangles that name a vertex outside `points`
      nonfinite       triangles with a NaN/Inf corner
      max_edge, median_edge   over the longest edge of each good triangle
      edge_ratio      max_edge / median_edge (0 when there is no good triangle)
      long_tris       good triangles whose longest edge is > long_factor x median_edge
      long_tri_ids    the first 16 of them (triangle numbers)
      bbox            [[minx,maxx],[miny,maxy],[minz,maxz]] of the vertices actually used
    """
    n = len(points)
    longest = []
    ids = []
    degenerate = bad = nonfinite = 0
    used = set()
    for t in range(len(indices) // 3):
        i0, i1, i2 = indices[3 * t], indices[3 * t + 1], indices[3 * t + 2]
        if not (0 <= i0 < n and 0 <= i1 < n and 0 <= i2 < n):
            bad += 1
            continue
        p0, p1, p2 = points[i0], points[i1], points[i2]
        if not all(math.isfinite(v) for p in (p0, p1, p2) for v in p[:3]):
            nonfinite += 1
            continue
        used.update((i0, i1, i2))
        e = (_dist(p0, p1), _dist(p1, p2), _dist(p2, p0))
        if min(e) == 0.0:
            degenerate += 1
            continue
        longest.append(max(e))
        ids.append(t)
    med = median(longest)
    mx = max(longest) if longest else 0.0
    long_ids = [ids[k] for k, v in enumerate(longest) if med > 0.0 and v > long_factor * med]
    bbox = None
    if used:
        dims = min(3, min(len(points[i]) for i in used))
        bbox = [[min(points[i][d] for i in used), max(points[i][d] for i in used)] for d in range(dims)]
    return dict(tris=len(indices) // 3, degenerate=degenerate, bad_index=bad, nonfinite=nonfinite,
                max_edge=mx, median_edge=med, edge_ratio=(mx / med if med > 0.0 else 0.0),
                long_tris=len(long_ids), long_tri_ids=long_ids[:16], bbox=bbox)


_PLANES = (
    lambda x, y, z, w: x + w, lambda x, y, z, w: w - x,
    lambda x, y, z, w: y + w, lambda x, y, z, w: w - y,
    lambda x, y, z, w: z, lambda x, y, z, w: w - z,
)


def clip_stats(xyzw, indices, vp, long_px=None):
    """Screen-space measures of a triangle list given as D3D clip-space positions.

    vp = (x, y, width, height) in pixels.  long_px defaults to a quarter of the viewport width.
    Returns a dict:
      tris, bad_index, nonfinite
      clipped_out     triangles fully outside one clip plane (never drawn)
      near_cross      triangles with a corner at w <= 0 that are not clipped out (drawn, but they cannot be
                      projected corner by corner, so they are counted and left out of the pixel measures)
      visible         the rest
      max_edge_px, median_edge_px, scr_edge_ratio   over the longest screen edge of each visible triangle
      long_tris       visible triangles with a screen edge > long_px
      long_tri_ids    first 16 of them
      area_px         sum of |screen area| of the visible triangles (unclipped; can exceed the viewport)
      long_area_px    the same sum over the long triangles only
      bounds_px       [[minx,maxx],[miny,maxy]] of the visible triangles
      w_range, z_over_w_range   over corners of visible triangles
    """
    vx, vy, vw, vh = vp
    if long_px is None:
        long_px = 0.25 * vw
    n = len(xyzw)
    bad = nonfinite = clipped = near = 0
    longest = []
    ids = []
    areas = []
    xs = []
    ys = []
    ws = []
    zs = []
    for t in range(len(indices) // 3):
        i0, i1, i2 = indices[3 * t], indices[3 * t + 1], indices[3 * t + 2]
        if not (0 <= i0 < n and 0 <= i1 < n and 0 <= i2 < n):
            bad += 1
            continue
        pts = (xyzw[i0], xyzw[i1], xyzw[i2])
        if not all(math.isfinite(v) for p in pts for v in p[:4]):
            nonfinite += 1
            continue
        if any(all(fn(*p[:4]) < 0 for p in pts) for fn in _PLANES):
            clipped += 1
            continue
        if any(p[3] <= 0.0 for p in pts):
            near += 1
            continue
        scr = []
        for x, y, z, w in (p[:4] for p in pts):
            scr.append((vx + (x / w + 1.0) * vw * 0.5, vy + (1.0 - y / w) * vh * 0.5))
            ws.append(w)
            zs.append(z / w)
        a, b, c = scr
        e = max(_dist(a, b), _dist(b, c), _dist(c, a))
        area = abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) * 0.5
        longest.append(e)
        areas.append(area)
        ids.append(t)
        xs.extend(p[0] for p in scr)
        ys.extend(p[1] for p in scr)
    med = median(longest)
    mx = max(longest) if longest else 0.0
    long_k = [k for k, v in enumerate(longest) if v > long_px]
    return dict(tris=len(indices) // 3, bad_index=bad, nonfinite=nonfinite, clipped_out=clipped,
                near_cross=near, visible=len(longest), max_edge_px=mx, median_edge_px=med,
                scr_edge_ratio=(mx / med if med > 0.0 else 0.0), long_tris=len(long_k),
                long_tri_ids=[ids[k] for k in long_k[:16]], area_px=sum(areas),
                long_area_px=sum(areas[k] for k in long_k),
                bounds_px=([[min(xs), max(xs)], [min(ys), max(ys)]] if xs else None),
                w_range=([min(ws), max(ws)] if ws else None),
                z_over_w_range=([min(zs), max(zs)] if zs else None))


# host (little-endian) attribute kinds -> (struct code, bytes, scale)
_KINDS = {
    "f32": ("f", 4, None), "f16": ("e", 2, None),
    "u8": ("B", 1, None), "u8n": ("B", 1, 1.0 / 255.0),
    "s8": ("b", 1, None), "s8n": ("b", 1, 1.0 / 127.0),
    "u16": ("H", 2, None), "u16n": ("H", 2, 1.0 / 65535.0),
    "s16": ("h", 2, None), "s16n": ("h", 2, 1.0 / 32767.0),
    "u32": ("I", 4, None), "s32": ("i", 4, None),
}


def kind_size(kind):
    """Bytes of one component of a host attribute kind."""
    return _KINDS[kind][1]


def decode_le(buf, off, kind, count):
    """Decode `count` little-endian components of `kind` at byte `off` of `buf` as a tuple of floats.
    Returns None when the bytes are not all inside `buf`."""
    code, size, scale = _KINDS[kind]
    if off < 0 or off + size * count > len(buf):
        return None
    vals = struct.unpack_from("<%d%s" % (count, code), buf, off)
    if scale is None:
        return tuple(float(v) for v in vals)
    return tuple(max(-1.0, v * scale) for v in vals)
