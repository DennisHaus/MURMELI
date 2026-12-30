
# ================================================ strokes
# The terrain engine of Earthworks: plain numpy, no Rhino. A stroke
# is a list of dabs (x, y) with a tool and its settings; the
# same strokes on the same terrain always give the same result.
# Inspired by Landform Brush by Zihao Zhang
# (zihaozhang.cc/tools/landform-brush); written from scratch.

TOOLS = ["raise", "dig", "level", "smooth"]
STEP = 0.15                      # distance of the dabs / radius


def falloff(t, soft):
    """Strength at t = distance / radius: 1 in the flat core,
    then a cosine down to 0 at the edge."""
    core = 1.0 - min(1.0, max(0.02, soft))
    u = np.clip((t - core) / (1.0 - core), 0.0, 1.0)
    return 0.5 + 0.5 * np.cos(math.pi * u)


def pass_sum(soft):
    """What one pass over a point adds up to, in dabs."""
    t = np.arange(-1.0, 1.0, STEP) + STEP / 2.0
    return float(falloff(np.abs(t), soft).sum())


def new_stroke(tool, r, h, soft, z=None):
    return {"b": tool, "r": float(r), "h": float(h),
            "s": float(soft), "z": z, "p": []}


def stroke_text(st):
    import json
    d = dict(st)
    d["p"] = [round(v, 3) for q in st["p"] for v in q]
    if d.get("z") is not None:
        d["z"] = round(d["z"], 4)
    return json.dumps(d, separators=(",", ":"))


def stroke_from(text):
    """One stroke from its text, or None."""
    import json
    try:
        d = json.loads(str(text))
        p = [float(v) for v in d["p"]]
        st = new_stroke(str(d["b"]), d["r"], d["h"], d["s"],
                        None if d.get("z") is None
                        else float(d["z"]))
        st["p"] = list(zip(p[0::2], p[1::2]))
        if st["b"] in TOOLS and st["r"] > 0 and st["p"]:
            return st
    except Exception:
        pass
    return None


def stroke_rect(st):
    p = np.asarray(st["p"], float)
    lo, hi = p.min(0) - st["r"], p.max(0) + st["r"]
    return (lo[0], lo[1], hi[0], hi[1])


def refine_to(V, T, max_len, rects, argb, limit):
    """Splits triangles longer than max_len, inside 'rects' or
    everywhere (None). -> V, T, argb, True if the limit held."""
    for _ in range(14):
        p = V[T][:, :, :2]
        e = np.hypot(*(p - np.roll(p, 1, axis=1)).transpose(
            2, 0, 1)).max(axis=1)
        mark = e > max_len * 1.001
        if rects is not None and mark.any():
            i = np.flatnonzero(mark)
            mark[i] = _overlap(p[i].min(1), p[i].max(1), rects)
        n = int(mark.sum())
        if not n:
            return V, T, argb, True
        if T.shape[0] + 3 * n > limit:
            return V, T, argb, False
        V, T, argb = split_tris(V, T, mark, argb)
    return V, T, argb, True


def _csr(keys, vals, n):
    """vals grouped by keys: (start, vals)."""
    o = np.argsort(keys, kind="stable")
    st = np.zeros(n + 1, np.int64)
    np.add.at(st, keys + 1, 1)
    return np.cumsum(st), vals[o]


def _take(start, vals, k):
    """All entries of the groups k."""
    a, c = start[k], start[k + 1] - start[k]
    n = int(c.sum())
    if n == 0:
        return vals[:0]
    first = np.repeat(np.cumsum(c) - c, c)
    return vals[np.repeat(a, c) + np.arange(n) - first]


def first_heights(keep):
    """Heights before a stroke, from the list of its dabs."""
    if not keep:
        return np.zeros(0, np.int64), np.zeros(0)
    ids = np.concatenate([a for a, _ in keep])
    z = np.concatenate([b for _, b in keep])
    ids, i = np.unique(ids, return_index=True)
    return ids, z[i]


class GroundMesh(object):
    """A terrain mesh under the tool. Only heights change, so
    the plan index and the neighbours are made once."""

    def __init__(self, V, T, per_chunk=4000):
        self.org = np.floor(V.min(0))
        P = V - self.org
        # vertices at the same place move together (seams)
        q = np.round(P / 1e-5).astype(np.int64)
        o = np.lexsort((q[:, 2], q[:, 1], q[:, 0]))
        d = np.ones(o.size, bool)
        d[1:] = (q[o[1:]] != q[o[:-1]]).any(axis=1)
        self.inv = np.empty(o.size, np.int64)
        self.inv[o] = np.cumsum(d) - 1
        self.P = P[o[d]]
        T = self.inv[T]
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2])
              & (T[:, 0] != T[:, 2])]
        self.T = T
        self.z0 = self.P[:, 2].copy()
        n = self.P.shape[0]
        p = self.P[T]
        self.up = ((p[:, 1, 0] - p[:, 0, 0])
                   * (p[:, 2, 1] - p[:, 0, 1])
                   - (p[:, 2, 0] - p[:, 0, 0])
                   * (p[:, 1, 1] - p[:, 0, 1]))
        dn = self.up < 0             # all faces look up
        T[dn] = T[dn][:, [0, 2, 1]]
        self.up = np.abs(self.up)
        a = self.up / 6.0
        self.area = np.bincount(T.ravel(), np.repeat(a, 3), n)
        e = np.hypot(*(p[:, 0] - p[:, 1])[:, :2].T)
        self.edge = float(np.median(e)) if e.size else 1.0
        self.size = np.ptp(self.P[:, :2], axis=0)
        self.cut = self.fill = 0.0
        self._bins()
        self._chunks(per_chunk)
        self._nb = None

    # ------------------------------------------------- indices

    def _bins(self):
        w = np.maximum(self.size, 1e-9)
        n = self.P.shape[0]
        self.bs = max(math.sqrt(w[0] * w[1] / max(1.0, n / 8.0)),
                      max(w) / 3000.0, 1e-9)
        ij = (self.P[:, :2] / self.bs).astype(np.int64)
        ij = np.maximum(ij, 0)
        self.bn = ij.max(0) + 1
        self.bin = _csr(ij[:, 1] * self.bn[0] + ij[:, 0],
                        np.arange(n), int(self.bn.prod()))

    def _chunks(self, per):
        T = self.T
        c = self.P[T].mean(axis=1)[:, :2]
        w = np.maximum(self.size, 1e-9)
        cs = max(math.sqrt(w[0] * w[1] * per
                           / max(T.shape[0], 1)),
                 max(w) / 200.0)
        ij = np.maximum((c / cs).astype(np.int64), 0)
        k = ij[:, 1] * (ij[:, 0].max() + 1) + ij[:, 0]
        _, k = np.unique(k, return_inverse=True)
        k = k.ravel()
        self.nc = int(k.max()) + 1
        self.tc = k
        self.ct = _csr(k, np.arange(T.shape[0]), self.nc)
        # chunks of each vertex
        n = self.P.shape[0]
        pair = np.unique(T.ravel() * self.nc + np.repeat(k, 3))
        self.vc = _csr(pair // self.nc, pair % self.nc, n)
        self.lo = np.empty((self.nc, 3))
        self.hi = np.empty((self.nc, 3))
        self.part = []
        for i in range(self.nc):
            t = self.tris(i)
            v, loc = np.unique(T[t], return_inverse=True)
            self.part.append((v, loc.reshape(-1, 3)))
            self.box(i)
        self.FN = self.face_n(np.arange(T.shape[0]))
        self.VN = np.zeros((n, 3))
        for j in range(3):
            self.VN[:, j] = np.bincount(
                T.ravel(), np.repeat(self.FN[:, j], 3), n)

    def tris(self, i):
        return self.ct[1][self.ct[0][i]:self.ct[0][i + 1]]

    def box(self, i):
        p = self.P[self.part[i][0]]
        self.lo[i], self.hi[i] = p.min(0), p.max(0)

    def face_n(self, t):
        p = self.P[self.T[t]]
        return np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])

    def neighbours(self):
        """Neighbours of each vertex, made when first used."""
        if self._nb is None:
            T, n = self.T, self.P.shape[0]
            e = np.vstack([T[:, :2], T[:, 1:], T[:, ::2]])
            e = np.vstack([e, e[:, ::-1]])
            u = np.unique(e[:, 0] * n + e[:, 1])
            self._nb = _csr(u // n, u % n, n)
        return self._nb

    # ------------------------------------------------- queries

    def near(self, x, y, r):
        """Vertices within r in plan and their distance."""
        x, y = x - self.org[0], y - self.org[1]
        i0 = max(0, int((x - r) / self.bs))
        i1 = min(self.bn[0] - 1, int((x + r) / self.bs))
        j0 = max(0, int((y - r) / self.bs))
        j1 = min(self.bn[1] - 1, int((y + r) / self.bs))
        if x + r < 0 or y + r < 0 or i1 < i0 or j1 < j0:
            return np.zeros(0, np.int64), np.zeros(0)
        # the bins of a row lie side by side
        j = np.arange(j0, j1 + 1) * self.bn[0]
        s, v = self.bin
        ids = np.concatenate([v[s[a + i0]:s[a + i1 + 1]]
                              for a in j.tolist()])
        d = np.hypot(self.P[ids, 0] - x, self.P[ids, 1] - y)
        k = d < r
        return ids[k], d[k]

    def hit(self, a, d):
        """First point of the terrain on a ray, or None."""
        a = np.asarray(a, float) - self.org
        d = np.asarray(d, float)
        d = d / max(np.linalg.norm(d), 1e-300)
        dd = np.where(np.abs(d) < 1e-12, 1e-12, d)
        pad = 1e-6 * max(1.0, float(self.size.max()))
        t0 = (self.lo - pad - a) / dd
        t1 = (self.hi + pad - a) / dd
        near = np.minimum(t0, t1).max(axis=1)
        far = np.maximum(t0, t1).min(axis=1)
        c = np.flatnonzero((far >= near) & (far >= 0))
        best = np.inf
        for i in c[np.argsort(near[c])]:
            if near[i] > best:
                break
            v, loc = self.part[i]
            p = self.P[v][loc]
            e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
            h = np.cross(d, e2)
            det = (e1 * h).sum(1)
            ok = np.abs(det) > 1e-14
            f = 1.0 / np.where(ok, det, 1.0)
            s = a - p[:, 0]
            u = f * (s * h).sum(1)
            q = np.cross(s, e1)
            w = f * (q @ d)
            t = f * (e2 * q).sum(1)
            ok &= ((u >= -1e-9) & (w >= -1e-9)
                   & (u + w <= 1 + 1e-9) & (t >= 0))
            if ok.any():
                best = min(best, float(t[ok].min()))
        if not np.isfinite(best):
            return None
        return a + best * d + self.org

    def height(self, x, y):
        top = float(self.hi[:, 2].max()) + self.org[2] + 1.0
        h = self.hit((x, y, top), (0.0, 0.0, -1.0))
        return None if h is None else float(h[2])

    # ------------------------------------------------- the tool

    def dab(self, st, x, y, k=1.0, keep=None):
        """One dab of stroke 'st' at x, y; k scales it.
        keep: list that collects (vertices, old heights).
        -> changed vertices."""
        ids, d = self.near(x, y, st["r"])
        if ids.size == 0:
            return ids
        f = falloff(d / st["r"], st["s"])
        n = pass_sum(st["s"])
        z = self.P[ids, 2]
        b = st["b"]
        if b in ("raise", "dig"):
            h = st["h"] if b == "raise" else -st["h"]
            zn = z + h * k / n * f
        elif b == "level":
            if st.get("z") is None:
                return ids[:0]
            # one pass brings the ground 98 % of the way
            a = 1.0 - np.exp(-4.0 * f * k / n)
            zn = z + a * (st["z"] - self.org[2] - z)
        else:
            zn = z + f * min(1.0, 2.5 * k / n) \
                * (self.blur(ids, st["r"]) - z)
        return self.put(ids, zn, keep)

    def blur(self, ids, r):
        """Smoothed heights of the vertices 'ids': the mean of
        the neighbours, repeated, after taking off the tilted
        plane (an even slope stays an even slope)."""
        s, v = self.neighbours()
        cnt = s[ids + 1] - s[ids]
        nb = _take(s, v, ids)
        own = np.repeat(np.arange(ids.size), cnt)
        al, inv = np.unique(np.concatenate([ids, nb]),
                            return_inverse=True)
        inv = inv.ravel()
        me, nb = inv[:ids.size], inv[ids.size:]
        P = self.P[al]
        c = P.mean(0)
        A = np.column_stack([P[:, :2] - c[:2],
                             np.ones(al.size)])
        M = A.T @ A + 1e-9 * np.eye(3)
        g = A @ np.linalg.solve(M, A.T @ (P[:, 2] - c[2]))
        z = P[:, 2] - c[2] - g
        L = np.hypot(P[me[own], 0] - P[nb, 0],
                     P[me[own], 1] - P[nb, 1])
        w = 1.0 / np.maximum(L, 1e-9)
        ws = np.maximum(np.bincount(own, w, ids.size), 1e-300)
        k = int(min(24, max(1, (r / 5.0 / self.edge) ** 2)))
        for _ in range(k):
            m = np.bincount(own, w * z[nb], ids.size) / ws
            z[me] = np.where(cnt > 0, 0.5 * z[me] + 0.5 * m,
                             z[me])
        return z[me] + g[me] + c[2]

    def put(self, ids, zn, keep=None):
        """Sets heights, keeps volumes and normals up to date."""
        z = self.P[ids, 2]
        ch = np.abs(zn - z) > 1e-9
        ids, zn, z = ids[ch], zn[ch], z[ch]
        if ids.size == 0:
            return ids
        if keep is not None:
            keep.append((ids, z))
        A, z0 = self.area[ids], self.z0[ids]
        self.fill += float((A * (np.maximum(zn - z0, 0)
                                 - np.maximum(z - z0, 0))).sum())
        self.cut += float((A * (np.maximum(z0 - zn, 0)
                                - np.maximum(z0 - z, 0))).sum())
        self.P[ids, 2] = zn
        return ids

    def update(self, ids):
        """After dabs: boxes and normals round the vertices
        'ids'. -> chunks to draw again."""
        if ids.size == 0:
            return []
        c = np.unique(_take(self.vc[0], self.vc[1], ids))
        m = np.zeros(self.P.shape[0], bool)
        m[ids] = True
        t = _take(self.ct[0], self.ct[1], c)
        t = t[m[self.T[t]].any(axis=1)]
        fn = self.face_n(t)
        dn = fn - self.FN[t]
        self.FN[t] = fn
        v, inv = np.unique(self.T[t], return_inverse=True)
        for j in range(3):
            self.VN[v, j] += np.bincount(
                inv.ravel(), np.repeat(dn[:, j], 3), v.size)
        for i in c:
            self.box(i)
        return np.unique(_take(self.vc[0], self.vc[1],
                               v)).tolist()

    # ------------------------------------------------- strokes

    def draw(self, st, keep=None):
        """A whole stroke, as it was drawn. A single click
        counts as a full pass."""
        k = pass_sum(st["s"]) if len(st["p"]) == 1 else 1.0
        out = []
        for x, y in st["p"]:
            out.append(self.dab(st, x, y, k, keep))
        return np.unique(np.concatenate(out)) if out else \
            np.zeros(0, np.int64)

    def heights(self):
        """Heights for the vertices given at the start."""
        return self.P[self.inv, 2] + self.org[2]

    def normals(self, v):
        n = self.VN[v]
        L = np.maximum(np.linalg.norm(n, axis=1), 1e-300)
        return n / L[:, None]

    def contour_lines(self, i, step):
        """Contour segments of chunk i as (n, 2, 3)."""
        v, loc = self.part[i]
        p = self.P[v] + (0.0, 0.0, self.org[2])
        z = p[:, 2] / step
        z = z + (np.abs(z - np.round(z)) < 1e-9) * 1e-7
        q, h = p[loc], z[loc]
        k0 = np.ceil(h.min(1)).astype(np.int64)
        c = np.maximum(np.floor(h.max(1)).astype(np.int64)
                       - k0 + 1, 0)
        if c.sum() == 0 or c.sum() > 400000:
            return np.zeros((0, 2, 3))
        t = np.repeat(np.arange(len(c)), c)
        lev = k0[t] + np.arange(t.size) \
            - np.repeat(np.cumsum(c) - c, c)
        q, h = q[t], h[t]
        ab = np.stack([h, np.roll(h, -1, 1)], 2)
        cr = (ab[:, :, 0] < lev[:, None]) \
            != (ab[:, :, 1] < lev[:, None])
        ok = cr.sum(1) == 2
        q, ab, cr, lev = q[ok], ab[ok], cr[ok], lev[ok]
        den = ab[:, :, 1] - ab[:, :, 0]
        s = (lev[:, None] - ab[:, :, 0]) \
            / np.where(den == 0, 1.0, den)
        pt = q + s[:, :, None] * (np.roll(q, -1, 1) - q)
        seg = pt[cr].reshape(-1, 2, 3)
        return seg + (self.org[0], self.org[1], 0.0)
