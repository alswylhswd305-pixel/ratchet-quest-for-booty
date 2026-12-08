# Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
# SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
"""Test of draw_wire.py on made-up dumps (no capture, no game file).
Writes ONE new folder test_out/draw_wire_<time>_<pid>/ next to this file and leaves it there (zero-deletion rule)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw_wire as m
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def dump(points, post, indices, vp=(0.0, 0.0, 960.0, 704.0, 0.0, 1.0)):
    return dict(state=dict(viewport=list(vp)), indices=indices,
                vertices=[dict(index=i, ATTR0=list(p), ATTR1=[0.0, 0.0, 0.0, 1.0], post_xyzw=list(q))
                          for i, (p, q) in enumerate(zip(points, post))])


def main():
    out = os.path.join(HERE, "test_out", "draw_wire_%s_%d" % (time.strftime("%Y%m%d_%H%M%S"), os.getpid()))
    os.makedirs(out)
    quad = [(-1.0, 0.0, -1.0, 1.0), (1.0, 0.0, -1.0, 1.0), (1.0, 0.0, 1.0, 1.0), (-1.0, 0.0, 1.0, 1.0)]
    # clip positions: a small square around the screen centre; vertex 3 of the second dump is behind the camera
    post = [(-0.1, 0.1, 0.5, 1.0), (0.1, 0.1, 0.5, 1.0), (0.1, -0.1, 0.5, 1.0), (-0.1, -0.1, 0.5, 1.0)]
    a = os.path.join(out, "draw_1.json"); b = os.path.join(out, "draw_2.json")
    for path, d in ((a, dump(quad, post, [0, 1, 2, 2, 3, 0])),
                    (b, dump(quad, post[:3] + [(-0.1, -0.1, 0.5, -1.0)], [0, 1, 2, 2, 3, 0]))):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(d, f)

    points, screen, tris, vp, skipped = m.load_dump(a, "ATTR0")
    assert tris == [(0, 1, 2), (2, 3, 0)] and skipped == 0 and vp == [0.0, 0.0, 960.0, 704.0]
    close = lambda p, q: abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) < 1e-6
    assert close(screen[0], (432.0, 316.8)) and close(screen[2], (528.0, 387.2)), screen   # D3D clip -> pixels, y down
    assert m.load_dump(b, "ATTR0")[4] == 1                                         # one triangle not projectable
    f = m.fit(0.0, 10.0, 0.0, 10.0, 100, 50)                                       # keeps the aspect, centred
    assert f(0.0, 0.0) == (31.0, 6.0) and f(10.0, 10.0) == (69.0, 44.0), (f(0.0, 0.0), f(10.0, 10.0))
    assert m.fit(5.0, 5.0, 5.0, 5.0, 100, 50)(5.0, 5.0) == (31.0, 6.0)             # a single point does not divide by 0
    assert m.rng([]) == "-" and m.rng([1.0, -2.5]) == "-2.5..1"

    png = os.path.join(out, "wire.png")
    assert m.main([png, "one=" + a, "two=" + b, "--cell", "200x120"]) == 0
    img = Image.open(png); img.load()
    assert img.size == (4 * 206 + 6, 2 * (18 + 120 + 16 + 6) + 6), img.size
    px = img.load()
    row_h = 18 + 120 + 16 + 6

    def count(panel, row, colour):
        x0 = 6 + panel * 206; y0 = 6 + row * row_h + 18
        return sum(1 for y in range(y0, y0 + 120) for x in range(x0, x0 + 200) if px[x, y] == colour)

    for panel in range(4):
        assert count(panel, 0, m.LINE) > 20, "row 0 panel %d has no wireframe" % panel
    assert count(1, 0, m.LINE) < count(0, 0, m.LINE)            # front view of a flat quad is one line
    assert count(2, 0, m.FRAME) > 300                           # the viewport frame is drawn in panel 3 only
    assert count(0, 0, m.FRAME) == 0
    assert 0 < count(2, 1, m.LINE) < count(2, 0, m.LINE)        # second dump: one triangle left out on screen
    assert count(0, 1, m.LINE) == count(0, 0, m.LINE)           # ... but its input panels are complete

    assert m.main([png, "one=" + a]) == 2                       # never overwrites
    assert m.main([os.path.join(out, "x.png"), "nolabel"]) == 2
    assert m.main([os.path.join(out, "x.png"), "one=" + os.path.join(out, "missing.json")]) == 2
    assert m.main([os.path.join(out, "x.png"), "one=" + a, "--attr", "ATTR99"]) == 2
    assert m.main([os.path.join(out, "x.png"), "one=" + a, "--cell", "10x10"]) == 2
    assert m.main([os.path.join(out, "x.png"), "one=" + a, "--gap", "-1"]) == 2
    assert not os.path.exists(os.path.join(out, "x.png"))
    gap_png = os.path.join(out, "wire_gap.png")
    assert m.main([gap_png, "one=" + a, "two=" + b, "--cell", "200x120", "--gap", "40"]) == 0
    with Image.open(gap_png) as g:
        assert g.size == (4 * 206 + 6, 2 * (row_h + 40) + 6), g.size      # 40 empty pixels under every row
    print("ALL OK")


if __name__ == "__main__":
    main()
