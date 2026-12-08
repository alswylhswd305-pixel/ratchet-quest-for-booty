# Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
# SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
"""rdc_scan_worker.py -- qrenderdoc worker: one row of mesh measurements for EVERY draw of a capture.

Adapted for BCES00301 from sfauto/tools/out/well_9676_codex/postvs.py (post-vertex-shader positions) and
sfauto/tools/attr1_scope_replay.py (loop over all draws); the originals are unchanged.  Start it with rdc_run.py:

  python rdc_run.py rdc_scan_worker.py CAPTURE.rdc OUT_DIR [--timeout 1800] [RDCW_LIMIT=n]

Writes OUT_DIR/scan.json:
  {"capture": ..., "draw_count": n, "draws": [row, ...]}
One row per draw:
  eid, indexed, num_indices, topology, vs, ps, target, viewport [x,y,w,h], vb_stride, index_stride
  v0_hash     md5 of the first vertex record the draw reads (first 64 bytes at most) -- draws of different
              meshes that share it read their vertices from the same place
  v0          input attribute 0 of that vertex, decoded
  in          meshmath.edge_stats of input attribute 0 over the draw's triangles (object space)
  out         meshmath.clip_stats of the vertex-shader output (screen space)
  error       text, when a part of the row could not be read
The file is the input of the Geometry Radar mesh check (radar.py mesh-check).  Read-only on the capture.
"""
import hashlib
import json
import os
import struct
import sys
import traceback

import renderdoc as rd

sys.path.insert(0, os.environ["RDCW_HERE"])
import meshmath  # noqa: E402

CAP = os.environ["RDCW_CAPTURE"]
OUT = os.environ["RDCW_OUT"]
LIMIT = int(os.environ.get("RDCW_LIMIT", "0"))


def rid(x):
    return str(x).replace("ResourceId::", "")


def flatten(actions, acc):
    for a in actions:
        if a.flags & rd.ActionFlags.Drawcall:
            acc.append(a)
        flatten(a.children, acc)


def host_kind(fmt):
    try:
        if fmt.type != rd.ResourceFormatType.Regular:
            return None
    except Exception:
        pass
    ct, bw = fmt.compType, fmt.compByteWidth
    if ct == rd.CompType.Float:
        return {4: "f32", 2: "f16"}.get(bw)
    if ct == rd.CompType.UNorm:
        return {1: "u8n", 2: "u16n"}.get(bw)
    if ct == rd.CompType.SNorm:
        return {1: "s8n", 2: "s16n"}.get(bw)
    if ct == rd.CompType.UInt:
        return {1: "u8", 2: "u16", 4: "u32"}.get(bw)
    if ct == rd.CompType.SInt:
        return {1: "s8", 2: "s16", 4: "s32"}.get(bw)
    return None


def as_triangles(topology, idx):
    """Flat triangle index list for a triangle list or strip; None for other topologies."""
    t = str(topology)
    if t.endswith("TriangleList"):
        return idx[:len(idx) - len(idx) % 3]
    if t.endswith("TriangleStrip"):
        out = []
        for i in range(len(idx) - 2):
            out.extend((idx[i], idx[i + 1], idx[i + 2]))
        return out
    return None


def scan_draw(c, a):
    row = {"eid": a.eventId, "indexed": bool(a.flags & rd.ActionFlags.Indexed), "num_indices": a.numIndices}
    c.SetFrameEvent(a.eventId, False)
    pipe = c.GetPipelineState()
    topo = pipe.GetPrimitiveTopology()
    vp = pipe.GetViewport(0)
    outs = [o.resource for o in pipe.GetOutputTargets() if o.resource != rd.ResourceId.Null()]
    row.update(topology=str(topo).replace("Topology.", ""), vs=rid(pipe.GetShader(rd.ShaderStage.Vertex)),
               ps=rid(pipe.GetShader(rd.ShaderStage.Pixel)), target=rid(outs[0]) if outs else None,
               viewport=[vp.x, vp.y, vp.width, vp.height])
    n = a.numIndices
    if n < 3:
        return row
    # --- indices
    if row["indexed"]:
        ib = pipe.GetIBuffer()
        st = ib.byteStride
        data = c.GetBufferData(ib.resourceId, ib.byteOffset + a.indexOffset * st, n * st)
        code = {1: "B", 2: "H", 4: "I"}[st]
        idx = [i + a.baseVertex for i in struct.unpack_from("<%d%s" % (len(data) // st, code), data, 0)]
        row["index_stride"] = st
    else:
        idx = [a.vertexOffset + i for i in range(n)]
        row["index_stride"] = 0
    tris = as_triangles(topo, idx)
    # --- input attribute 0
    attrs = [x for x in pipe.GetVertexInputs() if not x.perInstance]
    vbs = pipe.GetVBuffers()
    if attrs and idx:
        x0 = attrs[0]
        vb = vbs[x0.vertexBuffer]
        row["vb_stride"] = vb.byteStride
        kind = host_kind(x0.format)
        lo, hi = min(idx), max(idx)
        if vb.byteStride and kind is not None and hi - lo < 4000000:
            data = c.GetBufferData(vb.resourceId, vb.byteOffset + lo * vb.byteStride, (hi - lo + 1) * vb.byteStride)
            o0 = (idx[0] - lo) * vb.byteStride
            row["v0_hash"] = hashlib.md5(bytes(data[o0:o0 + min(vb.byteStride, 64)])).hexdigest()[:16]
            cc = x0.format.compCount
            pts = {}
            for i in set(idx):
                pts[i] = meshmath.decode_le(data, (i - lo) * vb.byteStride + x0.byteOffset, kind, cc)
            row["v0"] = pts[idx[0]]
            if tris is not None and all(p is not None for p in pts.values()):
                order = sorted(pts)
                remap = {v: k for k, v in enumerate(order)}
                row["in"] = meshmath.edge_stats([pts[i] for i in order], [remap[i] for i in tris])
    # --- vertex shader output
    mesh = c.GetPostVSData(0, 0, rd.MeshDataStage.VSOut)
    if mesh.vertexResourceId != rd.ResourceId.Null() and mesh.vertexByteStride >= 16:
        vdata = c.GetBufferData(mesh.vertexResourceId, mesh.vertexByteOffset, 0)
        nv = len(vdata) // mesh.vertexByteStride
        xyzw = [struct.unpack_from("<4f", vdata, i * mesh.vertexByteStride) for i in range(nv)]
        if mesh.indexResourceId != rd.ResourceId.Null():
            st = mesh.indexByteStride
            idata = c.GetBufferData(mesh.indexResourceId, mesh.indexByteOffset, mesh.numIndices * st)
            code = {1: "B", 2: "H", 4: "I"}[st]
            pidx = [i + mesh.baseVertex for i in struct.unpack_from("<%d%s" % (len(idata) // st, code), idata, 0)]
        else:
            pidx = list(range(mesh.numIndices))
        ptris = as_triangles(topo, pidx)
        if ptris is not None:
            row["out"] = meshmath.clip_stats(xyzw, ptris, (vp.x, vp.y, vp.width, vp.height))
    return row


def work(c):
    draws = []
    flatten(c.GetRootActions(), draws)
    if LIMIT:
        draws = draws[:LIMIT]
    rows = []
    for a in draws:
        try:
            rows.append(scan_draw(c, a))
        except Exception:
            rows.append({"eid": a.eventId, "error": traceback.format_exc()[-600:]})
    with open(os.path.join(OUT, "scan.json"), "x", encoding="utf-8") as f:
        json.dump({"capture": CAP, "draw_count": len(rows), "draws": rows}, f)


try:
    pyrenderdoc.LoadCapture(CAP, rd.ReplayOptions(), CAP, False, False)
    pyrenderdoc.Replay().BlockInvoke(work)
except Exception:
    with open(os.path.join(OUT, "scan_worker_error.txt"), "a", encoding="utf-8") as f:
        f.write(traceback.format_exc())
os._exit(0)
