"""Offline check of the panel adapter, without Rhino.

    python3 smoke_panel.py

Rhino, Grasshopper and Eto are replaced by mocks (as in
userobjects/smoke.py). Every tool of the built panel runs once
with empty inputs through the adapter; it must answer with a hint
in 'info' and no crash. Then a background re-run
(ExpireSolution) is checked: it must reuse the last inputs with
the buttons released.
"""
import os
import sys
from unittest.mock import MagicMock

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.normpath(os.path.join(HERE, "..", "..", "panel",
                                    "lib"))
os.environ["MURMELI_SKIP_BOOT"] = "1"

for name in ["System", "System.Runtime",
             "System.Runtime.InteropServices", "System.Collections",
             "System.Collections.Generic", "System.Drawing",
             "System.Drawing.Imaging", "System.Threading",
             "System.IO", "System.Net", "Rhino", "Rhino.Geometry",
             "Rhino.Display", "Rhino.UI", "Rhino.DocObjects",
             "Rhino.Input", "Rhino.Input.Custom", "Grasshopper",
             "Grasshopper.Kernel", "Grasshopper.Kernel.Data",
             "Grasshopper.Kernel.Special", "scriptcontext", "Eto",
             "Eto.Forms", "Eto.Drawing", "clr"]:
    sys.modules[name] = MagicMock()
sys.modules["Rhino"].RhinoDoc.ActiveDoc = None
sys.modules["scriptcontext"].sticky = {}
RG = sys.modules["Rhino.Geometry"]
for _t in ("Plane", "Point3d", "Mesh", "PointCloud", "Curve",
           "Brep", "GeometryBase", "Point", "Vector3d", "Polyline",
           "Line", "PolylineCurve", "LineCurve", "BoundingBox"):
    setattr(RG, _t, type(_t, (), {}))
sys.modules["Rhino"].Geometry = RG
sys.modules["System"].Guid.Empty = "empty"

sys.path.insert(0, LIB)
import murmeli_panel.runner as runner  # noqa: E402
from murmeli_panel import tools_data as data  # noqa: E402

R = runner.RUNNER
R.packages_ok.update(["numpy", "scipy", "laspy", "lazrs",
                      "pillow", "imageio-ffmpeg"])


def empty_inputs(tid):
    return [(d["name"], [] if d["list"] else None)
            for d in data.TOOLS[tid]["inputs"]]


bad = 0
for tid in sorted(data.TOOLS):
    sp = data.TOOLS[tid]
    res = R.run(tid, empty_inputs(tid))
    info = str(res.outputs.get("info"))
    ok = res.crash is None and res.outputs and info != "None"
    print("{} {:<22} {}".format(tid, sp["name"],
                                (info or "").split("\n")[0][:60]))
    if not ok:
        bad += 1
        print("   !!", res.crash, res.messages[:2])

# background re-run: buttons released, inputs kept
tid = sorted(data.TOOLS)[0]
btn = [d["name"] for d in data.TOOLS[tid]["inputs"]
       if d["kind"] == "button"]
if btn:
    ins = empty_inputs(tid)
    ins = [(n, True if n == btn[0] else v) for n, v in ins]
    seen = []
    R.listeners.append(lambda t, r: seen.append(t))
    R.run(tid, ins)
    last = dict(R.last_inputs[tid])
    assert last[btn[0]] is False, "button not released"
    R.component(tid).ExpireSolution(True)
    assert len(seen) == 2, "no re-run after ExpireSolution"
    print("re-run after ExpireSolution: ok")
print("smoke_panel: problems", bad, "of", len(data.TOOLS))
sys.exit(1 if bad else 0)
