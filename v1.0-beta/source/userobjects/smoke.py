import os as _o; _o.environ["MURMELI_SKIP_BOOT"] = "1"
import sys, glob, os, json, ast
import build_uo
from unittest.mock import MagicMock
for name in ["System", "System.Runtime", "System.Runtime.InteropServices",
             "System.Collections", "System.Collections.Generic",
             "System.Drawing", "Rhino", "Rhino.Geometry", "Grasshopper",
             "Grasshopper.Kernel", "Grasshopper.Kernel.Data",
             "scriptcontext", "Grasshopper.Kernel.Special",
             "System.Threading", "Rhino.Display", "System.IO",
             "System.Net", "System.Drawing.Imaging", "Eto",
             "Eto.Forms", "Eto.Drawing", "Rhino.UI"]:
    sys.modules[name] = MagicMock()
sys.modules["Rhino"].RhinoDoc.ActiveDoc = None
sys.modules["scriptcontext"].sticky = {}
for _t in ("Plane","Point3d","Mesh","PointCloud","Curve","Brep","GeometryBase","Point","Vector3d","Polyline"):
    setattr(sys.modules["Rhino.Geometry"], _t, type(_t, (), {}))
sys.modules["Rhino"].Geometry = sys.modules["Rhino.Geometry"]
D = sys.argv[1]
bad, desc = 0, {}
for f in sorted(glob.glob(D + "/*.py")):
    key = os.path.basename(f)[8:-3]
    if "astra" in f or "handheld" in f:
        continue
    g = {"ghenv": MagicMock(), "__name__": "gh"}
    # Grasshopper sets every input, unconnected ones to None
    doc = ast.get_docstring(ast.parse(open(f).read()))
    for n, a in build_uo.parse(doc)[0]:
        g[n] = [] if a else None
    try:
        exec(compile(open(f).read(), f, "exec"), g)
    except Exception as e:
        print("!! EXC", key, repr(e)[:120]); bad += 1; continue
    info = str(g.get("info"))
    ok = info.startswith("Connect")
    bad += not ok
    if not ok:
        print("!!", key, info[:100])
    d = dict(g.get("COMMON_DESCRIPTIONS", {}))
    d.update(g.get("DESCRIPTIONS", {}))
    desc[key] = d
# names that are used but never defined (also in code this test
# does not reach, e.g. the camera)
try:
    from pyflakes import checker, messages
    for f in sorted(glob.glob(D + "/*.py")):
        tree = ast.parse(open(f).read())
        names = set(m.message_args[0] for m in
                    checker.Checker(tree, f).messages
                    if isinstance(m, messages.UndefinedName))
        # hydro meshes are not used by the two exports
        names -= {"ghenv", "corner_heights", "build_mesh_rgb"} \
            if "_63_" in f or "_64_" in f else {"ghenv"}
        if names:
            print("!! undefined", os.path.basename(f), names)
            bad += 1
except ImportError:
    print("(pip install pyflakes to check for undefined names)")
print("smoke: problems", bad, "of", len(desc))
HERE = os.path.dirname(os.path.abspath(__file__))
json.dump(desc, open(os.path.join(HERE, "desc.json"), "w"),
          indent=0)
