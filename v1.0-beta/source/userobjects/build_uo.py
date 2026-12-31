"""Build drag-and-drop .ghuser user objects for MURMELI 1.0."""
import ast, base64, glob, json, os, re, sys, uuid, zlib
import ghio, ghw

HERE = os.path.dirname(os.path.abspath(__file__))
DESC = {}

NAMES = {
 "00": ("MURMELI Installer", "Install"),
 "01": ("swisstopo Download", "swisstopo"),
 "02": ("swisstopo SWISSIMAGE", "Image"),
 "03": ("Import LAS LAZ COPC", "LAS"),
 "04": ("Import XYZ", "XYZ"), "05": ("Import DXF", "DXF"),
 "06": ("Astra 2 Scan", "Astra2"),
 "07": ("Scan Alignment", "Align"),
 "08": ("Point Combiner", "Combine"), "09": ("Point Thinner", "Thin"),
 "10": ("Ground Filter", "Ground"),
 "11": ("Point Cloud Clipper", "PtClip"),
 "12": ("Point z-Value Max", "zMax"),
 "13": ("Point z-Value Min", "zMin"),
 "14": ("Cloud to Mesh", "C>M"), "15": ("Mesh to Cloud", "M>C"),
 "16": ("Mesh Clipper", "MClip"), "17": ("Mesh Flipper", "Flip"),
 "18": ("Mesh to Brep", "M>B"), "19": ("Mesh to df", "M>df"),
 "20": ("Shift to Zero", "Shift"),
 "21": ("Shift Z to Zero", "ShiftZ"),
 "22": ("Print Tiles", "Tiles"),
 "23": ("Print Check", "Check"),
 "24": ("Contours", "Cont"), "25": ("Hachures", "Hach"),
 "26": ("Section", "Sec"), "27": ("Section Series", "SecS"),
 "28": ("Slope Analysis", "Slope"),
 "29": ("Terrain Classes", "Class"), "30": ("Viewshed", "View"),
 "31": ("Cut and Fill", "C/F"), "32": ("Deviation", "Dev"),
 "33": ("Flow Lines", "Flow"),
 "34": ("Water Accumulation", "Water"),
 "35": ("Watershed", "Shed"),
 "36": ("Wetness Index", "WetI"), "37": ("Erosion Risk", "ErosR"),
 "38": ("Wetness Event", "WetE"), "39": ("Flood", "Flood"),
 "40": ("Legend", "Legend"),
 "41": ("Relative Point", "RelPt"), "42": ("Relative Path", "RelPa"),
 "43": ("Relative Area", "RelAr"),
 "44": ("Absolute Point", "AbsPt"), "45": ("Absolute Path", "AbsPa"),
 "46": ("Absolute Surface", "AbsSrf"),
 "47": ("Smooth", "Smooth"), "48": ("Noise", "Noise"),
 "49": ("Wave", "Wave"), "50": ("Pattern", "Pattern"),
 "51": ("Stamp", "Stamp"), "52": ("Drape", "Drape"),
 "53": ("Route", "Route"), "54": ("Erosion", "Erosion"),
 "55": ("Traces", "Traces"), "56": ("Bands", "Bands"),
 "57": ("Space-Time Stack", "Stack"),
 "58": ("Displacement", "Disp"),
 "59": ("Site Plan", "Site"), "60": ("Wetness over Time", "WetT"),
 "66": ("Chart", "Chart"),
 "67": ("Astra 2 Rig", "Rig"),
 "68": ("Gradient", "Grad"),
"69": ("Pattern Fill", "PatFill"), "70": ("Symbols", "Symb"),
"71": ("Orthophoto", "Ortho"), "72": ("Overlay", "Ovl"),
"73": ("Currents", "Curr"), "74": ("Phases", "Phase"),
"75": ("Space to Be Filled", "Fill"),
"76": ("Flood Levels", "FLev"), "77": ("Growth", "Grow"),
"78": ("Adjust", "Adjust"),
"79": ("River Network", "Rivers"),
"80": ("Web Simulation", "WebSim"),
"81": ("Earthworks", "Earth"),
 "82": ("Handheld Scan", "Handheld"),
 "61": ("Export STL", "STL"), "62": ("Export Cloud", "ExpCld"),
 "63": ("Export G-code", "Gcode"), "64": ("Export PDF", "PDF"),
 "65": ("Export Video", "Video"),
 "83": ("Painted View", "Painted"),
 "84": ("Sun and Shade", "Sun"),
 "85": ("Tree Finder", "Trees"),
 "86": ("Run-Out", "RunOut"),
 "87": ("Time Travel", "Past"),
 "88": ("Painted Film", "PFilm"),
}
# subcategory and exposure group (2 primary ... 32)
GROUPS = [
 (0, 0, "0 Installer", 2),
 (1, 1, "1 Import", 2), (59, 59, "1 Import", 2),
 (71, 71, "1 Import", 2), (79, 79, "1 Import", 2),
 (87, 87, "1 Import", 2),
 (3, 4, "1 Import", 4), (5, 5, "1 Import", 8),
 (6, 6, "1 Import", 16), (67, 67, "1 Import", 16),
 (82, 82, "1 Import", 16),
 (2, 2, "2 Tools", 2), (8, 13, "2 Tools", 2),
 (85, 85, "2 Tools", 2),
 (14, 15, "2 Tools", 4), (16, 19, "2 Tools", 8),
 (7, 7, "2 Tools", 16), (20, 21, "2 Tools", 16),
 (22, 23, "2 Tools", 32),
 (69, 70, "2 Tools", 64), (72, 72, "2 Tools", 64),
 (40, 40, "2 Tools", 64), (66, 66, "2 Tools", 64),
 (68, 68, "2 Tools", 64),
 (24, 27, "3a Spatial Analysis", 2),
 (28, 32, "3a Spatial Analysis", 4),
 (33, 35, "3a Spatial Analysis", 8),
 (36, 37, "3a Spatial Analysis", 16),
 (38, 38, "3b Temporal Analysis", 2),
 (60, 60, "3b Temporal Analysis", 2),
 (39, 39, "3b Temporal Analysis", 4),
 (73, 73, "3b Temporal Analysis", 4),
 (80, 80, "3b Temporal Analysis", 4),
 (55, 56, "3b Temporal Analysis", 8),
 (57, 58, "3b Temporal Analysis", 16),
 (84, 84, "3b Temporal Analysis", 32),
 (86, 86, "3b Temporal Analysis", 64),
 (41, 43, "4a Spatial Design", 2),
 (44, 46, "4a Spatial Design", 4),
 (47, 52, "4a Spatial Design", 8),
 (53, 53, "4a Spatial Design", 16),
 (81, 81, "4a Spatial Design", 32),
 (54, 54, "4b Temporal Design", 2),
 (77, 77, "4b Temporal Design", 2),
 (74, 74, "4b Temporal Design", 4),
 (75, 76, "4b Temporal Design", 8),
 (78, 78, "4b Temporal Design", 16),
 (61, 65, "5 Export", 2), (83, 83, "5 Export", 4),
 (88, 88, "5 Export", 4),
]
FORM_POINT = [("cls", 1), ("ground", 0), ("refine", 0), ("res", 0)]
OBJ = "1c282eeb-dd16-439f-94e4-7d92b542fe8b"
# GeometryBase hint: Rhino 8 hands over each geometry as one
# object. With the 'object' hint a point cloud is unpacked into
# a list of points and the conversion fails.
GEO = "c37956f4-d39c-49c7-af71-1e87f8031b26"
SCRIPT_BASE = "c9b2d725-6f87-4b07-af90-bd9aefef68eb"


def g():
    return str(uuid.uuid4())


def parse(doc):
    m = re.search(r"\nINPUTS[^\n]*\n(.*?)\nOUTPUTS[^\n]*\n(.*?)"
                  r"(\n\s*\n|\n-{5}|$)", doc, re.S)
    ins = []
    for line in m.group(1).split("\n"):
        mm = re.match(r"^  ([a-z_]\w*(?:, [a-z_]\w*)*)\s+(.*)$", line)
        if not mm:
            continue
        names, rest = mm.group(1).split(", "), mm.group(2)
        if rest.startswith("see Form Point"):
            have = {n for n, a in ins}
            want = set(names)
            ins += [(n, a) for n, a in FORM_POINT
                    if n in want and n not in have]
            continue
        acc = 1 if "List Access" in rest else 0
        ins += [(n, acc) for n in names]
    out_txt = m.group(2)
    first = out_txt.strip().split("\n")[0]
    if "," in first:
        outs = [x.strip() for x in out_txt.replace("\n", " ")
                .split(",") if x.strip()]
    else:
        outs = [l.split()[0] for l in out_txt.split("\n")
                if re.match(r"^  \w", l)]
    return ins, outs


def geo_inputs(doc):
    """Names of inputs declared as GeometryBase."""
    m = re.search(r"\nINPUTS[^\n]*\n(.*?)\nOUTPUTS", doc, re.S)
    out = set()
    for line in m.group(1).split("\n"):
        mm = re.match(r"^  ([a-z_]\w*(?:, [a-z_]\w*)*)\s+(.*)$",
                      line)
        if mm and "GeometryBase" in mm.group(2):
            out.update(mm.group(1).split(", "))
    return out


def summary(doc):
    paras = doc.split("\n\n")
    for p in paras[1:]:
        if "Rhino 8" in p and len(p) < 80:
            continue
        txt = " ".join(x.strip() for x in p.split("\n"))
        return txt
    return paras[0]


def attrs():
    return {"name": "Attributes", "index": -1, "items": [
        ("Bounds", -1, 35, bytes(16)),
        ("Pivot", -1, 31, bytes(8)),
        ("Selected", -1, 1, False)], "chunks": []}


def param(kind, idx, name, desc, acc, geo=False):
    items = []
    if acc:
        items.append(("Access", -1, 3, acc))
    items += [
        ("AllowTreeAccess", -1, 1, kind == "InputParam"),
        ("Description", -1, 10, desc),
        ("InstanceGuid", -1, 9, g()),
        ("Name", -1, 10, name),
        ("NickName", -1, 10, name),
        ("Optional", -1, 1, kind == "InputParam"),
        ("ScriptParamAccess", -1, 3, acc),
        ("ScriptParameterVersion", -1, 3, 2),
        ("ShowTypeHints", -1, 1, True),
        ("SourceCount", -1, 3, 0),
        ("ToolTip", -1, 10, ""),
        ("TypeHintID", -1, 9, GEO if geo else OBJ)]
    if geo:
        conv_items = [("AssemblyName", -1, 10, "RhinoCommon"),
                      ("TypeName", -1, 10,
                       "Rhino.Geometry.GeometryBase")]
    else:
        conv_items = [
            ("AssemblyName", -1, 10, "System.Private.CoreLib"),
            ("TypeName", -1, 10, "System.Object")]
    conv = {"name": "ConverterData", "index": -1,
            "items": conv_items, "chunks": []}
    return {"name": kind, "index": idx, "items": items,
            "chunks": [attrs(), conv]}


def build(path, tmpl_editor, PKG, OUT, fn=None):
    key = os.path.basename(path)[8:-3]
    num = key[:2]
    src = open(path).read()
    doc = ast.get_docstring(ast.parse(src)) or ""
    ins, outs = parse(doc)
    d = dict(DESC.get(key, {}))
    if not d:
        tree = ast.parse(src)
        for node in tree.body:
            if isinstance(node, ast.Assign) and getattr(
                    node.targets[0], "id", "") == "DESCRIPTIONS":
                d = ast.literal_eval(node.value)
    d.setdefault("info", "Status, hints and results as text.")
    name, nick = NAMES[num]
    sub, expo = [(s, e) for a, b, s, e in GROUPS
                 if a <= int(num) <= b][0]
    text = summary(doc)
    # ribbon icon follows the set (black / white); the icon on
    # the canvas stays black, components there are always light
    icon = open("%s/icons/%s/%s.png" % (PKG, ICONS, key),
                "rb").read()
    canvas_icon = open("%s/icons/png_24/%s.png" % (PKG, key),
                       "rb").read()
    code = src.replace("\r\n", "\n").replace("\n", "\r\n")
    pdata = [("InputCount", -1, 3, len(ins))]
    pdata += [("InputId", i, 9, "08908df5-fa14-4982-9ab2-1aa0927566aa")
              for i in range(len(ins))]
    pdata += [("OutputCount", -1, 3, len(outs))]
    pdata += [("OutputId", i, 9,
               "08908df5-fa14-4982-9ab2-1aa0927566aa")
              for i in range(len(outs))]
    geo = geo_inputs(doc)
    pch = [param("InputParam", i, n, d.get(n, ""), a, n in geo)
           for i, (n, a) in enumerate(ins)]
    pch += [param("OutputParam", i, n, d.get(n, ""), 0)
            for i, n in enumerate(outs)]
    inner = {"name": "UserObject", "index": -1, "items": [
        ("Description", -1, 10, text),
        ("GraftStandardOutputLines", -1, 1, True),
        ("IconOverride", -1, 37, canvas_icon),
        ("InstanceGuid", -1, 9, g()),
        ("MarshGuids", -1, 1, True),
        ("MarshInputs", -1, 1, True),
        ("MarshOutputs", -1, 1, True),
        ("Name", -1, 10, name),
        ("NickName", -1, 10, nick),
        ("ScriptComponentVersion", -1, 3, 3),
        ("Tooltip", -1, 10, ""),
        ("UsingLibraryInputParam", -1, 1, False),
        ("UsingScriptInputParam", -1, 1, False),
        ("UsingScriptOutputParam", -1, 1, False),
        ("UsingStandardOutputParam", -1, 1, False)],
        "chunks": [attrs(),
                   {"name": "ParameterData", "index": -1,
                    "items": pdata, "chunks": pch},
                   {"name": "Script", "index": -1, "items": [
                       ("MarshGuids", -1, 1, True),
                       ("MarshInputs", -1, 1, True),
                       ("MarshOutputs", -1, 1, True),
                       ("Text", -1, 10, base64.b64encode(
                           code.encode("utf-8")).decode()),
                       ("Title", -1, 10, "Script")],
                    "chunks": [{"name": "LanguageSpec", "index": -1,
                                "items": [
                                    ("Taxon", -1, 10, "*.*.python"),
                                    ("Version", -1, 10, "3.*")],
                                "chunks": []}]},
                   tmpl_editor]}
    obj = ghw.deflate(ghw.w_chunk(inner))
    outer = {"name": "UserObject", "index": -1, "items": [
        ("BaseID", -1, 9, SCRIPT_BASE),
        ("Category", -1, 10, "MURMELI"),
        ("Description", -1, 10, text),
        ("Exposure", -1, 3, expo),
        ("Icon", -1, 20, icon),
        ("InstanceGuid", -1, 9, g()),
        ("Name", -1, 10, name),
        ("NickName", -1, 10, nick),
        ("Object", -1, 20, obj),
        ("SubCategory", -1, 10, sub)], "chunks": []}
    fn = fn or "%s/MURMELI %s %s.ghuser" % (OUT, num, name)
    open(fn, "wb").write(ghw.deflate(ghw.w_chunk(outer)))
    return fn, ins, outs, d


def editor_chunk(template):
    tmpl = ghio.load(template)
    tsub = ghio.read_archive(zlib.decompress(
        bytes(ghio.item(tmpl, "Object")), -15))
    return ghio.child(tsub, "ScriptEditor")


ICONS = "png_24"


def main(PKG, OUT, TEMPLATE, icons="png_24"):
    global ICONS
    ICONS = icons
    DESC.update(json.load(open(os.path.join(HERE, "desc.json"))))
    os.makedirs(OUT, exist_ok=True)
    editor = editor_chunk(TEMPLATE)
    missing = 0
    for f in sorted(glob.glob(PKG + "/scripts/MURMELI_*.py")):
        fn, ins, outs, d = build(f, editor, PKG, OUT)
        nod = [n for n, a in ins if not d.get(n)] + \
              [n for n in outs if not d.get(n)]
        missing += len(nod)
        print(os.path.basename(fn), len(ins), "in", len(outs),
              "out", ("no desc: " + ",".join(nod)) if nod else "")
    print("missing descriptions:", missing)


if __name__ == "__main__":
    main(*sys.argv[1:5])
