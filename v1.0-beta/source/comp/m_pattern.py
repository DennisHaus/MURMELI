

DESCRIPTIONS = {
    "regions": (
        "Areas to fill (List Access): closed curves or flat\n"
        "surfaces, e.g. 'forest' or 'field' of Site Plan.\n"
        "Holes stay empty."),
    "pattern": (
        "One tile of the pattern (List Access): any curves,\n"
        "open or closed. Their bounding box is the tile that\n"
        "is repeated (plus 'gap'). Draw it at the size you\n"
        "want in the model, or adjust with 'scale'."),
    "scale": "Size factor of the pattern (default 1).",
    "angle": "Rotation of the pattern in degrees (default 0).",
    "gap": (
        "Extra space between neighbouring tiles in model\n"
        "units (default 0). Larger = sparser pattern."),
    "stagger": (
        "True = every other row shifted by half a tile, like\n"
        "bricks or a planting in triangles. Default False."),
    "whole": (
        "True = only copies that lie fully inside an area\n"
        "(signs are never cut). False = the pattern is cut\n"
        "exactly at the outline (default)."),
    "texture": (
        "Coloured mesh (List Access), e.g. 'mesh' of Slope\n"
        "Analysis (hillshade, slope) or any coloured terrain.\n"
        "Its colours, seen from above, are printed into the\n"
        "areas: output 'mesh'."),
    "image": (
        "Image file (JPG, PNG ...) repeated over the areas like\n"
        "a wallpaper, e.g. a scan of a hand-drawn texture.\n"
        "Output 'mesh'. Turned with 'angle'."),
    "image_size": (
        "Width of one copy of the image in model units\n"
        "(default: 1/10 of the areas' extent)."),
    "cell": (
        "Size of the mesh triangles for 'texture' or 'image'\n"
        "in model units. Default: 1/300 of the areas' extent,\n"
        "for an image 1/40 of 'image_size' (at most about 2\n"
        "million points). Smaller = sharper, heavier mesh."),
    "curves": "The pattern inside the areas.",
    "mesh": (
        "The areas as meshes in the colours of 'texture' or\n"
        "'image'."),
    "outlines": "Outlines of the areas (for reference).",
}
OUTPUT_NAMES = ["curves", "mesh", "outlines", "info"]


# ============================================ area geometry

def region_rings(items, step):
    """-> list of (rings [(k, 2) ...], z) per area."""
    regs = []
    crvs = []
    for g in items:
        if isinstance(g, rg.Curve):
            if g.IsClosed:
                crvs.append(g)
            continue
        if isinstance(g, rg.Surface):
            g = rg.Brep.CreateFromSurface(g)
        if isinstance(g, rg.Brep):
            for f in g.Faces:
                rings, z = [], 0.0
                for lp in f.Loops:
                    P = curve_polyline(lp.To3dCurve(), step)
                    z = float(P[:, 2].mean())
                    rings.append(P[:, :2])
                if rings:
                    regs.append((rings, z))
    if crvs:
        # closed curves: nest them (a curve inside another is a
        # hole of it)
        P = [curve_polyline(c, step) for c in crvs]
        rings = [p[:, :2] for p in P]
        depth = [sum(1 for q in range(len(rings)) if q != k and
                     pip_one(rings[k][0], rings[q]))
                 for k in range(len(rings))]
        for k in range(len(rings)):
            if depth[k] % 2 == 0:
                rr = [rings[k]] + [
                    rings[q] for q in range(len(rings))
                    if depth[q] == depth[k] + 1 and
                    pip_one(rings[q][0], rings[k])]
                regs.append((rr, float(P[k][:, 2].mean())))
    return regs


def ring_area2(r):
    return 0.5 * float(np.sum(r[:, 0] * np.roll(r[:, 1], -1)
                              - np.roll(r[:, 0], -1) * r[:, 1]))


def pip_one(p, r):
    x, y = p
    xs, ys = r[:, 0], r[:, 1]
    xn, yn = np.roll(xs, -1), np.roll(ys, -1)
    c = ((ys > y) != (yn > y)) & (
        x < (xn - xs) * (y - ys) / np.where(yn != ys, yn - ys,
                                            1e-30) + xs)
    return bool(np.count_nonzero(c) % 2)


class AreaIndex(object):
    """Fast inside test for many points against many areas
    (even-odd per area, edges binned in horizontal bands)."""

    def __init__(self, regs):
        E, R = [], []
        for k, (rings, z) in enumerate(regs):
            for r in rings:
                a = r
                b = np.roll(r, -1, axis=0)
                E.append(np.column_stack([a, b]))
                R.append(np.full(a.shape[0], k))
        self.E = np.vstack(E) if E else np.zeros((0, 4))
        self.R = np.concatenate(R) if R else np.zeros(0, int)
        self.n = len(regs)
        self.Eall = self.E                       # for crossings
        keep = self.E[:, 1] != self.E[:, 3]      # not horizontal
        self.E, self.R = self.E[keep], self.R[keep]
        ylo = np.minimum(self.E[:, 1], self.E[:, 3])
        yhi = np.maximum(self.E[:, 1], self.E[:, 3])
        self.y0 = float(ylo.min()) if ylo.size else 0.0
        span = (float(yhi.max()) - self.y0) if ylo.size else 1.0
        self.nb = max(1, min(4000, int(math.sqrt(max(
            self.E.shape[0], 1)) * 4)))
        self.h = max(span / self.nb, 1e-12)
        b0 = np.clip(((ylo - self.y0) / self.h).astype(int), 0,
                     self.nb - 1)
        b1 = np.clip(((yhi - self.y0) / self.h).astype(int), 0,
                     self.nb - 1)
        cnt = b1 - b0 + 1
        eid = np.repeat(np.arange(self.E.shape[0]), cnt)
        loc = np.arange(eid.size) - np.repeat(np.cumsum(cnt) - cnt,
                                              cnt)
        band = b0[eid] + loc
        o = np.argsort(band, kind="stable")
        self.band, self.eid = band[o], eid[o]

    def inside(self, P):
        """-> (bool inside any area, area index or -1)."""
        n = P.shape[0]
        res = np.zeros(n, dtype=bool)
        which = np.full(n, -1)
        if n == 0 or self.E.shape[0] == 0:
            return res, which
        b = ((P[:, 1] - self.y0) / self.h).astype(int)
        ok = (b >= 0) & (b < self.nb)
        idx = np.flatnonzero(ok)
        order = idx[np.argsort(b[idx], kind="stable")]
        bs = b[order]
        cuts = np.flatnonzero(np.diff(bs)) + 1
        for grp in np.split(order, cuts):
            if grp.size == 0:
                continue
            k = b[grp[0]]
            l = np.searchsorted(self.band, k, "left")
            r = np.searchsorted(self.band, k, "right")
            if r <= l:
                continue
            e = self.eid[l:r]
            E = self.E[e]
            for c0 in range(0, grp.size, 4000):
                g = grp[c0:c0 + 4000]
                x, y = P[g, 0][:, None], P[g, 1][:, None]
                y0, y1 = E[None, :, 1], E[None, :, 3]
                x0, x1 = E[None, :, 0], E[None, :, 2]
                span = (y0 > y) != (y1 > y)
                xi = x0 + (y - y0) * (x1 - x0) / np.where(
                    y1 != y0, y1 - y0, 1e-30)
                hit = span & (xi > x)
                if self.n == 1:
                    odd = (hit.sum(1) % 2) == 1
                    res[g] = odd
                    which[g] = np.where(odd, 0, -1)
                    continue
                pi, ei = np.nonzero(hit)
                key = pi * self.n + self.R[e][ei]
                u, c = np.unique(key, return_counts=True)
                odd = u[c % 2 == 1]
                res[g[odd // self.n]] = True
                which[g[odd // self.n]] = odd % self.n
        return res, which

    def crossing(self, a, b):
        """First crossing of segment a-b with an outline (t)."""
        d = b - a
        e = self.Eall
        lo_y, hi_y = min(a[1], b[1]), max(a[1], b[1])
        lo_x, hi_x = min(a[0], b[0]), max(a[0], b[0])
        sel = ((np.maximum(e[:, 1], e[:, 3]) >= lo_y)
               & (np.minimum(e[:, 1], e[:, 3]) <= hi_y)
               & (np.maximum(e[:, 0], e[:, 2]) >= lo_x)
               & (np.minimum(e[:, 0], e[:, 2]) <= hi_x))
        e = e[sel]
        if e.shape[0] == 0:
            return 0.5
        f = e[:, 2:] - e[:, :2]
        den = d[0] * f[:, 1] - d[1] * f[:, 0]
        w = e[:, :2] - a
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (w[:, 0] * f[:, 1] - w[:, 1] * f[:, 0]) / den
            u = (w[:, 0] * d[1] - w[:, 1] * d[0]) / den
        good = (np.abs(den) > 1e-15) & (t >= 0) & (t <= 1) & \
            (u >= 0) & (u <= 1)
        if not good.any():
            return 0.5
        return float(t[good].min())


# ================================================== pattern

def motif(crvs, scale, step):
    """Pattern curves -> polylines around the tile centre and
    the tile size."""
    lines = []
    for c in crvs:
        P = curve_polyline(c, step)[:, :2]
        lines.append((P, bool(c.IsClosed)))
    allp = np.vstack([p for p, _ in lines])
    lo, hi = allp.min(0), allp.max(0)
    ctr = (lo + hi) / 2.0
    size = np.maximum(hi - lo, 1e-9) * scale
    return [((p - ctr) * scale, cl) for p, cl in lines], size


def fill_pattern(regs, idx, mot, size, angle, gap, stagger, whole,
                 step):
    allp = np.vstack([r for rings, _ in regs for r in rings])
    lo, hi = allp.min(0), allp.max(0)
    ctr = (lo + hi) / 2.0
    rad = 0.5 * float(np.hypot(*(hi - lo)))
    tw, th = size[0] + gap, size[1] + gap
    ca, sa = math.cos(math.radians(angle)), math.sin(
        math.radians(angle))
    nx = int(rad / tw) + 2
    ny = int(rad / th) + 2
    if (2 * nx + 1) * (2 * ny + 1) > 200000:
        raise ValueError("the pattern is far too small for these "
                         "areas (more than 200'000 tiles); raise "
                         "'scale' or 'gap'")
    I, J = np.meshgrid(np.arange(-nx, nx + 1), np.arange(-ny, ny + 1))
    I, J = I.ravel().astype(float), J.ravel()
    if stagger:
        I = I + 0.5 * (J % 2)
    cx = I * tw
    cy = J.astype(float) * th
    C = ctr + np.column_stack([cx * ca - cy * sa, cx * sa + cy * ca])
    # only tiles near an area
    near, _ = idx.inside(C)
    r_tile = 0.5 * math.hypot(tw, th)
    keep = near.copy()
    if (~near).any():
        # tiles at the outline: centre outside but close
        edges = idx.Eall
        mid = 0.5 * (edges[:, :2] + edges[:, 2:])
        if mid.shape[0]:
            from scipy.spatial import cKDTree
            d, _ = cKDTree(mid).query(C[~near])
            seg = float(np.max(np.hypot(*(edges[:, 2:]
                                          - edges[:, :2]).T)))
            keep[~near] = d < r_tile + seg
    C = C[keep]
    parts = []
    for P0, closed in mot:
        if P0.shape[0] < 2:
            continue
        P0 = densify2(P0, step)
        R = np.column_stack([P0[:, 0] * ca - P0[:, 1] * sa,
                             P0[:, 0] * sa + P0[:, 1] * ca])
        allpts = (C[:, None, :] + R[None, :, :]).reshape(-1, 2)
        ins, which = idx.inside(allpts)
        parts.append((R, closed, ins.reshape(C.shape[0], -1),
                      which.reshape(C.shape[0], -1)))
    # a copy is whole when all its curves are fully inside
    full = np.ones(C.shape[0], dtype=bool)
    for R, closed, ins, which in parts:
        full &= ins.all(axis=1)
    out = []
    for i_p, (R, closed, ins, which) in enumerate(parts):
        for k in range(C.shape[0]):
            if k % 2000 == 0:
                stage(i_p, len(parts), "pattern",
                      k / float(C.shape[0]))
            m = ins[k]
            if whole:
                if full[k]:
                    out.append((C[k] + R, closed, int(which[k][0])))
                continue
            if not m.any():
                continue
            P = C[k] + R
            if m.all():
                out.append((P, closed, int(which[k][0])))
                continue
            for run in runs_inside(P, m, idx):
                out.append((run, False, -1))
    return out


def densify2(P, step):
    pts = [P[:1]]
    for a, b in zip(P[:-1], P[1:]):
        k = max(1, int(math.ceil(np.hypot(*(b - a)) / step)))
        t = np.linspace(0, 1, k + 1)[1:, None]
        pts.append(a + t * (b - a))
    return np.vstack(pts)


def runs_inside(P, m, idx):
    """Pieces of polyline P inside, cut exactly at the
    outline."""
    runs, cur = [], []
    for i in range(P.shape[0]):
        if m[i]:
            if not cur and i > 0:
                t = idx.crossing(P[i - 1], P[i])
                cur = [P[i - 1] + t * (P[i] - P[i - 1])]
            cur.append(P[i])
        elif cur:
            t = idx.crossing(P[i - 1], P[i])
            cur.append(P[i - 1] + t * (P[i] - P[i - 1]))
            runs.append(np.array(cur))
            cur = []
    if len(cur) >= 2:
        runs.append(np.array(cur))
    return [r for r in runs if r.shape[0] >= 2]


# ================================================== texture

def image_colours(path, size, angle, ctr):
    """Colour function of an image repeated over the plane:
    one copy is 'size' wide, turned by 'angle'."""
    from PIL import Image
    a = np.asarray(Image.open(path).convert("RGB"))
    h, w = a.shape[:2]
    tw = size
    th = size * h / float(w)
    ca, sa = math.cos(math.radians(angle)), math.sin(
        math.radians(angle))

    def fn(P):
        q = P - ctr
        x = q[:, 0] * ca + q[:, 1] * sa
        y = -q[:, 0] * sa + q[:, 1] * ca
        u = np.mod(x / tw, 1.0) * w
        v = (1.0 - np.mod(y / th, 1.0)) * h
        c = np.clip(u.astype(int), 0, w - 1)
        r = np.clip(v.astype(int), 0, h - 1)
        return a[r, c].astype(float)
    return fn


def mesh_colours(tex, lo_r, hi_r, cell):
    """Colour function of coloured meshes, seen from above, read
    on a raster over the areas only (lo_r, hi_r): a large
    texture (a whole valley) costs nothing outside them."""
    Vs, Ts, As = [], [], []
    for m in tex:
        V, F, argb = mesh_arrays(m)
        if argb is None:
            continue
        T = triangles(F)
        Vs.append(V)
        Ts.append(T)
        As.append(argb)
    if not Vs:
        raise ValueError("'texture' has no vertex colours")
    off, TT = 0, []
    for V, T in zip(Vs, Ts):
        TT.append(T + off)
        off += V.shape[0]
    V = np.vstack(Vs)
    T = np.vstack(TT)
    argb = np.concatenate(As)
    rgb = np.column_stack([(argb >> 16) & 255, (argb >> 8) & 255,
                           argb & 255]).astype(float)
    # texture colours on a fine raster, sampled smoothly
    pad = 2.0 * cell
    lo = np.maximum(V[:, :2].min(0), np.asarray(lo_r) - pad)
    hi = np.minimum(V[:, :2].max(0), np.asarray(hi_r) + pad)
    if np.any(hi <= lo):
        raise ValueError("'texture' does not lie under the areas")
    tc = max(cell / 2.0, max(hi - lo) / 3000.0,
             math.sqrt((hi[0] - lo[0]) * (hi[1] - lo[1]) / 6.0e6))
    nx = int((hi[0] - lo[0]) / tc) + 2
    ny = int((hi[1] - lo[1]) / tc) + 2
    _, col = raster_heights(V, T, lo[0], lo[1], tc, nx, ny,
                            upward=False, attr=rgb)

    def fn(P):
        r_ = (P[:, 1] - lo[1]) / tc
        c_ = (P[:, 0] - lo[0]) / tc
        return np.column_stack([ndimage.map_coordinates(
            col[:, :, q], [r_, c_], order=1, mode="nearest")
            for q in range(3)])
    return fn


def texture_mesh(regs, idx, colour_fn, cell):
    """Areas as meshes, coloured by colour_fn(xy)."""
    from scipy.spatial import Delaunay
    meshes = []
    for k, (rings, z) in enumerate(regs):
        B = np.vstack([densify2(np.vstack([r, r[:1]]), cell)
                       for r in rings])
        rl, rh = B.min(0), B.max(0)
        gx = np.arange(rl[0] + cell / 2, rh[0], cell)
        gy = np.arange(rl[1] + cell / 2, rh[1], cell)
        G = np.column_stack([a.ravel() for a in np.meshgrid(gx, gy)])
        if G.shape[0]:
            ins, which = idx.inside(G)
            G = G[ins & (which == k)]
        Pts = np.vstack([B, G]) if G.shape[0] else B
        Pts = np.unique(np.round(Pts / (cell * 1e-3)).astype(
            np.int64), axis=0) * (cell * 1e-3)
        if Pts.shape[0] < 3:
            continue
        tri = Delaunay(Pts).simplices
        cen = Pts[tri].mean(axis=1)
        ins, which = idx.inside(cen)
        tri = tri[ins & (which == k)]
        if tri.shape[0] == 0:
            continue
        cols = np.clip(colour_fn(Pts), 0, 255).astype(np.int64)
        a = 0xFF000000 | (cols[:, 0] << 16) | (cols[:, 1] << 8) | \
            cols[:, 2]
        Vm = np.column_stack([Pts, np.full(Pts.shape[0], z)])
        meshes.append(build_mesh(Vm, np.column_stack(
            [tri, tri[:, 2]]), a))
    return meshes


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    items = resolve(raw_items("regions"))
    if not items:
        remark("Connect closed curves or flat surfaces to "
               "'regions'.")
        out["info"] = "Connect areas."
        return out
    # outline resolution from the overall size
    bb = None
    for g in items:
        b = g.GetBoundingBox(True)
        bb = b if bb is None else rg.BoundingBox.Union(bb, b)
    ext = max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y, 1e-6)
    regs = region_rings(items, ext / 4000.0)
    if not regs:
        error("'regions' needs closed curves or flat surfaces.")
        return out
    idx = AreaIndex(regs)
    out["outlines"] = [rg.PolylineCurve([rg.Point3d(x, y, z) for
                                         x, y in np.vstack(
                                             [r, r[:1]]).tolist()])
                       for rings, z in regs for r in rings]
    info = ["{} area(s)".format(len(regs))]
    pat = load_curves("pattern")
    if pat:
        scale = get_opt("scale", 1.0, float)
        scale = scale if scale > 0 else 1.0
        mot, size = motif(pat, scale, ext / 4000.0)
        step = max(min(size.min() / 30.0, ext / 2000.0), 1e-9)
        gap = max(0.0, get_opt("gap", 0.0, float))
        try:
            pieces = fill_pattern(
                regs, idx, mot, size, get_opt("angle", 0.0, float),
                gap, get_opt("stagger", False, bool),
                get_opt("whole", False, bool), step)
        except ValueError as e:
            error(str(e))
            return out
        zs = [z for _, z in regs]
        crvs = []
        for P, closed, k in pieces:
            z = zs[k] if k >= 0 else zs[0]
            if closed and not np.allclose(P[0], P[-1]):
                P = np.vstack([P, P[:1]])
            crvs.append(rg.PolylineCurve([rg.Point3d(x, y, z) for
                                          x, y in P.tolist()]))
        out["curves"] = crvs
        info.append("{:,} pattern curves, tile {:.3g} x {:.3g}"
                    .format(len(crvs), size[0] + gap,
                            size[1] + gap))
    tex = [m for g in resolve(raw_items("texture"))
           for m in to_meshes(g, False)]
    img = str(globals().get("image") or "").strip().strip('"')
    if img and not os.path.exists(img):
        error("'image' not found: {}".format(img))
        img = ""
    cell = get_opt("cell", 0.0, float)
    area = sum(abs(ring_area2(r)) * (1 if k == 0 else -1)
               for rings, z in regs for k, r in enumerate(rings))
    if img:
        isize = get_opt("image_size", 0.0, float)
        if isize <= 0:
            isize = ext / 10.0
        if cell <= 0:
            cell = isize / 40.0
        # at most about 2 million mesh points
        cmin = math.sqrt(max(area, 1e-12) / 2.0e6)
        if cell < cmin:
            cell = cmin
            if cell > isize / 8.0:
                warn("The image repeats too often to show at this "
                     "size: raise 'image_size'.")
        ctr = np.array([(bb.Min.X + bb.Max.X) / 2.0,
                        (bb.Min.Y + bb.Max.Y) / 2.0])
        try:
            fn = image_colours(img, isize,
                               get_opt("angle", 0.0, float), ctr)
            out["mesh"] = texture_mesh(regs, idx, fn, cell)
            info.append("image repeated every {:.3g}, mesh cell "
                        "{:.3g}".format(isize, cell))
        except Exception as e:
            error("Image could not be used: {}".format(e))
    elif tex:
        if cell <= 0:
            cell = ext / 300.0
        try:
            out["mesh"] = texture_mesh(
                regs, idx, mesh_colours(
                    tex, (bb.Min.X, bb.Min.Y), (bb.Max.X, bb.Max.Y),
                    cell), cell)
            info.append("texture: {} mesh(es), cell {:.3g}".format(
                len(out["mesh"]), cell))
        except ValueError as e:
            error(str(e))
    if not pat and not tex and not img:
        remark("Connect curves to 'pattern', an image file to "
               "'image' or a coloured mesh to 'texture'.")
    out["info"] = "\n".join(info + ["time: {:.1f} s".format(
        time.time() - T0)])
    return out


safe_run(main, "Pattern Fill", DESCRIPTIONS)
