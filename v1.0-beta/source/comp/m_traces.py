

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update({
    "seeds": "Start points (optional, List Access).",
    "n": "Number of evenly spread start points (default 400).",
    "minutes": "Time span of the traces in minutes (default 30).",
    "interval": (
        "Minutes between two points of a trace (default\n"
        "0.5). Smaller = denser traces."),
    "rain": (
        "Rain intensity in mm/h (default 30). More rain,\n"
        "more water, faster flow."),
    "rough": (
        "Manning roughness n (default 0.05 meadow; 0.015\n"
        "paved, 0.12 forest)."),
    "dots": (
        "All trace points as one cloud, coloured by time:\n"
        "ochre at the start, indigo at the end."),
    "times": "Time of every point in minutes (same order).",
    "speeds": "Speed at every point in m/s (same order).",
    "paths": "Path of every particle as a curve.",
    "legend": "Legend of the time colours.",
    "tail": (
        "Film: length of the fading tail behind each\n"
        "particle in minutes (default 3). 0 = the points\n"
        "stay and pile up where the water is slow."),
    "film": (
        "For Export Video: the particles moving in time,\n"
        "ochre where slow, indigo where fast."),
})
OUTPUT_NAMES = ["dots", "times", "speeds", "paths", "film",
                "legend", "info"]


# film: slow water ochre, fast water Prussian blue to indigo
PAL_SPEED = [(0.0, (206, 146, 70)), (0.35, (150, 150, 140)),
             (0.7, (44, 80, 126)), (1.0, (24, 32, 66))]


def speed_grid(w, rain, rough):
    """Sheet-flow speed in m/s per raster cell."""
    g, s = w["g"], w["s"]
    cm = g.cell * s
    zf = np.where(w["ok"], w["zz"], np.nanmean(w["zz"])) * s
    gy, gx = np.gradient(ndimage.gaussian_filter(zf, 1.0), cm)
    S = np.maximum(np.hypot(gx, gy), 1e-4)
    A = w["acc"].reshape(w["zz"].shape)
    q = rain / 1000.0 / 3600.0 * A / cm             # m2/s
    v = q ** 0.4 * S ** 0.3 / rough ** 0.6
    v = np.clip(v, 0.005, 4.0)
    v[w["basin_lab"] > 0] = 0.003
    return v


def direction_surface(w):
    zs = np.where(w["ok"], w["zz"], np.nan)
    small = (w["depth"] > 0) & (w["basin_lab"] == 0)
    zs = np.where(small, w["filled"], zs)
    zs = fill_edges(zs, 3)
    zs = np.where(np.isnan(zs), np.nanmax(zs), zs)
    return ndimage.gaussian_filter(zs, 1.2, mode="nearest")


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup()
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok, s = w["g"], w["ok"], w["s"]
    cm = g.cell * s
    minutes = max(0.1, get_opt("minutes", 30.0, float))
    iv = max(0.01, get_opt("interval", 0.5, float))
    rain = max(0.1, get_opt("rain", 30.0, float))
    rough = max(0.005, get_opt("rough", 0.05, float))
    seeds = load_points("seeds")
    if seeds:
        xy = np.array([[p.X, p.Y] for p in seeds])
    else:
        n = max(1, get_opt("n", 400, int))
        W = g.xs[-1] - g.xs[0]
        D = g.ys[-1] - g.ys[0]
        k = max(1, int(round(math.sqrt(n * W / max(D, 1e-9)))))
        j = max(1, int(round(n / k)))
        rng = np.random.default_rng(5)
        X, Y = np.meshgrid((np.arange(k) + 0.5) / k,
                           (np.arange(j) + 0.5) / j)
        xy = np.column_stack([
            g.xs[0] + (X.ravel() + rng.uniform(-.3, .3, X.size) / k)
            * W,
            g.ys[0] + (Y.ravel() + rng.uniform(-.3, .3, Y.size) / j)
            * D])
    r, c = g.rc(xy)
    inn = (r >= 0) & (c >= 0) & (r <= g.ny - 1) & (c <= g.nx - 1)
    P = np.column_stack([r, c])[inn].astype(float)
    if P.shape[0] == 0:
        error("No start point lies on the terrain.")
        return out
    okf = ok.astype(float)
    on = ndimage.map_coordinates(okf, P.T, order=0)
    P = P[on > 0.5]
    m = P.shape[0]
    zs = direction_surface(w)
    gr, gc = np.gradient(zs)
    V = speed_grid(w, rain, rough)
    gone = np.zeros(m, dtype=bool)        # left the terrain
    stuck = np.zeros(m, dtype=bool)       # in a pond or flat
    zprev = ndimage.map_coordinates(zs, P.T, order=1)
    recs = [(P.copy(), np.zeros(m), np.ones(m, bool))]
    nsteps = int(math.ceil(minutes / iv))
    dt = iv * 60.0

    def grad(Q):
        a = ndimage.map_coordinates(gr, Q.T, order=1, mode="nearest")
        b = ndimage.map_coordinates(gc, Q.T, order=1, mode="nearest")
        return a, b
    for k_ in range(1, nsteps + 1):
        tr = np.full(m, dt)
        for _ in range(400):
            act = (tr > 1e-6) & ~gone & ~stuck
            if not act.any():
                break
            ia = np.flatnonzero(act)
            Q = P[ia]
            v = ndimage.map_coordinates(V, Q.T, order=1,
                                        mode="nearest")
            ds = np.minimum(v * tr[ia] / cm, 0.5)      # cells
            a, b = grad(Q)
            n1 = np.hypot(a, b)
            flat = n1 < 1e-7
            n1 = np.maximum(n1, 1e-12)
            mid = Q - np.column_stack([a, b]) / n1[:, None] * \
                (ds / 2)[:, None]
            a2, b2 = grad(mid)
            n2 = np.maximum(np.hypot(a2, b2), 1e-12)
            Qn = Q - np.column_stack([a2, b2]) / n2[:, None] * \
                ds[:, None]
            zn = ndimage.map_coordinates(zs, Qn.T, order=1,
                                         mode="nearest")
            out_ = ((Qn[:, 0] < 0) | (Qn[:, 0] > g.ny - 1)
                    | (Qn[:, 1] < 0) | (Qn[:, 1] > g.nx - 1))
            # leaving the data counts as leaving the terrain
            out_ |= ndimage.map_coordinates(
                okf, Qn.T, order=0, mode="constant", cval=0) < 0.5
            up = zn >= zprev[ia] - 1e-12
            move = ~(flat | out_ | up)
            P[ia[move]] = Qn[move]
            zprev[ia[move]] = zn[move]
            tr[ia[move]] -= ds[move] * cm / np.maximum(v[move],
                                                        1e-9)
            gone[ia[out_]] = True
            stuck[ia[~move & ~out_]] = True
        recs.append((P.copy(), np.full(m, k_ * iv), ~gone))
    pts, tms, keep_i = [], [], []
    for Pk, tk, alive in recs:
        pts.append(Pk[alive])
        tms.append(tk[alive])
        keep_i.append(np.flatnonzero(alive))
    Pa = np.vstack(pts)
    Ta = np.concatenate(tms)
    Ia = np.concatenate(keep_i)
    xyw = g.world(Pa)
    size = max(g.xs[-1] - g.xs[0], g.ys[-1] - g.ys[0])
    z = on_terrain(w, xyw) + size * 0.002
    spd = ndimage.map_coordinates(V, Pa.T, order=1, mode="nearest")
    rgb = ramp(Ta / minutes, PAL_TIME)
    out["dots"] = make_cloud(np.column_stack([xyw, z]),
                             net_colors(rgb))
    out["times"] = [round(float(t), 3) for t in Ta]
    out["speeds"] = [round(float(v), 4) for v in spd]
    paths = []
    order = np.lexsort((Ta, Ia))
    Ia_s, xs_, zs_ = Ia[order], xyw[order], z[order]
    cut = np.flatnonzero(np.diff(Ia_s)) + 1
    for a_, b_ in zip(np.r_[0, cut], np.r_[cut, Ia_s.size]):
        if b_ - a_ < 2:
            continue
        seg = xs_[a_:b_]
        keep = np.r_[True, np.hypot(*np.diff(seg, axis=0).T) > 1e-9]
        if keep.sum() < 2:
            continue
        paths.append(rg.PolylineCurve([
            rg.Point3d(x, y, zz_) for (x, y), zz_ in
            zip(seg[keep].tolist(), zs_[a_:b_][keep].tolist())]))
    out["paths"] = paths
    K = len(recs)
    X = np.full((m, K, 3), np.nan)
    for k_, (Pk, tk, alive) in enumerate(recs):
        wk = g.world(Pk[alive])
        X[alive, k_, :2] = wk
        X[alive, k_, 2] = on_terrain(w, wk) + size * 0.002
    tail = max(0.0, get_opt("tail", 3.0, float))
    out["film"] = film_publish({
        "name": "traces", "unit": "min", "t0": 0.0,
        "ground": film_ground_of(w),
        "t1": float(nsteps * iv), "legend": out.get("legend"),
        "layers": [{"type": "tracks", "xyz": X,
                    "times": [k_ * iv for k_ in range(K)],
                    "pal": PAL_SPEED, "color": "speed",
                    "tail": tail,
                    "size": size / 350.0}]})
    out["legend"] = legend_ramp(
        "time", 0.0, minutes, "min", PAL_TIME,
        ["a point every {:g} min; dense = slow".format(iv)])
    fast = float(np.percentile(spd, 95)) if spd.size else 0.0
    out["info"] = "\n".join([
        "{} particles, {:,} points over {:g} min".format(
            m, Pa.shape[0], minutes),
        "{} left the terrain, {} came to rest".format(
            int(gone.sum()), int(stuck.sum())),
        "speed: median {:.2f} m/s, fast 5 % above {:.2f} m/s"
        .format(float(np.median(spd)), fast),
        "rain {:g} mm/h, n {:g}; raster {} x {}".format(
            rain, rough, g.nx, g.ny),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Traces", DESCRIPTIONS)
