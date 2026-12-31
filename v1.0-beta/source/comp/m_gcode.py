

DESCRIPTIONS = {
    "tiles": (
        "Tile meshes in mm, lying on z = 0: the 'positive' or\n"
        "'negative' output of Print Tiles (List Access). Any\n"
        "closed mesh without overhangs works."),
    "names": "Names for the files, e.g. 'ids' (List Access).",
    "printer": (
        "0 = Prusa MK4 (default)\n"
        "1 = Prusa MK3S\n"
        "2 = Bambu Lab X1 / P1 (print from SD card)\n"
        "3 = Bambu Lab A1 (print from SD card)"),
    "layer": "Layer height in mm (default 0.2, 0.1-0.3).",
    "material": (
        "0 = PLA, 215 / 60 degrees (default)\n"
        "1 = PETG, 240 / 80 degrees, less fan, slower"),
    "walls": (
        "Lines around every layer, 1 to 6 (default 2). 3 for\n"
        "formworks that sand or clay is pressed into."),
    "infill": "Sparse infill in percent (default 15).",
    "brim": (
        "Width of a brim in mm that holds the corners of large\n"
        "tiles on the bed, e.g. 5. Default 0 = only one loop\n"
        "around the tile, to start the flow."),
    "temp": "Nozzle temperature. 0 = by 'material' (default).",
    "bed": "Bed temperature. 0 = by 'material' (default).",
    "folder": "Folder for the .gcode files.",
    "prefix": "File name prefix (default 'tile').",
    "export": "Connect a Button: slices and writes the files.",
    "show": (
        "Layer number to preview as curves (default -1 =\n"
        "none). Slices only the first tile."),
    "start": "Own start G-code; replaces the preset.",
    "end": "Own end G-code; replaces the preset.",
    "files": "Written G-code files.",
    "preview": "Tool paths of layer 'show' (outer, inner, infill).",
    "minutes": (
        "Estimated print time per tile in minutes, without\n"
        "heating up."),
    "grams": "Estimated filament per tile in grams.",
}
OUTPUT_NAMES = ["files", "preview", "minutes", "grams", "info"]

PRUSA_END = """G1 E-0.8 F2100
G91
G1 Z10 F720
G90
G1 X10 Y200 F3600
M104 S0
M140 S0
M107
M84"""
BAMBU_END = """G1 E-0.8 F1800
G91
G1 Z10 F900
G90
G1 X10 Y250 F12000
M104 S0
M140 S0
M106 P1 S0
M84"""

PRINTERS = [
    {"name": "Prusa MK4", "bed": (250.0, 210.0, 220.0),
     "fan_on": "M106 S255", "retract": 0.8,
     "start": """M862.3 P "MK4" ; printer check
M862.1 P0.4 ; nozzle check
G90
M83
M140 S{bed}
M104 S170
G28 ; home
G29 ; mesh bed levelling
M104 S{temp}
M190 S{bed}
M109 S{temp}
G1 Z0.3 F720
G1 X15 Y-2.5 F6000
G1 X100 E9 F1000 ; purge line
G1 X140 E4 F1000
G1 Z0.6 F720""", "end": PRUSA_END},
    {"name": "Prusa MK3S", "bed": (250.0, 210.0, 210.0),
     "fan_on": "M106 S255", "retract": 0.8,
     "start": """M862.3 P "MK3S" ; printer check
G90
M83
M104 S{temp}
M140 S{bed}
M190 S{bed}
M109 S{temp}
G28 W ; home without levelling
G80 ; mesh bed levelling
G1 Y-3.0 F1000.0
G92 E0.0
G1 X60.0 E9.0 F1000.0 ; purge line
G1 X100.0 E12.5 F1000.0
G1 Z0.6 F720""", "end": PRUSA_END},
    {"name": "Bambu Lab X1/P1", "bed": (256.0, 256.0, 250.0),
     "fan_on": "M106 P1 S255", "retract": 0.8,
     "start": """M140 S{bed}
M104 S{temp}
G90
M83
G28 ; home
M190 S{bed}
G29 ; bed levelling
M109 S{temp}
G1 Z0.3 F600
G1 X18 Y1.5 F12000
G1 X120 E15 F1500 ; purge line
G1 Y2.0 F3000
G1 X60 E6 F1500
G1 Z0.6 F600""", "end": BAMBU_END},
    {"name": "Bambu Lab A1", "bed": (256.0, 256.0, 250.0),
     "fan_on": "M106 P1 S255", "retract": 0.8,
     "start": """M140 S{bed}
M104 S{temp}
G90
M83
G28 ; home
M190 S{bed}
G29 ; bed levelling
M109 S{temp}
G1 Z0.3 F600
G1 X18 Y1.5 F12000
G1 X120 E15 F1500 ; purge line
G1 Y2.0 F3000
G1 X60 E6 F1500
G1 Z0.6 F600""", "end": BAMBU_END},
]


# nozzle and bed in degrees, fan 0-255, density, speed
MATERIALS = [
    {"name": "PLA", "temp": 215.0, "bed": 60.0, "fan": 255,
     "density": 1.24, "speed": 1.0},
    {"name": "PETG", "temp": 240.0, "bed": 80.0, "fan": 110,
     "density": 1.27, "speed": 0.8}]
# strips of the bed the purge line needs: y below this
PURGE = [0.0, 0.0, 4.0, 4.0]


def params(pr):
    lay = min(0.3, max(0.08, get_opt("layer", 0.2, float)))
    mt = MATERIALS[min(max(get_opt("material", 0, int), 0), 1)]
    temp = get_opt("temp", 0.0, float)
    bed = get_opt("bed", 0.0, float)
    temp = mt["temp"] if temp <= 0 else temp
    bed = mt["bed"] if bed <= 0 else bed
    if not 170 <= temp <= 290 or not 0 <= bed <= 110:
        warn("Nozzle 170 to 290 and bed 0 to 110 degrees are "
             "possible; the values are limited.")
        temp = min(290.0, max(170.0, temp))
        bed = min(110.0, max(0.0, bed))
    fast = mt["speed"]
    st = str(globals().get("start") or "").strip() or pr["start"]
    en = str(globals().get("end") or "").strip() or pr["end"]
    fmt = {"temp": "{:.0f}".format(temp),
           "bed": "{:.0f}".format(bed)}
    for k, v in fmt.items():
        st = st.replace("{" + k + "}", v)
        en = en.replace("{" + k + "}", v)
    return dict(
        name=pr["name"], layer=lay, first=0.2, width=0.45,
        width_first=0.5, material=mt["name"], temp=temp, bed=bed,
        perimeters=min(6, max(1, get_opt("walls", 2, int))),
        brim=min(20.0, max(0.0, get_opt("brim", 0.0, float))),
        skirt=4.0, layer_time=8.0, density=mt["density"],
        accel=2000.0, speed_brim=25.0,
        infill=min(1.0, max(0.0, get_opt("infill", 15.0, float)
                            / 100.0)),
        top=max(0.8, 5 * lay), bottom=max(3, int(round(0.8 / lay))),
        retract=pr["retract"], retract_speed=35.0, retract_min=2.0,
        hop=0.2, travel=150.0, speed_first=25.0,
        speed_outer=35.0 * fast, speed_inner=50.0 * fast,
        speed_solid=60.0 * fast, speed_infill=80.0 * fast,
        seam=(0.0, 1000.0), start=st, end=en,
        fan_on=pr["fan_on"].replace("S255", "S{}".format(
            mt["fan"])))


def solid_share(m, top, r):
    """Volume of the mesh against the block below its surface:
    1 = no hollow and no overhang; None when it is not closed"""
    try:
        if not m.IsClosed:
            return None
    except Exception:
        return None
    V, T = mesh_tris(m)
    V = V - [V[:, 0].mean(), V[:, 1].mean(), V[:, 2].min()]
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    v = abs(float((a * np.cross(b, c)).sum()) / 6.0)
    return v / max(float(np.nansum(top)) * r * r, 1e-9)


def tile_field(m, r):
    """Mesh -> top height field on an r grid (mm)."""
    V, T = mesh_tris(m)
    V = V.copy()
    V[:, 2] -= V[:, 2].min()
    lo, hi = V[:, :2].min(0), V[:, :2].max(0)
    nx = int(math.floor((hi[0] - lo[0]) / r)) + 1
    ny = int(math.floor((hi[1] - lo[1]) / r)) + 1
    x0, y0 = lo[0] + r / 2.0, lo[1] + r / 2.0
    top = raster_heights(V, T, x0, y0, r, nx - 1, ny - 1,
                         upward=True)
    return top, x0, y0, lo, hi


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    items = resolve(raw_items("tiles"))
    meshes = []
    for g in items:
        ms = to_meshes(g, True)
        if ms:
            meshes.append(join_meshes(ms) if len(ms) > 1 else ms[0])
    if not meshes:
        remark("Connect the tiles of Print Tiles to 'tiles'.")
        out["info"] = "Connect tiles."
        return out
    k = min(max(get_opt("printer", 0, int), 0), len(PRINTERS) - 1)
    pr = PRINTERS[k]
    p = params(pr)
    names = [str(v) for v in get_list("names")]
    show = get_opt("show", -1, int)
    do_export = get_opt("export", False, bool)
    r = 0.2
    bw, bd, bh = pr["bed"]
    files, mins, grams, lines = [], [], [], []
    for i, m in enumerate(meshes):
        if not do_export and not (show >= 0 and i == 0):
            continue
        stage(i, len(meshes), "slicing {} of {}".format(
            i + 1, len(meshes)))
        top, x0, y0, lo, hi = tile_field(m, r)
        w, d = hi - lo
        hmax = float(np.nanmax(top))
        name = names[i] if i < len(names) else "{:02d}".format(i + 1)
        # what lies around the tile needs room too, and the end
        # code lifts the head by 10 mm
        e = (p["brim"] or p["skirt"]) + 1.0
        free = bd - 2 * PURGE[k]
        fits = w + 2 * e <= bw and d + 2 * e <= free and \
            hmax + 10 <= bh
        if not fits:
            error("Tile {} is {:.0f} x {:.0f} x {:.0f} mm: with the "
                  "loop or brim around it the {} takes {:.0f} x "
                  "{:.0f} x {:.0f} mm. It is not written; make "
                  "smaller tiles in Print Tiles (px, py).".format(
                      name, w, d, hmax, pr["name"], bw - 2 * e,
                      free - 2 * e, bh - 10))
            if do_export:
                continue
        q = solid_share(m, top, r)
        if q is None:
            warn("Tile {} is not closed: check it with Print "
                 "Check.".format(name))
        elif q < 0.97:
            warn("Tile {} has hollows or overhangs: they are "
                 "printed solid, {:.0f} % more material.".format(
                     name, 100 / max(q, 0.01) - 100))
        layers = slice_tile(top, r, x0, y0, p)
        dx = (bw - w) / 2.0 - lo[0]
        dy = (bd - d) / 2.0 - lo[1]
        if show >= 0 and i == 0 and layers:
            z, paths = layers[min(show, len(layers) - 1)]
            crv = []
            for kind, P, closed in paths:
                pts = [rg.Point3d(float(a) + dx, float(b) + dy, z)
                       for a, b in P.tolist()]
                crv.append(rg.PolylineCurve(pts))
            out["preview"] = crv
        if not do_export:
            continue
        code, mn, gr = gcode_for(layers, p, dx, dy, name)
        mins.append(round(mn, 1))
        grams.append(round(gr, 1))
        folder = str(globals().get("folder") or "").strip()
        if not folder or not os.path.isdir(folder):
            error("Set 'folder' to an existing folder.")
            break
        prefix = str(globals().get("prefix") or "tile").strip()
        fn = os.path.join(folder, "{}_{}.gcode".format(prefix, name))
        with open(fn, "w") as fh:
            fh.write(code)
        files.append(fn)
        lines.append("{}: {} layers, {:.0f} min, {:.0f} g".format(
            name, len(layers), mn, gr))
    out["files"] = files
    out["minutes"] = mins
    out["grams"] = grams
    head = "{}, {}, layer {:.2f} mm, {} walls, infill {:.0f} %, " \
        "{:.0f} / {:.0f} C".format(
            pr["name"], p["material"], p["layer"], p["perimeters"],
            p["infill"] * 100, p["temp"], p["bed"])
    if not do_export:
        lines.append("press 'export' to slice and write the files")
    lines.append("time: {:.1f} s".format(time.time() - T0))
    out["info"] = "\n".join([head] + lines)
    return out


safe_run(main, "G-code", DESCRIPTIONS)
