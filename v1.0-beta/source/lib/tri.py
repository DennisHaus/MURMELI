
class TriIndex(object):
    """Triangles binned on an XY grid for fast vertical rays."""

    def __init__(self, V, T):
        a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
        area = ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1])
                - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]))
        keep = np.abs(area) > 1e-14
        self.a, self.b, self.c = a[keep], b[keep], c[keep]
        self.area = area[keep]
        n = self.a.shape[0]
        lo = np.minimum(np.minimum(self.a, self.b), self.c)[:, :2]
        hi = np.maximum(np.maximum(self.a, self.b), self.c)[:, :2]
        self.lo0 = lo.min(0) if n else np.zeros(2)
        self.hi0 = hi.max(0) if n else np.zeros(2)
        span = np.maximum(self.hi0 - self.lo0, 1e-9)
        cells = max(1, int(min(4 * n, 4000000)))
        self.cs = math.sqrt(span[0] * span[1] / cells) or 1.0
        self.cs = max(self.cs, max(span) / 4000.0)
        self.nx = int(span[0] / self.cs) + 1
        self.ny = int(span[1] / self.cs) + 1
        i0 = ((lo - self.lo0) / self.cs).astype(np.int64)
        i1 = ((hi - self.lo0) / self.cs).astype(np.int64)
        wx = i1[:, 0] - i0[:, 0] + 1
        wy = i1[:, 1] - i0[:, 1] + 1
        cnt = wx * wy
        tris = np.repeat(np.arange(n, dtype=np.int64), cnt)
        start = np.repeat(np.cumsum(cnt) - cnt, cnt)
        loc = np.arange(tris.size, dtype=np.int64) - start
        di = loc % wx[tris]
        dj = loc // wx[tris]
        keys = (i0[tris, 1] + dj) * self.nx + (i0[tris, 0] + di)
        order = np.argsort(keys, kind="stable")
        self.keys = keys[order]
        self.tris = tris[order]

    def cell_of(self, xy):
        ij = np.floor((xy - self.lo0) / self.cs).astype(np.int64)
        ok = ((ij[:, 0] >= 0) & (ij[:, 0] < self.nx)
              & (ij[:, 1] >= 0) & (ij[:, 1] < self.ny))
        return np.where(ok, ij[:, 1] * self.nx + ij[:, 0], -1)

    def _hits(self, p, tri):
        """Barycentric XY test; returns (hit mask, z at hit)."""
        a, b, c = self.a[tri], self.b[tri], self.c[tri]
        ar = self.area[tri]
        x, y = p[:, None, 0], p[:, None, 1]
        w0 = ((b[None, :, 0] - x) * (c[None, :, 1] - y)
              - (c[None, :, 0] - x) * (b[None, :, 1] - y)) / ar
        w1 = ((c[None, :, 0] - x) * (a[None, :, 1] - y)
              - (a[None, :, 0] - x) * (c[None, :, 1] - y)) / ar
        w2 = 1.0 - w0 - w1
        hit = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        z = (w0 * a[None, :, 2] + w1 * b[None, :, 2]
             + w2 * c[None, :, 2])
        return hit, z

    def scan(self, pts, fn):
        """Call fn(idx, hit, z) per grid cell for points inside."""
        cell = self.cell_of(pts[:, :2])
        valid = np.flatnonzero(cell >= 0)
        if valid.size == 0:
            return
        order = valid[np.argsort(cell[valid], kind="stable")]
        cs = cell[order]
        bounds = np.flatnonzero(np.diff(cs)) + 1
        starts = np.concatenate([[0], bounds])
        ends = np.concatenate([bounds, [cs.size]])
        for s, e in zip(starts.tolist(), ends.tolist()):
            k = cs[s]
            l = np.searchsorted(self.keys, k, "left")
            r = np.searchsorted(self.keys, k, "right")
            if r <= l:
                continue
            idx = order[s:e]
            tri = self.tris[l:r]
            for c0 in range(0, idx.size, 20000):
                sub = idx[c0:c0 + 20000]
                hit, z = self._hits(pts[sub], tri)
                fn(sub, hit, z)

    def inside_solid(self, pts):
        """Parity of crossings of a vertical ray going up.

        The ray is moved by a tiny odd offset in plan, so points
        on a grid never hit a shared edge or vertex twice."""
        res = np.zeros(pts.shape[0], dtype=bool)
        q = np.array(pts, dtype=float, copy=True)
        d = self.cs * 1e-5
        q[:, 0] += d * 0.6180339887
        q[:, 1] += d * 0.4142135624

        def fn(idx, hit, z):
            cnt = (hit & (z > q[idx, 2][:, None])).sum(1)
            res[idx] = (cnt % 2) == 1
        self.scan(q, fn)
        return res

    def below_surface(self, pts):
        """1 = below the surface, 0 = above, -1 = not under it."""
        res = np.full(pts.shape[0], -1, dtype=np.int8)

        def fn(idx, hit, z):
            has = hit.any(1)
            zz = np.where(hit, z, np.nan)
            with np.errstate(invalid="ignore"):
                zmax = np.nanmax(np.where(has[:, None], zz, 0), 1)
            below = pts[idx, 2] < zmax
            res[idx] = np.where(has, below.astype(np.int8), -1)
        self.scan(pts, fn)
        return res



    def height_at(self, xy):
        """Highest surface z above each xy point (NaN = none)."""
        pts = np.column_stack([xy, np.zeros(xy.shape[0])])
        res = np.full(xy.shape[0], np.nan)

        def fn(idx, hit, z):
            zz = np.where(hit, z, -np.inf).max(1)
            res[idx] = np.where(np.isfinite(zz), zz, np.nan)
        self.scan(pts, fn)
        return res


# ============================================ mesh subdivision

def _edge_table(T):
    """Unique edges and the edge index of each triangle side."""
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    e = np.sort(e, axis=1)
    uniq, inv = np.unique(e, axis=0, return_inverse=True)
    m = T.shape[0]
    te = inv.reshape(-1)
    te = np.column_stack([te[:m], te[m:2 * m], te[2 * m:]])
    return uniq, te


def _mix_argb(c1, c2):
    out = np.zeros(c1.shape[0], dtype=np.int64)
    for sh in (0, 8, 16, 24):
        a = (c1 >> sh) & 255
        b = (c2 >> sh) & 255
        out |= ((a + b) // 2) << sh
    return out


def split_tris(V, T, mark, argb=None):
    """Split marked triangles into four (conforming).

    Neighbours get one split (bisection) or are split into four
    when two of their sides are split. Returns V, T, argb."""
    E, te = _edge_table(T)
    split = np.zeros(E.shape[0], dtype=bool)
    split[te[mark].ravel()] = True
    # closure: two split sides -> split all three
    while True:
        k = split[te].sum(axis=1)
        prom = (k == 2)
        if not prom.any():
            break
        split[te[prom].ravel()] = True
    k = split[te].sum(axis=1)
    sid = np.flatnonzero(split)
    newid = np.full(E.shape[0], -1, dtype=np.int64)
    newid[sid] = V.shape[0] + np.arange(sid.size)
    mids = (V[E[sid, 0]] + V[E[sid, 1]]) / 2.0
    V2 = np.vstack([V, mids])
    if argb is not None:
        argb = np.concatenate(
            [argb, _mix_argb(argb[E[sid, 0]], argb[E[sid, 1]])])
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    mab, mbc, mca = (newid[te[:, 0]], newid[te[:, 1]],
                     newid[te[:, 2]])
    keep = T[k == 0]
    r = k == 3
    red = np.vstack([
        np.column_stack([a[r], mab[r], mca[r]]),
        np.column_stack([mab[r], b[r], mbc[r]]),
        np.column_stack([mca[r], mbc[r], c[r]]),
        np.column_stack([mab[r], mbc[r], mca[r]])])
    one = k == 1
    s0 = one & (mab >= 0)
    s1 = one & (mbc >= 0)
    s2 = one & (mca >= 0)
    green = np.vstack([
        np.column_stack([a[s0], mab[s0], c[s0]]),
        np.column_stack([mab[s0], b[s0], c[s0]]),
        np.column_stack([a[s1], b[s1], mbc[s1]]),
        np.column_stack([a[s1], mbc[s1], c[s1]]),
        np.column_stack([a[s2], b[s2], mca[s2]]),
        np.column_stack([mca[s2], b[s2], c[s2]])])
    T2 = np.vstack([keep, red, green]).astype(np.int64)
    return V2, T2, argb


# =========================================== raster of triangles

def raster_heights(V, T, x0, y0, cell, nx, ny, upward=False,
                   chunk=3000000, attr=None):
    """Highest triangle z at every grid point
    (x0 + i * cell, y0 + j * cell). -> (ny, nx), NaN = none.
    upward: only triangles that face up (the top surface).
    attr: optional (n_vertices, k) values, interpolated on the
    top triangle -> returns (z, (ny, nx, k))."""
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    tid = np.arange(T.shape[0])
    area = ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1])
            - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]))
    keep = (area > 1e-14) if upward else (np.abs(area) > 1e-14)
    a, b, c, area = a[keep], b[keep], c[keep], area[keep]
    tid = tid[keep]
    lo = np.minimum(np.minimum(a, b), c)
    hi = np.maximum(np.maximum(a, b), c)
    i0 = np.ceil((lo[:, 0] - x0) / cell - 1e-9).astype(np.int64)
    i1 = np.floor((hi[:, 0] - x0) / cell + 1e-9).astype(np.int64)
    j0 = np.ceil((lo[:, 1] - y0) / cell - 1e-9).astype(np.int64)
    j1 = np.floor((hi[:, 1] - y0) / cell + 1e-9).astype(np.int64)
    i0, j0 = np.maximum(i0, 0), np.maximum(j0, 0)
    i1, j1 = np.minimum(i1, nx - 1), np.minimum(j1, ny - 1)
    ok = (i1 >= i0) & (j1 >= j0)
    a, b, c, area = a[ok], b[ok], c[ok], area[ok]
    i0, i1, j0, j1 = i0[ok], i1[ok], j0[ok], j1[ok]
    tid = tid[ok]
    if attr is not None:
        attr = np.asarray(attr, float).reshape(V.shape[0], -1)
        aout = np.zeros((ny * nx, attr.shape[1]))
        zbest = np.full(ny * nx, -np.inf)
    wx = i1 - i0 + 1
    cnt = wx * (j1 - j0 + 1)
    out = np.full(ny * nx, -np.inf)
    cum = np.cumsum(cnt)
    s = 0
    while s < cnt.size:
        base = cum[s - 1] if s > 0 else 0
        e = int(np.searchsorted(cum, base + chunk, "right"))
        e = max(e, s + 1)
        sl = slice(s, e)
        cc = cnt[sl]
        t = np.repeat(np.arange(s, e), cc)
        loc = np.arange(t.size) - np.repeat(np.cumsum(cc) - cc, cc)
        ii = i0[t] + loc % wx[t]
        jj = j0[t] + loc // wx[t]
        x = x0 + ii * cell
        y = y0 + jj * cell
        A, B, C, ar = a[t], b[t], c[t], area[t]
        w0 = ((B[:, 0] - x) * (C[:, 1] - y)
              - (C[:, 0] - x) * (B[:, 1] - y)) / ar
        w1 = ((C[:, 0] - x) * (A[:, 1] - y)
              - (A[:, 0] - x) * (C[:, 1] - y)) / ar
        w2 = 1.0 - w0 - w1
        eps = -1e-9
        hit = (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
        z = w0 * A[:, 2] + w1 * B[:, 2] + w2 * C[:, 2]
        np.maximum.at(out, (jj * nx + ii)[hit], z[hit])
        if attr is not None:
            k = (jj * nx + ii)[hit]
            zh = z[hit]
            tt = T[tid[t[hit]]]
            val = (w0[hit, None] * attr[tt[:, 0]]
                   + w1[hit, None] * attr[tt[:, 1]]
                   + w2[hit, None] * attr[tt[:, 2]])
            better = zh >= zbest[k]
            o = np.argsort(zh[better], kind="stable")
            kk = k[better][o]
            aout[kk] = val[better][o]
            zbest[kk] = zh[better][o]
        s = e
    out[~np.isfinite(out)] = np.nan
    if attr is not None:
        return (out.reshape(ny, nx),
                aout.reshape(ny, nx, attr.shape[1]))
    return out.reshape(ny, nx)
