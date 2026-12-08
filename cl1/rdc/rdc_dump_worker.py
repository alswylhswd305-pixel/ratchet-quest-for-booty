# Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
# SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
"""rdc_dump_worker.py -- qrenderdoc worker: full detail of chosen draws of one capture.

Adapted for BCES00301 from sfauto/tools/out/well_9676_codex/trace_transforms.py and postvs.py (originals
unchanged).  Start it with rdc_run.py:

  python rdc_run.py rdc_dump_worker.py CAPTURE.rdc OUT_DIR RDCW_EVENTS=43445,43474 [RDCW_MAXV=96]

For every event id in RDCW_EVENTS it writes OUT_DIR/draw_<eid>.json with:
  action        name, index count, base vertex, index offset, instances
  state         topology, viewport, targets, vertex/pixel shader ids
  inputs        the host vertex layout (name, format, byte offset, buffer slot) and the buffer strides
  vs            input and output signature of the vertex shader; its disassembly goes to VS_<id>.txt
  constants     non-zero vec4 rows of vertex-shader constant block 0
  indices       the draw's indices (all of them up to RDCW_MAXI, default 6000)
  vertices      for the first RDCW_MAXV (default 96) distinct vertices: every input attribute decoded,
                the raw bytes of the vertex record (hex) and the post-vertex-shader clip position
  measures      meshmath.edge_stats on input attribute 0 and meshmath.clip_stats on the shader output
Read-only on the capture.  Errors of one section are stored in that section as "error".
"""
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
EVENTS = [int(x) for x in os.environ.get("RDCW_EVENTS", "").split(",") if x.strip()]
MAXV = int(os.environ.get("RDCW_MAXV", "96"))
MAXI = int(os.environ.get("RDCW_MAXI", "6000"))


def rid(x):
    return str(x).replace("ResourceId::", "")


def fmt_kind(fmt):
    """RenderDoc ResourceFormat -> (meshmath kind or None, component count, name)."""
    name = fmt.Name()
    try:
        special = fmt.type != rd.ResourceFormatType.Regular
    except Exception:
        special = False
    ct, bw, cc = fmt.compType, fmt.compByteWidth, fmt.compCount
    kind = None
    if not special:
        if ct == rd.CompType.Float:
            kind = {4: "f32", 2: "f16"}.get(bw)
        elif ct == rd.CompType.UNorm or ct == rd.CompType.UNormSRGB:
            kind = {1: "u8n", 2: "u16n"}.get(bw)
        elif ct == rd.CompType.SNorm:
            kind = {1: "s8n", 2: "s16n"}.get(bw)
        elif ct == rd.CompType.UInt:
            kind = {1: "u8", 2: "u16", 4: "u32"}.get(bw)
        elif ct == rd.CompType.SInt:
            kind = {1: "s8", 2: "s16", 4: "s32"}.get(bw)
    return kind, cc, name


def find_action(actions, eid):
    for a in actions:
        if a.eventId == eid:
            return a
        r = find_action(a.children, eid)
        if r is not None:
            return r
    return None


def section(fn):
    try:
        return fn()
    except Exception:
        return {"error": traceback.format_exc()}


def read_indices(c, a, pipe):
    """Indices of an action as a list (base vertex already added), plus index stride."""
    n = a.numIndices
    if not (a.flags & rd.ActionFlags.Indexed):
        return [a.vertexOffset + i for i in range(n)], 0
    ib = pipe.GetIBuffer()
    st = ib.byteStride
    data = c.GetBufferData(ib.resourceId, ib.byteOffset + a.indexOffset * st, n * st)
    code = {1: "B", 2: "H", 4: "I"}[st]
    raw = struct.unpack_from("<%d%s" % (len(data) // st, code), data, 0)
    return [i + a.baseVertex for i in raw], st


def dump_event(c, sf, eid):
    a = find_action(c.GetRootActions(), eid)
    if a is None:
        return {"eid": eid, "error": "no such event"}
    c.SetFrameEvent(eid, True)
    pipe = c.GetPipelineState()
    row = {"eid": eid, "capture": CAP}
    row["action"] = section(lambda: dict(
        name=a.GetName(sf), indexed=bool(a.flags & rd.ActionFlags.Indexed), num_indices=a.numIndices,
        num_instances=a.numInstances, base_vertex=a.baseVertex, index_offset=a.indexOffset,
        vertex_offset=a.vertexOffset))

    def state():
        vp = pipe.GetViewport(0)
        return dict(topology=str(pipe.GetPrimitiveTopology()),
                    viewport=[vp.x, vp.y, vp.width, vp.height, vp.minDepth, vp.maxDepth],
                    outputs=[rid(o.resource) for o in pipe.GetOutputTargets() if o.resource != rd.ResourceId.Null()],
                    depth=rid(pipe.GetDepthTarget().resource),
                    vs=rid(pipe.GetShader(rd.ShaderStage.Vertex)), ps=rid(pipe.GetShader(rd.ShaderStage.Pixel)))
    row["state"] = section(state)

    vbs = pipe.GetVBuffers()
    attrs = pipe.GetVertexInputs()

    def inputs():
        ib = pipe.GetIBuffer()
        return dict(
            vbuffers=[dict(slot=i, resource=rid(v.resourceId), byte_offset=v.byteOffset, stride=v.byteStride)
                      for i, v in enumerate(vbs)],
            ibuffer=dict(resource=rid(ib.resourceId), byte_offset=ib.byteOffset, stride=ib.byteStride),
            attributes=[dict(name=x.name, slot=x.vertexBuffer, byte_offset=x.byteOffset, per_instance=bool(x.perInstance),
                             format=fmt_kind(x.format)[2], kind=fmt_kind(x.format)[0], comps=fmt_kind(x.format)[1],
                             used=bool(getattr(x, "used", True))) for x in attrs])
    row["inputs"] = section(inputs)

    refl = pipe.GetShaderReflection(rd.ShaderStage.Vertex)

    def vs():
        name = "VS_%s.txt" % rid(pipe.GetShader(rd.ShaderStage.Vertex))
        path = os.path.join(OUT, name)
        if not os.path.exists(path):
            asm = c.DisassembleShader(pipe.GetGraphicsPipelineObject(), refl, "")
            with open(path, "x", encoding="utf-8") as f:
                f.write(asm)
        return dict(disassembly=name,
                    inputs=[dict(name=s.varName, sem=s.semanticIdxName, reg=s.regIndex, comps=s.compCount,
                                 used_mask=int(s.channelUsedMask)) for s in refl.inputSignature],
                    outputs=[dict(name=s.varName, sem=s.semanticIdxName, reg=s.regIndex, comps=s.compCount)
                             for s in refl.outputSignature],
                    cblocks=[dict(name=b.name, bytes=b.byteSize) for b in refl.constantBlocks])
    row["vs"] = section(vs)

    def constants():
        block = pipe.GetConstantBlock(rd.ShaderStage.Vertex, 0, 0)
        d = block.descriptor if hasattr(block, "descriptor") else block
        res = d.resource if hasattr(d, "resource") else d.resourceId
        size = min(8256, d.byteSize) if d.byteSize else 8256
        data = c.GetBufferData(res, d.byteOffset, size)
        rows = {}
        for i in range(0, len(data) - 15, 16):
            v = struct.unpack_from("<4f", data, i)
            if any(x != 0.0 for x in v):
                rows[str(i // 16)] = v
        return dict(resource=rid(res), byte_offset=d.byteOffset, bytes=len(data), nonzero_vec4=rows)
    row["constants"] = section(constants)

    idx, ist = section(lambda: read_indices(c, a, pipe)) if True else ([], 0)
    row["index_stride"] = ist
    row["indices"] = idx[:MAXI]
    row["indices_total"] = len(idx)

    lo, hi = (min(idx), max(idx)) if idx else (0, -1)
    order = []
    seen = set()
    for i in idx:
        if i not in seen:
            seen.add(i)
            order.append(i)
    row["distinct_vertices"] = len(order)
    row["index_range"] = [lo, hi]

    # input attributes, decoded for every vertex of the draw (attribute 0 feeds the measures)
    decoded = {}

    def read_inputs():
        out = {}
        bufs = {}
        for x in attrs:
            if x.perInstance:
                continue
            kind, cc, _ = fmt_kind(x.format)
            vb = vbs[x.vertexBuffer]
            if x.vertexBuffer not in bufs:
                bufs[x.vertexBuffer] = c.GetBufferData(vb.resourceId, vb.byteOffset + lo * vb.byteStride,
                                                       (hi - lo + 1) * vb.byteStride)
            data = bufs[x.vertexBuffer]
            vals = {}
            if kind is not None:
                for i in order:
                    vals[i] = meshmath.decode_le(data, (i - lo) * vb.byteStride + x.byteOffset, kind, cc)
            out[x.name] = vals
        decoded.update(out)
        raw = {}
        if vbs:
            vb = vbs[attrs[0].vertexBuffer] if attrs else vbs[0]
            data = bufs.get(attrs[0].vertexBuffer if attrs else 0, b"")
            for i in order[:MAXV]:
                o = (i - lo) * vb.byteStride
                raw[i] = bytes(data[o:o + min(vb.byteStride, 64)]).hex()
        return raw
    raw = section(read_inputs)

    # post vertex shader positions
    post = {}

    def read_post():
        mesh = c.GetPostVSData(0, 0, rd.MeshDataStage.VSOut)
        info = dict(num_indices=mesh.numIndices, stride=mesh.vertexByteStride, base_vertex=mesh.baseVertex,
                    index_stride=mesh.indexByteStride, indexed=mesh.indexResourceId != rd.ResourceId.Null())
        vdata = c.GetBufferData(mesh.vertexResourceId, mesh.vertexByteOffset, 0)
        if info["indexed"]:
            st = mesh.indexByteStride
            idata = c.GetBufferData(mesh.indexResourceId, mesh.indexByteOffset, mesh.numIndices * st)
            code = {1: "B", 2: "H", 4: "I"}[st]
            pidx = [i + mesh.baseVertex for i in struct.unpack_from("<%d%s" % (len(idata) // st, code), idata, 0)]
        else:
            pidx = list(range(mesh.numIndices))
        info["post_index_range"] = [min(pidx), max(pidx)] if pidx else None
        nv = len(vdata) // mesh.vertexByteStride if mesh.vertexByteStride else 0
        info["post_vertices_in_buffer"] = nv
        xyzw = [struct.unpack_from("<4f", vdata, i * mesh.vertexByteStride) for i in range(nv)]
        post["xyzw"] = xyzw
        post["idx"] = pidx
        return info
    row["postvs"] = section(read_post)

    def measures():
        out = {}
        a0 = decoded.get(attrs[0].name) if attrs else None
        if a0:
            remap = {v: k for k, v in enumerate(order)}
            pts = [a0[i] for i in order]
            if all(p is not None for p in pts):
                out["input_attr0"] = meshmath.edge_stats(pts, [remap[i] for i in idx])
        if post.get("xyzw"):
            vp = pipe.GetViewport(0)
            out["post_clip"] = meshmath.clip_stats(post["xyzw"], post["idx"], (vp.x, vp.y, vp.width, vp.height))
        return out
    row["measures"] = section(measures)

    def vertices():
        rows = []
        pidx = post.get("idx") or []
        xyzw = post.get("xyzw") or []
        first_use = {}
        for k, i in enumerate(idx):
            first_use.setdefault(i, k)
        for i in order[:MAXV]:
            r = {"index": i, "first_use": first_use[i]}
            for name, vals in decoded.items():
                if i in vals and vals[i] is not None:
                    r[name] = vals[i]
            if isinstance(raw, dict) and i in raw:
                r["raw_hex"] = raw[i]
            k = first_use[i]
            if k < len(pidx) and 0 <= pidx[k] < len(xyzw):
                r["post_xyzw"] = xyzw[pidx[k]]
            rows.append(r)
        return rows
    row["vertices"] = section(vertices)
    return row


def work(c):
    sf = c.GetStructuredFile()
    for eid in EVENTS:
        try:
            row = dump_event(c, sf, eid)
        except Exception:
            row = {"eid": eid, "error": traceback.format_exc()}
        path = os.path.join(OUT, "draw_%d.json" % eid)
        with open(path, "x", encoding="utf-8") as f:
            json.dump(row, f, indent=1)


try:
    pyrenderdoc.LoadCapture(CAP, rd.ReplayOptions(), CAP, False, False)
    pyrenderdoc.Replay().BlockInvoke(work)
except Exception:
    with open(os.path.join(OUT, "dump_worker_error.txt"), "a", encoding="utf-8") as f:
        f.write(traceback.format_exc())
os._exit(0)
