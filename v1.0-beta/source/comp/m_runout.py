

DESCRIPTIONS = {
    "terrain": (
        "Terrain: mesh, Brep or point cloud (List Access). It\n"
        "should reach from the release down to the valley\n"
        "floor. Channels need a fine terrain (2 m or finer)."),
    "start": (
        "Where it begins: one or several points, or closed\n"
        "curves around the release area (List Access)."),
    "kind": "0 = debris flow (default), 1 = rockfall.",
    "volume": (
        "Debris flow: volume in m3 (default 5000). It sets how\n"
        "thick the deposit gets; the reach depends on\n"
        "'friction' and 'drag'."),
    "friction": (
        "Sliding friction. Debris flow: 0.05 = very liquid,\n"
        "0.12 = default, 0.3 = dry and coarse. Rocks: 0.62 =\n"
        "default (32 degrees), 0.7 rough or soft ground, 0.5\n"
        "smooth and hard. 0 = default of the 'kind'."),
    "drag": (
        "Debris flow: mass to drag ratio in m (default 40).\n"
        "Larger = faster, mostly in steep channels; 20 to 150\n"
        "is usual."),
    "spread": (
        "How much the paths part from each other: 0 = always\n"
        "the steepest way, 1 = default, 2 = wide fan."),
    "paths": (
        "Number of paths, for all places of release together\n"
        "(default 800, at most 5000)."),
    "houses": (
        "Houses, walls or dams in the way: meshes, Breps or a\n"
        "cloud (List Access). The paths go around them; 'hit'\n"
        "tells how many touch them."),
    "forest": (
        "Closed curves around forest (List Access). Trunks\n"
        "brake rocks; a debris flow hardly notices them."),
    "show": (
        "Colours of 'mesh': 0 = share of the paths that reach a\n"
        "place (default), 1 = highest speed in m/s, 2 = deposit\n"
        "in m (debris flow)."),
    "seed": "Another number = another chance (default 1).",
    "cell": (
        "Raster size in model units (0 = automatic, at most\n"
        "about 700 x 700 cells)."),
    "mesh": "Terrain coloured after 'show', grey = not reached.",
    "path_crv": "Up to 300 of the paths, as curves on the ground.",
    "outline": (
        "Outline of the places that at least 1 % of the paths\n"
        "reach."),
    "ends": "Where the paths stop, one point each.",
    "speeds": "Highest speed of every path in m/s.",
    "hit": (
        "Share of the paths that touch 'houses', 0 to 1."),
    "film": (
        "The paths running down in real time, for Export Video."),
    "field": (
        "Deposit (debris flow) or highest speed (rocks) as a\n"
        "raster, for Hachures and others."),
    "legend": "Legend of the colours, for the Legend component.",
}
OUTPUT_NAMES = ["mesh", "path_crv", "outline", "ends", "speeds",
                "hit", "film", "field", "legend", "info"]
G0 = 9.81
PAL_REACH = [(0.0, (236, 222, 178)), (0.35, (222, 160, 82)),
             (0.7, (176, 72, 46)), (1.0, (84, 26, 44))]
PAL_MUD = [(0.0, (228, 214, 186)), (0.5, (160, 118, 80)),
           (1.0, (74, 48, 40))]


def without_pits(z, wall, passes=60):
    """Small holes of the terrain filled a little, so that a flow
    does not end in the noise of the scan."""
    q = z.copy()
    ring = np.ones((3, 3), bool)
    ring[1, 1] = False
    big = np.where(wall, 1e9, 0.0)
    for _ in range(passes):
        low = ndimage.minimum_filter(q + big, footprint=ring,
                                     mode="nearest")
        m = (low > q) & (low < 1e8)
        if not m.any():
            break
        q[m] = low[m] + 1e-4
        # deeper hollows stay hollows
        q = np.minimum(q, z + 1.5)
    return q


def run_paths(z, wall, ok, brake, at, n, o, rng):
    """Moves all paths at once over the raster. z in m, at =
    (row, col) of the starts. -> rows, cols, speeds (steps, n),
    times, number of steps of each path, touched a wall"""
    ny, nx = z.shape
    c = o["cell"]
    D = np.array([(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1),
                  (1, -1), (1, 0), (1, 1)])
    L = np.hypot(D[:, 0], D[:, 1]) * c
    unit = D / np.hypot(D[:, 0], D[:, 1])[:, None]
    j, i = at[:, 0].copy(), at[:, 1].copy()
    v = np.full(n, 0.0)
    t = np.zeros(n)
    head = np.zeros((n, 2))          # way of the last steps
    live = np.ones(n, bool)
    hit = np.zeros(n, bool)
    fall = np.zeros(n)
    fric = o["friction"] * np.exp(rng.normal(
        0, 0.06 if o["rock"] else 0.12, n))
    pj = np.pad(z, 1, constant_values=np.nan)
    pw = np.pad(wall, 1, constant_values=False)
    J, I, S, T = [j.copy()], [i.copy()], [v.copy()], [t.copy()]
    last = np.zeros(n, int)
    hot = o["spread"]
    most = int(6 * (nx + ny))
    # cells a path has been in are not entered again soon
    old = np.full((n, 6), -1, np.int64)
    for s in range(most):
        k = np.flatnonzero(live)
        if not k.size:
            break
        if s % 50 == 0:
            show_progress(0.15 + 0.6 * (1 - k.size / float(n)),
                          "{:,} paths on the way".format(k.size))
        a = j[k][:, None] + D[:, 0]
        b = i[k][:, None] + D[:, 1]
        h = pj[a + 1, b + 1]
        w = pw[a + 1, b + 1]
        here = z[j[k], i[k]]
        dz = here[:, None] - h                 # down is positive
        tan = dz / L
        gone = np.isnan(h)
        # speed after the step, for every way. A raster knows only
        # eight directions: the zigzag is longer than the way
        # really is, by 5 % in the mean and up to 8 %
        sl = np.arctan(tan)
        mu = (0.95 * fric[k] * brake[j[k], i[k]])[:, None]
        way = L / np.cos(sl)
        acc = G0 * (np.sin(sl) - mu * np.cos(sl))
        v0 = v[k][:, None] ** 2
        # a sharp bend costs speed, the corners of the raster not
        far = np.linalg.norm(head[k], axis=1)[:, None]
        cos = np.where(far > 0.1, (head[k] @ unit.T)
                       / np.maximum(far, 0.1), 1.0)
        v0 = v0 * np.clip((cos + 0.2) / 0.7, 0.05, 1.0)
        if o["rock"]:
            v1 = v0 + 2 * acc * way
        else:
            e = np.exp(-2 * way / o["drag"])
            v1 = acc * o["drag"] * (1 - e) + v0 * e
        been = ((a * nx + b)[:, :, None]
                == old[k][:, None, :]).any(2)
        # likely: steep, straight on, the faster the straighter
        inert = np.clip(v[k] / (v[k] + 5.0), 0, 0.9)[:, None]
        # upwards only as far as the speed carries
        lift = np.where(tan > 0, tan, 0.0)
        best = np.maximum(np.where(gone | w | been, 0, lift)
                          .max(1), 1e-3)[:, None]
        sharp = (9.0 if o["rock"] else 4.0) / max(hot, 0.02) ** 1.3
        p = np.minimum(lift / best, 1.0) ** sharp
        p = p + inert * np.clip(cos, 0, 1) ** 8 * np.where(
            tan > -0.12, 0.8, 0.0) * min(1.0, hot + 0.2)
        # on level ground every way forward is open
        flat = (best < 0.02) & (v[k][:, None] > 0.5)
        p = np.where(flat, p + 0.3 * np.clip(cos, 0, 1) ** 14, p)
        touch = (w & (p > 0.05)).any(1)
        hit[k[touch]] = True
        p = np.where(w | been, 0.0, p)
        p = np.where(gone, np.where(p > 0, p, 0), p)
        p = np.where((v1 <= 0) & (dz <= 0), 0.0, p)
        # the edge of the terrain: the path leaves
        edge = gone.any(1) & (np.where(gone, 0, p).sum(1) < 1e-9)
        p = np.where(gone, 0.0, p)
        q = p.sum(1)
        stop = q < 1e-9
        r = rng.random(k.size) * np.maximum(q, 1e-12)
        d = np.minimum((np.cumsum(p, 1) < r[:, None]).sum(1), 7)
        m = np.arange(k.size)
        nv = np.sqrt(np.maximum(v1[m, d], 0.0))
        nv = np.minimum(nv, o["vmax"])
        if o["rock"]:
            # the first impact after a free fall takes most of it
            steep = tan[m, d] > 1.7
            f = fall[k]
            first = (~steep) & (f > 2.0)
            nv = np.where(first, 0.5 * nv, nv)
            fall[k] = np.where(steep, f + dz[m, d], 0.0)
        # a start needs a push: the first 8 m never stop
        slow = (nv < 0.3) & (s * c > 8.0)
        stop |= slow | edge
        g = k[~stop]
        mm = m[~stop]
        dd = d[~stop]
        mean = np.maximum(0.5 * (nv[mm] + v[g]), 0.5)
        t[g] += way[mm, dd] / mean
        old[g, s % 6] = j[g] * nx + i[g]
        j[g] += D[dd, 0]
        i[g] += D[dd, 1]
        v[g] = np.maximum(nv[mm], 0.3)
        head[g] = 0.75 * head[g] + 0.25 * unit[dd]
        last[g] = s + 1
        live[k[stop]] = False
        J.append(j.copy())
        I.append(i.copy())
        S.append(np.where(live, v, 0.0))
        T.append(t.copy())
    return (np.array(J), np.array(I), np.array(S), np.array(T),
            last, hit)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    mesh = load_surface("terrain")
    begin = [x for x in resolve(raw_items("start"))
             if x is not None]
    if mesh is None or not begin:
        remark("Connect 'terrain' and 'start' (points or closed "
               "curves).")
        out["info"] = "Connect terrain and start."
        return out
    u = m_per_unit()
    bb = mesh.GetBoundingBox(True)
    cell = get_opt("cell", 0.0, float)
    if cell <= 0:
        cell = max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y)
        cell = max(cell / 700.0, 1.0 / u)
    g = Grid(bb, cell, 700000)
    show_progress(0.03, "terrain")
    zz = g.sample(mesh)
    ok = ~np.isnan(zz)
    c = g.cell * u
    z = zz * u
    wall = np.zeros(z.shape, bool)
    H, nh, _ = tops_of("houses", g, zz)
    if nh:
        wall = np.nan_to_num(H - zz, nan=0.0) * u > 1.0
    rock = get_opt("kind", 0, int) == 1
    # the raster in m, without the holes of the scan
    f = ndimage.distance_transform_edt(
        ~ok, return_distances=False, return_indices=True)
    q = ndimage.gaussian_filter(z[f[0], f[1]], 0.6)
    q = without_pits(q, wall)
    q = np.where(ok, q, np.nan)
    show_progress(0.1, "release")
    X, Y = np.meshgrid(g.xs, g.ys)
    n = int(min(5000, max(10, get_opt("paths", 800, int))))
    rng = np.random.default_rng(abs(get_opt("seed", 1, int)))
    pool = []
    for x in begin:
        p = to_point(x)
        if p is not None:
            j, i = g.index_of(p.X, p.Y)
            if g.inside(j, i) and ok[j, i] and not wall[j, i]:
                pool.append(np.array([[j, i]]))
            else:
                warn("A start lies outside the terrain or in a "
                     "house.")
        elif isinstance(x, rg.Curve):
            if not x.IsClosed:
                warn("A start curve is not closed.")
                continue
            m = in_poly(np.column_stack([X.ravel(), Y.ravel()]),
                        curve_polyline(x, g.cell / 2.0)[:, :2])
            m = m.reshape(z.shape) & ok & ~wall
            if m.any():
                pool.append(np.argwhere(m))
            else:
                warn("A start curve holds no cell of the terrain.")
        else:
            warn("'start' takes points and closed curves.")
    if not pool:
        return out
    size = np.array([len(p) for p in pool], float)
    # areas share the paths by size, single points alike
    if (size > 1).any():
        size = np.maximum(size, 0.05 * size.max())
    each = np.maximum(1, np.rint(n * size / size.sum())
                      .astype(int))
    at = np.concatenate([p[rng.integers(0, len(p), k)]
                         for p, k in zip(pool, each)])
    n = len(at)
    brake = np.ones(z.shape)
    if rock:
        for x in load_curves("forest"):
            if x.IsClosed:
                m = in_poly(np.column_stack([
                    X.ravel(), Y.ravel()]), curve_polyline(
                        x, g.cell / 2.0)[:, :2])
                brake[m.reshape(z.shape)] = 1.22
    fr = get_opt("friction", 0.0, float)
    o = {"cell": c, "rock": rock,
         "friction": fr if fr > 0 else (0.62 if rock else 0.12),
         "drag": max(5.0, get_opt("drag", 40.0, float)),
         "spread": min(2.0, max(0.0, get_opt("spread", 1.0,
                                             float))),
         "vmax": 45.0 if rock else 25.0}
    J, I, S, T, last, hit = run_paths(q, wall, ok, brake, at, n,
                                      o, rng)
    show_progress(0.8, "results")
    ny, nx = z.shape
    m = len(J)
    on = np.arange(m)[:, None] <= last[None]
    k = (J * nx + I)[on]
    who = np.broadcast_to(np.arange(n), (m, n))[on]
    # how many different paths reach a cell
    w = np.unique(k.astype(np.int64) * n + who)
    reach = np.bincount(w // n, minlength=ny * nx).reshape(
        ny, nx) / float(n)
    speed = np.zeros(ny * nx)
    np.maximum.at(speed, k, S[on])
    speed = speed.reshape(ny, nx)
    # a flow is wider than one cell
    cross = ndimage.generate_binary_structure(2, 1)
    soft = ndimage.gaussian_filter(reach, 0.7) * ok * ~wall
    speed = ndimage.maximum_filter(speed, footprint=cross) \
        * ok * ~wall
    top = np.where(on, S, 0).max(0)
    J1, I1 = J[last, np.arange(n)], I[last, np.arange(n)]
    away = np.minimum(np.minimum(J1, I1), np.minimum(
        ny - 1 - J1, nx - 1 - I1)) <= 1
    zp = np.nan_to_num(q)
    drop = zp[at[:, 0], at[:, 1]] - zp[J1, I1]
    run = np.hypot(J1 - at[:, 0], I1 - at[:, 1]) * c
    ang = np.degrees(np.arctan2(drop, np.maximum(run, 1e-6)))
    layer = np.zeros((ny, nx))
    V = max(1.0, get_opt("volume", 5000.0, float))
    if not rock:
        # the flow drops its load where it slows down
        d = np.where(on, S, 0.0)
        pk = np.maximum(np.maximum.accumulate(d, 0), 1.0)
        slow = np.clip(1 - d / pk, 0, 1) ** 2
        slow[0] = 0
        # and mostly near the end
        left = (last[None] - np.arange(m)[:, None]) * c
        slow = slow * np.exp(-np.maximum(left, 0) / 60.0) \
            + 1e-6 * on
        slow = np.where(on, slow, 0.0)
        slow /= np.maximum(slow.sum(0), 1e-12)
        a = np.bincount(k, slow[on], ny * nx).reshape(ny, nx)
        # mud levels itself out
        s = max(1.0, 5.0 / c)
        a = ndimage.gaussian_filter(a, s) * ok * ~wall
        layer = a / max(a.sum(), 1e-12) * V * (
            1 - away.mean()) / c ** 2
    pal, title, unit = PAL_REACH, "reached by", "% of the paths"
    F, hi = 100 * soft, 100 * float(soft.max())
    show = get_opt("show", 0, int)
    if show == 1:
        F, hi = speed, float(speed.max())
        title, unit = "highest speed", "m/s"
    elif show == 2 and rock:
        remark("Rockfall has no deposit: 'show' 0 is used.")
        show = 0
    elif show == 2:
        F, hi = layer, float(np.percentile(
            layer[layer > 0.02], 99)) if (layer > 0.02).any() \
            else 1.0
        pal, title, unit = PAL_MUD, "deposit", "m"
    hi = max(hi, 1e-6)
    seen = layer > 0.02 if show == 2 else soft > 0.2 / n
    # often and seldom lie far apart: finer steps for the seldom
    y = np.clip(F / hi, 0, 1)
    if show == 0:
        y = y ** 0.45
        pal2 = [(t ** (1 / 0.45), col) for t, col in pal]
    else:
        pal2 = pal
    rgb = ramp(y, pal)
    relief = hillshade_dir(*np.gradient(z[f[0], f[1]], c)[::-1],
                           315, 45)
    base = ramp(norm01(relief)[0], [(0, (150, 148, 142)),
                                    (1, (236, 233, 224))])
    rgb = np.where(seen[..., None], rgb, base).astype(np.uint8)
    out["mesh"] = grid_mesh(g, zz, rgb)
    out["legend"] = legend_ramp(title, 0, hi, unit, pal2)
    # the paths, rounded off
    step = max(1, int(math.ceil(n / 300.0)))
    lift = 0.15 / u
    crv = []
    XYZ = np.full((n, m, 3), np.nan)
    for p in range(n):
        e = last[p] + 1
        a, b = J[:e, p].astype(float), I[:e, p].astype(float)
        if e > 4:
            a = ndimage.gaussian_filter1d(a, 1.2, mode="nearest")
            b = ndimage.gaussian_filter1d(b, 1.2, mode="nearest")
        h = ndimage.map_coordinates(z[f[0], f[1]], [a, b],
                                    order=1, mode="nearest") / u
        XYZ[p, :e] = np.column_stack([
            g.xs[0] + b * g.cell, g.ys[0] + a * g.cell, h + lift])
        if p % step == 0 and e > 2:
            crv.append(rg.PolylineCurve([
                rg.Point3d(*r) for r in XYZ[p, :e].tolist()]))
    out["path_crv"] = crv
    r = ndimage.binary_closing(np.pad(
        ndimage.maximum_filter(reach, 3) >= 0.01, 2),
        iterations=2)[2:-2, 2:-2] & ok
    out["outline"] = region_curves(g, r, corner_heights(zz),
                                   None, True)
    out["ends"] = [rg.Point3d(*XYZ[p, last[p]].tolist())
                   for p in range(n)]
    out["speeds"] = [round(float(x), 1) for x in top]
    out["hit"] = round(float(hit.mean()), 3) if nh else 0.0
    show_progress(0.92, "film")
    end = float(T[last, np.arange(n)].max())
    K = 240
    ts = np.linspace(0, max(end, 1.0), K)
    pick = np.arange(0, n, max(1, int(math.ceil(n / 600.0))))
    tr = np.full((len(pick), K, 3), np.nan)
    for a, p in enumerate(pick):
        e = last[p] + 1
        for d in range(3):
            tr[a, :, d] = np.interp(ts, T[:e, p], XYZ[p, :e, d])
    out["film"] = film_publish({
        "name": "Rockfall" if rock else "Debris flow",
        "unit": "s", "t0": 0.0, "t1": float(ts[-1]),
        "legend": None,
        "ground": {"x0": float(g.xs[0]), "y0": float(g.ys[0]),
                   "cell": float(g.cell),
                   "z": zz.astype(np.float32)},
        "layers": [{
            "type": "tracks", "xyz": tr, "times": ts,
            "pal": PAL_REACH, "tail": float(ts[-1]) * 0.08,
            "size": 1.4 * g.cell}]})
    out["field"] = field_publish({
        "name": "speed" if rock else "deposit",
        "unit": "m/s" if rock else "m", "x0": float(g.xs[0]),
        "y0": float(g.ys[0]), "cell": float(g.cell),
        "values": np.where(ok, speed if rock else layer, np.nan),
        "signed": False, "z": zz})
    stay = ~away
    L = ["{} paths, {}".format(n, "rockfall" if rock
                               else "debris flow"),
         "friction {:.2f} ({:.0f} deg){}".format(
             o["friction"], math.degrees(math.atan(
                 o["friction"])), "" if rock else
             ", mass to drag {:.0f} m".format(o["drag"]))]
    if stay.any():
        L.append("reach {:.0f} m in the mean, {:.0f} m at most; "
                 "drop {:.0f} m; overall slope {:.0f} deg".format(
                     run[stay].mean(), run[stay].max(),
                     drop[stay].mean(), np.median(ang[stay])))
    L.append("speed {:.0f} m/s at most, {:.0f} m/s in the mean "
             "of the peaks; {:.0f} s until all is still".format(
                 top.max(), top.mean(), end))
    if not rock and stay.any():
        L.append("deposit up to {:.1f} m on {:,.0f} m2 (more "
                 "than 10 cm)".format(
                     layer.max(), (layer > 0.1).sum() * c * c))
        # an empirical value from Swiss events, to compare
        a = 1.9 * V ** 0.16 * max(1.0, drop[stay].mean()) ** 0.83
        L.append("to compare, after Rickenmann (1999): {:.0f} m "
                 "for this volume and drop".format(a))
    if nh:
        L.append("{:.0f} % of the paths touch houses".format(
            100 * hit.mean()))
    if away.any():
        L.append("{:.0f} % of the paths leave the terrain".format(
            100 * away.mean()))
        if away.mean() > 0.1:
            warn("Many paths leave the terrain: make it larger.")
    L.append("raster {} x {}, {:.3g} m. A study, no hazard map."
             .format(nx, ny, c))
    L.append("time: {:.1f} s".format(time.time() - T0))
    out["info"] = "\n".join(L)
    summary("{:.0f} m".format(run.mean()))
    return out


safe_run(main, "Run-Out", DESCRIPTIONS)
