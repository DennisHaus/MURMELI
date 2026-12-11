"""Build the MURMELI installer: one .ghuser with all others.

python build_installer.py <package folder> <template .ghuser>
"""
import base64, glob, os, sys
import build_uo

PKG, TEMPLATE = sys.argv[1], sys.argv[2]
SRC = os.path.join(PKG, "source", "comp", "installer_main.py")
code = open(SRC).read()
# MURMELI's own package install (no '# r:' lines), see lib/boot.py
_boot = open(os.path.join(PKG, "source", "lib", "boot.py")).read()
code = "".join(l for l in code.splitlines(True)
               if not l.startswith("# r:"))
_a = code.index('"""')
_b = code.index('"""', _a + 3) + 3
code = code[:_b] + "\n" + _boot + code[_b:]
# build stamp (sortable): an older installer will not overwrite
import time as _t
_stamp = _t.strftime("%Y%m%d-%H%M", _t.gmtime())
assert 'BUILD = "dev"' in code
code = code.replace('BUILD = "dev"', 'BUILD = "%s"' % _stamp, 1)
rows = []
for var, sub in (("PAYLOAD", "userobjects"),
                 ("PAYLOAD_W", "userobjects_white")):
    rows.append(var + " = [")
    d = os.path.join(PKG, sub)
    if not os.path.isdir(d):        # repository: UserObjects(_white)
        d = os.path.join(PKG, sub.replace("userobjects",
                                          "UserObjects"))
    files = sorted(glob.glob(os.path.join(d, "*.ghuser")))
    for p in files:
        b = base64.b64encode(open(p, "rb").read()).decode()
        rows.append("    ({!r}, (".format(os.path.basename(p)))
        for i in range(0, len(b), 56):
            rows.append("        '{}'".format(b[i:i + 56]))
        rows.append("    )),")
    rows.append("]")
payload = "\n".join(rows) + "\n\n\n"
mark = "set_descriptions()\nsuccess"
assert code.count(mark) == 1
code = code.replace(mark, payload + mark)
os.makedirs(os.path.join(PKG, "installer"), exist_ok=True)
out = os.path.join(PKG, "installer", "MURMELI_00_installer.py")
open(out, "w").write(code)
editor = build_uo.editor_chunk(TEMPLATE)
fn = os.path.join(PKG, "MURMELI_1.0_Installer.ghuser")
build_uo.build(out, editor, PKG, None, fn)
print(len(files), "user objects packed into", fn,
      os.path.getsize(fn) // 1024, "kB")
