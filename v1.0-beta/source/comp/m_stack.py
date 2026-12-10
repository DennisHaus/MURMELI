

DESCRIPTIONS = {
    "states": (
        "States in time order: meshes, Breps or clouds, e.g.\n"
        "Erosion 'states' or Flood 'states' (List Access)."),
    "times": (
        "Time of every state, e.g. Erosion 'years_out' or\n"
        "Flood 'state_times' (default 0, 1, 2 ...)."),
    "edges": (
        "One curve per state, e.g. Flood 'state_edges'.\n"
        "They are joined into the skin (List Access)."),
    "height": (
        "Height of the whole stack in model units (0 = 60 %\n"
        "of the site width)."),
    "flat": (
        "True = every layer flattened to a plane: a space-\n"
        "time cube (default). False = layers keep relief."),
    "point": "Place whose history is traced through the stack.",
    "layers": "The states, moved to their time level.",
    "frames": "Outline of every layer at its level.",
    "skin": (
        "Mesh through the edges from layer to layer: the\n"
        "shape of the change."),
    "axis": (
        "Line through the stack at 'point', with a corner at\n"
        "every layer."),
    "history": (
        "Height of every state at 'point' (model units),\n"
        "or None where the state has no data."),
}
OUTPUT_NAMES = ["layers", "frames", "skin", "axis", "history",
                "info"]
RING = 160          # points per edge in the skin


def state_arrays(g):
    """-> ('mesh', V, F, argb) or ('cloud', xyz, colors)."""
    if isinstance(g, rg.PointCloud):
        cols = g.GetColors() if g.ContainsColors else None
        return ("cloud", pts_to_np(g.GetPoints()), cols)
    ms = to_meshes(g, True)
    ms = [m for m in ms if m is not None]
    if not ms:
        return None
    m = ms[0] if len(ms) == 1 else join_meshes(ms)
    V, F, argb = mesh_arrays(m)
    return ("mesh", V, F, argb)


def ring(P, prev=None, n=RING):
    """Closed or open curve points -> n points, CCW, seam near
    the previous ring's start."""
    closed = np.allclose(P[0, :2], P[-1, :2])
    seg = np.hypot(*np.diff(P[:, :2], axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    s = np.linspace(0, cum[-1], n + (1 if closed else 0))
    if closed:
        s = s[:-1]
    Q = np.column_stack([np.interp(s, cum, P[:, 0]),
                         np.interp(s, cum, P[:, 1])])
    if closed:
        a = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) -
                         np.roll(Q[:, 0], -1) * Q[:, 1])
        if a < 0:
            Q = Q[::-1]
        if prev is not None:
            k = int(np.argmin(np.hypot(*(Q - prev[0]).T)))
            Q = np.roll(Q, -k, axis=0)
    elif prev is not None:
        if np.hypot(*(Q[0] - prev[0])) > np.hypot(*(Q[-1] -
                                                     prev[0])):
            Q = Q[::-1]
    return Q, closed


def height_at(st, x, y):
    if st[0] == "cloud":
        P = st[1]
        d = np.hypot(P[:, 0] - x, P[:, 1] - y)
        k = int(np.argmin(d))
        return float(P[k, 2]) if d[k] < 1e9 else None
    V, F = st[1], st[2]
    z = raster_heights(V, triangles(F), x, y, 1.0, 1, 1)
    return None if np.isnan(z[0, 0]) else float(z[0, 0])


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    items = resolve(raw_items("states"))
    sts = [st for st in (state_arrays(g) for g in items) if st]
    if len(sts) < 2:
        remark("Connect two or more states to 'states'.")
        out["info"] = "Connect states."
        return out
    tl = []
    for v in get_list("times"):
        try:
            tl.append(float(v))
        except Exception:
            tl.append(None)
    if len(tl) != len(sts) or any(t is None for t in tl):
        if tl:
            warn("'times' does not match the states; 0, 1, 2 ... "
                 "is used.")
        tl = list(range(len(sts)))
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    for st in sts:
        lo = np.minimum(lo, st[1].min(0))
        hi = np.maximum(hi, st[1].max(0))
    width = float(max(hi[:2] - lo[:2]))
    H = get_opt("height", 0.0, float)
    if H <= 0:
        H = 0.6 * width
    t0, t1 = min(tl), max(tl)
    span = (t1 - t0) or 1.0
    relief = float(hi[2] - lo[2])
    flat = get_opt("flat", True, bool)
    if not flat:
        H = max(H, relief * (len(sts) - 1) * 1.3)
    levels = [lo[2] + (t - t0) / span * H for t in tl]
    layers, frames = [], []
    for st, lv in zip(sts, levels):
        P = st[1].copy()
        P[:, 2] = lv if flat else P[:, 2] - lo[2] + lv
        if st[0] == "cloud":
            layers.append(make_cloud(P, st[2]))
        else:
            layers.append(build_mesh(P, st[2], st[3]))
        frames.append(rg.PolylineCurve([
            rg.Point3d(x_, y_, lv) for x_, y_ in
            ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]),
             (lo[0], hi[1]), (lo[0], lo[1]))]))
    out["layers"] = layers
    out["frames"] = frames
    ecs = [c for c in load_curves("edges")]
    raw_e = resolve(raw_items("edges"))
    if ecs and len(raw_e) == len(sts):
        rings, prev, closed = [], None, True
        for item, lv in zip(raw_e, levels):
            if item is None or not hasattr(item, "GetLength"):
                rings.append(None)
                continue
            P = curve_polyline(item, width / 1000.0)
            Q, closed = ring(P, prev)
            prev = Q
            rings.append(np.column_stack([Q, np.full(len(Q), lv)]))
        Vs, Fs, nv = [], [], 0
        for a, b in zip(rings[:-1], rings[1:]):
            if a is None or b is None:
                continue
            n = a.shape[0]
            V = np.vstack([a, b])
            i = np.arange(n if closed else n - 1)
            j = (i + 1) % n
            Fs.append(np.column_stack([i, j, n + j, n + i]) + nv)
            Vs.append(V)
            nv += V.shape[0]
        if Vs:
            out["skin"] = build_mesh(np.vstack(Vs), np.vstack(Fs))
    elif ecs:
        warn("'edges' needs one curve per state ({} curves, {} "
             "states).".format(len(raw_e), len(sts)))
    pts = load_points("point")
    if pts:
        x, y = pts[0].X, pts[0].Y
        hist = [height_at(st, x, y) for st in sts]
        out["history"] = [None if v is None else round(v, 4)
                          for v in hist]
        out["axis"] = rg.PolylineCurve([
            rg.Point3d(x, y, lv if flat or v is None else
                       v - lo[2] + lv)
            for v, lv in zip(hist, levels)])
    out["info"] = "\n".join([
        "{} states, t {:g} to {:g}".format(len(sts), t0, t1),
        "stack {:.3g} high ({}), {:.3g} per time unit".format(
            H, "flat layers" if flat else "relief", H / span),
        "skin: {}".format("yes" if out["skin"] else "no edges"),
    ])
    return out


safe_run(main, "Stack", DESCRIPTIONS)
