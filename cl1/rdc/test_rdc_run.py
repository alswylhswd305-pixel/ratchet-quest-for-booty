# Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
# SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
"""Test of rdc_run.py: argument handling only. It never starts qrenderdoc (every case fails before the launch)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rdc_run as m

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    assert m.parse_extra([]) == {}
    assert m.parse_extra(["A=1", "B=x=y", "C="]) == {"A": "1", "B": "x=y", "C": ""}
    for bad in (["A"], ["=1"]):
        try:
            m.parse_extra(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted %r" % bad)

    base = {"PATH": "p", "RDCW_OUT": "old"}
    env = m.build_env(base, "cap.rdc", "out", {"RDCW_EVENTS": "1,2"})
    assert env["RDCW_CAPTURE"] == os.path.abspath("cap.rdc") and env["RDCW_OUT"] == os.path.abspath("out")
    assert env["RDCW_HERE"] == HERE and env["RDCW_EVENTS"] == "1,2" and env["PATH"] == "p"
    assert base == {"PATH": "p", "RDCW_OUT": "old"}                    # the caller's environment is not changed
    assert m.build_env({}, "c", "o", {"RDCW_OUT": "mine"})["RDCW_OUT"] == "mine"   # an extra pair wins

    me = os.path.abspath(__file__)
    missing = os.path.join(HERE, "no_such_folder_for_test", "x")
    assert m.main([me, me, missing, "NOEQUALS"]) == 2                  # bad KEY=VALUE
    assert m.main([missing + ".py", me, missing]) == 2                 # worker not found
    assert m.main([me, missing + ".rdc", missing]) == 2                # capture not found
    assert not os.path.exists(os.path.dirname(missing))                # nothing was made on a refused call
    print("ALL OK")


if __name__ == "__main__":
    main()
