"""Build the MURMELI panel: a Rhino 8 plug-in (.rhp, .yak) with a
side panel that runs the MURMELI tools without Grasshopper.

    python3 build_panel.py --package        plug-in package
    python3 build_panel.py --tools 24,26    only some
    python3 build_panel.py --build          Script Editor build

Run it after assemble.py and build_uo.py, with each release. It
reads the component scripts (../../scripts/MURMELI_*.py if there,
else the scripts inside ../../UserObjects/*.ghuser), parses their
headers and writes to ../../panel/:

  lib/murmeli_panel/   the panel library with tools_data.py
                       (forms, descriptions, the scripts unchanged)
  commands/            the commands Murmeli and MurmeliWindow
  MURMELI_Panel.rhproj the Rhino 8 Script Editor project

--package packs the compiled C# plug-in plugin/bin/MURMELIPanel.rhp
with the Python panel into a Rhino package (no Rhino needed):

  ../../MURMELI_1.0_beta_Panel.yak    for the Package Manager
  ../../MURMELI_1.0_beta_Panel.zip    the same, to unpack by hand

--build instead builds the Script Editor project with Rhino's
rhinocode (needs Rhino 8 on the machine). That plug-in has no
docked panel of its own; the package from --package has.
"""

import argparse
import ast
import base64
import builtins
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(PKG, "panel")
PROJECT = os.path.join(OUT, "MURMELI_Panel.rhproj")
sys.path.insert(0, os.path.join(SRC, "userobjects"))

VERSION_LABEL = "1.0 beta"
VERSION = "1.0.0"
PROJECT_ID = "27d69393-2af2-4a19-820f-cc35ca027ffd"
FIRST_TOOLS = "all"
SECTIONS = ["1 Import", "2 Tools", "3a Spatial Analysis",
            "3b Temporal Analysis", "4a Spatial Design",
            "4b Temporal Design", "5 Export"]
SECTION_ALIAS = {"3 Analysis": "3a Spatial Analysis",
                 "4 Design": "4a Spatial Design"}
# Tabs and order come from the website's component list
# (content.js, see site_sections). Without it: the header, and
# for headers that still say '3 Analysis' / '4 Design' the groups
# 'time' of the README.
TEMPORAL = {"55": "3b Temporal Analysis",
            "56": "3b Temporal Analysis",
            "57": "3b Temporal Analysis",
            "58": "3b Temporal Analysis",
            "54": "4b Temporal Design"}
# hardware (Astra 2 camera), the installer and Painted Film (it
# needs Grasshopper's schedule): not in the panel
SKIP = ("00", "06", "67", "82", "88")
COMMANDS = [("Murmeli", "Murmeli.py"),
            ("MurmeliWindow", "MurmeliWindow.py")]
# outputs that are not added to the model unless switched on
BAKE_OFF = {"shift", "states", "state_edges", "film", "points",
            "sun_vecs", "tiles", "files", "images"}
# outputs that never hold geometry: no switch in the panel
NO_GEOMETRY = {"info", "values", "slope", "slope_pct", "aspect",
               "sun_hours", "irradiation", "heights", "length",
               "zmin", "zmax", "times", "state_times", "balance",
               "depth_max", "speed_max", "legend",
               "gauge", "names", "colors", "classes", "weights",
               "tiles", "files", "images", "film", "setup", "years_out",
               "speeds", "hit", "field", "picture"}
# Python module -> pip name, for the packages check
IMPORTS = {"laspy": "laspy", "lazrs": "lazrs", "PIL": "pillow",
           "imageio_ffmpeg": "imageio-ffmpeg", "scipy": "scipy",
           "numpy": "numpy"}
RHINOCODE = [
    "/Applications/Rhino 8.app/Contents/Resources/bin/rhinocode",
    r"C:\Program Files\Rhino 8\System\RhinoCode.exe",
]
HOST = {"name": "Rhino3D", "version": "8.20.25157+13001",
        "os": "windows", "arch": "x64"}


# ================================================ the website

def site_sections():
    """number -> (tab, position) from the component list of the
    website (content.js in the repository root), the curated
    order of the ribbon. {} if the file is not there."""
    path = os.path.join(PKG, "..", "content.js")
    try:
        with open(path, encoding="utf-8") as fh:
            s = fh.read()
    except OSError:
        return {}
    b = s[s.find("beta: {"):]
    m = re.search(r"tabs: \[(.*?)\]", b, re.S)
    if not m:
        return {}
    tabs = re.findall(r'"([^"]+)"', m.group(1))
    out, groups = {}, {}
    for i, (num, tab, sec) in enumerate(re.findall(
            r'num: "(\d+)", tab: (\d+), section: "([^"]*)"', b)):
        if int(tab) < len(tabs):
            g = groups.setdefault((tab, sec), len(groups))
            out.setdefault(num, (tabs[int(tab)], g * 1000 + i))
    return out


# ===================================================== scripts

def ghuser_scripts():
    """number -> dict(code, name, sub, expo, params) from the
    .ghuser files (the released components)."""
    import ghio
    out = {}
    for p in sorted(glob.glob(os.path.join(PKG, "UserObjects",
                                           "*.ghuser"))):
        try:
            o = ghio.load(p)
            sub = ghio.read_archive(zlib.decompress(
                bytes(ghio.item(o, "Object")), -15))
            sc = ghio.child(sub, "Script")
            code = base64.b64decode(ghio.item(sc, "Text")).decode(
                "utf-8").replace("\r\n", "\n")
        except Exception as e:
            print("skipped", os.path.basename(p), e)
            continue
        num = os.path.basename(p).split()[1]
        params = {}
        pd = ghio.child(sub, "ParameterData")
        for c in (pd or {}).get("chunks", []):
            params[ghio.item(c, "Name")] = \
                ghio.item(c, "Description") or ""
        rec = {"code": code, "name": ghio.item(o, "Name"),
               "nick": ghio.item(o, "NickName"),
               "sub": ghio.item(o, "SubCategory"),
               "expo": ghio.item(o, "Exposure") or 2,
               "params": params, "from": os.path.basename(p)}
        tid = num if num not in out else num + "b"
        rec["key"] = icon_key(num, rec["name"])
        out[tid] = rec
    return out


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def icon_key(num, name):
    """Script key (e.g. 38_wetness_event) from the icon files."""
    keys = [os.path.basename(f)[:-4] for f in sorted(glob.glob(
        os.path.join(PKG, "icons", "png_24", num + "_*.png")))]
    for k in keys:
        if k[3:] == slug(name) or slug(name).endswith(k[3:]):
            return k
    return keys[0] if keys else num + "_" + slug(name)


def assembled_scripts():
    """number -> (key, path) of assemble.py's output, if any."""
    out = {}
    for p in sorted(glob.glob(os.path.join(PKG, "scripts",
                                           "MURMELI_*.py"))):
        key = os.path.basename(p)[8:-3]
        num = key[:2]
        out[num if num not in out else num + "b"] = (key, p)
    return out


# ====================================================== header

def docstring(code):
    return ast.get_docstring(ast.parse(code)) or ""


def header_inputs(doc):
    """[(name, list, type, text)] from the INPUTS block."""
    m = re.search(r"\nINPUTS[^\n]*\n(.*?)\nOUTPUTS", doc, re.S)
    rows = []
    for line in m.group(1).split("\n"):
        mm = re.match(r"^  ([a-z_]\w*(?:, [a-z_]\w*)*)\s+(.*)$",
                      line)
        if mm:
            rest = mm.group(2)
            lst = False
            if rest.startswith("List Access"):
                lst = True
                rest = rest[len("List Access"):].lstrip(", ")
            rest = rest.replace("Type Hint ", "")
            typ, _, text = rest.partition(" ")
            for n in mm.group(1).split(", "):
                rows.append([n, lst, typ.strip(","), text.strip()])
        elif rows and line.startswith("    "):
            rows[-1][3] = (rows[-1][3] + " " + line.strip()).strip()
    return rows


def header_outputs(doc):
    import build_uo
    return build_uo.parse(doc)[1]


def header_title(doc):
    first = doc.strip().split("\n")[0]
    m = re.match(r"MURMELI (.+?) - (.+)$", first)
    if not m:
        return None, first
    return m.group(1).strip(), m.group(2).strip()


def summary(doc):
    paras = [p for p in doc.split("\n\n") if p.strip()]
    for p in paras[1:]:
        if "Rhino 8" in p and len(p) < 80:
            continue
        return " ".join(x.strip() for x in p.split("\n"))
    return paras[0] if paras else ""


# =================================================== from code

def code_info(code):
    """Literal defaults of get_opt calls, DESCRIPTIONS, script
    function names and package imports."""
    tree = ast.parse(code)
    defaults, desc, funcs, mods = {}, {}, set(), set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            funcs.add(node.name)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(
                node.func, "id", "") == "get_opt" and \
                len(node.args) >= 2 and \
                isinstance(node.args[0], ast.Constant):
            try:
                v = ast.literal_eval(node.args[1])
            except Exception:
                v = None
            defaults.setdefault(node.args[0].value, v)
        elif isinstance(node, ast.Assign) and getattr(
                node.targets[0], "id", "") in (
                    "DESCRIPTIONS", "COMMON_DESCRIPTIONS"):
            try:
                v = ast.literal_eval(node.value)
                if isinstance(v, dict):
                    desc.update(v)
            except Exception:
                pass
        elif isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    for line in code.split("\n")[:12]:
        m = re.match(r"#\s*r:\s*(.+)$", line)
        if m:
            for p in m.group(1).split(","):
                mods.add(p.strip().replace("-", "_"))
    return defaults, desc, funcs, mods


def text_default(text, as_text=False):
    m = re.search(r"\(default:? ([^),]+)", text)
    if not m:
        return None
    t = m.group(1).strip().strip("'\"")
    if t in ("True", "False"):
        return t == "True"
    try:
        return float(t) if "." in t else int(t)
    except ValueError:
        ok = as_text and t[:1].isalnum()
        return t if ok else None


def options(text):
    """'0 even, 1 thunderstorm peak (default 1)' -> list."""
    t = re.sub(r"\(default[^)]*\)", "", text)
    t = re.sub(r"^[^:0-9]*:\s*", "", t)
    parts = re.split(r",\s*(?=-?\d+ )", t)
    out = []
    for p in parts:
        m = re.match(r"^\s*(-?\d+)\s+(.+?)\s*$", p)
        if not m:
            return []
        out.append((int(m.group(1)), m.group(2).strip()))
    nums = [n for n, _ in out]
    if len(out) < 2 or nums != list(range(nums[0],
                                         nums[0] + len(nums))):
        return []
    return out


def kind_of(name, lst, typ, text):
    low = text.lower()
    if typ == "bool":
        return "button" if "button" in low else "switch"
    if typ == "int":
        if lst:
            return "numbers"
        return "choice" if options(text) else "int"
    if typ == "float":
        return "numbers" if lst else "float"
    if typ == "str":
        if name == "folder" or low.startswith(("where", "folder")):
            return "folder"
        if name in ("path", "image", "files") or "file(s)" in low:
            return "file"
        return "text"
    if typ == "Plane":
        return "plane"
    if typ == "Point3d":
        return "point"
    if typ == "Curve":
        return "curve"
    if typ in ("GeometryBase", "Mesh", "Brep", "PointCloud"):
        return "geometry"
    return "text"


def button_label(name, text):
    if name != "run":
        return name
    m = re.search(r"Button:\s*(\w+)", text)
    return m.group(1) if m else "start"


# ======================================================== tools

def make_spec(num, code, rec, key):
    import build_uo
    doc = docstring(code)
    sub, title = header_title(doc)
    defaults, desc, funcs, mods = code_info(code)
    jdesc = {}
    try:
        with open(os.path.join(SRC, "userobjects",
                               "desc.json")) as fh:
            jdesc = json.load(fh).get(key, {})
    except Exception:
        pass
    pdesc = (rec or {}).get("params", {})

    def tip(n, fallback):
        return (pdesc.get(n) or jdesc.get(n) or desc.get(n)
                or fallback).strip()

    rows = header_inputs(doc)
    names = [n for n, _ in build_uo.parse(doc)[0]]
    if [r[0] for r in rows] != names:
        print("  note {}: inputs {} vs {}".format(
            num, [r[0] for r in rows], names))
    inputs, problems = [], []
    for n, lst, typ, text in rows:
        k = kind_of(n, lst, typ, text)
        # the header states the default as the user sees it; the
        # literal in get_opt is the fallback
        d = text_default(text, k == "text")
        if d is None:
            d = defaults.get(n)
        if k in ("folder", "file"):
            d = None
        spec = {"name": n, "list": lst, "type": typ, "kind": k,
                "default": d, "text": text, "tip": tip(n, text)}
        if k == "choice":
            spec["options"] = options(text)
        if k == "button":
            spec["label"] = button_label(n, text)
        if k == "file":
            spec["exts"] = sorted({"." + e for e in re.findall(
                r"\.([a-z0-9]{2,4})\b(?!\.)", text.lower())})
        inputs.append(spec)
        if n in dir(builtins) or n in funcs:
            problems.append(n)
        if not spec["tip"]:
            problems.append(n + " (no description)")
    outputs = []
    for n in header_outputs(doc):
        t = tip(n, "")
        if not t and n == "info":
            t = "Status, hints and results as text."
        if not t:
            problems.append(n + " (no description)")
        if n in NO_GEOMETRY:
            continue
        outputs.append({"name": n, "tip": t or n,
                        "bake": n not in BAKE_OFF})
    outputs.append({"name": "info", "tip":
                    tip("info", "Status, hints and results.")
                    or "Status, hints and results.",
                    "bake": False})
    sub = (rec or {}).get("sub") or sub or "2 Tools"
    if header_title(doc)[0]:
        sub = header_title(doc)[0]
    sub = SECTION_ALIAS.get(sub, sub)
    if sub in ("3a Spatial Analysis", "4a Spatial Design") and \
            num[:2] in TEMPORAL:
        sub = TEMPORAL[num[:2]]
    site = SITE.get(num)
    if site:
        sub = site[0]
    if sub not in SECTIONS:
        sub = "2 Tools"
    name = (rec or {}).get("name") or build_uo.NAMES.get(
        num, (title.title(), title))[0]
    nick = (rec or {}).get("nick") or build_uo.NAMES.get(
        num, (name, name))[1]
    req = sorted({IMPORTS[m] for m in mods if m in IMPORTS})
    spec = {"key": key, "name": name, "nick": nick,
            "section": sub, "order": [
                SITE[num][1] if num in SITE else 999,
                (rec or {}).get("expo", 2), num],
            "summary": summary(doc), "inputs": inputs,
            "outputs": outputs, "requires": req,
            "has_meter": "def status_meter" in code}
    return spec, problems


def icon_b64(key, num, white):
    folder = "png_48w" if white else "png_48"
    cands = [os.path.join(PKG, "icons", folder, key + ".png")]
    cands += sorted(glob.glob(os.path.join(
        PKG, "icons", folder, num + "_*.png")))
    for c in cands:
        if os.path.isfile(c):
            with open(c, "rb") as fh:
                return base64.b64encode(fh.read()).decode()
    return ""


def chunks(s, n=56):
    return tuple(s[i:i + n] for i in range(0, len(s), n)) or ("",)


def blob(raw):
    return base64.b64encode(zlib.compress(raw, 9)).decode()


# ===================================================== writing

def write_data(path, tools, specs, codes, boot):
    secs = []
    for s in SECTIONS:
        ids = [t for t in tools if specs[t]["section"] == s]
        ids.sort(key=lambda t: specs[t]["order"])
        secs.append((s, ids))
    import pprint
    lines = ['"""Generated by source/panel/build_panel.py from the',
             'MURMELI component scripts. Do not edit."""', "",
             "VERSION = {!r}".format(VERSION_LABEL), "",
             "SECTIONS = " + pprint.pformat(secs, width=64), "",
             "TOOLS = " + pprint.pformat(
                 {t: specs[t] for t in tools}, width=64,
                 sort_dicts=True), ""]

    def blobs(var, d):
        lines.append(var + " = {")
        for k in sorted(d):
            lines.append("    {!r}: (".format(k))
            for c in chunks(d[k]):
                lines.append("        {!r},".format(c))
            lines.append("    ),")
        lines.append("}")
        lines.append("")

    blobs("CODE", {t: blob(codes[t].encode("utf-8")) for t in tools})
    blobs("ICON", {t: icon_b64(specs[t]["key"], t, False)
                   for t in tools})
    blobs("ICON_W", {t: icon_b64(specs[t]["key"], t, True)
                     for t in tools})
    lines.append("BOOT = (")
    for c in (chunks(blob(boot.encode("utf-8"))) if boot else ()):
        lines.append("    {!r},".format(c))
    lines.append(")")
    lines.append("")
    with open(os.path.join(HERE, "icons", "murmeli_panel.ico"),
              "rb") as fh:
        ico = base64.b64encode(fh.read()).decode()
    lines.append("PANEL_ICO = (")
    for c in chunks(ico):
        lines.append("    {!r},".format(c))
    lines.append(")")
    text = "\n".join(lines) + "\n"
    with open(path, "w", newline="\n") as fh:
        fh.write(text)
    long_ = [i for i, l in enumerate(text.split("\n"), 1)
             if len(l) >= 70]
    if long_:
        print("  warning: tools_data.py lines >= 70 chars:",
              long_[:10])


def read_b64(name):
    with open(os.path.join(HERE, "icons", name), "rb") as fh:
        return base64.b64encode(fh.read()).decode()


def image_set(svg_light, svg_dark, size):
    def svg(name):
        with open(os.path.join(HERE, "icons", name), "rb") as fh:
            return base64.b64encode(fh.read()).decode()
    return {
        "light": {"type": "svg", "data": svg(svg_light)},
        "dark": {"type": "svg", "data": svg(svg_dark)},
        "rendered": {
            "light": {"width": size, "height": size,
                      "bytes": read_b64(
                          "murmeli_panel_%d.png" % size)},
            "dark": {"width": size, "height": size,
                     "bytes": read_b64(
                         "murmeli_panel_w_%d.png" % size)}}}


def write_project(version):
    codes = []
    for title, fn in COMMANDS:
        cid = str(uuid.uuid5(uuid.UUID(PROJECT_ID),
                             "command:" + title))
        codes.append({
            "id": cid,
            "image": image_set("murmeli_panel.svg",
                               "murmeli_panel_w.svg", 24),
            "language": {"id": "*.*.python", "version": "3.*.*"},
            "title": title,
            "uri": "commands/" + fn})
    ident_img = {
        "light": {"type": "svg",
                  "data": image_set("murmeli_panel.svg",
                                    "murmeli_panel_w.svg",
                                    24)["light"]["data"]},
        "dark": {"type": "svg",
                 "data": image_set("murmeli_panel.svg",
                                   "murmeli_panel_w.svg",
                                   24)["dark"]["data"]},
        "categoryIcon": {
            "light": {"width": 16, "height": 16,
                      "bytes": read_b64("murmeli_panel_16.png")},
            "dark": {"width": 16, "height": 16,
                     "bytes": read_b64("murmeli_panel_w_16.png")}},
        "projectIcon": {
            "light": {"width": 24, "height": 24,
                      "bytes": read_b64("murmeli_panel_24.png")},
            "dark": {"width": 24, "height": 24,
                     "bytes": read_b64("murmeli_panel_w_24.png")},
            "icoData": read_b64("murmeli_panel.ico")}}
    proj = {
        "host": HOST,
        "id": PROJECT_ID,
        "identity": {
            "name": "MURMELIPanel",
            "version": version,
            "description": (
                "MURMELI " + VERSION_LABEL + " panel: the MURMELI "
                "terrain tools (swisstopo import, analysis, water, "
                "site plans) in a Rhino side panel, without "
                "Grasshopper. Command: Murmeli."),
            "copyright": "Copyright (c) 2025-2026 ETH Zurich",
            "license": "MIT",
            "url": "https://dennishaus.github.io/MURMELI/",
            "publisher": {"name": "Dennis H\u00e4usler",
                          "url": "https://github.com/DennisHaus"},
            "image": ident_img},
        "codes": codes,
        "libraries": [{"type": "uri", "library": {
            "base": "lib/murmeli_panel/",
            "language": {"id": "*.*.python",
                         "version": "3.*.*"}}}],
        "settings": {
            "buildPath": "build/",
            "buildTarget": {"host": {"name": "Rhino3D",
                                     "version": "8"},
                            "slug": "rh8", "title": "Rhino3D (8.*)"},
            "publishTarget": {"title": "McNeel Yak Server"}}}
    with open(PROJECT, "w", newline="\n") as fh:
        json.dump(proj, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


# ======================================================= build

def rhinocode(path):
    for p in ([path] if path else []) + RHINOCODE:
        if p and os.path.isfile(p):
            return p
    return None


def build_plugin(rc, version):
    bdir = os.path.join(OUT, "build")
    cmd = [rc, "project", "build", PROJECT, "--buildversion",
           version, "--buildpath", bdir]
    print(">", " ".join('"%s"' % c if " " in c else c
                        for c in cmd))
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit("rhinocode failed ({})".format(r.returncode))
    yaks = sorted(glob.glob(os.path.join(bdir, "**", "*.yak"),
                            recursive=True), key=os.path.getmtime)
    rhps = glob.glob(os.path.join(bdir, "**", "*.rhp"),
                     recursive=True)
    if not yaks:
        sys.exit("no .yak in " + bdir)
    dst = os.path.join(PKG, "MURMELI_1.0_beta_Panel.yak")
    shutil.copy2(yaks[-1], dst)
    print("package:", dst)
    for p in rhps:
        print("plug-in:", p)


PACKAGE_NAME = "murmelipanel"
YAK_VERSION = "1.0.0-beta.6"
MANIFEST = """name: murmelipanel
version: {version}
authors:
- Dennis H\u00e4usler
description: >
  MURMELI {label} panel for Rhino 8: the MURMELI terrain tools
  (swisstopo download, LiDAR and XYZ import, site plan,
  orthophoto, contours, hachures, sections, slope analysis,
  flood) in a docked panel, without Grasshopper. Command:
  Murmeli.
url: https://dennishaus.github.io/MURMELI/
icon: icon.png
keywords:
- murmeli
- terrain
- landscape
- swisstopo
- lidar
- guid:{guid}
"""


def package(version):
    """Rhino package: C# plug-in + Python panel, zipped."""
    import zipfile
    rhp = os.path.join(HERE, "plugin", "bin", "MURMELIPanel.rhp")
    if not os.path.isfile(rhp):
        sys.exit("missing " + rhp + " (run plugin/build_plugin.py)")
    files = [(rhp, "MURMELIPanel.rhp"),
             (os.path.join(HERE, "icons", "murmeli_panel_48.png"),
              "icon.png")]
    for f in ("attach.py", "window.py"):
        files.append((os.path.join(HERE, "plugin", "python", f),
                      "python/" + f))
    lib = os.path.join(OUT, "lib", "murmeli_panel")
    for f in sorted(glob.glob(os.path.join(lib, "*.py"))):
        files.append((f, "python/murmeli_panel/" +
                      os.path.basename(f)))
    manifest = MANIFEST.format(version=version,
                               label=VERSION_LABEL,
                               guid=PROJECT_ID)
    outs = []
    for name in ("MURMELI_1.0_beta_Panel.yak",
                 "MURMELI_1.0_beta_Panel.zip"):
        dst = os.path.join(PKG, name)
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("manifest.yml", manifest)
            for src, arc in files:
                z.write(src, arc)
        outs.append(dst)
        print("package:", dst, os.path.getsize(dst) // 1024, "kB")
    return outs


SITE = site_sections()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tools", default=FIRST_TOOLS,
                    help="numbers, comma separated, or 'all'")
    ap.add_argument("--version", default=VERSION)
    ap.add_argument("--package", action="store_true",
                    help="pack the plug-in package (.yak, .zip)")
    ap.add_argument("--build", action="store_true",
                    help="build the Script Editor project with "
                    "rhinocode (needs Rhino)")
    ap.add_argument("--rhinocode", default="",
                    help="path of rhinocode (found by default)")
    a = ap.parse_args()

    gh = ghuser_scripts()
    asm = assembled_scripts()
    if a.tools == "all":
        tools = sorted(set(gh) | set(asm))
        tools = [t for t in tools if t[:2] not in SKIP]
    else:
        tools = [t.strip().zfill(2) for t in a.tools.split(",")
                 if t.strip()]
    specs, codes = {}, {}
    bad = 0
    for t in tools:
        rec = gh.get(t)
        if t in asm:
            key, p = asm[t]
            with open(p) as fh:
                code = fh.read()
            src = "scripts/" + os.path.basename(p)
        elif rec:
            code = rec["code"]
            key = rec["key"]
            src = "UserObjects/" + rec["from"]
        else:
            sys.exit("no script for tool " + t)
        spec, problems = make_spec(t, code, rec, key)
        specs[t], codes[t] = spec, code
        print("{} {:<22} {:<20} {} in, {} out  <- {}".format(
            t, spec["name"], spec["section"], len(spec["inputs"]),
            len(spec["outputs"]), src))
        for p in problems:
            print("   check:", p)
        bad += len(problems)

    lib = os.path.join(OUT, "lib", "murmeli_panel")
    os.makedirs(lib, exist_ok=True)
    for f in glob.glob(os.path.join(lib, "*.py")):
        os.remove(f)
    shutil.rmtree(os.path.join(lib, "__pycache__"),
                  ignore_errors=True)
    for f in glob.glob(os.path.join(HERE, "murmeli_panel", "*.py")):
        shutil.copy2(f, lib)
    boot = ""
    bp = os.path.join(SRC, "lib", "boot.py")
    if os.path.isfile(bp):
        with open(bp) as fh:
            boot = fh.read()
    write_data(os.path.join(lib, "tools_data.py"), tools, specs,
               codes, boot)
    cdir = os.path.join(OUT, "commands")
    os.makedirs(cdir, exist_ok=True)
    for _, fn in COMMANDS:
        shutil.copy2(os.path.join(HERE, "commands", fn), cdir)
    write_project(a.version)
    print("project:", PROJECT)
    print("tools:", len(tools), " to check:", bad)
    if a.package:
        package(YAK_VERSION)
    if a.build:
        rc = rhinocode(a.rhinocode)
        if rc is None:
            sys.exit("rhinocode not found; pass --rhinocode PATH")
        build_plugin(rc, a.version)


if __name__ == "__main__":
    main()
