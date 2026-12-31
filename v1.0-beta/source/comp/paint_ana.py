# ------------------------------------- analyses painted into it

DRAWN = ("nothing", "hachures", "contours", "slope angle",
         "aspect", "hollows and ridges", "heights")
# 30, 35, 40, 45 degrees: as on the slope maps of swisstopo
STEEP = hexa("f0cf3a", "ec8a2c", "d23c34", "7d4a9c")
# north, north-east, ... north-west
ASPECT = hexa("3c6cb4", "3f9ab0", "6cb06a", "d8c74a", "ee9a3a",
              "dc5a40", "b4588c", "6a5cb0")
HEIGHTS = hexa("4f8a66", "9dba6a", "e6d27a", "d09a5c", "a8705c",
               "f6f1e8")


def wanted():
    """{analysis: strength} from 'draw' and 'draw_share'."""
    s = []
    for q in get_list("draw_share"):
        try:
            s.append(min(2.0, max(0.0, float(q))))
        except (TypeError, ValueError):
            pass
    out = {}
    for q in get_list("draw"):
        try:
            q = int(float(str(q)))
        except ValueError:
            continue
        if not 1 <= q < len(DRAWN):
            if q != 0:
                warn("'draw' knows 1 to {}, not {}.".format(
                    len(DRAWN) - 1, q))
            continue
        i = len(out)
        if q not in out:
            out[q] = s[min(i, len(s) - 1)] if s else 0.75
    return out


def ramp(t, colours):
    """Colours along t = 0 ... 1."""
    x = np.linspace(0, 1, len(colours))
    return np.dstack([np.interp(t, x, colours[:, i])
                      for i in range(3)])


def add_maps(g, want):
    """Slope, aspect, hollows and heights as maps of pigment."""
    z = ndimage.gaussian_filter(g.full, 1.5)
    gy, gx = np.gradient(z, g.cell)
    tan = np.hypot(gx, gy)

    def put(val, col, share):
        g.maps.append((np.clip(val, 0, 1), col, min(1.0, share),
                       True))
    if 3 in want:
        a = np.degrees(np.arctan(tan))
        lim = []
        for q in get_list("slope_from"):
            try:
                lim.append(float(q))
            except (TypeError, ValueError):
                pass
        lim = sorted(lim) or [30.0, 35.0, 40.0, 45.0]
        n = len(lim)
        c = ramp(np.linspace(0, 1, n)[None], STEEP)[0] \
            if n > 1 else STEEP[2:3]
        i = np.searchsorted(lim, a, side="right")
        force = np.concatenate([[0.0], np.linspace(
            0.5, 0.85, n)])
        put(force[i], c[np.maximum(i - 1, 0)],
            want[3])
        if (i[g.ok] > 0).mean() < 0.002:
            remark("No ground is steeper than {:g} degrees. Give "
                   "lower values in 'slope_from', e.g. 5, 10, 20."
                   .format(lim[0]))
    if 4 in want:
        t = (np.degrees(np.arctan2(-gx, -gy)) % 360.0) / 45.0
        i = np.floor(t).astype(int) % 8
        f = (t - np.floor(t))[..., None]
        put(0.4 * smooth01(tan, 0.02, 0.15),
            mix(ASPECT[i], ASPECT[(i + 1) % 8], f), want[4])
    if 5 in want:
        q = np.zeros(z.shape)
        for s in (3.0, 9.0, 27.0):
            if s > 0.2 * min(z.shape):
                break
            d = z - ndimage.gaussian_filter(z, s)
            q += np.clip(d / max(float(d[g.ok].std()),
                                 0.01 * g.cell), -2.5, 2.5)
        q /= 3.0
        put(0.75 * smooth01(np.abs(q), 0.35, 1.7), np.where(
            q[..., None] < 0, hexa("3a4a92")[0],
            hexa("f0b050")[0]), want[5])
    if 6 in want:
        t = (z - g.low) / max(g.high - g.low, 1e-9)
        put(np.full(z.shape, 0.6), ramp(t, HEIGHTS), want[6])


def seen_cells(v, g):
    """Cells of the raster the camera sees; metres per pixel
    and steepness in the middle of the picture."""
    k = np.flatnonzero((v.what == GROUND) & ~v.far)
    m = np.zeros(g.z.size, bool)
    if not k.size:
        return m.reshape(g.z.shape), 1.0, 0.1
    p = v.places(k)
    i, out = g.index(p[:, 0], p[:, 1])
    m[i[~out]] = True
    m = ndimage.binary_dilation(m.reshape(g.z.shape),
                                iterations=3) & g.ok
    n = v.N[k]
    tan = np.hypot(n[:, 0], n[:, 1]) / np.maximum(n[:, 2], 0.1)
    return (m, float(np.median(v.depth[k])) / v.px,
            max(0.02, float(np.median(tan))))


def nice(x):
    """The next of 1, 2, 5, 10, 20 ..."""
    b = 10.0 ** np.floor(np.log10(max(x, 1e-9)))
    return float(b * min((1, 2, 5, 10), key=lambda q: abs(
        np.log(q * b / x))))


def level_cuts(z, m, lv):
    """Pieces of the contour at height lv: (n, 2, 2) row, col."""
    up = z > lv
    f = m[:-1, :-1] & m[1:, :-1] & m[:-1, 1:] & m[1:, 1:]
    s = (up[:-1, :-1] * 1 + up[1:, :-1] + up[:-1, 1:]
         + up[1:, 1:])
    r, c = np.nonzero(f & (s > 0) & (s < 4))
    if not r.size:
        return np.zeros((0, 2, 2))
    # each cell as two triangles: never ambiguous
    out = []
    for tri in (((0, 0), (0, 1), (1, 1)), ((0, 0), (1, 1),
                                           (1, 0))):
        P = np.array([[r + a, c + b] for a, b in tri], float)
        Z = np.array([z[r + a, c + b] for a, b in tri]) - lv
        U = Z > 0
        n = U.sum(0)
        # the corner alone on its side
        one = np.where(n == 1, U.argmax(0), (~U).argmax(0))
        k = np.flatnonzero((n > 0) & (n < 3))
        o = one[k]
        q = []
        for d in (1, 2):
            e = (o + d) % 3
            t = Z[o, k] / (Z[o, k] - Z[e, k])
            q.append(P[o, :, k] + t[:, None] * (
                P[e, :, k] - P[o, :, k]))
        out.append(np.stack(q, 1))
    return np.concatenate(out)


def world_xy(g, rc):
    return np.stack([g.x0 + (rc[..., 1] + 0.5) * g.cell,
                     g.y0 + (rc[..., 0] + 0.5) * g.cell], -1)


def contour_cover(v, g, size, step, share):
    """Contours, found in the picture itself: even width and no
    corners, however near the ground is. -> cover, step"""
    m, mpp, tan = seen_cells(v, g)
    if not m.any():
        return None, step
    k = np.flatnonzero(v.what == GROUND)
    p = v.places(k)
    z = np.zeros(v.what.size)
    for a, far in ((g, False), (g.around, True)):
        i = np.flatnonzero(v.far[k] == far)
        if a is None or not i.size:
            continue
        r = 1.2 if far else float(np.clip(
            g.cell / (12.0 * v.W / 1000.0 * mpp), 1.2, 3.0))
        z[k[i]] = ndimage.map_coordinates(
            ndimage.gaussian_filter(a.full, r),
            [(p[i, 1] - a.y0) / a.cell - 0.5,
             (p[i, 0] - a.x0) / a.cell - 0.5],
            order=3, mode="nearest")
    if step <= 0:
        q = g.full[m]
        # near and far in one picture: fit the near ground
        f = np.percentile(v.depth[k][~v.far[k]], (20, 50, 90))
        if f[2] > 8 * f[0]:
            mpp *= f[0] / f[1]
        step = nice(max(26 * v.W / 1000.0 * mpp * tan,
                        float(q.max() - q.min()) / 90.0))
    on = (v.what == GROUND).reshape(v.H, v.W)
    # the heights go on a little behind houses and crests
    near = ndimage.distance_transform_edt(
        ~on, return_distances=False, return_indices=True)
    z = z.reshape(v.H, v.W)[near[0], near[1]]
    dp = np.log(np.where(on, v.depth.reshape(v.H, v.W), 1.0))
    e = ndimage.maximum_filter(dp, 3) - ndimage.minimum_filter(
        dp, 3)
    # a jump in depth is an edge, not a slope
    flat = np.median(e[on])
    jump = on & (e > np.maximum(0.12, 12 * flat)) & (
        v.far.reshape(v.H, v.W) | (e > 0.5))
    z = to_size(z, size)
    # only on the terrain itself, not on the land around
    on &= ~jump & ~v.far.reshape(v.H, v.W)
    on = to_size(on * 1.0, size)
    gy, gx = np.gradient(z)
    d = np.maximum(np.hypot(gx, gy), 1e-9)
    n = z / step
    i = np.rint(n)
    f = np.abs(n - i) * step / d
    w = size[0] / 1000.0 * max(1.0, share) * np.where(
        i % 5 == 0, 0.95, 0.5)
    c = 1 - smooth01(f / w, 0.6, 1.6)
    # paler where they crowd, none where the ground is level
    c *= smooth01(step / d / w, 3.0, 11.0)
    # level ground at the very height of a contour is no line
    c *= 1 - smooth01(step / d / size[0], 1.0, 3.0)
    return c * smooth01(on, 0.5, 0.9), step


def hachure_lines(v, g, step, rng):
    """Strokes down the slope from contour to contour, bold on
    steep ground; finer and closer the nearer they are.
    -> [(xy (n, k, 2), width (n,) in model units)], number"""
    seen, _, _ = seen_cells(v, g)
    if not seen.any():
        return [], 0
    z = ndimage.gaussian_filter(g.full, 1.5)
    gy, gx = np.gradient(z, g.cell)
    tan = np.hypot(gx, gy)
    ny, nx = z.shape
    X, Y = np.meshgrid(g.x0 + (np.arange(nx) + 0.5) * g.cell,
                       g.y0 + (np.arange(ny) + 0.5) * g.cell)
    dist = np.sqrt((X - v.o[0]) ** 2 + (Y - v.o[1]) ** 2
                   + (z - v.o[2]) ** 2)
    rise = np.abs(z - v.o[2]) / np.maximum(dist, 1e-9)
    band = np.floor(np.log2(np.maximum(dist, 1e-6))).astype(int)
    u = v.W / 1000.0
    out, total = [], 0
    for b in np.unique(band[seen]):
        # a ring around the eye; its cells and their neighbours
        m = seen & (band == b)
        mpp = 1.4 * 2.0 ** b / v.px
        gap = 7.0 * u * mpp
        t = max(0.03, float(np.median(tan[m])))
        # seen flat, the rows move together: further apart
        c = float(np.clip(np.median(rise[m]) + 0.5 * t, 0.08,
                          1.0))
        s = step or 2.0 ** np.round(np.log2(
            30 * u * mpp * t / np.sqrt(c)))
        m = ndimage.binary_dilation(m, iterations=1) & g.ok
        lo, hi = float(z[m].min()), float(z[m].max())
        s = max(s, (hi - lo) / 400.0, 1e-6)
        P, S = [], []
        for i in range(int(np.ceil(lo / s)),
                       int(np.floor(hi / s)) + 1):
            q = level_cuts(z, m, i * s)
            if not len(q):
                continue
            # points on the contour, one in each piece of 'gap'
            n = np.maximum(1, np.ceil(np.hypot(*(
                q[:, 1] - q[:, 0]).T) * g.cell / (0.5 * gap)))
            k = np.repeat(np.arange(len(q)), n.astype(int))
            q = world_xy(g, q[k, 0] + rng.random((len(k), 1)) * (
                q[k, 1] - q[k, 0]))
            f = np.sqrt((q[:, 0] - v.o[0]) ** 2
                        + (q[:, 1] - v.o[1]) ** 2
                        + (i * s - v.o[2]) ** 2)
            q = q[(f >= 2.0 ** b) & (f < 2.0 ** (b + 1))]
            c = np.floor((q - [g.x0, g.y0]) / gap).astype(
                np.int64)
            _, j = np.unique(c[:, 0] * 10000019 + c[:, 1],
                             return_index=True)
            P.append(q[j])
            S.append(np.full(len(j), (i - 0.93) * s))
        if not P:
            continue
        P, S = np.concatenate(P), np.concatenate(S)
        if len(P) > 60000:
            j = rng.choice(len(P), 60000, replace=False)
            P, S = P[j], S[j]
        a = np.hypot(g.at(gx, P[:, 0], P[:, 1]),
                     g.at(gy, P[:, 0], P[:, 1]))
        # none on level ground
        j = a > 0.02
        P, S, a = P[j], S[j], a[j]
        if not len(P):
            continue
        # to the next contour, but not endless
        far = np.minimum(s / a, 12.0 * gap)
        k = 9
        H = np.zeros((len(P), k, 2))
        H[:, 0] = P
        go = np.ones(len(P), bool)
        for i in range(1, k):
            d = np.column_stack([g.at(gx, P[:, 0], P[:, 1]),
                                 g.at(gy, P[:, 0], P[:, 1])])
            d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
            N = P - d * (far * 1.15 / (k - 1))[:, None]
            go &= g.at(z, N[:, 0], N[:, 1]) > S
            P = np.where(go[:, None], N, P)
            H[:, i] = P
        out.append((H, 0.42 * gap * np.clip(np.degrees(
            np.arctan(a)) / 45.0, 0.2, 1.0)))
        total += len(H)
    return out, total


def stamp(v, g, size, xy, wide, lo, hi, taper=None):
    """Draws many short lines at once. xy (n, k, 2) in the
    world, wide (n,) in model units -> cover 0-1."""
    from PIL import Image, ImageDraw
    f = 2 if size[0] <= 3000 else 1
    im = Image.new("L", (size[0] * f, size[1] * f), 0)
    d = ImageDraw.Draw(im)
    n, k = xy.shape[:2]
    q = xy.reshape(-1, 2)
    P = np.column_stack([q, g.at(g.full, q[:, 0], q[:, 1])
                         + 0.05 * g.cell])
    x, y, z = v.project(P)
    ok = (z > 1e-6) & (x >= 0) & (y >= 0) & (x < v.W) & (
        y < v.H)
    i = np.clip(y, 0, v.H - 1).astype(int) * v.W + np.clip(
        x, 0, v.W - 1).astype(int)
    ok &= (z < v.depth[i] * 1.02 + 2.0 * g.cell) & (
        v.what[i] == GROUND)
    s = size[0] * f / float(v.W)
    w = np.repeat(wide, k) * v.px * s / np.maximum(z, 1e-6)
    lo, hi = lo * size[0] * f, hi * size[0] * f
    if taper is not None:
        w = w * np.tile(taper, n)
    # too fine to be drawn: paler instead
    pale = np.clip(w / lo, 0.0, 1.0)
    w = np.clip(w, lo, hi)
    x, y, w, ok, pale = [a.reshape(n, k) for a in (
        x * s, y * s, w, ok, pale)]
    a = np.arange(n * k).reshape(n, k)[:, :-1][
        ok[:, :-1] & ok[:, 1:]]
    x, y, w, pale = x.ravel(), y.ravel(), w.ravel(), pale.ravel()
    # pale ones first, dark ones on top
    a = a[np.argsort(pale[a], kind="stable")]
    for x0, y0, x1, y1, r, c in zip(
            x[a].tolist(), y[a].tolist(), x[a + 1].tolist(),
            y[a + 1].tolist(), np.maximum(1, np.rint(
                w[a])).astype(int).tolist(),
            np.rint(255 * pale[a]).astype(int).tolist()):
        d.line([x0, y0, x1, y1], fill=c, width=r)
    return np.asarray(im.resize(size, Image.LANCZOS),
                      float) / 255


def drawn_lines(v, g, size, want, rng):
    """Covers of hachures and contours: [(cover, share)]."""
    out, said = [], []
    step = max(0.0, get_opt("draw_step", 0.0, float))
    if 1 in want:
        show_progress(0.5, "hachures")
        L, n = hachure_lines(v, g, step, rng)
        if n:
            s = want[1]
            H = np.concatenate([q[0] for q in L])
            t = np.concatenate([q[1] for q in L])
            c = stamp(v, g, size, H, t * max(1.0, s), 0.0006,
                      0.006, np.linspace(1.0, 0.45, H.shape[1]))
            out.append((c, min(1.0, s)))
            said.append("{:,} hachures".format(n))
    if 2 in want:
        show_progress(0.52, "contours")
        c, step = contour_cover(v, g, size, step, want[2])
        if c is not None:
            out.append((c, min(1.0, want[2])))
            said.append("contours every {:g}".format(step))
    return out, said


