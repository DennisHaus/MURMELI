

DESCRIPTIONS = {
    "cloud": (
        "Scanned points: only vegetation (class 3 to 5 of\n"
        "swissSURFACE3D, cleanest), or the whole cloud (List\n"
        "Access). Houses in it are taken for trees."),
    "terrain": (
        "Ground without trees: mesh, Brep or cloud, e.g.\n"
        "swissALTI3D (List Access). Empty = the ground is\n"
        "found in the cloud itself."),
    "min_h": (
        "Lowest tree in m (default 3). Lower things are left\n"
        "out: hedges, high grass, cars."),
    "split": (
        "How finely the canopy is divided: 1 = default, 0.4 =\n"
        "few large trees, 2.5 = many small ones. Compare the\n"
        "result with an orthophoto."),
    "min_crown": (
        "Smallest crown in m2 (default 2). Smaller ones are\n"
        "left out."),
    "cell": (
        "Raster size in model units (0 = automatic, from the\n"
        "density of the points, at least 0.4 m)."),
    "models": (
        "True = build a simple model of every tree (default).\n"
        "False is quicker for whole forests."),
    "bases": "Foot of every tree on the ground.",
    "tops": "Top of every tree.",
    "heights": "Height of every tree in m, in the same order.",
    "crowns": (
        "Diameter of every crown in m: that of a circle with\n"
        "the same area."),
    "crown_crv": "Outline of every crown, at the ground.",
    "coloured": (
        "The points of the trees, each tree in its own\n"
        "colour."),
    "models_out": (
        "Simple models as one mesh: trunk and crown, pointed or\n"
        "round after the scan. Goes into 'trees' of other\n"
        "components."),
}
OUTPUT_NAMES = ["bases", "tops", "heights", "crowns",
                "crown_crv", "coloured", "models_out", "info"]


def tree_tops(C, cell, low, split):
    """Tops of the canopy C (heights in m): a top is the highest
    cell within a distance that grows with its height."""
    out = np.zeros(C.shape, bool)
    edge = np.array([low, 6, 10, 15, 21, 28, 38, 1e9])
    edge = np.unique(np.maximum(edge, low))
    for a, b in zip(edge[:-1], edge[1:]):
        h = min(0.5 * (a + min(b, a + 12)), 40.0)
        # half the usual width of a crown of this height
        r = max((0.55 + 0.068 * h) / split / cell, 1.0)
        k = int(math.ceil(r))
        y, x = np.mgrid[-k:k + 1, -k:k + 1]
        q = ndimage.maximum_filter(
            C, footprint=x * x + y * y <= r * r + 0.01)
        out |= (C == q) & (C >= a) & (C < b)
    # equal neighbours are one top
    lab, n = ndimage.label(out, np.ones((3, 3)))
    if not n:
        return np.zeros((0, 2), int)
    c = ndimage.center_of_mass(out, lab, np.arange(1, n + 1))
    return np.rint(np.array(c)).astype(int)


def merged(C, top, cell, split):
    """Leaves out tops that belong to the crown of a higher one:
    close to it and without a real valley between."""
    from scipy.spatial import cKDTree
    h = C[top[:, 0], top[:, 1]]
    top, h = top[np.argsort(-h)], np.sort(h)[::-1]
    reach = (1.6 + 0.20 * h) / split
    near = cKDTree(top * cell).query_ball_point(top * cell, reach)
    keep = np.ones(len(top), bool)
    t = np.linspace(0, 1, 12)[:, None]
    for k, L in enumerate(near):
        L = [q for q in L if q < k and keep[q]]
        if not L:
            continue
        for q in L:
            w = np.rint(top[k] + t * (top[q] - top[k])).astype(
                int)
            if h[k] - C[w[:, 0], w[:, 1]].min() < max(
                    0.7, 0.13 * h[k]) / split:
                keep[k] = False
                break
    return top[keep]


def crowns_of(C, top, low, cell):
    """Number of the tree of every cell (0 = none): every cell
    climbs to the top above it."""
    from scipy.spatial import cKDTree
    ny, nx = C.shape
    P = np.pad(C, 1, constant_values=-1.0)
    best = C.copy()
    to = np.arange(ny * nx).reshape(ny, nx)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            if not (dj or di):
                continue
            q = P[1 + dj:1 + dj + ny, 1 + di:1 + di + nx]
            # climbs by steepness, so that diagonals do not win
            f = 1.0 / math.hypot(dj, di)
            r = C + (q - C) * f
            m = r > best
            best[m] = r[m]
            to[m] = np.arange(ny * nx).reshape(ny, nx)[m] \
                + dj * nx + di
    to = to.ravel()
    while True:
        q = to[to]
        if (q == to).all():
            break
        to = q
    # small tops go to the tree that reaches furthest to them
    end, inv = np.unique(to, return_inverse=True)
    h = C[top[:, 0], top[:, 1]]
    size = 0.55 + 0.068 * h
    e = np.column_stack([end // nx, end % nx])
    he = C.ravel()[end]
    k = min(8, len(top))
    d, i = cKDTree(top).query(e, k=k)
    d, i = d.reshape(-1, k) * cell, i.reshape(-1, k)
    w = d / size[i] + 5.0 * (h[i] < 0.9 * he[:, None])
    a = w.argmin(1)
    r = np.arange(len(e))
    own = i[r, a] + 1
    own[(w[r, a] > 3.0) | (he < 0.5 * low)] = 0
    lab = own[inv.ravel()].reshape(ny, nx)
    lab[C <= 0.5 * low] = 0
    # a crown does not hang far below its top
    H = np.r_[0.0, h]
    lab[C < 0.35 * H[lab]] = 0
    # only the piece with the top in it, and its holes
    out = np.zeros_like(lab)
    for n, b in enumerate(ndimage.find_objects(lab)):
        if b is None:
            continue
        m = lab[b] == n + 1
        p, c = ndimage.label(m)
        q = p[top[n, 0] - b[0].start, top[n, 1] - b[1].start] \
            if m.shape and b[0].start <= top[n, 0] < b[0].stop \
            and b[1].start <= top[n, 1] < b[1].stop else 0
        if c > 1 or not q:
            if not q:
                q = 1 + int(np.argmax(np.bincount(
                    p.ravel())[1:]))
            m = p == q
        m = ndimage.binary_opening(np.pad(m, 1))[1:-1, 1:-1] | (
            m & (m.sum() < 12))
        m = ndimage.binary_fill_holes(m)
        out[b] = np.where(m & (lab[b] * m <= n + 1) & (
            (lab[b] == n + 1) | (lab[b] == 0)), n + 1, out[b])
    return out


def tree_models(B, h, d, low, pointed, unit):
    """Trunks and crowns as one mesh: V, F (triangles), colours."""
    n = len(B)
    k = 8
    a = np.arange(k) * 2 * np.pi / k
    ring = np.column_stack([np.cos(a), np.sin(a)])
    # profile: share of the crown radius at shares of its height
    round_ = np.array([[0.0, 0.45], [0.2, 0.92], [0.5, 1.0],
                       [0.8, 0.7]])
    spire = np.array([[0.0, 0.85], [0.08, 1.0], [0.4, 0.62],
                      [0.75, 0.24]])
    V, F, C = [], [], []
    for shape, w, col in ((round_, ~pointed, (112, 146, 84)),
                          (spire, pointed, (58, 98, 78))):
        i = np.flatnonzero(w)
        if not i.size:
            continue
        m = len(shape)
        v = np.zeros((i.size, m * k + 2, 3))
        z0 = low[i]
        for s, (t, r) in enumerate(shape):
            q = v[:, s * k:(s + 1) * k]
            q[..., :2] = ring[None] * (0.5 * d[i] * r)[:, None,
                                                       None]
            q[..., 2] = (z0 + t * (h[i] - z0))[:, None]
        v[:, m * k, 2] = z0
        v[:, m * k + 1, 2] = h[i]
        f = []
        for e in range(k):
            g = (e + 1) % k
            f.append((m * k, g, e))
            f.append((m * k + 1, (m - 1) * k + e,
                      (m - 1) * k + g))
            for s in range(m - 1):
                p, q = s * k + e, s * k + g
                f += [(p, q, q + k), (p, q + k, p + k)]
        f = np.array(f)
        off = sum(len(x) for x in V)
        V.append((v / unit + B[i][:, None]).reshape(-1, 3))
        F.append((f[None] + (np.arange(i.size) * v.shape[1])[
            :, None, None]).reshape(-1, 3) + off)
        C.append(np.tile(col, (i.size * v.shape[1], 1)))
    # trunks: three sides
    a = np.arange(3) * 2 * np.pi / 3
    r = (0.012 * h + 0.05)[:, None]
    v = np.zeros((n, 6, 3))
    for s, z in ((0, -0.3 * np.ones(n)), (3, low + 0.1 * (
            h - low))):
        v[:, s:s + 3, 0] = r * np.cos(a)
        v[:, s:s + 3, 1] = r * np.sin(a)
        v[:, s:s + 3, 2] = z[:, None]
    f = np.array([(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4),
                  (2, 0, 3), (2, 3, 5)])
    off = sum(len(x) for x in V)
    V.append((v / unit + B[:, None]).reshape(-1, 3))
    F.append((f[None] + (np.arange(n) * 6)[:, None, None])
             .reshape(-1, 3) + off)
    C.append(np.tile((104, 84, 66), (n * 6, 1)))
    return np.concatenate(V), np.concatenate(F), \
        np.concatenate(C)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    P, _ = load_cloud("cloud")
    if P is None or len(P) < 20:
        remark("Connect a scanned 'cloud'.")
        out["info"] = "Connect a point cloud."
        return out
    u = m_per_unit()
    low = max(0.5, get_opt("min_h", 3.0, float))
    split = min(2.5, max(0.4, get_opt("split", 1.0, float)))
    lo, hi = P[:, :2].min(0), P[:, :2].max(0)
    size = np.maximum(hi - lo, 1e-6)
    # the raster: about four points in a cell with points
    q = np.floor((P[:, :2] - lo) * u / 2.0).astype(np.int64)
    n2 = np.unique(q[:, 0] * 10000019 + q[:, 1]).size
    dens = len(P) / (4.0 * max(1, n2))
    cell = get_opt("cell", 0.0, float)
    if cell <= 0:
        cell = max(0.4, min(1.5, math.sqrt(3.0 / dens))) / u
    most = 9.0e6
    if size[0] * size[1] / cell ** 2 > most:
        cell = math.sqrt(size[0] * size[1] / most)
        warn("Large area: the raster was set to {:.2f} m. Small "
             "trees get lost; work in parts.".format(cell * u))
    nx, ny = (np.ceil(size / cell).astype(int) + 1).tolist()
    show_progress(0.1, "ground")
    mesh = load_surface("terrain") if raw_items("terrain") \
        else None
    x0, y0 = float(lo[0]), float(lo[1])
    if mesh is not None:
        V, T = mesh_tris(mesh)
        G = raster_heights(V, T, x0, y0, cell, nx, ny)
        if np.isnan(G).all():
            warn("'terrain' does not lie under the cloud.")
            return out
    else:
        info = {}
        k = max(1, int(math.ceil(len(P) / 3.0e6)))
        g0 = ground_filter(P[::k], info=info)
        q = P[::k][g0]
        if len(q) < 10:
            warn("No ground was found. Connect a 'terrain'.")
            return out
        c2 = max(cell, 1.0 / u)
        r = Raster(lo, hi, c2).from_points(q)
        f = ndimage.gaussian_filter(r.filled(), 1.0)
        J, I = np.mgrid[0:ny, 0:nx]
        G = r.sample(f, np.column_stack([
            (x0 + I * cell).ravel(), (y0 + J * cell).ravel()
        ])).reshape(ny, nx)
    show_progress(0.3, "canopy")
    i = np.clip(np.rint((P[:, 0] - x0) / cell).astype(int), 0,
                nx - 1)
    j = np.clip(np.rint((P[:, 1] - y0) / cell).astype(int), 0,
                ny - 1)
    k = j * nx + i
    above = (P[:, 2] - G.ravel()[k]) * u
    ok = np.isfinite(above) & (above > -2) & (above < 70)
    if ok.mean() < 0.5:
        warn("Half of the points lie far from the ground: do "
             "'cloud' and 'terrain' belong together?")
    C = np.full(nx * ny, -np.inf)
    np.maximum.at(C, k[ok], above[ok])
    C = C.reshape(ny, nx)
    full = np.isfinite(C)
    # pores: the mean of the neighbours with points
    a = np.where(full, C, 0.0)
    w = ndimage.uniform_filter(full.astype(float), 3)
    m = ndimage.uniform_filter(a, 3) / np.maximum(w, 1e-9)
    C = np.where(full, a, np.where(w > 0.3, m, 0.0))
    C = np.maximum(C, 0.0)
    # single high points (birds, wires) are not a tree
    med = ndimage.median_filter(C, 3)
    C = np.where(C > med + 4.0, med, C)
    S = ndimage.gaussian_filter(C, max(0.5, 0.45 / (cell * u))
                                / math.sqrt(split))
    show_progress(0.5, "tops")
    top = tree_tops(S, cell * u, low, split)
    if not len(top):
        warn("No tree higher than {:g} m was found.".format(low))
        out["info"] = "no trees"
        return out
    top = merged(S, top, cell * u, split)
    show_progress(0.6, "crowns")
    lab = crowns_of(S, top, low, cell * u)
    n = len(top)
    area = np.bincount(lab.ravel(), minlength=n + 1)[1:] * (
        cell * u) ** 2
    keep = area >= max(0.0, get_opt("min_crown", 2.0, float))
    new = np.zeros(n + 1, int)
    new[1:][keep] = np.arange(1, keep.sum() + 1)
    lab, top, area = new[lab], top[keep], area[keep]
    n = len(top)
    if not n:
        warn("All crowns are smaller than 'min_crown'.")
        out["info"] = "no trees"
        return out
    # points of each tree, the highest one is the top
    t = np.where(ok & (above > 0.3 * low), lab.ravel()[k], 0)
    p = np.flatnonzero(t)
    o = p[np.lexsort((above[p], t[p]))]
    end = np.searchsorted(t[o], np.arange(1, n + 1), "right")
    has = end > np.searchsorted(t[o], np.arange(1, n + 1))
    X = np.column_stack([x0 + top[:, 1] * cell,
                         y0 + top[:, 0] * cell])
    h = S[top[:, 0], top[:, 1]].copy()
    best = o[np.maximum(end - 1, 0)]
    med = C[top[:, 0], top[:, 1]]
    near = has & (above[best] < np.maximum(h, med) + 5.0)
    h[near] = np.maximum(above[best[near]], 0.9 * h[near])
    h = np.maximum(h, low)
    X[near] = P[best[near], :2]
    jj = np.clip(np.rint((X[:, 1] - y0) / cell).astype(int), 0,
                 ny - 1)
    ii = np.clip(np.rint((X[:, 0] - x0) / cell).astype(int), 0,
                 nx - 1)
    gz = G[jj, ii]
    good = np.isfinite(gz)
    gz = np.where(good, gz, np.nanmedian(G))
    B = np.column_stack([X, gz])
    d = 2 * np.sqrt(area / np.pi)
    # pointed or round: how far the crown has dropped on the way
    # to its edge
    J, I = np.nonzero(lab)
    q = lab[J, I] - 1
    r = np.hypot(x0 + I * cell - X[q, 0], y0 + J * cell
                 - X[q, 1]) * u / np.maximum(0.5 * d[q], 1e-6)
    w = ((r > 0.35) & (r < 0.75) & full[J, I]).astype(float)
    f = np.bincount(q, w * C[J, I], n) / np.maximum(
        np.bincount(q, w, n), 1e-9) / np.maximum(h, 1e-6)
    pointed = (f < 0.80) & (h > 6) & (h / np.maximum(d, 0.1)
                                      > 1.6)
    # where the crown begins: few points lie below
    a = np.searchsorted(t[o], np.arange(1, n + 1))
    q = above[o[np.minimum(a + ((end - a) * 0.08).astype(int),
                           len(o) - 1)]] if len(o) else 0 * h
    begin = np.clip(np.where(has, q, 0.3 * h), 0.12 * h, 0.55 * h)
    out["bases"] = [rg.Point3d(*v) for v in B.tolist()]
    out["tops"] = [rg.Point3d(x, y, z) for x, y, z in np.
                   column_stack([X, gz + h / u]).tolist()]
    out["heights"] = [round(float(v), 2) for v in h]
    out["crowns"] = [round(float(v), 2) for v in d]
    show_progress(0.75, "outlines")
    out["crown_crv"] = crown_curves(lab, B, x0, y0, cell)
    rng = np.random.default_rng(4)
    pal = ramp(rng.random(n), [
        (0, (46, 92, 60)), (0.25, (150, 172, 96)),
        (0.5, (214, 178, 96)), (0.7, (186, 98, 62)),
        (0.85, (92, 128, 152)), (1, (66, 62, 112))])
    c = pal[t[p] - 1]
    try:
        out["coloured"] = make_cloud(P[p], color_array(c))
    except Exception:
        out["coloured"] = make_cloud(P[p])
    if get_opt("models", True, bool):
        show_progress(0.9, "models")
        if n > 60000:
            warn("More than 60,000 trees: no models. Work in "
                 "parts.")
        else:
            V, F, col = tree_models(B, h, d, begin, pointed, u)
            out["models_out"] = build_mesh_rgb(
                V, np.column_stack([F, F[:, 2]]), col)
    cover = 100.0 * (lab > 0).mean()
    out["info"] = "\n".join([
        "{:,} trees, {:.1f} to {:.1f} m high, half of them "
        "above {:.1f} m".format(n, h.min(), h.max(),
                                np.median(h)),
        "crowns {:.1f} m wide in the mean, they cover {:.0f} % "
        "of the area".format(d.mean(), cover),
        "{:,} pointed, {:,} round (form only, no species)".format(
            int(pointed.sum()), int((~pointed).sum())),
        "{:.1f} points per m2, raster {:.2f} m, ground {}".format(
            dens, cell * u, "from 'terrain'" if mesh is not None
            else "found in the cloud"),
        "time: {:.1f} s".format(time.time() - T0)])
    if dens < 3:
        remark("Only {:.1f} points per m2: single trees are "
               "uncertain.".format(dens))
    summary("{:,} trees".format(n))
    return out


def crown_curves(lab, B, x0, y0, cell):
    """Outline of every crown, one closed curve each."""
    out = []
    box = ndimage.find_objects(lab)
    if len(box) > 20000:
        remark("More than 20,000 crowns: 'crown_crv' stays empty.")
        return out
    for i, b in enumerate(box):
        if b is None:
            continue
        loops = boundary_loops(lab[b] == i + 1)
        if not loops:
            continue
        L = np.array(max(loops, key=len), float)[:-1]
        if len(L) < 4:
            continue
        # round off the steps of the raster
        L = (np.roll(L, 1, 0) + 2 * L + np.roll(L, -1, 0)) / 4.0
        L = (np.roll(L, 1, 0) + 2 * L + np.roll(L, -1, 0)) / 4.0
        q = L[::2] if len(L) > 12 else L
        x = x0 + (b[1].start + q[:, 1] - 0.5) * cell
        y = y0 + (b[0].start + q[:, 0] - 0.5) * cell
        pts = [rg.Point3d(s, r, float(B[i, 2])) for s, r in
               zip(x.tolist(), y.tolist())]
        out.append(rg.PolylineCurve(pts + [pts[0]]))
    return out


safe_run(main, "Tree Finder", DESCRIPTIONS)
