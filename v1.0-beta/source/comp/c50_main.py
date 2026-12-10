

DESCRIPTIONS = {
    "start": "Start point of the route.",
    "end": "End point of the route.",
    "f": (
        "Slope weight (default 10). 0 = shortest route,\n"
        "higher values avoid slopes more and give longer,\n"
        "flatter routes such as serpentines."),
    "grade": (
        "Gradient in percent (0 = no limit), e.g. 6 for an\n"
        "accessible path or 12 for a road. No segment gets\n"
        "steeper; where the terrain is steeper, the route\n"
        "winds across the slope and climbs at about this\n"
        "gradient."),
    "obstacles": "Closed curves the route must avoid (List Access).",
    "cell": (
        "Grid size in model units (0 = automatic, about\n"
        "300 cells on the longer side)."),
    "smooth": (
        "Smoothing of the route, 0-5 (default 3). 0 = the\n"
        "raw grid path with sharp corners; higher values\n"
        "give wider, softer curves."),
    "route": "The route as a smooth curve on the terrain.",
    "length": "Length of the route in m (3D).",
    "max_slope": "Steepest gradient along the route in %.",
    "mean_slope": "Average gradient along the route in %.",
    "slopes": "Gradient of every segment of the route in %.",
}

OUTPUT_NAMES = ["route", "length", "max_slope", "mean_slope",
                "slopes", "info"]
def directions(radius):
    """All step directions up to 'radius' cells (no repeats)."""
    out = []
    for dj in range(-radius, radius + 1):
        for di in range(-radius, radius + 1):
            if (dj, di) == (0, 0):
                continue
            if math.gcd(abs(dj), abs(di)) != 1:
                continue
            k = max(abs(dj), abs(di))
            cells = [(int(round(dj * q / float(k))),
                      int(round(di * q / float(k))))
                     for q in range(1, k)]
            out.append((dj, di, cells))
    return out


def dijkstra(z, cell, s, t, f, gmax, blocked, radius=2):
    ny, nx = z.shape
    zl = z.ravel().tolist()
    bl = blocked.ravel().tolist()
    n = ny * nx
    dist = [float("inf")] * n
    prev = [-1] * n
    dist[s] = 0.0
    heap = [(0.0, s)]
    steps = []
    for dj, di, mid in directions(radius):
        steps.append((dj, di, dj * nx + di,
                      cell * math.hypot(dj, di),
                      [a * nx + b for a, b in mid]))
    pop, push = heapq.heappop, heapq.heappush
    while heap:
        d, c = pop(heap)
        if c == t:
            break
        if d > dist[c]:
            continue
        j, i = divmod(c, nx)
        zc = zl[c]
        for dj, di, off, h, mids in steps:
            jj = j + dj
            ii = i + di
            if jj < 0 or jj >= ny or ii < 0 or ii >= nx:
                continue
            nb = c + off
            if bl[nb]:
                continue
            g = abs(zl[nb] - zc) / h
            if gmax > 0 and g > gmax + 1e-9:
                continue
            if mids and any(bl[c + m] for m in mids):
                continue
            nd = d + h * (1.0 + f * g)
            if nd < dist[nb]:
                dist[nb] = nd
                prev[nb] = c
                push(heap, (nd, nb))
    if dist[t] == float("inf"):
        return None
    path = [t]
    while path[-1] != s:
        path.append(prev[path[-1]])
    return path[::-1]


def simplify(P, eps):
    """Douglas-Peucker in plan (keeps the end points)."""
    keep = np.zeros(P.shape[0], dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, P.shape[0] - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = P[i, :2], P[j, :2]
        ab = b - a
        L = math.hypot(ab[0], ab[1])
        q = P[i + 1:j, :2] - a
        if L < 1e-12:
            d = np.hypot(q[:, 0], q[:, 1])
        else:
            d = np.abs(q[:, 0] * ab[1] - q[:, 1] * ab[0]) / L
        k = int(np.argmax(d))
        if d[k] > eps:
            m = i + 1 + k
            keep[m] = True
            stack += [(i, m), (m, j)]
    return P[keep]


def chaikin(P, n):
    """Corner cutting: n rounds, end points fixed."""
    for _ in range(n):
        if P.shape[0] < 3:
            break
        Q = 0.75 * P[:-1] + 0.25 * P[1:]
        R = 0.25 * P[:-1] + 0.75 * P[1:]
        mid = np.empty((2 * Q.shape[0], P.shape[1]))
        mid[0::2] = Q
        mid[1::2] = R
        P = np.vstack([P[:1], mid[1:-1], P[-1:]])
    return P


def resample(P, step):
    seg = np.hypot(*np.diff(P[:, :2], axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    if s[-1] <= 0:
        return P
    n = max(2, int(s[-1] / step) + 1)
    t = np.linspace(0.0, s[-1], n)
    return np.column_stack([np.interp(t, s, P[:, k])
                            for k in range(P.shape[1])])


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t = load_terrain()
    a = load_points("start")
    b = load_points("end")
    if t is None or not a or not b:
        remark("Connect 'terrain', 'start' and 'end'.")
        out["info"] = "Connect terrain, start and end."
        return out
    s_ = m_per_unit()
    xyz = t.xyz
    lo = xyz[:, :2].min(0)
    hi = xyz[:, :2].max(0)
    cell = get_opt("cell", 0.0, float)
    if cell <= 0:
        cell = max(hi[0] - lo[0], hi[1] - lo[1]) / 300.0
        if t.kind == "cloud":
            cell = max(cell, auto_res(xyz))
    gmax_in = max(0.0, get_opt("grade", 0.0, float))
    cap = 80000 if gmax_in > 0 else 250000
    ras = Raster(lo, hi, cell, max_cells=cap).from_points(xyz)
    if t.kind == "mesh":
        m = build_mesh(t.xyz, t.faces)
        ras.z[:] = np.nan
        ras.from_mesh(m)
    outside = np.isnan(ras.z)
    if t.kind == "cloud":
        # close small gaps between points, keep the real edge
        outside = ~ndimage.binary_closing(~outside, iterations=2)
    z = ndimage.gaussian_filter(ras.filled(), 0.7, mode="nearest")

    blocked = outside.copy()
    obst = [c for c in load_curves("obstacles") if c.IsClosed]
    if obst:
        X, Y = np.meshgrid(ras.xs(), ras.ys())
        cxy = np.column_stack([X.ravel(), Y.ravel()])
        for c in obst:
            poly = curve_polyline(c, ras.cell / 2.0)
            near = bbox_near(cxy, poly, 0.0)
            hit = np.zeros(cxy.shape[0], dtype=bool)
            hit[near] = in_poly(cxy[near], poly)
            blocked |= hit.reshape(z.shape)

    def cell_of(p):
        r, c = ras.ij(np.array([[p.X, p.Y]]))
        r = int(min(max(round(r[0]), 0), ras.ny - 1))
        c = int(min(max(round(c[0]), 0), ras.nx - 1))
        return r * ras.nx + c

    si, ti = cell_of(a[0]), cell_of(b[0])
    blocked.ravel()[[si, ti]] = False
    f = max(0.0, get_opt("f", 10.0, float))
    gmax = gmax_in / 100.0
    path = dijkstra(z, ras.cell, si, ti, f, gmax, blocked,
                    5 if gmax > 0 else 3)
    if path is None:
        error("No route found. Raise 'grade', or check the "
              "obstacles.")
        out["info"] = "No route found."
        return out

    pts = []
    for c in path:
        j, i = divmod(c, ras.nx)
        pts.append((ras.x0 + i * ras.cell, ras.y0 + j * ras.cell,
                    float(z[j, i])))
    pts[0] = (a[0].X, a[0].Y, pts[0][2])
    pts[-1] = (b[0].X, b[0].Y, pts[-1][2])
    P = np.array(pts)

    # smooth: drop the grid steps, cut the corners, then put the
    # route back onto the terrain. With a gradient limit the
    # strongest smoothing that keeps the limit is used.
    sm_in = max(0, min(5, get_opt("smooth", 3, int)))
    raw = P

    def smoothed(level):
        if level <= 0 or raw.shape[0] <= 2:
            return raw
        Q = simplify(raw, ras.cell * (0.5 + 0.25 * level))
        Q = chaikin(Q, level + 1)
        Q = resample(Q, ras.cell / 2.0)
        Q[:, 2] = ras.sample(z, Q[:, :2], order=3)
        k = max(1, level)
        if Q.shape[0] > 2 * k + 1:
            ker = np.ones(2 * k + 1) / (2 * k + 1)
            zp = np.pad(Q[:, 2], k, mode="edge")
            Q[:, 2] = np.convolve(zp, ker, mode="valid")
        return Q

    def steepest(Q):
        d = np.diff(Q, axis=0)
        h = np.hypot(d[:, 0], d[:, 1])
        with np.errstate(invalid="ignore", divide="ignore"):
            return float(np.nanmax(np.where(h > 0, np.abs(d[:, 2])
                                            / h, 0.0)))
    sm = sm_in
    P = smoothed(sm)
    dev = 0.0
    if gmax > 0 and sm > 0 and steepest(P) > gmax * 1.01:
        # the rounded curves are a little shorter than the grid
        # path: grade the height profile so that no part is
        # steeper than 'grade' (small cut and fill along it)
        zt = P[:, 2].copy()
        zz_ = zt.copy()
        dist = np.hypot(*np.diff(P[:, :2], axis=0).T)
        lim = gmax * dist
        for _ in range(200):
            old_ = zz_.copy()
            for i in range(1, zz_.size):
                zz_[i] = min(max(zz_[i], zz_[i - 1] - lim[i - 1]),
                             zz_[i - 1] + lim[i - 1])
            for i in range(zz_.size - 2, -1, -1):
                zz_[i] = min(max(zz_[i], zz_[i + 1] - lim[i]),
                             zz_[i + 1] + lim[i])
            zz_ = 0.5 * (zz_ + np.clip(zt, zz_ - 1e-9, zz_ + 1e-9))
            if np.abs(zz_ - old_).max() < 1e-6:
                break
        P[:, 2] = zz_
        dev = float(np.abs(zz_ - zt).max())
    seg = np.diff(P, axis=0)
    hl = np.hypot(seg[:, 0], seg[:, 1])
    with np.errstate(invalid="ignore", divide="ignore"):
        g = np.where(hl > 0, np.abs(seg[:, 2]) / hl, 0.0)
    length = float(np.sqrt((seg ** 2).sum(1)).sum()) * s_
    p3 = [rg.Point3d(*p) for p in P.tolist()]
    crv = None
    if sm > 0 and len(p3) > 3:
        crv = rg.Curve.CreateInterpolatedCurve(p3, 3)
    out["route"] = crv if crv is not None else \
        rg.PolylineCurve(p3)
    out["length"] = round(length, 2)
    out["max_slope"] = round(float(g.max()) * 100.0, 1)
    out["slopes"] = [round(float(v) * 100.0, 1)
                     for v in g.tolist()]
    out["mean_slope"] = round(
        float((g * hl).sum() / max(hl.sum(), 1e-9)) * 100.0, 1)
    if dev > 0:
        remark("The route is graded to {:g} %: it lies up to "
               "{:.2f} m above or below the terrain. Use it with "
               "Absolute Path to build it.".format(
                   gmax_in, dev * s_))
    out["info"] = "\n".join([
        "Route: f {:g}, gradient {:g} %, smooth {}".format(
            f, gmax_in, sm),
        "terrain: {}".format(t.kind),
        "grid: {} x {}, cell {:.3f}".format(ras.nx, ras.ny,
                                            ras.cell),
        "length {:,.1f} m, max {:.1f} %, mean {:.1f} %".format(
            out["length"], out["max_slope"], out["mean_slope"]),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Route", DESCRIPTIONS)
