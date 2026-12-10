

DESCRIPTIONS = {
    "terrain": "Terrain: mesh, Brep or point cloud (List Access).",
    "mode": "0 = slope classes (default)\n1 = landform",
    "breaks": (
        "Own slope breaks in percent (List Access), e.g.\n"
        "2, 6, 12, 33. Default: 2, 6, 12, 25, 33, 50, 100."),
    "radius": (
        "Landform: neighbourhood radius in model units\n"
        "(0 = 10 cells). Larger finds larger ridges and\n"
        "valleys."),
    "cell": "Raster size in model units (0 = automatic).",
    "mesh": "Terrain coloured by class.",
    "names": "Class names (with design notes for slopes).",
    "areas": "Area per class in m2.",
    "outlines": "Outlines per class (tree, one branch per class).",
    "legend": "Classes with areas, as text.",
    "colors": "Colour of every class (for the Legend component).",
}
OUTPUT_NAMES = ["mesh", "names", "areas", "outlines", "legend",
                "colors", "info"]

BREAKS = [2.0, 6.0, 12.0, 25.0, 33.0, 50.0, 100.0]
NOTES = ["flat: check drainage", "accessible paths (SIA 500)",
         "ramps, short", "stairs, terraces", "steep: planting",
         "mowing limit 1:3", "embankment, stabilise",
         "retaining structures"]
CLASS_RGB = [(70, 140, 200), (90, 180, 90), (170, 210, 90),
             (240, 220, 90), (245, 170, 60), (230, 100, 50),
             (190, 40, 50), (110, 30, 90)]
LANDFORMS = ["valley", "lower slope", "flat", "middle slope",
             "upper slope", "ridge"]
LANDFORM_RGB = [(40, 90, 170), (120, 180, 220), (220, 220, 190),
                (170, 200, 120), (210, 160, 90), (150, 70, 40)]


def landform(zz, slope, r):
    tpi = zz - box_mean(zz, r)
    sd_ = float(np.nanstd(tpi)) or 1.0
    z = tpi / sd_
    cls = np.full(zz.shape, 3, dtype=np.int64)
    with np.errstate(invalid="ignore"):
        cls[(np.abs(z) <= 0.5) & (slope <= 5.0)] = 2
        cls[(z > 0.5) & (z <= 1.0)] = 4
        cls[z > 1.0] = 5
        cls[(z < -0.5) & (z >= -1.0)] = 1
        cls[z < -1.0] = 0
    return cls


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    mesh = load_surface("terrain")
    if mesh is None:
        remark("Connect a terrain to 'terrain'.")
        out["info"] = "Connect a terrain."
        return out
    s = m_per_unit()
    g = Grid(mesh.GetBoundingBox(True), get_opt("cell", 0.0, float))
    zz = g.sample(mesh)
    ok = ~np.isnan(zz)
    slope, _, _, _ = slope_aspect(zz, g.cell)
    if get_opt("mode", 0, int) == 1:
        r = get_opt("radius", 0.0, float)
        rc = max(2, int(round(r / g.cell))) if r > 0 else 10
        cls = landform(zz, slope, rc)
        names = list(LANDFORMS)
        cols = LANDFORM_RGB
    else:
        br = []
        for v in get_list("breaks"):
            try:
                br.append(float(v))
            except Exception:
                pass
        br = sorted(set(b for b in br if b > 0))
        custom = bool(br)
        br = br or BREAKS
        edges = [0.0] + br + [float("inf")]
        names = []
        for k in range(len(edges) - 1):
            a, b = edges[k], edges[k + 1]
            n = (">{:g} %".format(a) if b == float("inf")
                 else "{:g}-{:g} %".format(a, b))
            if not custom and k < len(NOTES):
                n += "  " + NOTES[k]
            names.append(n)
        pct = np.tan(np.radians(slope)) * 100.0
        with np.errstate(invalid="ignore"):
            cls = np.digitize(pct, br)
        cols = CLASS_RGB if len(names) <= len(CLASS_RGB) else \
            [tuple(c) for c in ramp(np.linspace(0, 1, len(names)),
                                    PAL_SLOPE).tolist()]
    rgb = np.zeros(zz.shape + (3,), dtype=np.uint8)
    for k, c in enumerate(cols):
        rgb[cls == k] = c
    rgb[~ok] = GRAY
    a = (g.cell * s) ** 2
    areas = [round(float(((cls == k) & ok).sum()) * a, 1)
             for k in range(len(names))]
    zc = corner_heights(zz)
    out["mesh"] = grid_mesh(g, zz, rgb)
    out["names"] = names
    out["areas"] = areas
    out["outlines"] = tree_of([region_curves(g, (cls == k) & ok, zc,
                                             None, True)
                               for k in range(len(names))])
    out["legend"] = legend_classes(
        "terrain classes", [(c, "{}  {:,.0f} m2".format(n, ar))
                            for c, n, ar in zip(cols, names, areas)])
    out["colors"] = [sd.Color.FromArgb(*[int(v) for v in c])
                     for c in cols[:len(names)]]
    out["info"] = "{} classes on {:,.0f} m2".format(
        len(names), ok.sum() * a)
    return out


safe_run(main, "Classes", DESCRIPTIONS)
