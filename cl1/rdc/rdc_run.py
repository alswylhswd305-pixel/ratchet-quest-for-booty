#!/usr/bin/env python3
# Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
# SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
"""rdc_run.py -- start one qrenderdoc worker script on a RenderDoc capture and wait for it.

Adapted for BCES00301 from the launcher part of sfauto/tools/rdc_export.py (the original is unchanged).

  python rdc_run.py WORKER.py CAPTURE.rdc OUT_DIR [--timeout 900] [KEY=VALUE ...]

The worker runs inside qrenderdoc.exe (RenderDoc's own Python) and reads these environment variables:
  RDCW_CAPTURE   absolute path of the capture
  RDCW_OUT       absolute path of the output folder (made if missing)
  RDCW_HERE      folder of this file (so the worker can import meshmath)
  plus every KEY=VALUE given on the command line (for example RDCW_EVENTS=43445,43474).

Process rules (same as rdc_export.py): it starts ONE qrenderdoc.exe, waits for it to end by itself, and only
when the timeout runs out it stops that same PID.  It never touches another process, the game, or sources.
A RenderDoc window appears on the desktop while the worker runs.  Exit code 0 = worker ended by itself,
3 = timeout, 2 = bad arguments.
"""
import argparse
import os
import subprocess
import sys
import time

# Portable (2026-12-17): RENDERDOC_QRENDERDOC = full path of qrenderdoc.exe; default = the standard install folder.
QRD = os.environ.get("RENDERDOC_QRENDERDOC") or os.path.join(
    os.environ.get("ProgramFiles", r"C:\Program Files"), "RenderDoc", "qrenderdoc.exe")
HERE = os.path.dirname(os.path.abspath(__file__))


def parse_extra(pairs):
    """['A=1', 'B=x=y'] -> {'A': '1', 'B': 'x=y'}; raises ValueError on a pair without '=' or an empty key."""
    out = {}
    for p in pairs:
        if "=" not in p or p.startswith("="):
            raise ValueError("not KEY=VALUE: %r" % p)
        k, v = p.split("=", 1)
        out[k] = v
    return out


def build_env(base, capture, out_dir, extra):
    """Environment for the worker: a copy of `base` plus the RDCW_* variables and the extra pairs."""
    env = dict(base)
    env["RDCW_CAPTURE"] = os.path.abspath(capture)
    env["RDCW_OUT"] = os.path.abspath(out_dir)
    env["RDCW_HERE"] = HERE
    env.update(extra)
    return env


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("worker")
    ap.add_argument("capture")
    ap.add_argument("out_dir")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("extra", nargs="*", help="KEY=VALUE passed to the worker as environment")
    a = ap.parse_args(argv)
    try:
        extra = parse_extra(a.extra)
    except ValueError as exc:
        print("error:", exc)
        return 2
    for path, what in ((a.worker, "worker"), (a.capture, "capture"), (QRD, "qrenderdoc.exe")):
        if not os.path.isfile(path):
            print("error: %s not found: %s" % (what, path))
            return 2
    os.makedirs(a.out_dir, exist_ok=True)
    env = build_env(os.environ, a.capture, a.out_dir, extra)
    p = subprocess.Popen([QRD, "--python", os.path.abspath(a.worker)], env=env)
    t0 = time.time()
    while p.poll() is None and time.time() - t0 < a.timeout:
        time.sleep(2)
    if p.poll() is None:
        print("timeout after %d s: stopping my own qrenderdoc pid %d" % (a.timeout, p.pid))
        p.kill()
        return 3
    print("worker ended by itself after %.0f s; output folder: %s" % (time.time() - t0, os.path.abspath(a.out_dir)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
