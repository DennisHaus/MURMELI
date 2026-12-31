
# ================================================ painted views
# 1  The scene is seen by rays: terrain as a height raster, trees
#    and houses as points; per pixel depth, normal, material.
# 2  Sun with cast shadows, light of the sky, haze, clouds.
# 3  A manner of painting turns this picture into strokes that
#    follow the form of the ground.

SKY, GROUND, TREE, HOUSE, WATER = 0, 1, 2, 3, 4


def hexa(*a):
    return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)]
                     for h in a], float)


# sky from the horizon up, light and shadow on things, haze; per
# material: colour in the light, colour in the shadow
MANNERS = [
    dict(name="light", sun=(235, 24), haze=0.45, clouds=0.4,
         sky=hexa("f1e4cd", "bfd0d8", "7b9fba"), mist="dfdcd2",
         glow="fff0c8", ground=("cfcc9e", "647684"),
         patch="e0d0a6", steep=("cfc3b2", "666c7e"),
         tree=("74895a", "2f4648"), house=("e9d9c4", "6c6470"),
         water=("bfd3da", "4c6d80"), cloud=("fff8ea", "a9b4c0")),
    dict(name="Segantini", sun=(250, 22), haze=0.3, clouds=0.3,
         sky=hexa("f2e2ae", "9fc4cf", "3d72ac"), mist="b9cbd6",
         glow="ffe9a6", ground=("cdb865", "4f7068"),
         patch="b3b866", steep=("d9c4ae", "5f6c9a"),
         tree=("7d8d4a", "24464f"), house=("cf9a70", "57496c"),
         water=("9fccd8", "33628f"), cloud=("fff3d2", "a9b5cf")),
    dict(name="Kirchner", sun=(290, 34), haze=0.15, clouds=0.5,
         sky=hexa("e9c3cf", "a9a6d6", "4d5fa8"), mist="b6a3cc",
         glow="ffd766", ground=("bcc258", "2f7a78"),
         patch="e59fae", steep=("dd8fb0", "42499c"),
         tree=("2f8c78", "1c2a62"), house=("e8a048", "7f2a4c"),
         water=("62abd0", "2f3a8c"), cloud=("f4cfc8", "8a72b8")),
    dict(name="Turner", sun=(262, 12), haze=1.0, clouds=0.75,
         sky=hexa("ffefb4", "f0cf90", "8fa6b8"), mist="f3dfae",
         glow="fffcea", ground=("dcb566", "77727a"),
         patch="e8cb8e", steep=("e6c79c", "717a92"),
         tree=("a98d4c", "4f5560"), house=("f6e2b8", "857480"),
         water=("fbe9bc", "8496a6"), cloud=("fff3d0", "8f97a8")),
    dict(name="Hodler", sun=(215, 40), haze=0.25, clouds=0.5,
         sky=hexa("f3edcc", "b3d3da", "5b98c4"), mist="c6dade",
         glow="fff7d0", ground=("bcc678", "528a80"),
         patch="d3cf8c", steep=("d9d2c4", "5f84b4"),
         tree=("6b9264", "2a566e"), house=("ecd2a6", "6f6a98"),
         water=("a5d0dc", "3f7fb0"), cloud=("fffdf0", "b4c8dc")),
    dict(name="woodblock", sun=(120, 30), haze=0.45, clouds=0.3,
         sky=hexa("f2d6b8", "dfe0cc", "2f5d8c"), mist="e6dec8",
         glow="ea7a5c", ground=("c3c48c", "7f9a7c"),
         patch="d8cc9a", steep=("d9cdb4", "7c90a0"),
         tree=("5f7f62", "2c4c50"), house=("d98c62", "6a5a64"),
         water=("8fb4c4", "2f5d8c"), cloud=("f6eedc", "d8d6c8")),
]


def mix(a, b, t):
    return a + (b - a) * t


def smooth01(x, a, b):
    t = np.clip((x - a) / float(b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def soft_noise(shape, sigma, rng):
    """Smooth noise, mean 0, deviation 1."""
    k = max(1, int(sigma / 3.0))
    sh = [n // k + 4 for n in shape]
    a = ndimage.gaussian_filter(rng.standard_normal(sh),
                                sigma / float(k), mode="wrap")
    if k > 1:
        a = ndimage.zoom(a, k, order=1)
    a = a[:shape[0], :shape[1]]
    return (a - a.mean()) / max(a.std(), 1e-9)


class Ground(object):
    """Heights on a raster. 'top' = with trees and houses."""

    def __init__(self, x0, y0, cell, z, rgb=None):
        self.x0, self.y0, self.cell = x0, y0, cell
        ok = ~np.isnan(z)
        self.ok = ok
        self.low = float(np.nanmin(z))
        self.z = np.where(ok, z, -1e9)
        fill = _fill_holes(np.where(ok, z, 0.0), ok)
        self.full = fill
        gy, gx = np.gradient(fill, cell)
        self.n = np.dstack([-gx, -gy, np.ones_like(gx)])
        self.n /= np.linalg.norm(self.n, axis=2)[..., None]
        self.rgb = rgb
        self.around = None
        # the large forms lead the brush
        q = [ndimage.gaussian_filter(self.n[..., i], 5.0)
             for i in range(3)]
        self.form = np.dstack(q)
        self.top = self.z.copy()
        # hollows are darker
        ao = np.zeros_like(fill)
        for s in (3.0, 9.0, 27.0):
            d = ndimage.gaussian_filter(fill, s) - fill
            ao += d / (s * cell)
        self.ao = np.clip(1.0 - 1.1 * ao, 0.55, 1.1)
        # how near the edge of the terrain
        e = ndimage.distance_transform_edt(np.pad(ok, 1))[
            1:-1, 1:-1]
        self.edge = np.clip(e / (0.10 * max(z.shape)), 0, 1)
        self.high = float(np.nanmax(z))

    def index(self, x, y):
        ny, nx = self.z.shape
        i = np.floor((x - self.x0) / self.cell).astype(np.int64)
        j = np.floor((y - self.y0) / self.cell).astype(np.int64)
        out = (i < 0) | (j < 0) | (i >= nx) | (j >= ny)
        i = np.clip(i, 0, nx - 1)
        j = np.clip(j, 0, ny - 1)
        return j * nx + i, out

    def at(self, a, x, y):
        """Raster a at world points, between the cells."""
        u = (x - self.x0) / self.cell - 0.5
        v = (y - self.y0) / self.cell - 0.5
        if a.ndim == 2:
            return ndimage.map_coordinates(a, [v, u], order=1,
                                           mode="nearest")
        return np.column_stack([ndimage.map_coordinates(
            a[..., k], [v, u], order=1, mode="nearest")
            for k in range(a.shape[2])])

    def set_around(self, a):
        """Coarse land around; under this terrain it lies lower."""
        ny, nx = a.z.shape
        x = a.x0 + (np.arange(nx) + 0.5) * a.cell
        y = a.y0 + (np.arange(ny) + 0.5) * a.cell
        X, Y = np.meshgrid(x, y)
        k, out = self.index(X.ravel(), Y.ravel())
        q = np.flatnonzero(~out)
        q = q[self.ok.ravel()[k[q]]]
        if q.size:
            low = ndimage.minimum_filter(self.full, size=max(
                1, int(1.5 * a.cell / self.cell)))
            for b in (a.z, a.top, a.full):
                f = b.ravel()
                f[q] = np.minimum(f[q], low.ravel()[k[q]]
                                  - 0.3 * a.cell)
                b[...] = f.reshape(b.shape)
        self.around = a

    def add_top(self, P):
        """Points of trees and houses cast shadows."""
        k, out = self.index(P[:, 0], P[:, 1])
        k, z = k[~out], P[~out, 2]
        o = np.argsort(z)
        t = self.top.ravel()
        t[k[o]] = np.maximum(t[k[o]], z[o])
        self.top = t.reshape(self.z.shape)
        self.high = max(self.high, float(self.top.max()))


def march(g, H, o, D, t0, t1, high, fine=0.0012, steep=1.6,
          even=False):
    """First hit of rays o + t D with the raster H; inf = none."""
    ny, nx = H.shape
    h = H.ravel()
    n = D.shape[0]
    hit = np.full(n, np.inf)
    run = np.maximum(np.hypot(D[:, 0], D[:, 1]), 1e-9)
    # from the box of the terrain on
    t = np.full(n, float(t0))
    end = np.full(n, float(t1))
    lo = (g.x0, g.y0)
    hi = (g.x0 + nx * g.cell, g.y0 + ny * g.cell)
    for a in (0, 1):
        d = np.where(np.abs(D[:, a]) < 1e-12, 1e-12, D[:, a])
        p, q = (lo[a] - o[..., a]) / d, (hi[a] - o[..., a]) / d
        t = np.maximum(t, np.minimum(p, q))
        end = np.minimum(end, np.maximum(p, q))
    down = D[:, 2] < -1e-12
    s = (high - o[..., 2]) / np.where(down, D[:, 2], -1.0)
    t = np.where(down, np.maximum(t, s), t)
    up = D[:, 2] > 1e-12
    s = (high - o[..., 2]) / np.where(up, D[:, 2], 1.0)
    end = np.where(up, np.minimum(end, s), end)
    end = np.where(~down & (o[..., 2] > high), -1.0, end)
    act = np.flatnonzero(t < end)
    t = t[act] + 1e-6
    O = np.broadcast_to(o, D.shape)
    many = O.strides[0] != 0
    least = 0.55 * g.cell
    for it in range(900):
        if act.size == 0:
            break
        d = D[act]
        q = O[act] if many else O[0]
        x = q[..., 0] + d[:, 0] * t
        y = q[..., 1] + d[:, 1] * t
        z = q[..., 2] + d[:, 2] * t
        i = ((x - g.x0) / g.cell).astype(np.int64)
        j = ((y - g.y0) / g.cell).astype(np.int64)
        np.clip(i, 0, nx - 1, out=i)
        np.clip(j, 0, ny - 1, out=j)
        at = h[j * nx + i]
        gap = z - at
        if even:
            # near the ground: the surface between the cells
            c = np.flatnonzero((np.abs(gap) < 2.0 * g.cell)
                               & (at > -1e8))
            if c.size:
                gap[c] = z[c] - g.at(g.full, x[c], y[c])
        r = run[act]
        got = gap <= 0
        # not the cut edge: only from above
        side = gap < -12.0 * g.cell - 3.0 * r * least
        hit[act[got & ~side]] = t[got & ~side]
        step = np.maximum(gap / (steep * r + np.abs(d[:, 2])),
                          np.maximum(least / r,
                                     fine * t if not many
                                     else 0.03 * (t - t0)))
        t2 = t + np.where(got, least / r, step)
        go = (~got | side) & (t2 < end[act])
        act, t = act[go], t2[go]
    return hit


def refine_hit(g, H, o, D, t):
    """The exact place of the hits, on the smooth surface."""
    a = t - 1.2 * g.cell / np.maximum(
        np.hypot(D[:, 0], D[:, 1]), 0.2)
    a = np.maximum(a, 0.0)
    b = t.copy()
    for _ in range(7):
        m = 0.5 * (a + b)
        p = o + D * m[:, None]
        over = p[:, 2] > g.at(H, p[:, 0], p[:, 1])
        a = np.where(over, m, a)
        b = np.where(over, b, m)
    return b


def sunlight(g, P, sun, bias, off=0.0):
    """1 in the sun, 0 in the shadow; P lies on the scene."""
    n = P.shape[0]
    D = np.broadcast_to(sun, (n, 3))
    # walls start their way to the sun a little outside
    o = P + np.array([0.0, 0.0, 1.0]) * bias + off
    far = (g.high - g.low) / max(sun[2], 0.02) * 1.1 + g.cell
    t = march(g, g.top, o, D, 1.5 * g.cell, far,
              g.high + float(np.max(bias)))
    if g.around is not None:
        a = g.around
        far = (a.high - g.low) / max(sun[2], 0.02) * 1.1
        t = np.minimum(t, march(a, a.top, o, D, 2.0 * a.cell,
                                far, a.high, 0.004, 1.0))
    return np.isinf(t).astype(float)


class View(object):
    """Camera and what it sees."""

    def __init__(self, W, H, loc, tgt, lens):
        f = np.asarray(tgt, float) - np.asarray(loc, float)
        f /= max(np.linalg.norm(f), 1e-9)
        r = np.cross(f, [0.0, 0.0, 1.0])
        if np.linalg.norm(r) < 1e-6:
            r = np.array([1.0, 0.0, 0.0])
        r /= np.linalg.norm(r)
        self.W, self.H = W, H
        self.o, self.f, self.r = np.asarray(loc, float), f, r
        self.u = np.cross(r, f)
        self.px = W * lens / 36.0
        x = (np.arange(W) + 0.5 - W / 2.0) / self.px
        y = (H / 2.0 - np.arange(H) - 0.5) / self.px
        X, Y = np.meshgrid(x, y)
        self.D = (f + X.ravel()[:, None] * r
                  + Y.ravel()[:, None] * self.u)
        n = W * H
        self.depth = np.full(n, np.inf)
        self.what = np.zeros(n, np.int8)
        self.N = np.zeros((n, 3))
        self.N[:, 2] = 1.0
        self.own = np.full((n, 3), np.nan)
        self.form = np.zeros((n, 3))
        self.form[:, 2] = 1.0
        self.far = np.zeros(n, bool)
        self.gone = np.zeros(n)
        self.cell = 1.0

    def project(self, P):
        d = P - self.o
        z = d @ self.f
        s = self.px / np.where(z > 1e-6, z, 1e-6)
        return (self.W / 2.0 + (d @ self.r) * s,
                self.H / 2.0 - (d @ self.u) * s, z)

    def see_ground(self, g, far_one=False):
        if not far_one:
            self.cell = g.cell
        far = 4.0 * g.cell * sum(g.z.shape) + 2.0 * np.abs(
            self.o - [g.x0, g.y0, g.low]).sum()
        t = march(g, g.z, self.o, self.D, 0.02, far, g.high,
                  *((0.004, 1.0) if far_one else ()),
                  even=not far_one)
        k = np.flatnonzero(t < self.depth)
        if not k.size:
            return
        t = refine_hit(g, g.full, self.o, self.D[k], t[k])
        p = self.o + self.D[k] * t[:, None]
        self.depth[k] = t
        self.what[k] = GROUND
        n = g.at(g.n, p[:, 0], p[:, 1])
        self.N[k] = n / np.linalg.norm(n, axis=1)[:, None]
        self.form[k] = g.at(g.form, p[:, 0], p[:, 1])
        self.far[k] = far_one
        if g.rgb is not None:
            self.own[k] = g.at(g.rgb, p[:, 0], p[:, 1])

    def see_mesh(self, V, T, what, own=None):
        """Triangles, exactly, also when close to the camera."""
        A = V[T]
        n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
        q = np.linalg.norm(n, axis=1)
        A, n = A[q > 0], n[q > 0] / q[q > 0][:, None]
        c = None if own is None else own[T].mean(1)[q > 0]
        # seen from both sides
        back = ((A.mean(1) - self.o) * n).sum(1) > 0
        n[back] = -n[back]
        near = 0.02 * max(1e-6, float(np.median(np.linalg.norm(
            A.mean(1) - self.o, axis=1))))
        near = min(near, 0.3 * float(np.median(np.sqrt(
            q[q > 0]))) + 1e-9)
        z = (A - self.o) @ self.f - near
        many = (z > 0).sum(1)
        parts, ids = [A[many == 3]], [np.flatnonzero(many == 3)]
        for m in (1, 2):
            # cut at the plane in front of the camera
            k = np.flatnonzero(many == m)
            if not k.size:
                continue
            one = z[k] > 0 if m == 1 else z[k] <= 0
            i = one.argmax(1)
            r = np.arange(k.size)
            B = [A[k][r, (i + j) % 3] for j in range(3)]
            w = [z[k][r, (i + j) % 3] for j in range(3)]
            P1 = B[0] + (B[1] - B[0]) * (
                w[0] / (w[0] - w[1]))[:, None]
            P2 = B[0] + (B[2] - B[0]) * (
                w[0] / (w[0] - w[2]))[:, None]
            if m == 1:
                parts.append(np.stack([B[0], P1, P2], 1))
                ids.append(k)
            else:
                parts += [np.stack([P1, B[1], B[2]], 1),
                          np.stack([P1, B[2], P2], 1)]
                ids += [k, k]
        A, i = np.vstack(parts), np.concatenate(ids)
        if not len(A):
            return
        x, y, z = self.project(A.reshape(-1, 3))
        # 1 / depth is even across the picture; highest = nearest
        S = np.column_stack([x, y, 1.0 / np.maximum(z, 1e-9)])
        t = np.arange(len(S)).reshape(-1, 3)
        nr = np.repeat(i.astype(float), 3)[:, None]
        zi, a = raster_heights(S, t, 0.5, 0.5, 1.0, self.W,
                               self.H, attr=nr)
        zi = zi.ravel()
        k = np.flatnonzero(~np.isnan(zi))
        d = 1.0 / zi[k]
        k, d = k[d < self.depth[k]], d[d < self.depth[k]]
        i = np.rint(a.reshape(-1)[k]).astype(np.int64)
        self.depth[k] = d
        self.what[k] = what
        self.N[k] = n[i]
        self.own[k] = np.nan if c is None else c[i]

    def leaves(self, P, N, what, size, own, rng):
        """Near points of trees become many small ones."""
        x, y, z = self.project(P)
        size = np.broadcast_to(np.asarray(size, float),
                               (len(P),))
        r = 0.5 * size * self.px / np.maximum(z, 1e-6)
        k = np.flatnonzero(
            (what == TREE) & (z > 0.5 * size) & (r > 1.8)
            & (x > -4 * r) & (y > -4 * r)
            & (x < self.W + 4 * r) & (y < self.H + 4 * r))
        m = np.clip((r[k] / 1.3) ** 2, 2, 60)
        m *= min(1.0, 1.2e6 / max(m.sum(), 1.0))
        m = np.maximum(m, 1).astype(np.int64)
        j = np.repeat(k, m)
        s, sj = size, size[j]
        q = P[j] + np.clip(rng.standard_normal((
            j.size, 3)), -1.6, 1.6) * sj[:, None] * [0.55, 0.55, 0.45]
        n = N[j] + 0.5 * rng.standard_normal((j.size, 3))
        n /= np.linalg.norm(n, axis=1)[:, None]
        small = np.maximum(sj * 1.5 / r[j], 0.03 * sj)
        left = np.ones(len(P), bool)
        left[k] = False
        return (np.vstack([P[left], q]), np.vstack([N[left], n]),
                np.concatenate([what[left], what[j]]),
                np.concatenate([s[left], small]),
                None if own is None else np.vstack(
                    [own[left], own[j]]))

    def see_points(self, P, N, what, size, own=None):
        """Points as small discs, the nearest wins."""
        x, y, z = self.project(P)
        r = 0.5 * size * self.px / np.maximum(z, 1e-6)
        lim = 0.05 * self.W
        ok = (z > np.maximum(0.3 * size, 1e-3)) & (x > -r) \
            & (y > -r) & (x < self.W + r) & (y < self.H + r) \
            & (r < lim)
        k = np.flatnonzero(ok)
        k = k[np.argsort(-z[k])]
        ri = np.ceil(r[k] - 0.5).astype(np.int64)
        best = np.full(self.W * self.H, -1, np.int64)
        zb = self.depth.copy()
        for R in np.unique(ri):
            q = k[ri == R]
            xi = np.floor(x[q]).astype(np.int64)
            yi = np.floor(y[q]).astype(np.int64)
            for dy in range(-R, R + 1):
                for dx in range(-R, R + 1):
                    if dx * dx + dy * dy > (R + 0.4) ** 2:
                        continue
                    a, b = xi + dx, yi + dy
                    m = ((a >= 0) & (b >= 0) & (a < self.W)
                         & (b < self.H))
                    c = b[m] * self.W + a[m]
                    e = q[m]
                    near = z[e] < zb[c]
                    c, e = c[near], e[near]
                    # sorted far to near: the last one stays,
                    # but only if it beats what is there
                    zb[c] = z[e]
                    best[c] = e
        k = np.flatnonzero(best >= 0)
        e = best[k]
        self.depth[k] = z[e]
        self.what[k] = what if np.isscalar(what) else what[e]
        self.N[k] = N[e]
        self.own[k] = np.nan if own is None else own[e]

    def places(self, k):
        return self.o + self.D[k] * self.depth[k][:, None]

    def run_of(self, k, v):
        """Direction of world vectors v on the picture."""
        d = self.D[k] * self.depth[k][:, None]
        z = self.depth[k]
        a = (v @ self.r) * z - (d @ self.r) * (v @ self.f)
        b = (v @ self.u) * z - (d @ self.u) * (v @ self.f)
        return np.column_stack([a, -b])


def sun_vector(az, alt):
    a, e = math.radians(az), math.radians(alt)
    return np.array([math.sin(a) * math.cos(e),
                     math.cos(a) * math.cos(e), math.sin(e)])


def paint_sky(v, m, sun, clouds, rng):
    """Colour of the sky for every pixel, and the clouds."""
    D = v.D / np.linalg.norm(v.D, axis=1)[:, None]
    up = D[:, 2]
    t = np.clip(up, 0, 1) ** 0.6
    s = m["sky"]
    c = np.where((t < 0.45)[:, None],
                 mix(s[0], s[1], (t / 0.45)[:, None]),
                 mix(s[1], s[2], ((t - 0.45) / 0.55)[:, None]))
    # clouds: a layer high above, seen flat towards the horizon
    q = 0.16 + np.clip(up, 0, 1)
    n = 512
    a = (soft_noise((n, n), 26, rng) + 0.55 * soft_noise(
        (n, n), 9, rng) + 0.3 * soft_noise((n, n), 3.5, rng))
    a /= a.std()
    x, y = 60 * D[:, 0] / q + 900, 60 * D[:, 1] / q + 900
    d = ndimage.map_coordinates(a, [y, x], order=1, mode="wrap")
    e = ndimage.map_coordinates(
        a, [y + 5 * sun[1], x + 5 * sun[0]], order=1, mode="wrap")
    cover = smooth01(d, 1.6 - 2.6 * clouds, 2.6 - 2.6 * clouds)
    lit = np.clip(0.62 - 0.35 * (e - d) - 0.18 * d, 0, 1)
    cc = hexa(*m["cloud"])
    cover *= smooth01(up, -0.02, 0.10) * 0.9
    c = mix(c, mix(cc[1], cc[0], lit[:, None]), cover[:, None])
    near = np.clip(D @ sun, 0, 1)
    k = 0.75 * near ** 40 + 0.45 * near ** 6
    c = mix(c, hexa(m["glow"])[0], np.clip(k, 0, 1)[:, None])
    return c, near


def light_scene(v, g, m, sun, haze, keep, snow, clouds, rng,
                size):
    """The lit picture (h, w, 3), before the painting."""
    pic, near = paint_sky(v, m, sun, clouds, rng)
    sky = pic.copy()
    k = np.flatnonzero(v.what > 0)
    lit = np.ones(v.what.size)
    if k.size:
        p = v.places(k)
        w = v.what[k]
        sh = sunlight(g, p, sun, np.where(
            w == TREE, 1.2, 0.35)[:, None] * g.cell,
            v.N[k] * (1.5 * g.cell * (w == HOUSE))[:, None])
        n = v.N[k]
        lam = np.clip(n @ sun, 0, 1)
        lam = np.where(w == TREE, 0.35 + 0.65 * lam, lam)
        ref = max(sun[2], 0.18)
        s = np.clip(lam / (lam + 0.55 * ref) * 1.25, 0, 1) * sh
        # soft edges: a cell of the raster is large when near
        S = np.ones(v.what.size)
        S[k] = s
        S = S.reshape(v.H, v.W)
        q = np.where(w == GROUND, smooth01(
            v.px * g.cell / v.depth[k], 2.0, 14.0), 0.0)
        e = v.W / 1000.0
        s = mix(ndimage.gaussian_filter(S, 0.8 * e).ravel()[k],
                ndimage.gaussian_filter(S, (3 * e, 8 * e)
                                        ).ravel()[k], q)
        S = S.ravel()
        S[k] = s
        lit = S
        ao = g.at(g.ao, p[:, 0], p[:, 1])
        amb = (0.72 + 0.28 * n[:, 2]) * np.where(w == GROUND,
                                                  ao, 1.0)
        L = np.zeros((k.size, 3))
        A = np.zeros((k.size, 3))
        flat = smooth01(n[:, 2], 0.62, 0.86)
        for i, key in ((GROUND, "ground"), (TREE, "tree"),
                       (HOUSE, "house"), (WATER, "water")):
            q = w == i
            if q.any():
                L[q], A[q] = hexa(*m[key])
        q = w == GROUND
        a, b = hexa(*m["steep"])
        L[q] = mix(a, L[q], flat[q][:, None])
        A[q] = mix(b, A[q], flat[q][:, None])
        # fields and patches
        ny, nx = g.z.shape
        no = (0.6 * soft_noise((ny, nx), 14, rng)
              + 0.4 * soft_noise((ny, nx), 3, rng))
        no = g.at(no, p[:, 0], p[:, 1])
        q = (w == GROUND)[:, None] * flat[:, None]
        L = mix(L, hexa(m["patch"])[0], q * smooth01(
            no, -0.4, 1.4)[:, None])
        L *= 1 + (0.05 * no * (w == GROUND))[:, None] \
            * np.array([1.0, 0.6, -0.6])
        if snow is not None:
            f = smooth01(p[:, 2] + no * 0.02 * (g.high - g.low),
                         snow - 0.02 * (g.high - g.low), snow)
            f *= smooth01(n[:, 2], 0.45, 0.75) * (w == GROUND)
            f = f[:, None]
            L = mix(L, hexa("fffaf0")[0], f)
            A = mix(A, mix(m["sky"][2], hexa("ffffff")[0], 0.35),
                    f)
        own = v.own[k]
        has = ~np.isnan(own[:, 0])
        if has.any() and keep > 0:
            o = own[has]
            g0 = o.mean(1, keepdims=True)
            o = np.clip(g0 + 1.25 * (o - g0), 0, 255) * 1.12
            L[has] = mix(L[has], o, keep)
            A[has] = mix(A[has], 0.42 * o + 0.3 * A[has], keep)
        c = mix(A * amb[:, None], L, s[:, None])
        # water shows the sky
        q = np.flatnonzero(w == WATER)
        if q.size:
            up = np.clip(-v.D[k[q], 2] / np.linalg.norm(
                v.D[k[q]], axis=1), 0, 1)
            f = (0.15 + 0.75 * (1 - up) ** 3)[:, None]
            c[q] = mix(c[q], m["sky"][0] * 0.6
                       + m["sky"][1] * 0.4, f)
        # the air between; the edge of the terrain in the mist
        z = v.depth[k]
        ext = 1.1 * size * g.cell
        z = np.where(z > ext, ext * (1 + 0.8 * np.log(
            np.maximum(z / ext, 1.0))), z)
        far = 1.0 - np.exp(-haze * z / ext)
        ground = smooth01(p[:, 2], g.low, g.low + 0.45 * (
            g.high - g.low))
        far = np.clip(far * (1.2 - 0.45 * ground), 0, 1)
        e = g.at(g.edge, p[:, 0], p[:, 1])
        if haze > 0:
            e = np.where(v.far[k], 1.0, e)
            if g.around is None:
                # seen from outside it dissolves, from inside
                # the crests at the edge stay
                if g.index(v.o[:1], v.o[1:2])[1][0]:
                    f = 1 - smooth01(e + 0.12 * no, 0.02, 0.9)
                else:
                    f = 0.7 * (1 - smooth01(e, 0.0, 0.5))
                far = np.maximum(far, f)
                v.gone[k] = f
        mist = mix(hexa(m["mist"])[0], hexa(m["glow"])[0],
                   0.7 * near[k][:, None] ** 5)
        back = mix(mist, sky[k], 0.25)
        pic[k] = mix(c, back, far[:, None])
    # below the horizon, beside the terrain: mist
    q = np.flatnonzero((v.what == 0) & (v.D[:, 2] < 0.02))
    if q.size:
        d = v.D[q, 2] / np.linalg.norm(v.D[q], axis=1)
        f = smooth01(-d, -0.02, 0.10)[:, None]
        pic[q] = mix(pic[q], hexa(m["mist"])[0], f)
    sh = (v.H, v.W)
    return pic.reshape(sh + (3,)), lit.reshape(sh)


# ------------------------------------------------------- strokes

def flow_field(v, sun, style, rng):
    """Unit direction of the brush for every pixel."""
    H, W = v.H, v.W
    n = H * W
    F = np.zeros((n, 2))
    k = np.flatnonzero(v.what > 0)
    N = np.where((v.what[k] == GROUND)[:, None], v.form[k],
                 v.N[k])
    # along the slope lines on steep ground, across on gentle
    fall = np.column_stack([N[:, 0] * N[:, 2], N[:, 1] * N[:, 2],
                            -(N[:, 0] ** 2 + N[:, 1] ** 2)])
    lev = np.column_stack([-N[:, 1], N[:, 0],
                           np.zeros(k.size)])
    st = smooth01(1 - N[:, 2], 0.10, 0.30)[:, None]
    a, b = v.run_of(k, fall), v.run_of(k, lev)
    for q in (a, b):
        q /= np.maximum(np.linalg.norm(q, axis=1), 1e-12)[:, None]
    # lying strokes where the ground is nearly level
    b *= np.sign(b[:, 0] + 1e-9)[:, None]
    q = smooth01(1 - N[:, 2], 0.002, 0.03)[:, None]
    b = mix(np.array([[1.0, 0.0]]), b, q)
    a *= np.sign((a * b).sum(1) + 1e-9)[:, None]
    F[k] = mix(b, a, 0.75 * st)
    tree = v.what[k] == TREE
    F[k[tree]] = [0.25, 1.0]
    F[k[v.what[k] == WATER]] = [1.0, 0.0]
    if style == "Kirchner":
        F[k] = 0.5 * F[k] + np.array([0.55, -0.85]) * 0.6
    s = np.flatnonzero(v.what == 0)
    yy, xx = np.divmod(s, W)
    F[s] = [1.0, 0.0]
    if style == "Turner":
        # round the sun
        z = sun @ v.f
        if z > 0.05:
            cx = W / 2.0 + v.px * (sun @ v.r) / z
            cy = H / 2.0 - v.px * (sun @ v.u) / z
        else:
            cx, cy = W * 0.5, H * 0.3
        F[s] = np.column_stack([-(yy - cy), xx - cx]) + 1e-6
    elif style == "Kirchner":
        F[s] = [0.8, 0.45]
    # double angle: directions without a sign can be smoothed
    F /= np.maximum(np.linalg.norm(F, axis=1), 1e-12)[:, None]
    an = np.arctan2(F[:, 1], F[:, 0]).reshape(H, W)
    turn = {"Turner": 0.35, "Hodler": 0.03, "Kirchner": 0.25,
            "Segantini": 0.07}.get(style, 0.1)
    an = an + turn * soft_noise((H, W), W / 40.0, rng)
    c, s = np.cos(2 * an), np.sin(2 * an)
    r = W / 260.0
    c, s = [ndimage.gaussian_filter(q, r) for q in (c, s)]
    an = 0.5 * np.arctan2(s, c)
    return np.dstack([np.cos(an), np.sin(an)])


def stroke_layer(img, F, zone, slack, step, length, rng,
                 steps=6):
    """Seeds on a loose grid, paths along F inside one zone."""
    H, W = zone.shape
    ny, nx = int(H / step) + 1, int(W / step) + 1
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
    x = (gx.ravel() + rng.random(nx * ny)) * step
    y = (gy.ravel() + rng.random(nx * ny)) * step
    ok = (x < W - 1) & (y < H - 1)
    x, y = x[ok], y[ok]
    n = x.size
    at = y.astype(int) * W + x.astype(int)
    z0 = zone.ravel()[at]
    col = img.reshape(-1, 3)[at]
    L = length * (0.6 + 0.8 * rng.random(n))
    if np.ndim(length):
        L = L.ravel()[:n]
    path = [np.column_stack([x, y])]
    fx, fy = F[..., 0].ravel(), F[..., 1].ravel()
    f0 = np.column_stack([fx[at], fy[at]])
    for sign in (1.0, -1.0):
        p, d = path[0].copy(), f0 * sign
        live, zl = np.ones(n, bool), z0
        arm = []
        for _ in range(steps // 2):
            q = p + d * (L / steps)[:, None]
            i = np.clip(q[:, 0], 0, W - 1).astype(int)
            j = np.clip(q[:, 1], 0, H - 1).astype(int)
            k = j * W + i
            zk = zone.ravel()[k]
            live &= np.abs(zk - zl) < 0.07 + slack[k] * L / steps
            zl = zk
            p = np.where(live[:, None], q, p)
            e = np.column_stack([fx[k], fy[k]])
            e *= np.sign((e * d).sum(1) + 1e-9)[:, None]
            d = e
            arm.append(p.copy())
        path = path + arm if sign > 0 else arm[::-1] + path
    P = np.stack(path, axis=1)
    return P, col, z0, at


class Canvas(object):
    """Strokes in colour, and the relief of the paint."""

    def __init__(self, base, k):
        from PIL import Image, ImageDraw
        self.k = k
        H, W = base.shape[:2]
        im = Image.fromarray(np.clip(base, 0, 255).astype(
            np.uint8)).resize((int(W * k), int(H * k)),
                              Image.BICUBIC)
        self.im = im
        self.hi = Image.new("L", im.size, 128)
        self.d = ImageDraw.Draw(im)
        self.e = ImageDraw.Draw(self.hi)

    def strokes(self, P, col, width, rng, order=None):
        n = P.shape[0]
        w = np.maximum(1, np.rint(np.broadcast_to(
            width, (n,)) * self.k)).astype(int).tolist()
        c = np.clip(np.rint(col), 0, 255).astype(int).tolist()
        h = rng.integers(70, 190, n).tolist()
        Q = np.rint(P * self.k).astype(int).reshape(n, -1)
        Q = Q.tolist()
        o = rng.permutation(n) if order is None else order
        for i in o.tolist():
            q = Q[i]
            self.d.line(q, tuple(c[i]), w[i], "curve")
            self.e.line(q, h[i], w[i], "curve")

    def picture(self, size, relief):
        from PIL import Image
        a = np.asarray(self.im.resize(size, Image.LANCZOS), float)
        if relief > 0:
            h = np.asarray(self.hi.resize(size, Image.LANCZOS),
                           float)
            h = ndimage.gaussian_filter(h, 0.6)
            gy, gx = np.gradient(h)
            a = a * (1 + relief * np.clip(
                (gx + gy) / 60.0, -0.5, 0.5))[..., None]
        return np.clip(a, 0, 255)


def hue_turn(c, a):
    """Turns the hue by a (radians, one per row)."""
    y = c @ np.array([0.299, 0.587, 0.114])
    i = c @ np.array([0.596, -0.274, -0.322])
    q = c @ np.array([0.211, -0.523, 0.312])
    s, t = np.sin(a), np.cos(a)
    i, q = i * t - q * s, i * s + q * t
    return np.column_stack([y + 0.956 * i + 0.621 * q,
                            y - 0.272 * i - 0.647 * q,
                            y - 1.106 * i + 1.703 * q])


def strong(c, k):
    y = (c @ np.array([0.299, 0.587, 0.114]))[..., None]
    return y + (c - y) * k


def lying(v):
    """How fast the depth runs away on ground seen flat."""
    d = v.D / np.linalg.norm(v.D, axis=1)[:, None]
    c = np.abs((d * v.N).sum(1))
    e = 1.0 / (v.px * np.maximum(c, 0.004))
    flat = (v.what == GROUND) | (v.what == WATER)
    return np.where(flat, e, 0.0).reshape(v.H, v.W)


def outlines(v, wide):
    """0-1, dark lines where one form ends."""
    H, W = v.H, v.W
    z = np.log(np.where(np.isinf(v.depth), 1e7, np.maximum(
        v.depth, 1e-6))).reshape(H, W)
    e = np.zeros((H, W))
    for a in (0, 1):
        d = np.abs(np.diff(z, axis=a))
        # on a plane seen flat the depth also runs away
        q = np.abs(np.diff(z, 2, axis=a))
        p = np.zeros((H, W))
        if a == 0:
            p[1:-1] = np.minimum(q, np.maximum(d[:-1], d[1:]))
        else:
            p[:, 1:-1] = np.minimum(q, np.maximum(
                d[:, :-1], d[:, 1:]))
        e = np.maximum(e, p)
    q = ndimage.maximum_filter(lying(v), size=3)
    # between two parts of the ground only clear steps count
    w = v.what.reshape(H, W)
    a = ndimage.minimum_filter(w, size=3)
    same = ((a == ndimage.maximum_filter(w, size=3))
            & ((a == GROUND) | (a == WATER)))
    # and only when the ground behind is much farther away
    m = np.where(np.isinf(v.depth), 0.0, v.depth).reshape(H, W)
    m = smooth01(np.minimum(e, 3.0) * m, 25 * v.cell,
                 80 * v.cell)
    e = np.where(same, m * smooth01(e - 2.5 * q, 0.30, 0.55),
                 smooth01(e - 2.5 * q, 0.03, 0.12))
    e = e * (1 - smooth01(ndimage.maximum_filter(
        v.gone.reshape(H, W), size=5), 0.3, 0.8))
    e = ndimage.maximum_filter(e, size=max(1, int(wide)))
    return ndimage.gaussian_filter(e, 0.35 * wide)


def zones(v):
    """Strokes stop where this changes: depth and material."""
    z = np.log(np.maximum(np.where(np.isinf(v.depth), 1.0,
                                   v.depth), 1e-6))
    return (0.9 * z + v.what * 5.0).reshape(v.H, v.W)


def put_lines(a, e, colour, much):
    return mix(a, hexa(colour)[0], (much * e)[..., None])


def to_size(a, size):
    from PIL import Image
    f = [np.asarray(Image.fromarray(a[..., k].astype(
        np.float32)).resize(size, Image.BICUBIC), float)
        for k in range(a.shape[2])] if a.ndim == 3 else None
    if f is None:
        return np.asarray(Image.fromarray(a.astype(
            np.float32)).resize(size, Image.BICUBIC), float)
    return np.dstack(f)


def paint(v, pic, lit, m, sun, size, stroke, rng, say=None):
    """The picture in the manner m, as (h, w, 3) 0-255."""
    say = say or (lambda f, t: None)
    style = m["name"]
    W = v.W
    u = W / 1000.0 * stroke       # one unit of the brush
    k = min(2.0 * size[0] / W, 3.0)
    paper = soft_noise((size[1], size[0]), 1.1, rng)
    if style == "light":
        a = to_size(pic, size)
        a = a + 0.16 * (a - 128) * (1 - np.abs(a - 128) / 128)
        return np.clip(a + 2.2 * paper[..., None], 0, 255)
    F = flow_field(v, sun, style, rng)
    Z = zones(v)
    slack = 1.5 * lying(v).ravel()
    dim = 1 - lit.ravel()
    sky = v.what == 0
    mid = float(np.median(v.depth[~sky])) if (~sky).any() else 1.0

    def layer(img, c, step, length, dress, steps=6):
        P, col, z, at = stroke_layer(
            img, F, Z, slack, step * u, length * u, rng, steps)
        col, wd = dress(col, at, len(P))
        # broad and long in front, fine far away
        q = np.where(np.isinf(v.depth[at]), 1.0, np.clip(
            (mid / np.maximum(v.depth[at], 1e-6)) ** 0.3,
            0.6, 1.7))
        P = P[:, 3:4] + (P - P[:, 3:4]) * q[:, None, None] \
            if steps == 6 else P
        wd = wd * q
        # far things first
        o = np.argsort(-v.depth[at] * (1 + 0.1 * rng.random(
            len(P))), kind="stable") if step > 3 else None
        c.strokes(P, col, wd * u, rng, o)

    say(0.62, "painting")
    if style == "Segantini":
        # threads of pure colour side by side
        c = Canvas(mix(pic, hexa("a8663a")[0], 0.35), k)
        base = strong(pic, 1.05)

        def broad(col, at, n):
            return col * (0.92 + 0.12 * rng.random((n, 1))), 4.0

        def thread(col, at, n):
            r = rng.random(n)
            t = np.where(r < 0.5, 0.0, np.where(
                r < 0.75, 0.55, -0.55))
            q = hue_turn(strong(col, 1.2), t)
            sh = dim[at] > 0.5
            f = (r > 0.86)[:, None]
            q = np.where(f & sh[:, None], mix(
                q, hexa("4a55b0")[0], 0.55), q)
            q = np.where(f & ~sh[:, None], mix(
                q, hexa("ffe9a0")[0], 0.55), q)
            q = q * (0.86 + 0.28 * rng.random((n, 1)))
            return q, 1.15 + 0.5 * rng.random(n)
        layer(base, c, 5.0, 34, broad)
        say(0.72, "painting")
        layer(base, c, 2.4, 30, thread)
        say(0.86, "painting")
        layer(base, c, 3.0, 20, thread)
        a = c.picture(size, 0.55)
    elif style == "Kirchner":
        # few strong colours, angular strokes, dark contours
        b = strong(pic, 1.0)
        q = ndimage.gaussian_filter(b, (1.5 * u, 1.5 * u, 0))
        lev = 44.0
        y = q @ np.array([0.299, 0.587, 0.114])
        t = np.floor(y / lev + 0.5) * lev * 0.95 + 8
        q = strong(q * (t / np.maximum(y, 1.0))[..., None], 1.04)
        c = Canvas(q, k)

        def slab(col, at, n):
            j = hue_turn(col, 0.35 * (rng.random(n) - 0.5))
            return j * (0.88 + 0.22 * rng.random((n, 1))), \
                5.0 + 5.0 * rng.random(n)

        def hatch(col, at, n):
            r = rng.random(n)
            j = hue_turn(strong(col, 1.0), np.where(
                r < 0.25, 0.8, np.where(r < 0.45, -0.7, 0.0)))
            d = (dim[at] > 0.5) & (r > 0.72)
            j = np.where(d[:, None], hexa("1b1c50")[0], j)
            j = np.where((r > 0.95)[:, None] & ~d[:, None]
                         & ~sky[at][:, None],
                         hexa("ffe45c")[0], j)
            return j, 1.6 + 2.6 * rng.random(n)
        layer(q, c, 7.5, 44, slab, 2)
        say(0.76, "painting")
        layer(q, c, 7.0, 30, hatch, 2)
        a = c.picture(size, 0.35)
        e = to_size(outlines(v, max(2.0, 3.2 * u)), size)
        a = put_lines(a, np.clip(e, 0, 1), "14163c", 0.92)
    elif style == "Turner":
        # everything dissolves in the light
        far = np.where(np.isinf(v.depth), 1.0, np.clip(
            v.depth / np.percentile(v.depth[~sky], 80)
            if (~sky).any() else 1.0, 0, 1)).reshape(pic.shape[:2])
        b1 = ndimage.gaussian_filter(pic, (3 * u, 3 * u, 0))
        b2 = ndimage.gaussian_filter(pic, (12 * u, 12 * u, 0))
        f = far[..., None]
        b = mix(mix(pic, b1, 0.6), mix(b1, b2, 0.6), f)
        c = Canvas(b, k)

        def wash(col, at, n):
            j = hue_turn(col, 0.3 * (rng.random(n) - 0.5))
            return j * (0.95 + 0.1 * rng.random((n, 1))), \
                5.0 + 9.0 * rng.random(n)

        def touch(col, at, n):
            r = rng.random((n, 1))
            y = (dim[at] < 0.5)[:, None]
            j = np.where((r > 0.8) & y, mix(col, hexa(
                "fff6d0")[0], 0.5), np.where(r < 0.12, mix(
                    col, hexa("a8604a")[0], 0.25), np.where(
                        r > 0.8, mix(col, hexa("6f86a8")[0],
                                     0.35), col)))
            return j * (0.94 + 0.12 * rng.random((n, 1))), \
                1.6 + 2.6 * rng.random(n)
        layer(b, c, 8.0, 70, wash)
        w = c.picture((W, v.H), 0)
        w = mix(ndimage.gaussian_filter(w, (3 * u, 3 * u, 0)), b,
                0.35)
        say(0.78, "painting")
        c = Canvas(w, k)
        layer(w, c, 6.0, 30, touch)
        a = c.picture(size, 0.30)
        g = to_size(w, size)
        t = to_size(far, size)[..., None]
        a = mix(a, g, np.clip(0.25 + 0.4 * t, 0, 1))
    elif style == "Hodler":
        # calm planes, parallel strokes, a blue contour
        b = strong(ndimage.gaussian_filter(
            pic, (1.6 * u, 1.6 * u, 0)), 1.2)
        c = Canvas(b, k)

        def plane(col, at, n):
            return col * (0.95 + 0.1 * rng.random((n, 1))), \
                3.0 + 3.0 * rng.random(n)

        def line(col, at, n):
            r = rng.random((n, 1))
            j = np.where((r > 0.75) & (dim[at] > 0.5)[:, None],
                         mix(col, hexa("2f62a8")[0], 0.45), col)
            return j * (0.93 + 0.14 * rng.random((n, 1))), \
                1.2 + 1.2 * rng.random(n)
        layer(b, c, 5.0, 60, plane)
        say(0.78, "painting")
        layer(b, c, 5.0, 52, line)
        a = c.picture(size, 0.25)
        e = to_size(outlines(v, max(1.0, 2.4 * u)), size)
        a = put_lines(a, np.clip(e, 0, 1), "27508c", 0.75)
    else:
        # flat colours, thin lines, sky printed in a gradient
        b = ndimage.gaussian_filter(pic, (1.2 * u, 1.2 * u, 0))
        y = b @ np.array([0.299, 0.587, 0.114])
        lev = 26.0
        t = np.floor(y / lev) * lev + 0.55 * lev
        q = b * (t / np.maximum(y, 1.0))[..., None]
        q = np.where(sky.reshape(y.shape)[..., None], b, q)
        a = to_size(ndimage.median_filter(q, (3, 3, 1)), size)
        e = to_size(outlines(v, max(1.0, 1.3 * u)), size)
        a = put_lines(a, np.clip(e, 0, 1), "2b3440", 0.85)
        # grain of the block
        r = soft_noise((size[1], size[0]), 1.0, rng)
        r = ndimage.gaussian_filter1d(r, 14, axis=1)
        a = a * (1 + 0.10 * r / max(r.std(), 1e-9) * 0.35)[
            ..., None]
    return np.clip(a + 1.6 * paper[..., None], 0, 255)
