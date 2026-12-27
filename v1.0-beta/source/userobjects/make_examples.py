"""Example Grasshopper files (.gh) built from the MURMELI user
objects: components placed and wired, values in Panels, actions
on Buttons, notes in Panels, titles as Scribbles.

python3 make_examples.py <PKG> <OUT folder>
"""
import os, sys, struct, uuid, zlib, glob, datetime
import ghio, ghw

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_BASE = "c9b2d725-6f87-4b07-af90-bd9aefef68eb"
PANEL = "59e0b89a-e487-49f8-bab8-b5bab16be14c"
BUTTON = "a8b97322-2d53-47cd-905e-b932c3ccd74e"
CURVE = "d5967b9f-e8ee-436b-a8ad-29fdcecf32d5"
POINT = "fbac3e32-f100-4292-8692-77240a42fd1a"
SCRIBBLE = "7f5c6c55-f846-4a08-9c9a-cfdc285cc6fe"
TEMPLATE = "/home/claude/dbt-ethz/docofossor/examples/dfNoise.gh"


def g():
    return str(uuid.uuid4())


def rectf(x, y, w, h):
    return struct.pack("<4f", x, y, w, h)


def ptf(x, y):
    return struct.pack("<2f", x, y)


def attrs(x, y, w=0, h=0, extra=()):
    return {"name": "Attributes", "index": -1, "items": [
        ("Bounds", -1, 35, rectf(x, y, w, h)),
        ("Pivot", -1, 31, ptf(x, y))] + list(extra), "chunks": []}


class Example(object):
    def __init__(self, uo):
        self.uo = uo            # number -> user object path
        self.objs = []          # (GUID, Name, container chunk)

    # ---------------------------------------------- components
    def comp(self, num, x, y):
        """Component with its top left corner at x, y."""
        outer = ghio.load(self.uo[num])
        inner = ghio.read_archive(zlib.decompress(
            bytes(ghio.item(outer, "Object")), -15))
        inner["name"] = "Container"
        self._set(inner, "InstanceGuid", g())
        pdata = ghio.child(inner, "ParameterData")
        ins, outs, order = {}, {}, []
        for ch in pdata["chunks"]:
            self._set(ch, "InstanceGuid", g())
            nm = ghio.item(ch, "Name")
            if ch["name"] == "InputParam":
                ins[nm] = ch
                order.append(nm)
            else:
                outs[nm] = ch
        n = max(len(ins), len(outs), 1)
        h = 20.0 * n
        lin = max([len(k) for k in ins] or [2])
        lout = max([len(k) for k in outs] or [2])
        w = 48 + 6.2 * (lin + lout)
        for ch in inner["chunks"]:
            if ch["name"] == "Attributes":
                ch["items"] = attrs(x + w / 2, y + h / 2)["items"]
        rows = {nm: y + (k + 0.5) * h / max(len(order), 1)
                for k, nm in enumerate(order)}
        node = {"ins": ins, "outs": outs, "num": num, "x": x, "y": y,
                "w": w, "h": h, "rows": rows}
        self.objs.append((SCRIPT_BASE, "Script", inner))
        return node

    def place(self, col, num):
        """Next component in a column (dict with x, y)."""
        node = self.comp(num, col["x"], col["y"])
        col["y"] += node["h"] + 70
        return node

    def note_in(self, col, text, w=None):
        w = w or col.get("w", 260)
        lines = sum(1 + len(l) // int(w / 5.2)
                    for l in text.split("\n"))
        h = 14 + 11 * lines
        self.note(text, col["x"], col["y"], w, h)
        col["y"] += h + 25

    @staticmethod
    def _set(ch, name, v):
        for k, it in enumerate(ch["items"]):
            if it[0] == name:
                ch["items"][k] = (it[0], it[1], it[2], v)
                return
        raise KeyError(name)

    # ------------------------------------------------- objects
    def _simple(self, gid, name, nick, x, y, w, h, items=(),
                chunks=(), desc=""):
        iid = g()
        c = {"name": "Container", "index": -1, "items": [
            ("Description", -1, 10, desc),
            ("InstanceGuid", -1, 9, iid),
            ("Name", -1, 10, name),
            ("NickName", -1, 10, nick),
            ("Optional", -1, 1, False),
            ("SourceCount", -1, 3, 0)] + list(items),
            "chunks": [attrs(x, y, w, h)] + list(chunks)}
        self.objs.append((gid, name, c))
        return {"guid": iid}

    def panel(self, text, x, y, w=120, h=22, nick="", note=False):
        props = {"name": "PanelProperties", "index": -1, "items": [
            ("Colour", -1, 36, bytes([255, 255, 255, 255]) if not note
             else bytes([200, 245, 255, 255])),
            ("DrawIndices", -1, 1, False),
            ("DrawPaths", -1, 1, False),
            ("Multiline", -1, 1, bool(note)),
            ("SpecialCodes", -1, 1, False),
            ("Stream", -1, 1, False),
            ("Wrap", -1, 1, True)],
            "chunks": [{"name": "Font", "index": -1, "items": [
                ("Family", -1, 10, "Arial"),
                ("Size", -1, 5, 8.0 if note else 8.0)],
                "chunks": []}]}
        node = self._simple(PANEL, "Panel", nick, x, y, w, h, [
            ("ScrollRatio", -1, 6, 0.0),
            ("UserText", -1, 10, text)], [props],
            "A panel for custom notes and text values")
        a = self.objs[-1][2]["chunks"][0]
        a["items"] += [("MarginLeft", -1, 3, 0),
                       ("MarginRight", -1, 3, 0),
                       ("MarginTop", -1, 3, 0)]
        return node

    def note(self, text, x, y, w=260, h=None):
        lines = sum(1 + len(l) // 52 for l in text.split("\n"))
        return self.panel(text, x, y, w, h or 14 + 11 * lines,
                          note=True)

    def button(self, x, y, nick):
        return self._simple(BUTTON, "Button", nick, x, y, 66, 22, [
            ("ExpressionNormal", -1, 10, "False"),
            ("ExpressionPressed", -1, 10, "True")],
            desc="Button object with two values")

    def curve(self, x, y, nick):
        return self._simple(CURVE, "Curve", nick, x, y, 50, 20,
                            desc="Contains a collection of generic "
                                 "curves")

    def point(self, x, y, nick):
        return self._simple(POINT, "Point", nick, x, y, 50, 20,
                            desc="Contains a collection of three-"
                                 "dimensional points")

    def title(self, text, x, y, size=26):
        w = len(text) * size * 0.58
        h = size * 1.4
        c = {"name": "Container", "index": -1, "items": [
            ("Bold", -1, 1, True),
            ("Ca", -1, 31, ptf(x, y)),
            ("Cb", -1, 31, ptf(x + w, y)),
            ("Cc", -1, 31, ptf(x + w, y + h)),
            ("Cd", -1, 31, ptf(x, y + h)),
            ("Description", -1, 10, "A quick note"),
            ("Font", -1, 10, "Arial"),
            ("InstanceGuid", -1, 9, g()),
            ("Italic", -1, 1, False),
            ("Name", -1, 10, "Scribble"),
            ("NickName", -1, 10, "Scribble"),
            ("Size", -1, 5, float(size)),
            ("Text", -1, 10, text)],
            "chunks": [attrs(x, y, w, h)]}
        self.objs.append((SCRIBBLE, "Scribble", c))

    # --------------------------------------------------- wires
    def wire(self, src, out_name, dst, in_name):
        if "outs" in src:
            sg = ghio.item(src["outs"][out_name], "InstanceGuid")
        else:
            sg = src["guid"]
        ip = dst["ins"][in_name]
        n = ghio.item(ip, "SourceCount") or 0
        ip["items"].append(("Source", n, 9, sg))
        self._set(ip, "SourceCount", n + 1)

    def value(self, dst, in_name, text, w=None, dx=0):
        """Panel with a value, left of the input it feeds."""
        n = text.count("\n") + 1
        w = w or max(30, 7 * max(len(l) for l in text.split("\n"))
                     + 12)
        h = 8 + 11 * n
        y = dst["rows"][in_name] - h / 2
        p = self.panel(text, dst["x"] - w - 25 - dx, y, w, h)
        self.wire(p, None, dst, in_name)
        return p

    def button_for(self, dst, in_name):
        y = dst["rows"][in_name] - 11
        b = self.button(dst["x"] - 66 - 25, y, in_name)
        self.wire(b, None, dst, in_name)
        return b

    def param_for(self, dst, in_name, kind, nick):
        y = dst["rows"][in_name] - 10
        mk = self.curve if kind == "curve" else self.point
        p = mk(dst["x"] - 60 - 25, y, nick)
        self.wire(p, None, dst, in_name)
        return p

    # ---------------------------------------------------- save
    def save(self, path, name, desc):
        tmpl = ghio.load(TEMPLATE)
        root = {"name": "Root", "index": -1,
                "items": tmpl["items"], "chunks": []}
        tdef = ghio.child(tmpl, "Definition")
        objs = {"name": "DefinitionObjects", "index": -1,
                "items": [("ObjectCount", -1, 3, len(self.objs))],
                "chunks": []}
        for k, (gid, nm, c) in enumerate(self.objs):
            objs["chunks"].append({
                "name": "Object", "index": k,
                "items": [("GUID", -1, 9, gid), ("Name", -1, 10, nm)],
                "chunks": [c]})
        head = ghio.child(tdef, "DocumentHeader")
        self._set(head, "DocumentID", g())
        props = ghio.child(tdef, "DefinitionProperties")
        self._set(props, "Name", name)
        self._set(props, "Description", desc)
        author = {"name": "Author", "index": -1, "items": [
            ("Company", -1, 10, "studio komaba"),
            ("Name", -1, 10, "Dennis Häusler"),
            ("Website", -1, 10, "github.com/DennisHaus/MURMELI")],
            "chunks": []}
        libs = {"name": "GHALibraries", "index": -1,
                "items": [("Count", -1, 3, 0)], "chunks": []}
        defn = {"name": "Definition", "index": -1,
                "items": tdef["items"],
                "chunks": [head, props,
                           ghio.child(tdef, "RcpLayout"), author,
                           libs, objs]}
        root["chunks"] = [defn]
        open(path, "wb").write(ghw.deflate(ghw.w_chunk(root)))
        return path


# ---------------------------------------------------- examples
def cols(*xs):
    return [{"x": x, "y": 0.0, "w": 260} for x in xs]


def head(e, title, text):
    e.title(title, 0, -150)
    e.note(text, 0, -100, 640, 60)


def terrain_source(e, c, product="1"):
    """swisstopo Download -> Import XYZ: a terrain mesh from the
    map, no geometry needed."""
    e.note_in(c, "1  Press 'browse': the swisstopo map opens in "
              "your web browser. Draw the area (a few hundred "
              "metres to start) and press 'Use this area'.\n"
              "2  Press 'download'; the tiles are saved to "
              "Documents/MURMELI/swisstopo.\n3  Import XYZ reads "
              "them; 'mesh' is the terrain.", 300)
    c["x"] += 100
    dl = e.place(c, "01")
    e.button_for(dl, "browse")
    e.value(dl, "product", product)
    e.button_for(dl, "download")
    imp = e.place(c, "04")
    e.wire(dl, "files", imp, "path")
    e.value(imp, "pct", "100")
    return dl, imp


def ex1(e):
    head(e, "Site model and site plan",
         "From the swisstopo map to a terrain with a site plan, "
         "orthophoto, contours, hachures and a slope overlay. "
         "Everything stays in LV95; connect 'shift' to the "
         "'origin' inputs to work near 0/0.")
    a, b, c, d = cols(0, 560, 1000, 1400)
    dl, imp = terrain_source(e, a)
    site = e.place(b, "59")
    e.wire(imp, "mesh", site, "terrain")
    e.wire(dl, "area_out", site, "area")
    e.value(site, "roof_plan", "True")
    e.value(site, "fill", "True")
    e.button_for(site, "bake")
    orth = e.place(b, "71")
    e.wire(dl, "area_out", orth, "area")
    e.value(orth, "pixel", "0.5")
    e.button_for(orth, "run")
    cont = e.place(c, "24")
    e.wire(imp, "mesh", cont, "terrain")
    e.value(cont, "step", "1")
    e.value(cont, "drop_small", "True")
    hach = e.place(c, "25")
    e.wire(imp, "mesh", hach, "terrain")
    e.value(hach, "scale", "1000")
    slope = e.place(c, "28")
    e.wire(imp, "mesh", slope, "terrain")
    e.note_in(d, "Overlay: the slope colours laid over the "
              "orthophoto like a Photoshop layer ('mode' 1 = "
              "multiply).", 240)
    d["x"] += 60
    ovl = e.place(d, "72")
    e.wire(slope, "mesh", ovl, "layer")
    e.wire(orth, "mesh", ovl, "base")
    e.value(ovl, "opacity", "0.5")


def ex2(e):
    head(e, "Water on the terrain",
         "Where water runs and collects: flow lines, the "
         "catchment above a point, the wet ground, a heavy rain "
         "as a flood and a year of real rain from MeteoSwiss. "
         "The films go to Export Video.")
    a, b, c, d = cols(0, 560, 1000, 1420)
    dl, imp = terrain_source(e, a)
    flow = e.place(b, "33")
    e.wire(imp, "mesh", flow, "terrain")
    e.value(flow, "motion", "1")
    e.note_in(b, "Right-click 'outlet' > Set one Point: the "
              "catchment above it is drawn.", 260)
    shed = e.place(b, "35")
    e.wire(imp, "mesh", shed, "terrain")
    e.param_for(shed, "pts", "point", "outlet")
    wet = e.place(b, "36")
    e.wire(imp, "mesh", wet, "terrain")
    fl = e.place(c, "39")
    e.wire(imp, "mesh", fl, "terrain")
    e.value(fl, "rain", "60")
    e.value(fl, "hours", "1")
    wpt = e.place(c, "60")
    e.wire(imp, "mesh", wpt, "terrain")
    e.value(wpt, "station", "SMA")
    e.value(wpt, "start", "2025-01-01")
    e.value(wpt, "end", "2025-12-31")
    leg = e.place(d, "40")
    e.wire(fl, "legend", leg, "legend")
    e.note_in(d, "Connect the 'film' of Flow Lines or Wetness over "
              "Time to 'films' instead, or several at once.", 260)
    vid = e.place(d, "65")
    e.wire(fl, "film", vid, "films")
    e.wire(imp, "mesh", vid, "terrain")
    e.value(vid, "seconds", "10")
    e.button_for(vid, "export")


def ex3(e):
    head(e, "Erosion: risk, process and drawing",
         "Erosion Risk shows where soil is lost; Erosion lets the "
         "terrain change over 200 years. Both drawn as hachures: "
         "heavy strokes and arrows where soil is carried away, "
         "dots where it is laid down. A section through every "
         "state, stacked in time.")
    a, b, c, d = cols(0, 560, 1000, 1420)
    dl, imp = terrain_source(e, a)
    risk = e.place(b, "37")
    e.wire(imp, "mesh", risk, "terrain")
    e.value(risk, "arrows", "15")
    ero = e.place(b, "54")
    e.wire(imp, "mesh", ero, "terrain")
    e.value(ero, "years", "200")
    e.value(ero, "save", "6")
    h1 = e.place(c, "25")
    e.wire(imp, "mesh", h1, "terrain")
    e.wire(risk, "field", h1, "field")
    e.value(h1, "scale", "1000")
    e.value(h1, "heads", "2")
    h2 = e.place(c, "25")
    e.wire(imp, "mesh", h2, "terrain")
    e.wire(ero, "field", h2, "field")
    e.value(h2, "scale", "1000")
    e.value(h2, "heads", "2")
    e.note_in(d, "Right-click 'cut' > Set one Curve: a line across "
              "the slope.", 260)
    sec = e.place(d, "26")
    e.wire(ero, "states", sec, "terrain")
    e.param_for(sec, "crv", "curve", "cut")
    e.wire(ero, "years_out", sec, "times")
    st = e.place(d, "57")
    e.wire(sec, "section", st, "states")
    e.wire(ero, "years_out", st, "times")
    vid = e.place(d, "65")
    e.wire(sec, "film", vid, "films")
    e.button_for(vid, "export")


def ex4(e):
    head(e, "River and floodplain",
         "River Network loads the rivers of the area and gives a "
         "line across each where it enters. Flood lets the water "
         "in there, Currents draws how it moves, Flood Levels "
         "shapes terraces that flood at different return periods.")
    a, b, c, d = cols(0, 560, 1000, 1400)
    dl, imp = terrain_source(e, a)
    riv = e.place(b, "79")
    e.wire(imp, "mesh", riv, "terrain")
    e.wire(dl, "area_out", riv, "area")
    e.note_in(b, "'discharge': one value per river, largest "
              "first. '20, 0' lets 20 m3/s into the largest and "
              "nothing into the others. 'discharge' of River "
              "Network shows the mean flow of each; a flood is "
              "many times higher.", 260)
    fl = e.place(b, "39")
    e.wire(imp, "mesh", fl, "terrain")
    e.value(fl, "hours", "1")
    e.value(fl, "after", "0")
    e.wire(riv, "inflow", fl, "inflow")
    e.value(fl, "discharge", "20\n0")
    cur = e.place(c, "73")
    e.wire(fl, "field", cur, "field")
    vid = e.place(d, "65")
    e.wire(cur, "film", vid, "films")
    e.button_for(vid, "export")
    e.note_in(c, "Set one closed Curve on 'terraces': where they "
              "go. 'levels' are water levels as heights (LV95), "
              "e.g. from Flood runs with different discharges; "
              "without them every 'step' m.", 260)
    lev = e.place(c, "76")
    e.wire(imp, "mesh", lev, "terrain")
    e.param_for(lev, "area", "curve", "terraces")
    e.value(lev, "periods", "1\n30\n100", dx=45)
    e.value(lev, "step", "0.5")


def ex5(e):
    head(e, "Designing in time",
         "A design as a sequence: an earthwork in phases, a hollow "
         "that floods fill event by event, the ground adjusted "
         "until no ponds remain, and trees growing for 50 years.")
    a, b, c, d = cols(0, 560, 1000, 1420)
    dl, imp = terrain_source(e, a)
    e.note_in(b, "Set one closed Curve on 'platform': the area of "
              "the earthwork (2 m deeper).", 260)
    rel = e.place(b, "43")
    e.wire(imp, "mesh", rel, "terrain")
    plat = e.param_for(rel, "crv", "curve", "platform")
    e.value(rel, "h", "-2")
    site = e.place(b, "59")
    e.wire(imp, "mesh", site, "terrain")
    e.wire(dl, "area_out", site, "area")
    ph = e.place(c, "74")
    e.wire(imp, "mesh", ph, "states")
    e.wire(rel, "result", ph, "states")
    e.value(ph, "times", "2027\n2035")
    e.value(ph, "at", "2027\n2030\n2035")
    e.note_in(c, "Set one Point on 'source' inside the hollow: "
              "where the water enters.", 260)
    sf = e.place(c, "75")
    e.wire(rel, "result", sf, "terrain")
    e.param_for(sf, "source", "point", "source")
    e.value(sf, "volume", "200")
    e.value(sf, "events", "6")
    adj = e.place(c, "78")
    e.wire(rel, "result", adj, "terrain")
    e.wire(plat, None, adj, "area")
    e.value(adj, "mode", "0")
    gr = e.place(c, "77")
    e.wire(site, "tree_points", gr, "places")
    e.wire(imp, "mesh", gr, "terrain")
    e.value(gr, "at", "0\n10\n30")
    e.note_in(d, "Swap the film: Space to Be Filled, Adjust or "
              "Growth 'film' into 'films'.", 260)
    vid = e.place(d, "65")
    e.wire(ph, "film", vid, "films")
    e.wire(imp, "mesh", vid, "terrain")
    e.button_for(vid, "export")


def ex6(e):
    head(e, "River in the window",
         "River Pulse, the web tool, runs in a window beside "
         "Grasshopper. The terrain goes there by itself, and the "
         "states of the river come back to the same place: cut, "
         "stacked in time and filmed. Exploratory, not calibrated.")
    a, b, c, d = cols(0, 560, 1000, 1420)
    dl, imp = terrain_source(e, a)
    riv = e.place(b, "79")
    e.wire(imp, "mesh", riv, "terrain")
    e.wire(dl, "area_out", riv, "area")
    e.note_in(c, "Press 'browse': River Pulse opens with your "
              "terrain. Set 'run' to True: the river runs for "
              "'until' hours and the states arrive here. Change the "
              "terrain or add walls, and it runs again. Flow "
              "and flood are estimated from the width of the "
              "river; set 'discharge' and 'peak' if you know "
              "them. 'site' 1 to 6 opens the other tools.", 260)
    web = e.place(c, "80")
    e.button_for(web, "browse")
    e.wire(imp, "mesh", web, "terrain")
    e.wire(riv, "inflow", web, "inflow")
    e.value(web, "site", "0")
    e.value(web, "run", "False")
    e.value(web, "until", "72")
    e.value(web, "count", "12")
    e.param_for(web, "protect", "curve", "protected bank")
    e.note_in(d, "Right-click 'cut' > Set one Curve: a line across "
              "the river.", 260)
    sec = e.place(d, "26")
    e.wire(web, "states", sec, "terrain")
    e.param_for(sec, "crv", "curve", "cut")
    e.wire(web, "times", sec, "times")
    st = e.place(d, "57")
    e.wire(web, "states", st, "states")
    e.wire(web, "times", st, "times")
    vid = e.place(d, "65")
    e.wire(web, "film", vid, "films")
    e.button_for(vid, "export")


EXAMPLES = [
    ("MURMELI 1 Site model and plan.gh", ex1,
     "swisstopo Download, Import XYZ, Site Plan, Orthophoto, "
     "Contours, Hachures, Slope Analysis, Overlay"),
    ("MURMELI 2 Water on the terrain.gh", ex2,
     "Flow Lines, Watershed, Wetness Index, Flood, Wetness over "
     "Time, Legend, Export Video"),
    ("MURMELI 3 Erosion.gh", ex3,
     "Erosion Risk, Erosion, Hachures with fields, Section of "
     "states, Space-Time Stack, Export Video"),
    ("MURMELI 4 River and floodplain.gh", ex4,
     "River Network, Flood with a river inflow, Currents, Flood "
     "Levels, Export Video"),
    ("MURMELI 5 Designing in time.gh", ex5,
     "Relative Area, Phases, Space to Be Filled, Adjust, Site "
     "Plan, Growth, Export Video"),
    ("MURMELI 6 River in the window.gh", ex6,
     "River Network, Web Simulation (River Pulse), Section of "
     "states, Space-Time Stack, Export Video"),
]


def main(PKG, OUT):
    os.makedirs(OUT, exist_ok=True)
    uo = {}
    for f in glob.glob(os.path.join(PKG, "userobjects",
                                    "MURMELI *.ghuser")):
        uo[os.path.basename(f).split()[1]] = f
    made = []
    for fn, fun, desc in EXAMPLES:
        e = Example(uo)
        fun(e)
        made.append(e.save(os.path.join(OUT, fn), fn, desc))
        print(fn, len(e.objs), "objects")
    return made


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
