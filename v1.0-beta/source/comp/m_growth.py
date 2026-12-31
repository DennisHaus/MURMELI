

DESCRIPTIONS = {
    "places": (
        "Where the trees stand (List Access), e.g. Site Plan\n"
        "'tree_points' or Symbols 'centres'."),
    "years": "Years covered by the film (default 50).",
    "at": (
        "Years after planting to output (List Access;\n"
        "default 0, 5, 10, 20, 50). One branch per year."),
    "crown": (
        "Crown diameter of a grown tree in m (one value for\n"
        "all, or one per tree; default 10)."),
    "height": "Height of a grown tree in m (default 20).",
    "rate": (
        "Growth rate per year (default 0.06: half the final\n"
        "size after about 25 years; 0.03 slow, e.g. oak;\n"
        "0.1 fast, e.g. birch or poplar)."),
    "age": "Age of the trees when planted, in years (default 3).",
    "vary": (
        "How different the trees grow, 0-1 (default 0.15):\n"
        "each tree gets its own rate."),
    "terrain": (
        "Ground the trees stand on (optional): heights and\n"
        "the film's ground."),
    "area": (
        "Closed curve(s) for 'cover' (optional; default: the\n"
        "area around all trees)."),
    "crowns": "Crown outline of every tree in plan, per year.",
    "trees": (
        "Simple tree volumes (crown and trunk) as one mesh\n"
        "per year, for 'trees' of Sun and Shade and\n"
        "'obstacles' of Viewshed."),
    "heights": "Height of every tree in m, per year.",
    "diameters": "Crown diameter of every tree in m, per year.",
    "cover": "Share of the area under the canopy in %, per year.",
    "canopy": "Outline of the joined canopy, per year.",
    "film": "For Export Video: the canopy growing.",
}
OUTPUT_NAMES = ["crowns", "trees", "heights", "diameters", "cover",
                "canopy", "film", "info"]


def size_at(t, k, age):
    """Share of the final size after t years (0-1)."""
    return (1.0 - np.exp(-k * (t + age))) ** 1.5


def per_tree(name, n, default):
    vals = []
    for v in get_list(name):
        try:
            vals.append(max(0.0, float(v)))
        except Exception:
            pass
    if not vals:
        vals = [default]
    return np.array([vals[i] if i < len(vals) else vals[-1]
                     for i in range(n)], float)


def tree_mesh(x, y, z, d, h, seg=10):
    """Crown as a low ellipsoid on a trunk."""
    r = d / 2.0
    cz = z + h * 0.62
    rz = h * 0.38
    V, F = [], []
    rings = 5
    V.append((x, y, cz + rz))
    for a in range(1, rings):
        ph = math.pi * a / rings
        for b in range(seg):
            th = 2 * math.pi * b / seg
            V.append((x + r * math.sin(ph) * math.cos(th),
                      y + r * math.sin(ph) * math.sin(th),
                      cz + rz * math.cos(ph)))
    V.append((x, y, cz - rz))
    for b in range(seg):
        F.append((0, 1 + b, 1 + (b + 1) % seg, 1 + (b + 1) % seg))
    for a in range(rings - 2):
        o = 1 + a * seg
        for b in range(seg):
            F.append((o + b, o + seg + b, o + seg + (b + 1) % seg,
                      o + (b + 1) % seg))
    last = len(V) - 1
    o = 1 + (rings - 2) * seg
    for b in range(seg):
        F.append((o + b, last, last, o + (b + 1) % seg))
    # trunk: a thin square prism
    tw = max(d * 0.04, 0.05)
    n0 = len(V)
    for zz_ in (z, cz - rz):
        for dx, dy in ((-tw, -tw), (tw, -tw), (tw, tw), (-tw, tw)):
            V.append((x + dx, y + dy, zz_))
    for q in range(4):
        F.append((n0 + q, n0 + (q + 1) % 4, n0 + 4 + (q + 1) % 4,
                  n0 + 4 + q))
    return np.array(V), np.array(F)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    pts = load_points("places")
    if not pts:
        remark("Connect tree places to 'places' (e.g. Site Plan "
               "'tree_points').")
        out["info"] = "Connect places."
        return out
    s = m_per_unit()
    xy = np.array([[p.X, p.Y] for p in pts])
    n = xy.shape[0]
    crown = per_tree("crown", n, 10.0) / s
    height = per_tree("height", n, 20.0) / s
    k0 = max(1e-3, get_opt("rate", 0.06, float))
    age = max(0.0, get_opt("age", 3.0, float))
    vary = min(max(get_opt("vary", 0.15, float), 0.0), 1.0)
    rng = np.random.default_rng(7)
    kk = k0 * np.clip(1 + vary * rng.standard_normal(n), 0.3, 2.0)
    years = max(1.0, get_opt("years", 50.0, float))
    at = []
    for v in get_list("at"):
        try:
            at.append(max(0.0, float(v)))
        except Exception:
            pass
    if not at:
        at = [t for t in (0, 5, 10, 20, 50) if t <= years] or [0.0]
    w = None
    if raw_items("terrain"):
        w = water_setup(route=False, max_cells=250000)
    if w is not None:
        gz = np.asarray(on_terrain(w, xy), float)
    else:
        gz = np.array([p.Z for p in pts])
    # plan raster for cover, canopy and film
    pad = float(crown.max()) * 0.6
    if w is not None:
        g = w["g"]
    else:
        lo, hi = xy.min(0) - pad, xy.max(0) + pad
        g = WGrid(lo, hi, max(float(crown.min()) / 8.0,
                              float(max(hi - lo)) / 400.0), 250000)
    X, Y = np.meshgrid(g.xs, g.ys)
    crvs_a = [c for c in load_curves("area") if c.IsClosed]
    if crvs_a:
        m = np.zeros(X.size, bool)
        for c in crvs_a:
            m |= in_poly(np.column_stack([X.ravel(), Y.ravel()]),
                         curve_polyline(c, g.cell / 2.0))
        amask = m.reshape(X.shape)
    else:
        amask = np.zeros(X.shape, bool)
        for (x, y), d in zip(xy.tolist(), crown.tolist()):
            amask |= np.hypot(X - x, Y - y) <= d / 2.0
    if w is not None:
        amask &= w["ok"]

    def coverage(t):
        """Soft canopy raster 0-1 at year t."""
        c = np.zeros(X.shape)
        f = size_at(t, kk, age)
        for (x, y), d in zip(xy.tolist(), (crown * f).tolist()):
            r = d / 2.0
            if r <= 0:
                continue
            i0 = max(0, int((x - r - g.xs[0]) / g.cell) - 1)
            i1 = min(g.nx, int((x + r - g.xs[0]) / g.cell) + 2)
            j0 = max(0, int((y - r - g.ys[0]) / g.cell) - 1)
            j1 = min(g.ny, int((y + r - g.ys[0]) / g.cell) + 2)
            if i1 <= i0 or j1 <= j0:
                continue
            dd = np.hypot(X[j0:j1, i0:i1] - x, Y[j0:j1, i0:i1] - y)
            c[j0:j1, i0:i1] = np.maximum(
                c[j0:j1, i0:i1],
                np.clip((r - dd) / max(g.cell, 1e-9) + 0.5, 0, 1))
        return c
    crowns, trees, hts, dias, cover, canopy = [], [], [], [], [], []
    a2 = g.cell ** 2
    zc = float(np.mean(gz))
    wl = w if w is not None else {"g": g, "ok": np.ones(X.shape,
                                                         bool)}
    for t in at:
        f = size_at(t, kk, age)
        d, h = crown * f, height * f ** 0.8
        crowns.append([rg.Circle(rg.Point3d(x, y, z), di / 2.0)
                       .ToNurbsCurve()
                       for (x, y), z, di in zip(xy.tolist(),
                                                gz.tolist(),
                                                d.tolist())])
        Vs, Fs, nv = [], [], 0
        for (x, y), z, di, hi_ in zip(xy.tolist(), gz.tolist(),
                                      d.tolist(), h.tolist()):
            V, F = tree_mesh(x, y, z, di, hi_)
            Vs.append(V)
            Fs.append(F + nv)
            nv += V.shape[0]
        trees.append([build_mesh(np.vstack(Vs), np.vstack(Fs))])
        hts.append([round(v * s, 2) for v in h.tolist()])
        dias.append([round(v * s, 2) for v in d.tolist()])
        c = coverage(t)
        cover.append(round(100.0 * float((c[amask] > 0.5).sum()) /
                           max(float(amask.sum()), 1.0), 1))
        F = ndimage.gaussian_filter(c, 0.6)
        if w is not None:
            canopy.append(smooth_curves(w, F, 0.5, rounds=2,
                                        min_len=4))
        else:
            canopy.append(smooth_curves(wl, F, 0.5, z=zc, rounds=2,
                                        min_len=4))
    out["crowns"] = tree_of(crowns)
    out["trees"] = tree_of(trees)
    out["heights"] = tree_of(hts)
    out["diameters"] = tree_of(dias)
    out["cover"] = cover
    out["canopy"] = tree_of(canopy)
    tf = list(np.linspace(0.0, years, 26))
    vals = [coverage(t) for t in tf]
    zg = w["zz"] if w is not None else np.full(X.shape, zc)
    wf = {"g": g, "ok": np.ones(X.shape, bool) if w is None
          else w["ok"], "zz": zg}
    out["film"] = grid_film(wf, "growth", "years", tf, vals,
                            PAL_GREEN, 0.0, 1.0, 0.05, alpha=0.85)
    summary("{} trees".format(n))
    lines = ["{} trees, rate {:g}, planted at {:g} years".format(
        n, k0, age)]
    for t, cv, hh in zip(at, cover, hts):
        lines.append("year {:g}: cover {:.0f} %, mean height "
                     "{:.1f} m".format(t, cv, float(np.mean(hh))))
    out["info"] = "\n".join(lines)
    return out


safe_run(main, "Growth", DESCRIPTIONS)
