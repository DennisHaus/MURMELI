"""Component data for build_doc.py from the built scripts:
number, name, summary (the header text), inputs, outputs."""
import ast, glob, json, os, re, sys
PKG, TMP = sys.argv[1], sys.argv[2]        # package, work folder
sys.path.insert(0, os.path.join(PKG, "source", "userobjects"))
src = open(os.path.join(PKG, "source", "userobjects",
                        "build_uo.py")).read()
ns = {"__file__": os.path.join(PKG, "source", "userobjects", "build_uo.py")}
exec(src.split("if __name__")[0], ns)
names = dict(re.findall(r'"(\d\d)": \("([^"]+)"', src))
out, extra = [], {}
files = sorted(glob.glob(os.path.join(PKG, "scripts", "*.py")))
files.append(os.path.join(PKG, "installer", "MURMELI_00_installer.py"))
for f in files:
    num = os.path.basename(f)[8:10]
    doc = ast.get_docstring(ast.parse(open(f).read())) or ""
    try:
        ins, outs = ns["parse"](doc)
    except Exception:
        ins, outs = [], []
    body = doc.split("\nINPUTS")[0].split("\n-----")[0]
    paras = [p for p in body.split("\n\n")[1:]
             if not ("Rhino 8" in p and len(p) < 80)]
    txt = " ".join(" ".join(x.strip() for x in p.split("\n"))
                   for p in paras).strip()
    out.append({"num": num, "name": names.get(num, num),
                "summary": txt, "ins": [n for n, a in ins],
                "outs": outs})
    extra[num] = [[n for n, a in ins], outs]
json.dump(out, open(os.path.join(TMP, "comps.json"), "w"), indent=1)
json.dump(extra, open(os.path.join(TMP, "io_extra.json"), "w"))
print(len(out), "components")
for c in out:
    if not c["ins"] or not c["summary"]:
        print("check", c["num"], len(c["ins"]), c["summary"][:60])
