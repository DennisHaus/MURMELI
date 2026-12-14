

CONT_DESCRIPTIONS = {
    "terrain": (
        "Terrain: mesh, Brep, surface or point cloud\n"
        "(List Access, GeometryBase)."),
    "step": (
        "Height step between contours in model units.\n"
        "Empty: the height range / 20, i.e. about 20 lines.\n"
        "Smaller = more lines."),
    "base": (
        "Height that every contour step counts from\n"
        "(default 0), e.g. 0.5 for lines at 0.5, 1.5, 2.5."),
    "major": (
        "Every n-th contour is a major one (default 5,\n"
        "0 = no majors)."),
    "minor": "Minor contour lines.",
    "majors": "Major contour lines.",
    "heights": "Height of every contour (minor, then major).",
}


# ============================================== height grid

def height_grid(mesh, cell=0.0, max_cells=4000000):
    """Topmost height on a regular grid.
    -> z (ny, nx) with NaN outside, x0, y0, cell."""
    V, T = mesh_tris(mesh)
    lo, hi = V.min(0), V.max(0)
    w = max(hi[0] - lo[0], 1e-9)
    d = max(hi[1] - lo[1], 1e-9)
    if cell <= 0:
        e = V[T[:, 1], :2] - V[T[:, 0], :2]
        el = np.hypot(e[:, 0], e[:, 1])
        el = el[el > 0]
        med = float(np.median(el)) if el.size else max(w, d)
        cell = max(med * 0.7, max(w, d) / 2000.0)
    cell = max(cell, math.sqrt(w * d / max_cells))
    nx = int(w / cell) + 2
    ny = int(d / cell) + 2
    z = raster_heights(V, T, lo[0], lo[1], cell, nx, ny)
    return z, lo[0], lo[1], cell


def soften(z, sigma):
    """Gaussian blur that ignores NaN cells (no edge bias)."""
    if sigma <= 0:
        return z
    ok = ~np.isnan(z)
    a = ndimage.gaussian_filter(np.where(ok, z, 0.0), sigma,
                                mode="nearest")
    w = ndimage.gaussian_filter(ok.astype(float), sigma,
                                mode="nearest")
    out = a / np.maximum(w, 1e-12)
    out[~ok] = np.nan
    return out


# ========================================== marching squares

def march(z, level, x0, y0, cell):
    """Contour polylines of a grid at one level.
    -> list of (points (n,3), closed)."""
    ny, nx = z.shape
    za, zb = z[:-1, :-1], z[:-1, 1:]      # 00, 10
    zc, zd = z[1:, 1:], z[1:, :-1]        # 11, 01
    ok = ~(np.isnan(za) | np.isnan(zb) | np.isnan(zc)
           | np.isnan(zd))
    with np.errstate(invalid="ignore"):
        a, b = za >= level, zb >= level
        c, d = zc >= level, zd >= level
    code = (a * 1 + b * 2 + c * 4 + d * 8)
    use = ok & (code != 0) & (code != 15)
    jj, ii = np.nonzero(use)
    if jj.size == 0:
        return []
    code = code[jj, ii]
    nh = ny * (nx - 1)
    # edge ids: bottom, right, top, left
    eid = np.column_stack([
        jj * (nx - 1) + ii,
        nh + jj * nx + ii + 1,
        (jj + 1) * (nx - 1) + ii,
        nh + jj * nx + ii])
    A, B = a[jj, ii], b[jj, ii]
    C, D = c[jj, ii], d[jj, ii]
    cross = np.column_stack([A != B, B != C, D != C, A != D])
    sad = (code == 5) | (code == 10)
    plain = ~sad
    k = np.argsort(~cross[plain], axis=1, kind="stable")[:, :2]
    rows = np.arange(k.shape[0])
    s0 = eid[plain][rows, k[:, 0]]
    s1 = eid[plain][rows, k[:, 1]]
    if sad.any():
        e = eid[sad]
        zs = z[jj[sad], ii[sad]] + z[jj[sad], ii[sad] + 1] + \
            z[jj[sad] + 1, ii[sad] + 1] + z[jj[sad] + 1, ii[sad]]
        hi_mid = zs / 4.0 >= level
        c5 = code[sad] == 5
        # 5: 00 and 11 high; 10: 10 and 01 high
        # high centre joins the high corners: cut off the low ones
        pair_br_tl = (c5 & hi_mid) | (~c5 & ~hi_mid)
        p1a = np.where(pair_br_tl, e[:, 0], e[:, 3])
        p1b = np.where(pair_br_tl, e[:, 1], e[:, 0])
        p2a = np.where(pair_br_tl, e[:, 2], e[:, 1])
        p2b = np.where(pair_br_tl, e[:, 3], e[:, 2])
        s0 = np.concatenate([s0, p1a, p2a])
        s1 = np.concatenate([s1, p1b, p2b])
    pos = edge_points(z, level, x0, y0, cell,
                      np.unique(np.concatenate([s0, s1])))
    return link(s0, s1, pos)


def edge_points(z, level, x0, y0, cell, ids):
    ny, nx = z.shape
    nh = ny * (nx - 1)
    out = {}
    h = ids < nh
    jh, ih = np.divmod(ids[h], nx - 1)
    za, zb = z[jh, ih], z[jh, ih + 1]
    t = np.clip((level - za) / np.where(zb == za, 1, zb - za),
                0, 1)
    xh = x0 + (ih + t) * cell
    yh = y0 + jh * cell
    v = ~h
    jv, iv = np.divmod(ids[v] - nh, nx)
    za, zb = z[jv, iv], z[jv + 1, iv]
    t = np.clip((level - za) / np.where(zb == za, 1, zb - za),
                0, 1)
    xv = x0 + iv * cell
    yv = y0 + (jv + t) * cell
    xs = np.empty(ids.size)
    ys = np.empty(ids.size)
    xs[h], ys[h] = xh, yh
    xs[v], ys[v] = xv, yv
    return ids, xs, ys


def link(s0, s1, pos):
    """Chain segments (edge-id pairs) into polylines."""
    ids, xs, ys = pos
    n = s0.size
    ends = np.concatenate([s0, s1])
    seg = np.concatenate([np.arange(n), np.arange(n)])
    o = np.argsort(ends, kind="stable")
    ends, seg = ends[o], seg[o]
    first = np.searchsorted(ends, ends, "left")
    last = np.searchsorted(ends, ends, "right")
    # partner segment across each edge (-1 = none)
    other = np.full(ends.size, -1, dtype=np.int64)
    two = (last - first) == 2
    other[two] = np.where(seg[first[two]] == seg[two],
                          seg[last[two] - 1], seg[first[two]])
    nbr = {}
    for e, s, q in zip(ends.tolist(), seg.tolist(),
                       other.tolist()):
        nbr[(s, e)] = q
    a = s0.tolist()
    b = s1.tolist()
    used = bytearray(n)
    loc = dict(zip(ids.tolist(), range(ids.size)))
    # open chains start at a segment end without partner
    starts = [s for (s, e), q in nbr.items() if q < 0]
    lines = []

    def walk(s, came):
        chain = [came]
        while True:
            used[s] = 1
            nxt = b[s] if a[s] == came else a[s]
            chain.append(nxt)
            q = nbr.get((s, nxt), -1)
            if q < 0 or used[q]:
                return chain, q >= 0
            came, s = nxt, q

    for s in starts:
        if used[s]:
            continue
        came = a[s] if nbr.get((s, a[s]), -1) < 0 else b[s]
        chain, _ = walk(s, came)
        lines.append((chain, False))
    for s in range(n):
        if not used[s]:
            chain, _ = walk(s, a[s])
            lines.append((chain, True))
    out = []
    for chain, closed in lines:
        k = np.array([loc[e] for e in chain])
        p = np.column_stack([xs[k], ys[k]])
        if p.shape[0] > 1:
            keep = np.r_[True, np.any(np.abs(np.diff(p, axis=0))
                                      > 1e-12, axis=1)]
            p = p[keep]
        if closed and p.shape[0] > 2 and \
                np.allclose(p[0], p[-1]):
            p = p[:-1]
        if p.shape[0] >= 2:
            out.append((p, closed and p.shape[0] >= 3))
    return out


# ============================================ line clean-up

def smooth_line(p, passes, closed):
    """Moving-average passes; open ends stay where they are."""
    p = p.copy()
    if p.shape[0] < 3:
        return p
    for _ in range(int(passes)):
        if closed:
            p = 0.5 * p + 0.25 * (np.roll(p, 1, 0)
                                  + np.roll(p, -1, 0))
        else:
            q = p.copy()
            q[1:-1] = 0.5 * p[1:-1] + 0.25 * (p[:-2] + p[2:])
            p = q
    return p


def simplify_line(p, tolerance, closed):
    """Douglas-Peucker: keep points that deviate > tolerance."""
    if tolerance <= 0 or p.shape[0] < 4:
        return p
    if closed:
        far = int(np.argmax(np.hypot(*(p - p[0]).T)))
        a = simplify_line(np.vstack([p[:far + 1]]), tolerance,
                          False)
        b = simplify_line(np.vstack([p[far:], p[:1]]), tolerance,
                          False)
        q = np.vstack([a, b[1:-1]])
        return q if q.shape[0] >= 3 else p
    keep = np.zeros(p.shape[0], dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, p.shape[0] - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = p[i], p[j]
        ab = b - a
        L = math.hypot(ab[0], ab[1])
        q = p[i + 1:j] - a
        if L < 1e-15:
            dist = np.hypot(q[:, 0], q[:, 1])
        else:
            dist = np.abs(q[:, 0] * ab[1] - q[:, 1] * ab[0]) / L
        k = int(np.argmax(dist))
        if dist[k] > tolerance:
            m = i + 1 + k
            keep[m] = True
            stack.append((i, m))
            stack.append((m, j))
    return p[keep]


def line_length(p, closed):
    d = np.diff(p, axis=0)
    L = float(np.hypot(d[:, 0], d[:, 1]).sum())
    if closed:
        L += float(np.hypot(*(p[0] - p[-1])))
    return L


def to_curve(p, z, closed, spline):
    pts = [rg.Point3d(float(x), float(y), z) for x, y in p]
    if spline and len(pts) >= 4:
        try:
            if closed:
                c = rg.NurbsCurve.Create(True, 3, pts)
            else:
                c = rg.Curve.CreateControlPointCurve(pts, 3)
            if c is not None and c.IsValid:
                return c
        except Exception:
            pass
    if closed:
        pts.append(pts[0])
    return rg.PolylineCurve(pts)


# ================================================== component

def contour_main(refine):
    out = dict.fromkeys(OUTPUT_NAMES)
    mesh = load_surface("terrain")
    if mesh is None:
        remark("Connect a terrain to 'terrain'.")
        out["info"] = "Connect a terrain."
        return out
    z, x0, y0, cell = height_grid(mesh)
    zmin, zmax = float(np.nanmin(z)), float(np.nanmax(z))
    width = max(z.shape) * cell
    step = get_opt("step", 0.0, float)
    if step <= 0:
        step = max((zmax - zmin) / 20.0, 1e-6)
        remark("No 'step' given, using {:.3g}.".format(step))
    if (zmax - zmin) / step > 2000:
        error("'step' gives {:.0f} contours. Use a larger "
              "step.".format((zmax - zmin) / step))
        return out
    base = get_opt("base", 0.0, float)
    major = get_opt("major", 5, int)
    gen = max(get_opt("generalize", 0.0, float), 0.0)
    smooth = get_opt("smooth", 2.0, float) if refine else 0.0
    smooth = int(max(0, min(20, round(smooth))))
    simp = max(get_opt("simplify", 0.0, float), 0.0) \
        if refine else 0.0
    drop = bool(get_opt("drop_small", False, bool))
    min_len = get_opt("min_length", 0.0, float)
    if min_len <= 0:
        min_len = 0.05 * width
    if gen > 0:
        z = soften(z, gen / cell)
    k = int(math.ceil((zmin - base) / step - 1e-9))
    minor, majors, hmin, hmaj = [], [], [], []
    n_drop = 0
    while base + k * step <= zmax + 1e-9:
        show_progress((base + k * step - zmin)
                      / max(zmax - zmin, 1e-9), "contours")
        lv = base + k * step
        is_major = major > 0 and k % major == 0
        for p, closed in march(z, lv, x0, y0, cell):
            if refine:
                p = smooth_line(p, smooth, closed)
                p = simplify_line(p, simp, closed)
            if drop and line_length(p, closed) < min_len:
                n_drop += 1
                continue
            c = to_curve(p, lv, closed, refine and smooth > 0)
            (majors if is_major else minor).append(c)
            (hmaj if is_major else hmin).append(round(lv, 6))
        k += 1
    out["minor"] = minor
    out["majors"] = majors
    out["heights"] = hmin + hmaj
    info = ["{} minor, {} major contours, step {:g}".format(
        len(minor), len(majors), step),
        "grid {:.3g} (model units)".format(cell)]
    if gen > 0:
        info.append("generalized over {:g}".format(gen))
    if drop:
        info.append("{} lines shorter than {:.3g} removed".format(
            n_drop, min_len))
    summary("{} lines".format(len(minor) + len(majors)))
    out["info"] = "\n".join(info)
    return out
