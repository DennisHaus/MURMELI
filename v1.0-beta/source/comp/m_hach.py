

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update({
    "scale": (
        "Map scale the hachures are drawn for: the number\n"
        "after the colon, e.g. 20000 for 1:20'000 (0.00005\n"
        "or 1/20000 also works). Sets everything else: the\n"
        "strokes are 0.8 mm apart on paper and about 2-4 mm\n"
        "long. Larger number = coarser, fewer strokes.\n"
        "Default: the scale at which the terrain is about\n"
        "25 cm wide on paper. Values that would give more\n"
        "than about 40'000 strokes are coarsened (see info)."),
    "spacing": (
        "Distance between neighbouring strokes in model\n"
        "units. Overrides the scale. Smaller = denser and\n"
        "darker, more strokes, slower. Default: 0.8 mm on\n"
        "paper at 'scale'."),
    "step": (
        "Height between two rows of strokes in model units:\n"
        "every row starts on a contour and ends on the next.\n"
        "Smaller = shorter strokes, more rows. Default: from\n"
        "the spacing and the slopes (strokes about 4 x the\n"
        "spacing long on average slopes)."),
    "min_slope": (
        "Below this slope (degrees) no strokes are drawn:\n"
        "flat ground stays white. Larger = more white on\n"
        "valley floors and plateaus. Default 2."),
    "smooth": (
        "Smoothing passes of the terrain before hachuring.\n"
        "Hachures need simple forms: more passes = calmer,\n"
        "more generalised strokes, small bumps disappear.\n"
        "Default 2, 0 = raw terrain."),
    "style": (
        "0 = slope: the steeper, the darker (Lehmann,\n"
        "default)\n"
        "1 = shadow: darker away from the north-west light\n"
        "2 = slope and aspect: width by slope, colour by the\n"
        "facing direction"),
    "heads": (
        "0 = plain strokes\n"
        "1 = round heads at the upper end ('blob and streak',\n"
        "    as drawn by hand), softens the top of steep\n"
        "    slopes (default, also True)\n"
        "2 = arrow heads at the lower end: the way water and\n"
        "    soil go (with 'field' a drawing of erosion)"),
    "field": (
        "A 'field' of Erosion Risk (soil loss) or Erosion\n"
        "(change in height). Strokes get heavier where more\n"
        "soil is lost and thin out where little is; with\n"
        "Erosion, the places where soil is laid down get\n"
        "dots instead of strokes (stipple), as in geological\n"
        "maps. Use heads = 2 for arrows."),
    "dots": (
        "Stipple where a signed 'field' (Erosion) lays soil\n"
        "down: more dots where more is deposited."),
    "cell": (
        "Raster size for reading the terrain, in model\n"
        "units. Default: automatic, about 500 cells on the\n"
        "longer side. Smaller = strokes follow finer forms,\n"
        "slower."),
    "strokes": "Centre line of every stroke, on the terrain.",
    "wedges": (
        "All strokes as one mesh of tapering bands, width\n"
        "after the style, for plans, prints and Export PDF."),
    "weights": "Mean darkness of every stroke, 0-1.",
    "rows": "The contour lines the rows start from.",
    "states": (
        "States of the terrain over time, e.g. Erosion\n"
        "'states' (optional, List Access). The film then\n"
        "draws the hachures anew on every state."),
    "times": "Time of every state, e.g. Erosion 'years_out'.",
    "film": (
        "For Export Video: the hachures engraved row by row\n"
        "from the top down, or redrawn on every state."),
})
OUTPUT_NAMES = ["strokes", "wedges", "dots", "weights", "rows",
                "film", "info"]
TURN = math.radians(45.0)   # flowlines stop at sharper turns
DEPTH = 3                   # insertion recursion (Samsonov's R)
ASPECT8 = np.array([(31, 45, 82), (44, 80, 126), (52, 110, 112),
                    (86, 112, 58), (150, 108, 38), (156, 60, 38),
                    (112, 48, 70), (70, 50, 104)], float)


class Occupancy(object):
    """Points of the hachures of one row on a hash grid, for
    the distance rule (closer than d to an earlier stroke)."""

    def __init__(self, lo, hi, d):
        self.cs = d
        self.lo = lo
        n = np.ceil((hi - lo) / d).astype(int) + 3
        while n[0] * n[1] > 4e6:
            self.cs *= 1.5
            n = np.ceil((hi - lo) / self.cs).astype(int) + 3
        self.n = n
        self.d = d
        self.id = np.full(n[0] * n[1], -1, dtype=np.int64)
        self.xy = np.zeros((n[0] * n[1], 2))

    def cell(self, P):
        ij = np.floor((P - self.lo) / self.cs).astype(int) + 1
        return np.clip(ij, 0, self.n - 1)

    def blocked(self, P, ids):
        ij = self.cell(P)
        hit = np.zeros(P.shape[0], dtype=bool)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                k = (np.clip(ij[:, 0] + di, 0, self.n[0] - 1) *
                     self.n[1] + np.clip(ij[:, 1] + dj, 0,
                                         self.n[1] - 1))
                o = self.id[k]
                near = np.hypot(*(self.xy[k] - P).T) < self.d
                hit |= (o >= 0) & (o < ids) & near
        return hit

    def add(self, P, ids):
        ij = self.cell(P)
        k = ij[:, 0] * self.n[1] + ij[:, 1]
        self.id[k] = ids
        self.xy[k] = P


def bil(grid, g, P):
    r, c = g.rc(P)
    return ndimage.map_coordinates(grid, [r, c], order=1,
                                   mode="nearest")


def trace(g, zs, gx, gy, seeds, ids, sign, z_stop, min_tan, st,
          n_max, occ, okm=None):
    """Flowlines from seeds, all at once. sign -1 downhill, +1
    uphill. -> list of (k, 2) paths, end reason per path:
    0 reached the next contour, 1 flat, 2 too close, 3 turn or
    border."""
    m = seeds.shape[0]
    P = seeds.astype(float).copy()
    act = np.ones(m, dtype=bool)
    why = np.full(m, 3)
    prev = np.zeros((m, 2))
    hist = [P.copy()]
    for it in range(n_max):
        if not act.any():
            break
        ia = np.flatnonzero(act)
        Q = P[ia]
        a, b = bil(gx, g, Q), bil(gy, g, Q)
        t = np.hypot(a, b)
        flat = t < min_tan
        d = sign * np.column_stack([a, b]) / np.maximum(t, 1e-12)[
            :, None]
        turn = np.zeros(ia.size, dtype=bool)
        if it > 0:
            cosang = np.sum(d * prev[ia], axis=1)
            turn = cosang < math.cos(TURN)
        N = Q + d * st
        r, c = g.rc(N)
        outb = (r < 1) | (c < 1) | (r > g.ny - 2) | (c > g.nx - 2)
        if okm is not None:
            # the edge of the data counts as border
            outb |= bil(okm, g, N) < 0.5
        z0 = bil(zs, g, Q)
        z1 = bil(zs, g, N)
        reach = (z1 <= z_stop) if sign < 0 else (z1 >= z_stop)
        # end exactly on the next contour
        f = np.clip((z0 - z_stop) / np.where(np.abs(z0 - z1) > 1e-12,
                                              z0 - z1, 1e-12), 0, 1)
        N = np.where(reach[:, None], Q + d * st * f[:, None], N)
        close = occ.blocked(N, ids[ia]) if occ is not None else \
            np.zeros(ia.size, dtype=bool)
        stop = flat | turn | outb | close
        why[ia[flat]] = 1
        why[ia[close & ~flat]] = 2
        why[ia[(turn | outb) & ~flat & ~close]] = 3
        go = ~stop
        P[ia[go]] = N[go]
        prev[ia[go]] = d[go]
        done = go & reach
        why[ia[done]] = 0
        act[ia[stop | done]] = False
        if occ is not None and go.any():
            occ.add(N[go], ids[ia[go]])
        snap = np.full((m, 2), np.nan)
        snap[ia[go]] = N[go]
        hist.append(snap)
    H = np.stack(hist, 1)
    out = []
    for k in range(m):
        q = H[k]
        q = q[~np.isnan(q[:, 0])]
        out.append(q)
    return out, why


def contour_seeds(xy, e, closed):
    """Seeds every e' along a contour, e' adjusted so a whole
    number of steps fits (Samsonov, eq. 1)."""
    seg = np.hypot(*np.diff(xy, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    L = cum[-1]
    if L < e * 0.5:
        return np.empty((0, 2)), e
    n = max(1, int(round(L / e)))
    ep = L / n
    s = (np.arange(n) + 0.5) * ep
    return np.column_stack([np.interp(s, cum, xy[:, 0]),
                            np.interp(s, cum, xy[:, 1])]), ep


def pair_split(A, B, e):
    """First point where two neighbouring flowlines are 2e apart
    -> midpoint or None."""
    n = min(A.shape[0], B.shape[0])
    if n < 2:
        return None
    d = np.hypot(*(A[:n] - B[:n]).T)
    k = np.flatnonzero(d >= 2 * e)
    if k.size == 0:
        return None
    i = int(k[0])
    return (A[i] + B[i]) / 2.0


def hach_core(w, zz, ok, step, e, min_tan, smooth):
    """Hachures of one terrain raster on grid w['g'].
    -> list of dicts (P, z, slope, aspect, light, row, frac,
       why, up), contour rows [(xy, level)], number of rows"""
    g = w["g"]
    zf = np.where(ok, zz, np.nanmean(zz))
    okf = ok.astype(float)
    zs = zf
    for _ in range(max(0, smooth)):
        zs = ndimage.uniform_filter(zs, 3, mode="nearest")
    gy, gx = np.gradient(zs, g.cell)
    zmask = np.where(ok, zs, np.nan)
    zmin, zmax = float(np.nanmin(zmask)), float(np.nanmax(zmask))
    st = min(e / 3.0, 0.5 * g.cell)
    n_max = int(min(600, step / max(min_tan, 1e-3) / st + 2))
    lo = np.array([g.xs[0], g.ys[0]])
    hi = np.array([g.xs[-1], g.ys[-1]])
    res, rows = [], []
    nid = 0
    lv = math.floor(zmax / step) * step
    row = 0
    while lv > zmin and len(res) < 120000:
        show_progress((zmax - lv) / max(zmax - zmin, 1e-9),
                      "hachures, row {}".format(row + 1))
        occ = Occupancy(lo, hi, e / 4.0)
        seeds, keys = [], []
        for li, L in enumerate(iso_lines(zmask, lv)):
            closed = L.shape[0] > 3 and np.allclose(L[0], L[-1])
            xy = g.world(chaikin_xy(L, 1, closed))
            if xy.shape[0] > 2:
                rows.append((xy, lv))
            S, ep = contour_seeds(xy, e, closed)
            for k in range(S.shape[0]):
                seeds.append(S[k])
                keys.append((li, float(k), S.shape[0], closed))
        if seeds:
            S = np.array(seeds)
            ids = np.arange(nid, nid + S.shape[0])
            nid += S.shape[0]
            paths, why = trace(g, zs, gx, gy, S, ids, -1, lv - step,
                               min_tan, st, n_max, occ, okf)
            line = [dict(P=p, why=int(y), key=k, up=False)
                    for p, y, k in zip(paths, why, keys)]
            # insert hachures where neighbours spread apart
            for depth in range(DEPTH):
                line.sort(key=lambda h: (h["key"][0], h["key"][1]))
                new_s, new_k = [], []
                for a_, b_ in zip(line[:-1], line[1:]):
                    if a_["key"][0] != b_["key"][0]:
                        continue
                    mid = pair_split(a_["P"], b_["P"], e)
                    if mid is not None:
                        new_s.append(mid)
                        new_k.append((a_["key"][0], (a_["key"][1] +
                                                     b_["key"][1]) /
                                      2.0, a_["key"][2],
                                      a_["key"][3]))
                if not new_s:
                    break
                S2 = np.array(new_s)
                ids2 = np.arange(nid, nid + S2.shape[0])
                nid += S2.shape[0]
                p2, w2 = trace(g, zs, gx, gy, S2, ids2, -1,
                               lv - step, min_tan, st, n_max,
                               occ, okf)
                line += [dict(P=p, why=int(y), key=k, up=False)
                         for p, y, k in zip(p2, w2, new_k)]
            # hilltops: uphill strokes, kept where they end flat
            occ_up = Occupancy(lo, hi, e / 4.0)
            ids3 = np.arange(nid, nid + S.shape[0])
            nid += S.shape[0]
            p3, w3 = trace(g, zs, gx, gy, S, ids3, +1, lv + step,
                           min_tan, st, n_max, occ_up, okf)
            for p, y, k in zip(p3, w3, keys):
                if y in (1, 2) and p.shape[0] > 2:
                    line.append(dict(P=p, why=int(y), key=k,
                                     up=True))
            for h in line:
                P = h["P"]
                if P.shape[0] < 2 or np.hypot(*(P[-1] - P[0])) < \
                        0.5 * e:
                    continue
                k = h["key"]
                h["row"] = row
                h["frac"] = k[1] / max(float(k[2]), 1.0)
                res.append(h)
        row += 1
        lv -= step
    # attributes per vertex
    asp = np.degrees(np.arctan2(-gx, -gy)) % 360.0
    for h in res:
        P = h["P"]
        h["z"] = g.sample(zf, P)
        a, b = bil(gx, g, P), bil(gy, g, P)
        h["slope"] = np.degrees(np.arctan(np.hypot(a, b)))
        h["aspect"] = bil(asp, g, P)
        n = np.column_stack([-a, -b, np.ones_like(a)])
        n /= np.linalg.norm(n, axis=1)[:, None]
        Ld = np.array([-0.5, 0.5, 0.707])
        h["light"] = np.clip(n @ (Ld / np.linalg.norm(Ld)), 0, 1)
    return res, rows, row


def widths(h, e, style):
    """Half widths per vertex and colour of one hachure."""
    if style == 1:
        dark = np.clip(1.0 - h["light"] / 0.9, 0.04, 0.95)
    else:
        dark = np.clip(h["slope"] / 45.0, 0.04, 0.95)
    hw = 0.5 * e * dark
    fac = h.get("fac")
    if fac is not None:
        hw = hw * fac
        dark = dark * fac
    k = hw.size
    if h["why"] != 0 and k > 2:
        # trimmed strokes taper to a point (Samsonov's outlook)
        t = np.linspace(0, 1, k)
        hw = hw * np.clip((1.0 - t) / 0.4, 0.15, 1.0)
    if style == 2:
        cls = (np.round(float(np.mean(h["aspect"])) / 45.0) % 8)
        rgb = ASPECT8[int(cls)]
    else:
        rgb = np.array([20.0, 20.0, 22.0])
    return hw, rgb, float(dark.mean())


def head(P, z, r, lift, seg=10):
    """Round head ('blob') at the upper end of a stroke."""
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    ring = np.column_stack([P[0, 0] + r * np.cos(a),
                            P[0, 1] + r * np.sin(a),
                            np.full(seg, z[0] + lift)])
    V = np.vstack([[P[0, 0], P[0, 1], z[0] + lift], ring])
    i = np.arange(seg)
    j = 1 + (i + 1) % seg
    F = np.column_stack([np.zeros(seg, int), 1 + i, j, j])
    return V, F


def arrow_head(P, z, r, lift):
    """Arrow head at the lower end of a stroke."""
    d = P[-1] - P[-2] if P.shape[0] > 1 else np.array([1.0, 0.0])
    n = math.hypot(d[0], d[1]) or 1.0
    d = d / n
    q = np.array([-d[1], d[0]])
    tip = P[-1] + d * r * 2.2
    a = P[-1] + q * r * 1.3
    b = P[-1] - q * r * 1.3
    zz = z[-1] + lift
    V = np.array([[tip[0], tip[1], zz], [a[0], a[1], zz],
                  [b[0], b[1], zz]])
    return V, np.array([[0, 1, 2, 2]])


def apply_field(res, F, w, e):
    """Stroke weights from a field; dots where a signed field
    lays soil down. -> (strokes kept, dot xy (n, 2), dot r)"""
    vals = np.asarray(F["values"], float)
    fin = vals[np.isfinite(vals)]
    signed = bool(F.get("signed"))
    if fin.size == 0:
        return res, None, None
    ref = float(np.percentile(np.abs(fin), 95)) or 1e-9
    keep = []
    n = [h["P"].shape[0] for h in res]
    allv = np.nan_to_num(field_at(
        F, np.vstack([h["P"] for h in res])), nan=0.0)
    for h, v in zip(res, np.split(allv, np.cumsum(n)[:-1])):
        if signed:
            loss = np.clip(-v / ref, 0, 1)
            if float(v.mean()) > 0.05 * ref and loss.max() < 0.05:
                continue          # deposition: dots, no stroke
        else:
            loss = np.clip(v / ref, 0, 1)
        h["fac"] = 0.12 + 0.88 * loss ** 0.6
        keep.append(h)
    if not signed:
        return keep, None, None
    g = w["g"]
    sp = e * 1.1
    xs = np.arange(g.xs[0], g.xs[-1], sp)
    ys = np.arange(g.ys[0], g.ys[-1], sp * 0.866)
    X, Y = np.meshgrid(xs, ys)
    X = X + (np.arange(ys.size) % 2)[:, None] * sp / 2
    rng = np.random.default_rng(11)
    xy = np.column_stack([X.ravel(), Y.ravel()])
    xy += rng.uniform(-0.3, 0.3, xy.shape) * sp
    v = field_at(F, xy)
    p = np.clip(np.nan_to_num(v, nan=0.0) / ref, 0, 1)
    sel = (rng.random(p.size) < p) & (p > 0.05)
    if not sel.any():
        return keep, None, None
    return keep, xy[sel], e * (0.14 + 0.12 * p[sel])


def band(P, z, hw, lift):
    """Quad strip around a centre line -> (V, F)."""
    d = np.gradient(P, axis=0)
    n = np.hypot(d[:, 0], d[:, 1])[:, None]
    nrm = np.column_stack([-d[:, 1], d[:, 0]]) / np.maximum(n,
                                                             1e-12)
    L = P + nrm * hw[:, None]
    R = P - nrm * hw[:, None]
    zz = z + lift
    V = np.vstack([np.column_stack([L, zz]),
                   np.column_stack([R, zz])])
    k = P.shape[0]
    i = np.arange(k - 1)
    F = np.column_stack([i, i + 1, k + i + 1, k + i])
    return V, F


def state_raster(geo, w):
    """Raster of one state (mesh, Brep or cloud) on w's grid."""
    g = w["g"]
    if isinstance(geo, rg.PointCloud):
        P = pts_to_np(geo.GetPoints())
        ras = Raster((g.xs[0] - g.cell / 2, g.ys[0] - g.cell / 2),
                     (g.xs[-1] + g.cell / 2, g.ys[-1] + g.cell / 2),
                     g.cell, max_cells=10 ** 9)
        ras.from_points(P)
        return ras.filled()[:g.ny, :g.nx]
    ms = [m for m in to_meshes(geo, True) if m is not None]
    if not ms:
        return None
    V, T = mesh_tris(ms[0] if len(ms) == 1 else join_meshes(ms))
    return raster_heights(V, T, g.xs[0], g.ys[0], g.cell, g.nx,
                          g.ny)


def params(w, zz, ok):
    """Spacing e and row height h (Samsonov, eq. 6 and 7)."""
    g, s = w["g"], w["s"]
    size = max(g.xs[-1] - g.xs[0], g.ys[-1] - g.ys[0])
    M = get_opt("scale", 0.0, float)
    if 0 < M < 1:
        M = 1.0 / M
        remark("'scale' read as 1:{:,.0f}.".format(M))
    if M <= 0:
        raw = size * s / 0.25
        e10 = 10 ** math.floor(math.log10(raw))
        M = next(n * e10 for n in (1, 2, 2.5, 5, 10)
                 if n * e10 >= raw)
    lmin = 0.0008 * M / s                   # 0.8 mm on paper
    e = get_opt("spacing", 0.0, float) or lmin
    # keep the number of strokes manageable (memory, Rhino):
    # about area / (4 e^2) strokes, at most ~40000
    area = float(ok.sum()) * g.cell ** 2
    e_min = max(math.sqrt(area / (4.0 * 40000.0)), 0.5 * g.cell)
    if e < e_min:
        warn("Spacing {:.3g} would give far too many strokes; "
             "using {:.3g} (= 1:{:,.0f}). For 1:20'000 enter "
             "20000 in 'scale'.".format(e, e_min,
                                         e_min * s / 0.0008))
        e = e_min
        M = e * s / 0.0008
    zf = np.where(ok, zz, np.nanmean(zz))
    gy, gx = np.gradient(ndimage.uniform_filter(zf, 3), g.cell)
    sl = np.hypot(gx, gy)[ok]
    tmax = float(np.percentile(sl, 98)) if sl.size else 1.0
    tmed = float(np.percentile(sl, 50)) if sl.size else 1.0
    # shortest strokes one spacing long on the steepest ground,
    # typical strokes about four spacings (Samsonov, Fig. 13b)
    h = get_opt("step", 0.0, float) or max(e * tmax, 4 * e * tmed,
                                           1e-6)
    h = max(h, 1e-9)
    zr = float(np.nanmax(zz) - np.nanmin(zz))
    if zr / h > 120:
        h = zr / 120.0
    return e, h, M, size


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup(route=False)
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, zz, ok, s = w["g"], w["zz"], w["ok"], w["s"]
    e, step, M, size = params(w, zz, ok)
    min_tan = math.tan(math.radians(
        max(0.1, get_opt("min_slope", 2.0, float))))
    smooth = max(0, get_opt("smooth", 2, int))
    style = min(max(get_opt("style", 0, int), 0), 2)
    try:
        heads = int(round(float(globals().get("heads", 1)
                                if globals().get("heads") is not None
                                else 1)))
    except Exception:
        heads = 1
    heads = min(max(heads, 0), 2)
    # raster fine enough for the spacing
    lift = size * 0.0015
    res, rws, nrow = hach_core(w, zz, ok, step, e, min_tan, smooth)
    if not res:
        warn("No strokes: the terrain is flatter than "
             "'min_slope'.")
        out["info"] = "No strokes."
        return out
    dots_xy, dots_r = None, None
    Fd = field_load(get_list("field"))
    if Fd:
        res, dots_xy, dots_r = apply_field(res, Fd[0], w, e)
    elif get_list("field"):
        warn("'field' needs the 'field' output of Erosion Risk or "
             "Erosion.")
    strokes, weights = [], []
    Vs, Fs, Cs, nv = [], [], [], 0
    for h in res:
        hw, rgb, dk = widths(h, e, style)
        P, z = h["P"], h["z"]
        if h["up"]:
            # head at the top: uphill strokes are drawn downwards
            P, z, hw = P[::-1], z[::-1], hw[::-1]
        strokes.append(rg.PolylineCurve([
            rg.Point3d(x, y, zv + lift)
            for (x, y), zv in zip(P.tolist(), z.tolist())]))
        weights.append(round(dk, 3))
        V, F = band(P, z, hw, lift)
        Vs.append(V)
        Fs.append(F + nv)
        Cs.append(np.tile(rgb, (V.shape[0], 1)))
        nv += V.shape[0]
        if heads == 2 and hw.max() > 0:
            V, F = arrow_head(P, z, max(float(hw.max()), e * 0.08),
                              lift)
            Vs.append(V)
            Fs.append(F + nv)
            Cs.append(np.tile(rgb, (V.shape[0], 1)))
            nv += V.shape[0]
        elif heads == 1 and hw[0] > 0:
            V, F = head(P, z, hw[0] * 1.15, lift)
            Vs.append(V)
            Fs.append(F + nv)
            Cs.append(np.tile(rgb, (V.shape[0], 1)))
            nv += V.shape[0]
    if dots_xy is not None:
        dz_ = np.asarray(on_terrain(w, dots_xy), float)
        pts = []
        for (x_, y_), z_, r_ in zip(dots_xy.tolist(), dz_.tolist(),
                                    dots_r.tolist()):
            V, F = head(np.array([[x_, y_]]), np.array([z_]), r_,
                        lift, seg=8)
            Vs.append(V)
            Fs.append(F + nv)
            Cs.append(np.tile([20.0, 20.0, 22.0], (V.shape[0], 1)))
            nv += V.shape[0]
            pts.append(rg.Point3d(x_, y_, z_ + lift))
        out["dots"] = pts
    V = np.vstack(Vs)
    F = np.vstack(Fs)
    C = np.clip(np.vstack(Cs), 0, 255).astype(np.int64)
    argb = 0xFF000000 | (C[:, 0] << 16) | (C[:, 1] << 8) | C[:, 2]
    out["wedges"] = build_mesh(V, F, argb)
    out["strokes"] = strokes
    out["weights"] = weights
    out["rows"] = [rg.PolylineCurve([rg.Point3d(x, y, lv)
                                     for x, y in xy.tolist()])
                   for xy, lv in rws]
    # film: engraved row by row, or redrawn on every state
    items = resolve(raw_items("states"))
    film_layers, unit, t0, t1 = [], "", 0.0, 1.0

    def pack(rs):
        pts, wid = [], []
        for h in rs:
            hw, rgb, dk = widths(h, e, style)
            pts.append(np.column_stack([h["P"], h["z"] + lift]))
            wid.append(float(2 * hw.max()))
        return pts, wid
    if items:
        tl = []
        for v in get_list("times"):
            try:
                tl.append(float(v))
            except Exception:
                pass
        if len(tl) != len(items):
            tl = list(range(len(items)))
        unit = "years" if tl[-1] > 3 else ""
        t0, t1 = tl[0], tl[-1]
        pts, wid, ton, toff = [], [], [], []
        for k, geo in enumerate(items):
            zk = state_raster(geo, w)
            if zk is None:
                continue
            okk = ~np.isnan(zk) & ok
            rk, _, _ = hach_core(w, zk, okk, step, e, min_tan,
                                 smooth)
            p_, w_ = pack(rk)
            nxt = tl[k + 1] if k + 1 < len(tl) else 1e18
            pts += p_
            wid += w_
            ton += [tl[k]] * len(p_)
            toff += [nxt] * len(p_)
        film_layers.append({
            "type": "strokes", "pts": pts, "width": wid,
            "t_on": ton, "t_off": toff, "rgb": (20, 20, 22),
            "taper": 0.6,
            "fade": 0.25 * (t1 - t0) / max(len(tl) - 1, 1)})
        name = "hachures over time"
    else:
        pts, wid = pack(res)
        film_layers.append({
            "type": "strokes", "pts": pts, "width": wid,
            "t_on": [(h["row"] + 0.9 * h["frac"]) / float(nrow)
                     for h in res],
            "t_off": [1e18] * len(res), "rgb": (20, 20, 22),
            "taper": 0.6, "fade": 0.6 / float(nrow)})
        name = "hachures"
    out["film"] = film_publish({
        "name": name, "unit": unit, "t0": t0, "t1": t1,
        "layers": film_layers, "ground": film_ground_of(w)})
    n_up = sum(1 for h in res if h["up"])
    summary("{:,} strokes".format(len(res)))
    out["info"] = "\n".join([
        "{:,} hachures in {} rows ({} uphill on hilltops)".format(
            len(res), nrow, n_up),
        "for 1:{:,.0f}: spacing {:.3g}, rows {:.3g} apart in "
        "height".format(M, e, step),
        "style: {}, smoothing {} passes".format(
            ["slope", "shadow", "slope and aspect"][style], smooth),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Hachures", DESCRIPTIONS)
