

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update({
    "blue": (
        "Flow lines (fine) and streams (wider) as blue bands\n"
        "on the terrain. The curve outputs keep working, but\n"
        "their red/green preview is off at first."),
    "motion": (
        "Film: 0 = the lines grow downhill from their start\n"
        "(default), 1 = dashes run along them like water."),
    "film": "For Export Video: the flow lines in motion.",
})
DESCRIPTIONS.update({
    "rivers": (
        "River curves (List Access, optional), e.g. 'rivers' of\n"
        "River Network: the water follows them, through\n"
        "culverts and bridges and across flat valley floors,\n"
        "where the terrain alone leads it astray. The terrain\n"
        "itself stays as it is. Drawn curves work too; one\n"
        "that runs uphill is turned round."),
    "seeds": (
        "Start points of the flow lines (List Access).\n"
        "Empty = evenly spread start points."),
    "spacing": (
        "Distance between the automatic start points in\n"
        "model units (default: 60 along the longer side).\n"
        "Smaller = more lines."),
    "stream": (
        "Upstream area in m2 from which flow is drawn as a\n"
        "stream (0 = automatic, 0.5 % of the site)."),
    "lines": "Flow lines, downhill, as smooth curves.",
    "ends": "End point of every flow line.",
    "lengths": "Length of every flow line in m.",
    "drops": "Height difference of every flow line in m.",
    "streams": "Stream network as smooth curves.",
    "mesh": "Your terrain coloured by flow accumulation.",
    "legend": "Legend of the colours.",
})
OUTPUT_NAMES = ["lines", "ends", "lengths", "drops", "streams",
                "mesh", "blue", "film", "legend", "info"]


def thin_xy(xy, every=3):
    if xy.shape[0] > 2 * every:
        keep = np.r_[np.arange(0, xy.shape[0] - 1, every),
                     xy.shape[0] - 1]
        xy = xy[keep]
    return xy


def to_curves(w, xys):
    """World xy paths -> smooth curves on the terrain."""
    xys = [thin_xy(xy) for xy in xys]
    return [to_curve(w, xy, z) for xy, z in
            zip(xys, on_terrain_many(w, xys))]


def to_curve(w, xy, z=None):
    """World xy path -> smooth curve on the terrain."""
    if z is None:
        xy = thin_xy(xy)
        z = on_terrain(w, xy)
    pts = [rg.Point3d(float(a), float(b), float(c))
           for (a, b), c in zip(xy.tolist(), z.tolist())]
    if len(pts) < 2:
        return None
    if len(pts) > 3:
        c = rg.Curve.CreateInterpolatedCurve(pts, 3)
        if c is not None:
            return c
    return rg.PolylineCurve(pts)


def stream_heads(w, thr):
    acc = w["acc_d8"]
    recv = w["recv"]
    stream = acc >= thr
    has_up = np.zeros(acc.shape, dtype=bool)
    src = np.flatnonzero(stream & (recv >= 0))
    has_up[recv[src]] = True
    return np.flatnonzero(stream & ~has_up)


BLUE = (46, 96, 168)          # flow lines
BLUE_DEEP = (24, 56, 120)     # streams


def blue_ribbons(w, line_xy, stream_xy):
    """Flow lines and streams as thin blue bands on the terrain:
    Grasshopper shows curves only in its own colours, meshes in
    theirs."""
    g = w["g"]
    size = max(g.xs[-1] - g.xs[0], g.ys[-1] - g.ys[0])
    Vs, Fs, Cs, nv = [], [], [], 0
    lift = size * 0.001
    for xys, wd, col in ((line_xy, size / 900.0, BLUE),
                         (stream_xy, size / 380.0, BLUE_DEEP)):
        prep = []
        for xy in xys:
            if xy.shape[0] < 2:
                continue
            if xy.shape[0] > 8:
                xy = xy[np.r_[np.arange(0, xy.shape[0] - 1, 4),
                              xy.shape[0] - 1]]
            prep.append(chaikin_xy(xy, 1, False))
        for xy, z in zip(prep, on_terrain_many(w, prep)):
            P = np.column_stack([xy, z + lift])
            d = np.gradient(P[:, :2], axis=0)
            n = np.hypot(d[:, 0], d[:, 1])[:, None]
            nr = np.column_stack([-d[:, 1], d[:, 0]]) / np.maximum(
                n, 1e-12) * wd / 2.0
            k = P.shape[0]
            V = np.vstack([
                np.column_stack([P[:, :2] + nr, P[:, 2]]),
                np.column_stack([P[:, :2] - nr, P[:, 2]])])
            i = np.arange(k - 1)
            Fs.append(np.column_stack([i, i + 1, k + i + 1, k + i])
                      + nv)
            Vs.append(V)
            Cs.append(np.tile(col, (2 * k, 1)))
            nv += 2 * k
    if not Vs:
        return None
    return build_mesh_rgb(np.vstack(Vs), np.vstack(Fs),
                          np.vstack(Cs).astype(np.uint8))


def flow_film(w, paths, sp_paths):
    """Lines that grow downhill (motion 0) or carry moving
    dashes (motion 1)."""
    g = w["g"]
    size = max(g.xs[-1] - g.xs[0], g.ys[-1] - g.ys[0])
    lift = size * 0.0015

    def pack(xys):
        pts, tv = [], []
        xys = [xy for xy in xys if xy.shape[0] >= 2]
        for xy, z in zip(xys, on_terrain_many(w, xys)):
            z = z + lift
            P = np.column_stack([xy, z])
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
            pts.append(P)
            tv.append(np.concatenate([[0], np.cumsum(seg)]))
        return pts, tv
    p1, t1 = pack(paths)
    p2, t2 = pack(sp_paths)
    # every line grows over the whole film, slightly staggered
    rng = np.random.default_rng(3)

    def times(tv):
        return [0.15 * rng.random() + 0.85 * t / max(t[-1], 1e-9)
                for t in tv]
    style = "flow" if get_opt("motion", 0, int) == 1 else "grow"
    per = size / 60.0
    lay = []
    for pts, tv, wd in ((p1, t1, size / 900.0),
                        (p2, t2, size / 380.0)):
        if pts:
            lay.append({"type": "lines", "pts": pts,
                        "tv": times(tv), "style": style,
                        "rgb": (28, 52, 96), "width": wd,
                        "period": per, "speed": per * 24})
    return film_publish({"name": "flow lines", "unit": "",
                         "t0": 0.0, "t1": 1.0, "layers": lay,
                         "ground": film_ground_of(w)})


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup()
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok, s = w["g"], w["ok"], w["s"]
    basin = w["basin_lab"] > 0
    seeds = load_points("seeds")
    if seeds:
        sxy = np.array([[p.X, p.Y] for p in seeds])
    else:
        sp = get_opt("spacing", 0.0, float)
        ext = max(g.nx, g.ny) * g.cell
        if sp <= 0:
            sp = ext / 60.0
        sp = max(sp, g.cell)
        xs = np.arange(g.xs[0] + sp / 2, g.xs[-1], sp)
        ys = np.arange(g.ys[0] + sp / 2, g.ys[-1], sp)
        X, Y = np.meshgrid(xs, ys)
        rng = np.random.RandomState(7)
        sxy = np.column_stack([X.ravel(), Y.ravel()])
        sxy += rng.uniform(-0.4, 0.4, sxy.shape) * sp
        if sxy.shape[0] > 20000:
            sxy = sxy[rng.choice(sxy.shape[0], 20000, False)]
    r, c = g.rc(sxy)
    ri = np.clip(np.rint(r).astype(int), 0, g.ny - 1)
    ci = np.clip(np.rint(c).astype(int), 0, g.nx - 1)
    use = ok[ri, ci] & ~basin[ri, ci]
    sxy = sxy[use]
    paths = flow_paths(w, sxy, stop=basin)
    lines, ends, lens, drops = [], [], [], []
    line_xy, stream_xy = [], []
    for xy, crv in zip(paths, to_curves(w, paths)):
        if crv is None:
            continue
        lines.append(crv)
        line_xy.append(xy)
        e = crv.PointAtEnd
        ends.append(e)
        lens.append(round(crv.GetLength() * s, 2))
        drops.append(round((crv.PointAtStart.Z - e.Z) * s, 3))

    site = ok.sum() * w["cell_m2"]
    thr = get_opt("stream", 0.0, float)
    if thr <= 0:
        thr = site * 0.005
    heads = stream_heads(w, thr)
    # streams also leave full ponds at their spill point
    flat_lab = w["basin_lab"].ravel()
    for b in w["basins"]:
        cells = np.flatnonzero(b["mask"].ravel())
        ex = basin_exit(w["recv"], flat_lab, b["id"], cells)
        if ex >= 0 and w["acc_d8"][ex] >= thr:
            # start a few cells below the spill point
            c = ex
            for _ in range(6):
                r_ = int(w["recv"][c])
                if r_ < 0 or flat_lab[r_]:
                    break
                c = r_
            heads = np.append(heads, c)
    hxy = g.world(np.column_stack(np.unravel_index(
        heads, w["zz"].shape)).astype(float))
    sp_paths = flow_paths(w, hxy, stop=basin)
    sp_paths.sort(key=lambda p: -p.shape[0])
    occ = np.zeros(w["zz"].shape, dtype=bool)
    streams, parts = [], []
    for xy in sp_paths:
        rr, cc = g.rc(xy)
        ri = np.clip(np.rint(rr).astype(int), 0, g.ny - 1)
        ci = np.clip(np.rint(cc).astype(int), 0, g.nx - 1)
        hit = occ[ri, ci]
        hit[:3] = False
        k = int(np.argmax(hit)) if hit.any() else xy.shape[0]
        part = xy[:min(xy.shape[0], k + 1)]
        occ[ri[:k], ci[:k]] = True
        if part.shape[0] >= 4:
            parts.append(part)
    for part, crv in zip(parts, to_curves(w, parts)):
        if crv is not None:
            streams.append(crv)
            stream_xy.append(part)
    out["streams"] = streams
    out["film"] = flow_film(w, paths, sp_paths)
    out["blue"] = blue_ribbons(w, line_xy, stream_xy)
    hide_once(["lines", "streams"])
    out["lines"] = lines
    out["ends"] = ends
    out["lengths"] = lens
    out["drops"] = drops
    out["mesh"], out["legend"] = accumulation_mesh(w)
    summary("{} lines, {} streams".format(len(lines),
                                          len(streams)))
    out["info"] = "\n".join([
        "{} flow lines, {} streams (from {:,.0f} m2 upstream)"
        .format(len(lines), len(streams), thr),
        "{} ponds deeper than min_depth {:.3g}".format(
            len(w["basins"]), w["min_depth"]),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
    ] + river_note(w) + [
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Flow", DESCRIPTIONS)
