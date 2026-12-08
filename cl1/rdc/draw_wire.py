#!/usr/bin/env python3
# Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
# SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
"""draw_wire.py -- wireframe pictures of single draws, from the dumps of rdc_dump_worker.py.

  python draw_wire.py OUT.png "LABEL=draw_A.json" ["LABEL=draw_B.json" ...] [--attr ATTR0] [--cell 360x264] [--gap 0]

Why: to show ONE object before and after a fix as the numbers say it is, without the rest of the frame.
One row per dump, four panels per row:
  1. shader INPUT, top view    (x to the right, z down)   of attribute --attr (default ATTR0 = position)
  2. shader INPUT, front view  (x to the right, y up)
  3. shader OUTPUT on screen   (grey frame = the viewport of the draw; same scale in every row)
  4. shader OUTPUT, zoomed     (fitted to the draw's own screen bounds)
Under each panel: the number range it shows. Panels 1, 2 and 4 are fitted per row, so read their ranges.
Triangles with a corner at w <= 0 cannot be projected corner by corner; they are left out of panels 3 and 4
and counted in the row title.
--gap N leaves N empty pixels under every row (room for labels added later by annotate_shot.ps1).
Read-only for the dumps. OUT is a new file: the tool refuses to write over an existing file.
Needs Pillow (already installed). Own code (Claude, 2026-12-07). Test: test_draw_wire.py
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw

TITLE_H = 18
NOTE_H = 16
PAD = 6
BG = (20, 20, 20)
PANEL = (36, 36, 36)
FRAME = (120, 120, 120)
LINE = (255, 220, 60)
TEXT = (235, 235, 235)


def parse_cell(text):
    w, h = text.lower().split("x")
    w, h = int(w), int(h)
    if w < 64 or h < 64:
        raise ValueError("cell too small: %s" % text)
    return w, h


def load_dump(path, attr):
    """(points, screen, indices, viewport, skipped) of one dump.
    points = input attribute per vertex number; screen = (px, py) per vertex number or None when w <= 0."""
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)
    vp = d["state"]["viewport"][:4]
    points, screen = {}, {}
    for v in d["vertices"]:
        if attr not in v:
            raise ValueError("%s: vertex %s has no %s" % (path, v.get("index"), attr))
        points[v["index"]] = v[attr]
        p = v.get("post_xyzw")
        if p and p[3] > 0.0:
            screen[v["index"]] = (vp[0] + (p[0] / p[3] + 1.0) * vp[2] * 0.5, vp[1] + (1.0 - p[1] / p[3]) * vp[3] * 0.5)
        else:
            screen[v["index"]] = None
    idx = d["indices"]
    tris = [tuple(idx[i:i + 3]) for i in range(0, len(idx) - 2, 3)]
    tris = [t for t in tris if all(i in points for i in t)]
    skipped = sum(1 for t in tris if any(screen[i] is None for i in t))
    return points, screen, tris, vp, skipped


def fit(lo_x, hi_x, lo_y, hi_y, w, h):
    """A function mapping (x, y) of the given range into a w x h box, keeping the aspect, with a small margin."""
    sx = (hi_x - lo_x) or 1.0
    sy = (hi_y - lo_y) or 1.0
    s = min((w - 2 * PAD) / sx, (h - 2 * PAD) / sy)
    ox = (w - s * sx) * 0.5
    oy = (h - s * sy) * 0.5
    return lambda x, y: (ox + (x - lo_x) * s, oy + (y - lo_y) * s)


def draw_tris(dr, x0, y0, pts2, tris, to_box):
    n = 0
    for t in tris:
        if any(pts2.get(i) is None for i in t):
            continue
        c = [to_box(*pts2[i]) for i in t]
        c = [(x0 + a, y0 + b) for a, b in c]
        dr.line([c[0], c[1], c[2], c[0]], fill=LINE, width=1)
        n += 1
    return n


def rng(vals):
    return "%.6g..%.6g" % (min(vals), max(vals)) if vals else "-"


def render(rows, attr, cell, gap=0):
    """rows = [(label, path)] -> PIL image.  gap = empty pixels under every row."""
    cw, ch = cell
    row_h = TITLE_H + ch + NOTE_H + PAD + gap
    img = Image.new("RGB", (4 * (cw + PAD) + PAD, len(rows) * row_h + PAD), BG)
    dr = ImageDraw.Draw(img)
    for r, (label, path) in enumerate(rows):
        points, screen, tris, vp, skipped = load_dump(path, attr)
        used = sorted({i for t in tris for i in t})
        xs = [points[i][0] for i in used]
        ys = [points[i][1] for i in used]
        zs = [points[i][2] for i in used]
        y0 = PAD + r * row_h
        dr.text((PAD, y0), "%s: %d triangles, %d vertices%s" % (
            label, len(tris), len(used), (", %d not projectable (w<=0)" % skipped) if skipped else ""), fill=TEXT)
        py = y0 + TITLE_H
        vis = [screen[i] for i in used if screen[i] is not None]
        panels = [
            ("input %s top: x %s  z %s" % (attr, rng(xs), rng(zs)),
             {i: (points[i][0], points[i][2]) for i in used},
             fit(min(xs), max(xs), min(zs), max(zs), cw, ch) if used else None, False),
            ("input %s front: x %s  y %s" % (attr, rng(xs), rng(ys)),
             {i: (points[i][0], -points[i][1]) for i in used},
             fit(min(xs), max(xs), -max(ys), -min(ys), cw, ch) if used else None, False),
            ("screen: viewport %dx%d" % (vp[2], vp[3]), screen,
             fit(vp[0], vp[0] + vp[2], vp[1], vp[1] + vp[3], cw, ch), True),
            ("screen zoom: x %s  y %s px" % (rng([p[0] for p in vis]), rng([p[1] for p in vis])), screen,
             fit(min(p[0] for p in vis), max(p[0] for p in vis), min(p[1] for p in vis), max(p[1] for p in vis),
                 cw, ch) if vis else None, False),
        ]
        for k, (note, pts2, to_box, frame) in enumerate(panels):
            px = PAD + k * (cw + PAD)
            dr.rectangle([px, py, px + cw - 1, py + ch - 1], fill=PANEL)
            if to_box is not None:
                if frame:
                    a = to_box(vp[0], vp[1])
                    b = to_box(vp[0] + vp[2], vp[1] + vp[3])
                    dr.rectangle([px + a[0], py + a[1], px + b[0], py + b[1]], outline=FRAME)
                draw_tris(dr, px, py, pts2, tris, to_box)
            dr.text((px, py + ch + 1), note, fill=TEXT)
    return img


def main(argv=None):
    ap = argparse.ArgumentParser(description="wireframe pictures of single draws from rdc_dump_worker.py dumps")
    ap.add_argument("out")
    ap.add_argument("items", nargs="+", help="LABEL=draw_EID.json")
    ap.add_argument("--attr", default="ATTR0")
    ap.add_argument("--cell", default="360x264")
    ap.add_argument("--gap", type=int, default=0)
    a = ap.parse_args(argv)
    try:
        cell = parse_cell(a.cell)
        rows = []
        for it in a.items:
            if "=" not in it or it.startswith("="):
                raise ValueError("not LABEL=PATH: %r" % it)
            label, path = it.split("=", 1)
            if not os.path.isfile(path):
                raise ValueError("dump not found: %s" % path)
            rows.append((label, path))
        if os.path.exists(a.out):
            raise ValueError("refusing to write over an existing file: %s" % a.out)
        if a.gap < 0:
            raise ValueError("gap must be 0 or more")
        img = render(rows, a.attr, cell, a.gap)
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        print("error:", exc)
        return 2
    img.save(a.out)
    print("wrote %s (%dx%d, %d rows)" % (a.out, img.width, img.height, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
