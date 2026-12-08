# Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
# SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
"""side_link -- make a new-named BCES00301 side exe from an existing build tree WITHOUT touching that tree.

  python side_link.py TAG --bld <existing ninja build dir> [--add SRC.c@LIKE[@PREINC;PREINC] ...] [--add-list FILE ...]
                      [--drop OBJ_SUFFIX ...] [--dry]

What it does (run inside a vcvars64 environment; see build_side.bat):
  1. reads <bld>\\build.ninja: the object list, link flags and libraries of SAUD_PS3_BCES00301.exe (read-only);
  2. compiles every --add source into cl1\\bld_<TAG>\\ with the exact flags/includes ninja uses for the source whose path
     ends with LIKE (e.g. runtime\\syscalls\\sys_cond.c, or spu\\jobmods_register.c), plus -I of LIKE's own folder;
     PREINC folders (optional third field, ';' separated) are searched BEFORE ninja's include folders -- needed for a
     copy of a runtime-layer source that Salem's build_rl_objs.ps1 compiles with extra -I folders in front.
     --add-list FILE reads more --add values from a text file, one per line (# = comment);
  3. links  <existing objects, minus --drop> + <new objects> + <same libs>  into
     BCES00301\\BCES00301\\build\\SAUD_PS3_BCES00301_<TAG>.exe  (map: cl1\\bld_<TAG>\\SAUD_PS3_BCES00301_<TAG>.map).
An object given explicitly wins over the same symbols in ps3recomp_runtime.lib, so "--add copy_of_sys_cond.c@...sys_cond.c"
replaces that one library member in the side exe only; the shared source and the other build stay as they are.
Refuses to overwrite an existing exe of the same tag (pick a new tag). Nothing is deleted.
Own code (Claude, 2026-12-07).
"""
import argparse, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(os.path.dirname(HERE), "BCES00301", "build")
TARGET = "SAUD_PS3_BCES00301"


def unesc(s):
    return s.replace("$:", ":").replace("$ ", " ").replace("$$", "$")


def split_ninja(line):
    return [unesc(x) for x in re.split(r"(?<!\$) ", line) if x]


def parse_build(ninja_text, out_suffix):
    """(inputs, vars) of the first build statement whose output ends with out_suffix."""
    for m in re.finditer(r"^build ([^\n]*?): (\S+) ([^\n]*)\n((?:  [^\n]*\n)*)", ninja_text, re.M):
        outs = split_ninja(m.group(1))
        if any(o.endswith(out_suffix) for o in outs):
            ins = []
            for tok in split_ninja(m.group(3)):
                if tok in ("|", "||"):
                    break
                ins.append(tok)
            v = dict(re.findall(r"^  (\w+) = (.*)$", m.group(4), re.M))
            return ins, v
    return None, None


def rule_command(rules_text, source_suffix, ninja_text):
    """compiler exe path used for C objects (from rules.ninja)."""
    m = re.search(r"command = \$\{LAUNCHER\}\$\{CODE_CHECK\}(\S*clang-cl\.exe)", rules_text)
    return m.group(1) if m else "clang-cl.exe"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("tag"); ap.add_argument("--bld", required=True)
    ap.add_argument("--add", action="append", default=[], help="SRC.c@LIKE_SOURCE_SUFFIX[@PREINC_DIR;PREINC_DIR...]")
    ap.add_argument("--add-list", action="append", default=[], help="text file with one --add value per line")
    ap.add_argument("--drop", action="append", default=[], help="suffix of an existing object to leave out")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    bld = os.path.abspath(a.bld)
    ninja = open(os.path.join(bld, "build.ninja"), encoding="utf-8", errors="replace").read()
    rules = open(os.path.join(bld, "CMakeFiles", "rules.ninja"), encoding="utf-8", errors="replace").read()
    objs, lv = parse_build(ninja, TARGET + ".exe")
    if objs is None:
        sys.exit("link statement for %s.exe not found in %s" % (TARGET, bld))
    objs = [o if os.path.isabs(o) else os.path.join(bld, o) for o in objs]
    kept = [o for o in objs if not any(o.endswith(d) for d in a.drop)]
    for d in a.drop:
        if not any(o.endswith(d) for o in objs):
            sys.exit("--drop %s matches no object" % d)
    missing = [o for o in kept if not os.path.isfile(o)]
    if missing:
        sys.exit("missing objects (is the source build complete?): %s" % missing[:3])
    work = os.path.join(HERE, "bld_" + a.tag); os.makedirs(work, exist_ok=True)
    exe = os.path.join(OUT_DIR, "%s_%s.exe" % (TARGET, a.tag))
    if os.path.exists(exe) and not a.dry:
        sys.exit("refusing to overwrite %s (use a new tag)" % exe)
    cc = rule_command(rules, "", ninja)
    new_objs = []
    specs = list(a.add)
    for lst in a.add_list:                                   # one SRC@LIKE[@PREINC;...] per line, # = comment
        with open(lst, encoding="utf-8") as f:
            specs += [l.strip() for l in f if l.strip() and not l.lstrip().startswith("#")]
    names = [os.path.basename(s.split("@")[0]).lower() for s in specs]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        sys.exit("two --add sources have the same file name (their objects would overwrite each other): %s" % dup)
    for spec in specs:
        src, like, pre = (spec.split("@") + ["", ""])[:3]
        pre_inc = ["-I" + os.path.abspath(d) for d in pre.split(";") if d]
        for d in pre_inc:
            if not os.path.isdir(d[2:]):
                sys.exit("pre-include folder not found: %s" % d[2:])
        src = os.path.abspath(src)
        _, cv = parse_build(ninja, like.replace("/", "\\") + ".obj")
        if cv is None:
            sys.exit("no compile statement ends with %s.obj" % like)
        like_src, _ = None, None
        m = re.search(r"^build [^\n]*?%s\.obj: \S+ (\S+)" % re.escape(like.replace("/", "\\")), ninja, re.M)
        like_dir = os.path.dirname(unesc(m.group(1))) if m else None
        obj = os.path.join(work, os.path.basename(src) + ".obj")
        cmd = [cc, "/nologo"] + cv.get("DEFINES", "").split() + pre_inc + cv.get("INCLUDES", "").split() \
            + (["-I" + like_dir] if like_dir else []) + cv.get("FLAGS", "").split() + ["/Fo" + obj, "-c", "--", src]
        print("[side_link] compile %s (flags of %s)" % (os.path.basename(src), like), flush=True)
        if not a.dry:
            r = subprocess.run(cmd, capture_output=True, text=True)
            open(os.path.join(work, os.path.basename(src) + ".compile.log"), "w").write(" ".join(cmd) + "\n" + r.stdout + r.stderr)
            if r.returncode != 0:
                sys.stderr.write(r.stdout[-3000:] + r.stderr[-3000:]); sys.exit("compile failed: %s" % src)
        new_objs.append(obj)
    libs = []
    for tok in lv.get("LINK_LIBRARIES", "").split():
        libs.append(os.path.join(bld, tok) if (not os.path.isabs(tok) and os.path.isfile(os.path.join(bld, tok))) else tok)
    flags = []
    for tok in lv.get("LINK_FLAGS", "").split():
        if tok.upper().startswith("/MAP:"):
            tok = "/MAP:" + os.path.join(work, "%s_%s.map" % (TARGET, a.tag))
        flags.append(tok)
    rsp = os.path.join(work, "link.rsp")
    open(rsp, "w").write("\n".join('"%s"' % o for o in new_objs + kept) + "\n" + "\n".join('"%s"' % l for l in libs) + "\n")
    m = re.search(r"(\S*lld-link\.exe)", rules)
    linker = m.group(1) if m else "lld-link.exe"
    cmd = [linker, "/nologo", "@" + rsp, "/out:" + exe, "/version:0.0"] + flags
    print("[side_link] link %d existing + %d new objects -> %s" % (len(kept), len(new_objs), exe), flush=True)
    if a.dry:
        print(" ".join(cmd)); return
    r = subprocess.run(cmd, capture_output=True, text=True)
    open(os.path.join(work, "link.log"), "w").write(" ".join(cmd) + "\n" + r.stdout + r.stderr)
    if r.returncode != 0:
        sys.stderr.write(r.stdout[-4000:] + r.stderr[-4000:]); sys.exit("link failed")
    print("[side_link] OK %s (%d bytes); map in %s" % (exe, os.path.getsize(exe), work))


if __name__ == "__main__":
    main()
