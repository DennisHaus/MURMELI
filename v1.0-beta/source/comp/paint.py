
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
    dict(name="Kirchner", sun=(290, 34), haze=0.12, clouds=0.5,
         sky=hexa("eda9b8", "9c97d0", "3f58a8"), mist="a898cc",
         glow="ffd766", ground=("b9c44a", "1f7f80"),
         patch="ea8fa6", steep=("d877a8", "36429a"),
         tree=("1f8f7c", "17245c"), house=("ee9a3a", "8a2348"),
         water=("58a8d4", "2a358c"), cloud=("f8cfc4", "7f66b4")),
    dict(name="Turner blue", sun=(100, 9), haze=0.8, clouds=0.3,
         sky=hexa("f7e6b4", "d5dcd6", "9bb6cc"), mist="d5dbd8",
         glow="fff3c4", ground=("c3c9b4", "56749c"),
         patch="d9d0ae", steep=("bccad0", "4d6f9e"),
         tree=("8c9c88", "3a5272"), house=("e9dcc0", "6c7890"),
         water=("d3dcdc", "7f9cb8"), cloud=("fbf3dc", "a9bccb")),
    dict(name="Hodler", sun=(215, 30), haze=0.55, clouds=0.5,
         sky=hexa("f7ebbc", "b4d3dc", "5597c8"), mist="8db4de",
         glow="fff4c8", ground=("cfcf76", "5d9180"),
         patch="dfcb8a", steep=("c9cfe4", "4672ae"),
         tree=("5f8f5c", "24506e"), house=("edd3a4", "6f6a98"),
         water=("9ccfe0", "3778b4"), cloud=("fffcf0", "c3cfe2")),
    dict(name="woodblock", sun=(120, 30), haze=0.45, clouds=0.3,
         sky=hexa("f2d6b8", "dfe0cc", "2f5d8c"), mist="e6dec8",
         glow="ea7a5c", ground=("c3c48c", "7f9a7c"),
         patch="d8cc9a", steep=("d9cdb4", "7c90a0"),
         tree=("5f7f62", "2c4c50"), house=("d98c62", "6a5a64"),
         water=("8fb4c4", "2f5d8c"), cloud=("f6eedc", "d8d6c8")),
    dict(name="Turner red", sun=(268, 7), haze=0.8, clouds=0.35,
         sky=hexa("f9e0a8", "efd0b4", "a9b8cc"), mist="edd3c4",
         glow="fff0b8", ground=("dc9c84", "9484a4"),
         patch="e4b494", steep=("d87e70", "8f78a4"),
         tree=("a8805c", "5a5268"), house=("f2d6a8", "80687c"),
         water=("f0d0a4", "8f92ac"), cloud=("fdeccc", "b09aa8")),
    dict(name="pencil", sun=(235, 32), haze=0.35, clouds=0.4,
         sky=hexa("f6f4ec", "efeee8", "d6d5d0"), mist="f2f0e9",
         glow="fffdf6", ground=("efece2", "98958f"),
         patch="e6e2d6", steep=("e4e0d6", "7e7b76"),
         tree=("b4b1a8", "4c4a47"), house=("f4f1e8", "8c8882"),
         water=("e9eaea", "a4a6a8"), cloud=("fbf9f2", "b9b8b4")),
    dict(name="points", sun=(235, 30), haze=0.25, clouds=0.0,
         sky=hexa("0b0f16", "0b0f16", "0b0f16"), mist="38506a",
         glow="5a7088", ground=("d9d2b4", "35506c"),
         patch="c4d0a8", steep=("e4d4c4", "4c5878"),
         tree=("9ccc74", "1f6458"), house=("ffb877", "8a5470"),
         water=("4fa4d8", "2a5c94"), cloud=("0b0f16", "0b0f16")),
    dict(name="points, white", sun=(235, 32), haze=0.35,
         clouds=0.0,
         sky=hexa("f8f7f3", "f8f7f3", "f8f7f3"), mist="d3dade",
         glow="e6e6e0", ground=("a89c80", "4a5866"),
         patch="98a07c", steep=("a8968c", "4c5266"),
         tree=("5c8a50", "1c4840"), house=("c8683c", "5c3044"),
         water=("5c94b8", "2c5c84"), cloud=("f8f7f3", "f8f7f3")),
]
# roofs: light and shade
ROOFS = dict(zip([m["name"] for m in MANNERS], (
    ("c48a72", "644c52"), ("c06a48", "52345c"),
    ("dc4a34", "6a1746"), ("bf9c84", "566080"),
    ("cc8464", "6c4a70"), ("6c7880", "3c4854"),
    ("c46c54", "684460"), ("cbc6ba", "66625c"),
    ("ff8a5c", "8c4060"), ("b04c34", "54283c"))))
for _m in MANNERS:
    _m["roof"] = ROOFS[_m["name"]]
# the pigment for maps and lines of water
INKS = dict(zip([m["name"] for m in MANNERS], (
    "4f88b4", "2a6cac", "2846b0", "2460c4", "2f78c4", "2a5a8c",
    "5c4f9a", "2f5fa0", "56c8ff", "1f6fc8")))
for _m in MANNERS:
    _m["ink"] = INKS[_m["name"]]


for _m in MANNERS:
    # up to which steepness the ground is green
    _m["slope"] = np.array(
        [0.84, 0.97] if _m["name"] in ("Kirchner", "Hodler")
        else [0.62, 0.86])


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
        self.maps = []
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
        self.high = max(float(np.nanmax(z)),
                        self.low + 0.01 * cell)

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

    def modelling(self, sun):
        """Light on the forms of the land, each size of form as
        strong as the others: about -2 (shade) to 2 (light)."""
        d = np.array(sun[:2]) / max(np.hypot(*sun[:2]), 1e-6)
        t = np.zeros(self.z.shape)
        for s, w in ((2.0, 0.55), (6.0, 0.8), (18.0, 1.0)):
            if s > 0.2 * min(self.z.shape):
                break
            a = ndimage.gaussian_filter(self.full, s)
            gy, gx = np.gradient(a, self.cell)
            b = -(gx * d[0] + gy * d[1])
            # the general slope of the site does not count
            b -= ndimage.gaussian_filter(b, 3.0 * s)
            # flat land stays flat
            q = max(float(b[self.ok].std()), 0.012)
            t += w * np.clip(b / q, -2.5, 2.5)
        return np.clip(t / 1.35, -2.2, 2.2)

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
        self.cell, self.unit = 1.0, 1.0
        self.map = self.wash = self.crowns = self.houses = None
        self.cloud = None
        self.cast, self.air = np.ones(n), np.zeros(n)
        self.relief = 1.0
        self.tint = np.array([90.0, 110.0, 150.0])
        self.tone = np.zeros(n)
        self.meadow = np.zeros(n)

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

    def see_lake(self, poly, h):
        """Level water inside a closed line, with a sharp shore."""
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (h - self.o[2]) / self.D[:, 2]
        k = np.flatnonzero((t > 1e-6) & (t < self.depth))
        if not k.size:
            return
        p = self.o + self.D[k] * t[k][:, None]
        lo, hi = poly.min(0), poly.max(0)
        q = ((p[:, 0] > lo[0]) & (p[:, 0] < hi[0])
             & (p[:, 1] > lo[1]) & (p[:, 1] < hi[1]))
        k, p = k[q], p[q]
        if not k.size:
            return
        k = k[in_poly(p[:, :2], poly)]
        self.depth[k] = t[k]
        self.what[k] = WATER
        self.N[k] = [0.0, 0.0, 1.0]
        self.own[k] = np.nan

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

    def trim(self):
        """Crowns get a closed outline: no loose leaves, no pin
        holes."""
        m = (self.what == TREE).reshape(self.H, self.W)
        if not m.any():
            return
        s = max(3, int(round(self.W / 170.0)))
        f = ndimage.uniform_filter(m.astype(float), s) > 0.5
        for a, b in ((m & ~f, ~m), (~m & f, m)):
            # holes: only sky and ground right behind the crown
            if not a.any() or not b.any():
                continue
            j, i = ndimage.distance_transform_edt(
                ~b, return_distances=False, return_indices=True)
            k = np.flatnonzero(a)
            q = (j * self.W + i).ravel()[k]
            ok = (self.what[k] == TREE) | (
                self.depth[k] >= self.depth[q])
            k, q = k[ok], q[ok]
            for r in (self.depth, self.what, self.N, self.own,
                      self.form, self.far):
                r[k] = r[q]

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


def long_clouds(D, clouds, rng):
    """Hodler: long flat clouds, parallel, one above another."""
    az = np.arctan2(D[:, 0], D[:, 1])
    el = np.arcsin(np.clip(D[:, 2], -1, 1))
    a, lit = np.zeros(len(D)), np.ones(len(D))
    n = int(3 + 13 * clouds)
    for r in np.linspace(0.10, 0.62, n)[::-1]:
        for _ in range(6):
            c = rng.uniform(-math.pi, math.pi)
            w = rng.uniform(0.09, 0.26) * (1.15 - r)
            e = r + rng.uniform(-0.02, 0.02)
            d = np.mod(az - c + math.pi, 2 * math.pi) - math.pi
            k = np.flatnonzero((np.abs(d) < 1.2 * w)
                               & (np.abs(el - e) < 0.5 * w))
            if not k.size:
                continue
            x, y = d[k] / w, (el[k] - e) / w
            # round heads side by side on a level base
            top = np.zeros(k.size)
            for b in np.linspace(-0.8, 0.8, 6):
                b += rng.uniform(-0.1, 0.1)
                s = rng.uniform(0.18, 0.34)
                t = 1 - ((x - b) / s) ** 2
                top = np.maximum(top, s * 0.75 * (
                    1.1 - b * b) * np.sqrt(np.maximum(t, 0)))
            low = -0.035 * np.sqrt(np.maximum(
                1 - (x / 1.0) ** 2, 0))
            q = np.minimum(top - y, y - low)
            q = np.where(top > 0, q, -1.0)
            q = smooth01(q, 0.0, 0.03)
            a[k] = np.maximum(a[k], q)
            f = smooth01(y / np.maximum(top, 0.05), 0.05, 0.6)
            lit[k] = mix(lit[k], f, q)
    return a, lit


def paint_sky(D, m, sun, clouds, rng):
    """Colour of the sky in the directions D, and how near the
    sun they are."""
    D = D / np.linalg.norm(D, axis=1)[:, None]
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
    if m["name"] == "Hodler":
        cover, lit = long_clouds(D, clouds, rng)
        cover = 0.94 * cover
    c = mix(c, mix(cc[1], cc[0], lit[:, None]), cover[:, None])
    near = np.clip(D @ sun, 0, 1)
    k = 0.75 * near ** 40 + 0.45 * near ** 6
    c = mix(c, hexa(m["glow"])[0], np.clip(k, 0, 1)[:, None])
    return c, near


def over(a, ca, b, cb):
    """Pigment b (share, colour) over pigment a."""
    t = 1 - (1 - a) * (1 - b)
    f = (b / np.maximum(t, 1e-6))[:, None]
    return t, np.where(t[:, None] > 0, mix(ca, cb, f), cb)


def light_scene(v, g, m, sun, haze, keep, snow, clouds, rng,
                size):
    """The lit picture (h, w, 3), before the painting."""
    sk = int(rng.integers(1 << 30))
    pic, near = paint_sky(v.D, m, sun, clouds,
                          np.random.default_rng(sk))
    sky = pic.copy()
    k = np.flatnonzero(v.what > 0)
    lit = np.ones(v.what.size)
    if k.size:
        p = v.places(k)
        w = v.what[k]
        sh = sunlight(g, p, sun, np.where(
            w == TREE, 1.2, 0.35)[:, None] * g.cell,
            v.N[k] * (1.5 * g.cell * (w == HOUSE))[:, None])
        # a cell of the raster is large when near: soft edges,
        # each material for itself
        e = v.W / 1000.0
        q = smooth01(v.px * g.cell / v.depth[k], 2.0, 14.0)
        for i in np.unique(w):
            if i == TREE:
                continue
            m0 = np.zeros(v.what.size)
            m0[k[w == i]] = 1.0
            s0 = np.zeros(v.what.size)
            s0[k] = sh
            m0 = m0.reshape(v.H, v.W)
            s0 = s0.reshape(v.H, v.W) * m0
            wide = (3 * e, 8 * e) if i == GROUND else (
                5 * e, 5 * e)
            r = [(ndimage.gaussian_filter(s0, b)
                  / np.maximum(ndimage.gaussian_filter(m0, b),
                               1e-3)).ravel()[k]
                 for b in (0.8 * e, wide)]
            sh = np.where(w == i, mix(r[0], r[1], q), sh)
        if m["name"] in ("Hodler", "Kirchner", "woodblock"):
            sh = smooth01(sh, 0.38, 0.62)
        n = v.N[k]
        lam = np.clip(n @ sun, 0, 1)
        lam = np.where(w == TREE, 0.35 + 0.65 * lam, lam)
        ref = max(sun[2], 0.18)
        s = np.clip(lam / (lam + 0.55 * ref) * 1.25, 0, 1) * sh
        # hills and hollows are modelled more than they are
        to = np.zeros(k.size)
        v.tint = hexa(m["ground"][1])[0]
        v.level = np.zeros(v.what.size)
        v.level[k] = p[:, 2]
        for a, i in ((g, ~v.far[k]), (g.around, v.far[k])):
            i = np.flatnonzero(i & (w == GROUND))
            if a is not None and i.size:
                to[i] = a.at(a.modelling(sun), p[i, 0], p[i, 1])
                v.level[k[i]] = ndimage.map_coordinates(
                    ndimage.gaussian_filter(a.full, 2.5),
                    [(p[i, 1] - a.y0) / a.cell - 0.5,
                     (p[i, 0] - a.x0) / a.cell - 0.5],
                    order=3, mode="nearest")
        v.tone = np.zeros(v.what.size)
        v.tone[k] = to
        i = np.flatnonzero((w == TREE) & ~v.far[k])
        if i.size:
            f = smooth01(v.depth[k[i]] / v.px
                         * v.unit, 0.05, 0.3)
            to[i] = 0.8 * f * g.at(g.modelling(sun), p[i, 0],
                                   p[i, 1])
        s = np.clip(s + (0.09 if m["name"].startswith(
            "Turner") else 0.17) * v.relief * to * (
            0.35 + 0.65 * sh), 0, 1)
        S = np.ones(v.what.size)
        S[k] = s
        lit = S
        ao = g.at(g.ao, p[:, 0], p[:, 1])
        amb = (0.72 + 0.28 * n[:, 2]) * np.where(w == GROUND,
                                                  ao, 1.0)
        L = np.zeros((k.size, 3))
        A = np.zeros((k.size, 3))
        q = v.form[k, 2] if m["name"] in (
            "Kirchner", "Hodler") else n[:, 2]
        flat = smooth01(q, *m["slope"])
        for i, key in ((GROUND, "ground"), (TREE, "tree"),
                       (HOUSE, "house"), (WATER, "water")):
            q = w == i
            if q.any():
                L[q], A[q] = hexa(*m[key])
        # small houses need their roof to be seen as houses
        q = smooth01(n[:, 2], 0.25, 0.45) * (w == HOUSE)
        q = (q * smooth01(v.depth[k] / v.px * v.unit, 0.06,
                          0.35))[:, None]
        a, b = hexa(*m["roof"])
        L, A = mix(L, a, q), mix(A, b, q)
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
        v.map = v.wash = None
        if g.maps:
            # maps of analyses, in pigments
            wet = m["name"].startswith("Turner")
            vm, pig = np.zeros(k.size), np.zeros((k.size, 3))
            wm, wp = vm, pig
            here = (w == GROUND) & ~v.far[k]
            for val, own, much, thin in g.maps:
                q = np.clip(g.at(val, p[:, 0], p[:, 1]), 0, 1)
                q = q * here * much
                if own is None:
                    o = np.tile(hexa(m["ink"])[0], (k.size, 1))
                else:
                    o = g.at(own, p[:, 0], p[:, 1])
                f = q[:, None]
                if not thin:
                    # keeps its colours, all over
                    f = (much * here)[:, None]
                    L, A = mix(L, o, f), mix(A, 0.5 * o, f)
                elif wet:
                    # laid on later, as a wash of its own
                    wm, wp = over(wm, wp, q, o)
                else:
                    if own is not None:
                        f = f ** 0.6
                    L = mix(L, mix(L, o, 0.86) + 10 * (1 - f), f)
                    A = mix(A, 0.62 * o, 0.9 * f)
                vm, pig = over(vm, pig, q, o)
            v.map = np.zeros(v.what.size)
            v.pig = np.tile(hexa(m["ink"])[0], (v.what.size, 1))
            v.map[k], v.pig[k] = vm, pig
            if wet and wm.max() > 0:
                a = np.zeros(v.what.size)
                b = v.pig.copy()
                a[k], b[k] = wm, wp
                v.wash = (a.reshape(v.H, v.W),
                          b.reshape(v.H, v.W, 3))
        own = v.own[k]
        has = ~np.isnan(own[:, 0])
        if has.any() and keep > 0:
            o = own[has]
            g0 = o.mean(1, keepdims=True)
            o = np.clip(g0 + 1.25 * (o - g0), 0, 255) * 1.12
            L[has] = mix(L[has], o, keep)
            A[has] = mix(A[has], 0.42 * o + 0.3 * A[has], keep)
        c = mix(A * amb[:, None], L, s[:, None])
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
        if m["name"].startswith("Turner") and haze > 0:
            # mist lies at the foot of the mountains
            f = np.exp(-(p[:, 2] - g.low) / (0.16 * max(
                g.high - g.low, 1e-9)))
            f *= smooth01(z / ext, 0.05, 0.35) * (w != WATER)
            far = np.maximum(far, 0.75 * np.clip(f, 0, 1)
                             * min(1.0, haze))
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
        v.meadow = np.zeros(v.what.size)
        q = np.where(has, 1 - keep, 1.0) * (w == GROUND)
        if v.map is not None:
            q = q * (1 - v.map[k])
        v.meadow[k] = q * (1 - far) * (0.35 + 0.65 * flat)
        v.air = np.zeros(v.what.size)
        v.air[k] = far
        v.cast = np.ones(v.what.size)
        v.cast[k] = sh
        mist = mix(hexa(m["mist"])[0], hexa(m["glow"])[0],
                   0.7 * near[k][:, None] ** 5)
        back = mix(mist, sky[k], 0.25)
        pic[k] = mix(c, back, far[:, None])
    # water is a mirror, more so when seen flat
    q = np.flatnonzero(v.what == WATER)
    if q.size:
        d = v.D[q] * [1.0, 1.0, -1.0]
        up = np.clip(d[:, 2] / np.linalg.norm(d, axis=1), 0, 1)
        r, _ = paint_sky(d, m, sun, clouds,
                         np.random.default_rng(sk))
        o = v.places(q)
        o[:, 2] += 0.3 * g.cell
        for a in (g, g.around):
            if a is None:
                continue
            t = march(a, a.top, o, d, 2 * a.cell, 60.0 * size
                      * g.cell, a.high, 0.004, 1.0)
            j = np.flatnonzero(np.isfinite(t))
            if not j.size:
                continue
            x, y, z = v.project(o[j] + d[j] * t[j][:, None])
            i0 = np.clip(x, 0, v.W - 1).astype(int)
            j0 = np.clip(y, 0, v.H - 1).astype(int)
            i1 = j0 * v.W + i0
            see = (z > 0) & (v.what[i1] > 0) & (
                v.what[i1] != WATER)
            r[j[see]] = pic[i1[see]]
            # what only the water sees: in its own shadow
            u = o[j] + d[j] * t[j][:, None]
            u = u[:, 2] > a.at(a.full, u[:, 0], u[:, 1]) + (
                1.5 * a.cell)
            r[j[~see]] = np.where(
                u[:, None], hexa(m["tree"][1])[0],
                hexa(m["ground"][1])[0])[~see]
        f = (0.30 + 0.62 * (1 - up) ** 4)[:, None]
        pic[q] = mix(pic[q], r * 0.94, f)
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
        if n == 0:
            return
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
    w = v.what.reshape(H, W)
    if (w == TREE).any():
        # crowns as wholes, not leaf by leaf
        s = max(3, int(round(W / 130.0)) | 1)
        z = np.where(w == TREE, ndimage.median_filter(
            z, size=s), z)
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
    a = ndimage.minimum_filter(w, size=3)
    same = ((a == ndimage.maximum_filter(w, size=3))
            & ((a == GROUND) | (a == WATER)))
    # and only when the ground behind is much farther away
    m = np.where(np.isinf(v.depth), 0.0, v.depth).reshape(H, W)
    m = smooth01(np.minimum(e, 3.0) * m, 25 * v.cell,
                 80 * v.cell)
    crown = (a == TREE) & (ndimage.maximum_filter(
        w, size=3) == TREE)
    e = np.where(crown, 0.8 * smooth01(e, 0.14, 0.40), e)
    # the edges of a house, where wall and roof meet
    N = v.N.reshape(H, W, 3)
    h = w == HOUSE
    c = np.zeros((H, W))
    for b in (0, 1):
        q1 = (N * np.roll(N, 1, axis=b)).sum(2)
        q2 = h & np.roll(h, 1, axis=b)
        c = np.maximum(c, q2 * smooth01(1 - q1, 0.03, 0.12))
    # what is far away is drawn with a finer line
    f = np.where(np.isfinite(v.depth), v.depth, 0.0).reshape(
        H, W) / v.px * v.unit
    f = np.clip(0.22 / np.maximum(f, 1e-6), 0.25, 1.0)
    fold = 0.7 * c * f
    e = np.where(same, m * smooth01(e - 2.5 * q, 0.30, 0.55),
                 np.where(crown, e,
                          smooth01(e - 2.5 * q, 0.03, 0.12)))
    e = np.maximum(e, fold)
    e = e * (1 - smooth01(ndimage.maximum_filter(
        v.gone.reshape(H, W), size=5), 0.3, 0.8))
    a = ndimage.maximum_filter(e, size=max(1, int(wide)))
    a = ndimage.gaussian_filter(a, 0.35 * wide)
    near = ndimage.maximum_filter(np.where(h, f, 0.0), size=3)
    if (near > 0).any() and near[near > 0].min() < 0.9:
        b = ndimage.gaussian_filter(e * near ** 0.5, 0.4)
        q = np.where(h, 1.0, 0.0)
        q = ndimage.maximum_filter(q, size=max(3, int(
            2 * wide) | 1)) * (ndimage.maximum_filter(np.where(
                h, 1 - f, 0.0), size=max(3, int(2 * wide) | 1)))
        a = mix(a, b, q)
    return a


def crowns(v, g, sun, size, u, rng):
    """The crowns of a forest seen from afar, each one round
    with a lit and a dark side: (light -1 to 1, edges 0-1) in
    the size of the picture, or None."""
    from PIL import Image, ImageDraw
    tall = g.top - g.full
    if not (v.what == TREE).any() or tall.max() <= 0:
        return None
    c = ndimage.gaussian_filter(np.where(
        tall * v.unit > 2.0, g.top, g.full), 0.6)
    s = size[0] / float(v.W)
    r0 = 3.4 * u                 # the smallest crown, pixels
    X, R_, T = [], [], []
    ny, nx = c.shape
    cell = g.cell * v.unit
    w = max(3, int(round(5.0 / cell)) | 1)
    while w * g.cell < 0.1 * g.cell * max(ny, nx):
        top = (c == ndimage.maximum_filter(c, size=w)) & (
            tall * v.unit > 2.5)
        j, i = np.nonzero(top)
        P = np.column_stack([
            g.x0 + (i + 0.5 + rng.uniform(-0.3, 0.3, i.size))
            * g.cell, g.y0 + (j + 0.5 + rng.uniform(
                -0.3, 0.3, i.size)) * g.cell, c[j, i]])
        x, y, z = v.project(P)
        r = 0.62 * w * g.cell * v.px / np.maximum(z, 1e-6)
        ok = (z > 0) & (x > -9) & (y > -9) & (x < v.W + 9) & (
            y < v.H + 9) & (r >= r0)
        # each distance has its own size of crowns
        ok &= (r < 1.75 * r0) | (len(X) == 0)
        q = np.clip(y, 0, v.H - 1).astype(int) * v.W + np.clip(
            x, 0, v.W - 1).astype(int)
        # hidden behind a hill or a house
        ok &= z < v.depth[q] + 0.02 * z + 3.0 * w * g.cell
        if ok.any():
            X.append(np.column_stack([x, y, z])[ok])
            R_.append(np.minimum(r[ok], 16 * r0)
                      * rng.uniform(0.72, 1.22, int(ok.sum())))
            T.append(rng.uniform(0.75, 1.15, int(ok.sum())))
        w = int(round(w * 1.6)) | 1
    if not X:
        return None
    X, r, t = np.concatenate(X), np.concatenate(R_), \
        np.concatenate(T)
    # near ones are painted leaf by leaf already
    t = t * smooth01(X[:, 2] / v.px * v.unit, 0.2, 0.45)
    q = t > 0.02
    if not q.any():
        return None
    X, r, t = X[q], r[q], t[q]
    o = np.argsort(-X[:, 2])
    X, r, t = X[o] * [s, s, 1.0], r[o] * s, t[o]
    side = np.array([sun @ v.r, -(sun @ v.u)])
    side = side / max(np.hypot(*side), 0.35)
    f = 2 if size[0] <= 3000 else 1
    im = Image.new("L", (size[0] * f, size[1] * f), 128)
    ed = Image.new("L", im.size, 0)
    d, e = ImageDraw.Draw(im), ImageDraw.Draw(ed)
    a0 = np.degrees(np.arctan2(-side[1], -side[0]))
    lw = max(1, int(round(0.9 * u * s * f)))
    for (x, y, _), b, h in zip((X * [f, f, 1.0]).tolist(), (
            r * f).tolist(), t.tolist()):
        if h <= 0.02:
            continue
        q = 0.86 * b
        d.ellipse([x - b, y - q, x + b, y + q],
                  fill=int(128 - 92 * h))
        x1, y1 = x + 0.20 * b * side[0], y + 0.20 * b * side[1]
        d.ellipse([x1 - 0.80 * b, y1 - 0.8 * q, x1 + 0.80 * b,
                   y1 + 0.8 * q], fill=int(128 + 22 * h))
        x1, y1 = x + 0.38 * b * side[0], y + 0.38 * b * side[1]
        d.ellipse([x1 - 0.46 * b, y1 - 0.46 * q, x1 + 0.46 * b,
                   y1 + 0.46 * q], fill=int(128 + 78 * h))
        e.ellipse([x - b, y - q, x + b, y + q], fill=0)
        e.arc([x - b, y - q, x + b, y + q], a0 - 105, a0 + 105,
              fill=int(min(255, 215 * h)), width=lw)
    K = np.asarray(im.resize(size, Image.LANCZOS), float) / 128
    E = np.asarray(ed.resize(size, Image.LANCZOS), float) / 255
    m = to_size((v.what == TREE).reshape(v.H, v.W) * 1.0, size)
    m = smooth01(m, 0.35, 0.75) * (1 - np.clip(to_size(
        v.gone.reshape(v.H, v.W), size), 0, 1))
    # the haze takes the contrast of far ones
    return (K - 1) * m, E * m


def plant(a, v, m, u, rng):
    """Lays the crowns into a painting, each manner its way."""
    if v.crowns is None:
        return a
    K, E = v.crowns
    name = m["name"]
    if name == "pencil":
        return a * (1 - 0.62 * E - 0.16 * np.clip(-K, 0, 1))[
            ..., None]
    wet = name.startswith("Turner")
    if wet:
        K = ndimage.gaussian_filter(K, 0.9 * u)
    lit, dark = np.clip(K, 0, 1), np.clip(-K, 0, 1)
    f = dict(light=0.8, Segantini=0.6, Kirchner=1.15,
             Hodler=0.9, woodblock=0.8).get(name, 0.6)
    hi, lo = hexa(*m["tree"])
    hi = np.clip(1.12 * hi + (hexa("ffe9a0")[0] - hi) * 0.22, 0,
                 255)
    a = mix(a, a * (0.45 + 0.55 * lo / max(lo.max(), 1.0)),
            np.clip(1.15 * f * dark, 0, 1)[..., None])
    a = mix(a, mix(np.maximum(a, 0.5 * hi), hi, 0.55),
            np.clip(1.1 * f * lit, 0, 1)[..., None])
    if name in ("woodblock", "Kirchner"):
        a = mix(a, 0.35 * lo, (0.55 * E)[..., None])
    return a


def small_houses(v, meshes, sun):
    """Houses seen from afar: faces and edges in the picture,
    to be drawn at the end. meshes: [(V, F, what, colours)]"""
    out = []
    for V, F, what, _ in meshes:
        if what != HOUSE or not len(F):
            continue
        V, F = np.asarray(V, float), np.asarray(F)[:, :3]
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        n = np.cross(B - A, C - A)
        a = np.linalg.norm(n, axis=1)
        ok = a > 1e-9
        F, A, B, C, n = F[ok], A[ok], B[ok], C[ok], n[ok]
        n /= a[ok][:, None]
        c = (A + B + C) / 3.0
        n *= np.where(((v.o - c) * n).sum(1) < 0, -1, 1)[:, None]
        x, y, z = v.project(c)
        j = np.clip(y, 0, v.H - 1).astype(int) * v.W + np.clip(
            x, 0, v.W - 1).astype(int)
        far = z / v.px * v.unit > 0.09
        t = 2.5 / v.unit + 0.012 * z
        ok = far & (z > 0) & (x > -20) & (y > -20) & (
            x < v.W + 20) & (y < v.H + 20) & (
                z < v.depth[j] + t)
        # both faces of a thin wall: the one behind is hidden
        x, y, z0 = v.project(V)
        P = np.column_stack([x, y])
        # edges between planes, each once
        E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]],
                               F[:, [2, 0]]]), axis=1)
        k = np.tile(np.arange(len(F)), 3)
        o = np.lexsort((E[:, 1], E[:, 0]))
        E, k = E[o], k[o]
        same = np.r_[(E[1:] == E[:-1]).all(1), False]
        flat = np.zeros(len(E), bool)
        i = np.flatnonzero(same)
        q = np.abs((n[k[i]] * n[k[i + 1]]).sum(1)) > 0.94
        flat[i[q]] = True
        flat[i[q] + 1] = True
        e = np.flatnonzero(~flat & ok[k])
        out.append(dict(
            P=P[F[ok]], z=z[ok], roof=n[ok, 2] > 0.3,
            sun=np.clip(n[ok] @ sun, 0, 1), at=j[ok],
            E=P[E[e]], ez=z[k[e]]))
    return out


def settle(a, v, m, u, rng):
    """Draws the small houses into a painting: roofs, walls and
    fine edges, softer in the watercolour."""
    from PIL import Image, ImageDraw
    if not v.houses:
        return a
    name = m["name"]
    H, W = a.shape[:2]
    f = 2 if W <= 3000 else 1
    s = W * f / float(v.W)
    im = Image.new("RGB", (W * f, H * f), (0, 0, 0))
    ma = Image.new("L", im.size, 0)
    d, e = ImageDraw.Draw(im), ImageDraw.Draw(ma)
    wall, roof = hexa(*m["house"]), hexa(*m["roof"])
    if name == "pencil":
        wall = roof = hexa("fbf8ee", "8f8c86")
    ink = dict(Kirchner="1a1638", Hodler="3a4c86", pencil="2e2d2e",
               Segantini="4a3f6a", woodblock="2b3440").get(
                   name, "6b6470")
    ink = tuple(int(q) for q in hexa(ink)[0])
    much = dict(Segantini=0.55, light=0.9, Hodler=0.9, pencil=1.0,
                Kirchner=0.92, woodblock=0.92).get(name, 0.95)
    wide = max(1, int(round(0.55 * u * f)))
    todo = []
    for q in v.houses:
        t = smooth01(q["sun"], 0.05, 0.6) * (
            0.25 + 0.75 * v.cast[q["at"]])
        c = np.where(q["roof"][:, None], mix(
            roof[1], roof[0], t[:, None]), mix(
                wall[1], wall[0], t[:, None]))
        w = 255 * much * (1 - 0.6 * v.air[q["at"]])
        # far ones first, an edge right after its face
        for z, P, b, g in zip(q["z"].tolist(), (
                q["P"] * s).reshape(-1, 6).tolist(),
                np.rint(c).astype(int).tolist(),
                np.rint(w).astype(int).tolist()):
            todo.append((-z, 0, P, tuple(b), g))
        i = 255 * much
        for z, P in zip(q["ez"].tolist(), (
                q["E"] * s).reshape(-1, 4).tolist()):
            todo.append((-z * 0.9985, 1, P, ink, int(i)))
    todo.sort(key=lambda q: q[0])
    line = not name.startswith("Turner")
    for _, k, P, c, g in todo:
        if k == 0:
            d.polygon(P, fill=c, outline=c)
            e.polygon(P, fill=g, outline=g)
        elif line:
            d.line(P, fill=c, width=wide)
            # never where there is no house
    b = np.asarray(im.resize((W, H), Image.LANCZOS), float)
    t = np.asarray(ma.resize((W, H), Image.LANCZOS), float) / 255
    # what stands in front, trees and hills, covers them
    q = (v.what == HOUSE).reshape(v.H, v.W) * 1.0
    q = ndimage.maximum_filter(q, size=3)
    t = t * smooth01(to_size(q, (W, H)), 0.25, 0.7)
    if name.startswith("Turner"):
        t = ndimage.gaussian_filter(t, 0.8 * u)
        b = ndimage.gaussian_filter(b, (0.8 * u, 0.8 * u, 0))
        b = b / np.maximum(ndimage.gaussian_filter(np.asarray(
            ma.resize((W, H), Image.LANCZOS), float) > 8.0,
            0.8 * u, output=float), 0.2)[..., None]
        # transparent colour on the paper
        t = t * (1 + 0.10 * soft_noise((H, W), 6 * u, rng))
        return mix(a, np.clip(b, 0, 255), np.clip(t, 0, 0.9)[
            ..., None])
    # the grain of the painting stays
    y = grey(a)
    g = np.clip(y / np.maximum(ndimage.gaussian_filter(
        y, 2.5 * u), 1.0), 0.8, 1.25)
    if name == "Segantini":
        b = b * g[..., None]
    return mix(a, np.clip(b, 0, 255), np.clip(t, 0, 1)[..., None])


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


def quiet(pic, v, r, times=2):
    """Smooths inside the forms, keeps their edges."""
    z = zones(v)
    a = pic
    for _ in range(times):
        n = np.zeros(z.shape)
        s = np.zeros(pic.shape)
        # shares of soft layers of depth and material
        lo, hi = float(z.min()), float(z.max())
        t = np.arange(lo, hi + 0.35, 0.35)
        for q in t:
            w = np.clip(1 - np.abs(z - q) / 0.35, 0, 1)
            if w.max() <= 0:
                continue
            g = ndimage.gaussian_filter(w, r)
            c = ndimage.gaussian_filter(a * w[..., None],
                                        (r, r, 0))
            s += c / np.maximum(g, 1e-4)[..., None] * w[
                ..., None]
            n += w
        a = s / np.maximum(n, 1e-6)[..., None]
    return a


def grey(a):
    return a @ np.array([0.299, 0.587, 0.114])


def steps(y, lev, soft):
    """Steps of tone with short soft passages."""
    q = y / lev
    f = np.floor(q)
    return (f + smooth01(q - f, 0.5 - soft, 0.5 + soft)) * lev


def wobble(a, amount, sigma, rng):
    """Edges as a hand draws them, not as a ruler."""
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    yy += amount * soft_noise((H, W), sigma, rng)
    xx += amount * soft_noise((H, W), sigma, rng)
    if a.ndim == 2:
        return ndimage.map_coordinates(a, [yy, xx], order=1,
                                       mode="nearest")
    return np.dstack([ndimage.map_coordinates(
        a[..., k], [yy, xx], order=1, mode="nearest")
        for k in range(a.shape[2])])


def watercolour(v, pic, F, size, u, rng):
    """Transparent washes on paper: few tones, wet passages,
    pigment that gathers at the edges and in the paper."""
    paper = np.array([250.0, 246.0, 234.0])
    sky = (v.what == 0).reshape(v.H, v.W)
    a = quiet(pic, v, 2.6 * u)
    a = mix(a, ndimage.gaussian_filter(a, (5 * u, 5 * u, 0)),
            np.where(sky, 0.9, 0.25)[..., None])
    # washes laid over each other, each with its own edge
    y = grey(a)
    H, W = y.shape
    t = np.zeros((H, W))
    rim = np.zeros((H, W))
    tones = np.percentile(y[~sky], (82, 60, 38, 18)) \
        if (~sky).any() else [180, 150, 120, 90]
    ys = ndimage.gaussian_filter(y, 1.5 * u)
    ys = wobble(ys, 1.6 * u, 6 * u, rng)
    for i, q in enumerate(tones):
        q = q + 5 * soft_noise((H, W), 30 * u, rng)
        w = smooth01(q - ys, -3.0, 5.0)
        # wet places: the edge runs out
        wet = smooth01(soft_noise((H, W), 26 * u, rng), 0.1, 1.0)
        w = mix(w, ndimage.gaussian_filter(w, 7 * u), wet)
        w = np.where(sky, 0.0, w)
        t += w
        e = w - ndimage.gaussian_filter(w, 2.2 * u)
        rim += np.clip(e, 0, 1) * (1 - wet)
    a = to_size(a, size)
    t, rim = to_size(t, size), to_size(rim, size)
    s = to_size(sky.astype(float), size)
    k = size[0] / float(W)
    sh = (size[1], size[0])
    dens = -np.log(np.clip(a / paper, 0.03, 0.995))
    # even tone inside the washes
    mean = 0.42 + 0.17 * t
    g = mean / 0.95
    dens = dens * mix(g, 1.0, np.clip(s, 0, 1))[..., None]
    # shade on the land is blue or violet, never grey
    h = -np.log((v.tint + 4) / 254.0)
    h = h / h.mean()
    d = dens.mean(2)
    q = (0.6 if v.wash is not None else 0.25) * smooth01(
        d, 0.2, 0.7) * np.clip(1 - s, 0, 1)
    dens = mix(dens, 0.9 * d[..., None] * h, q[..., None])
    if v.wash is not None:
        # the map: clear colour in steps, dark where it dried
        q = ndimage.gaussian_filter(v.wash[0], 1.2 * u)
        q = wobble(q, 1.4 * u, 7 * u, rng)
        b = np.zeros((H, W))
        for i, x in enumerate((0.22, 0.42, 0.64)):
            w = smooth01(q, x - 0.05, x + 0.05)
            b += (0.42, 0.42, 0.5)[i] * w
            b += 0.5 * np.clip(w - ndimage.gaussian_filter(
                w, 2.5 * u), 0, 1)
        b = to_size(b, size)[..., None]
        # colours run into each other, not into dry paper
        g = v.wash[0][..., None] + 1e-4
        c = ndimage.gaussian_filter(v.wash[1] * g, (
            1.6 * u, 1.6 * u, 0)) / ndimage.gaussian_filter(
                g, (1.6 * u, 1.6 * u, 0))
        dens = dens * (1 - np.clip(1.7 * b, 0, 0.85)) - b * np.log(
            np.clip(to_size(c, size) + 8, 8, 258) / 258.0)
    # pigment: clouds of it, grains in the hollows of the paper
    bloom = soft_noise(sh, 38 * u * k, rng)
    tooth = 0.6 * soft_noise(sh, 1.3 * k, rng) \
        + 0.4 * soft_noise(sh, 2.9 * k, rng)
    d = grey(dens)
    dens *= (1 + 0.13 * bloom + 0.75 * rim
             + 0.13 * tooth * np.clip(d / 0.5, 0.25, 1.2))[
                 ..., None]
    # a few dry strokes in front, with the point of the brush
    c = Canvas(np.full(pic.shape, 255.0), k * 1.5)
    P, col, z, at = stroke_layer(
        pic, F, zones(v), 1.5 * lying(v).ravel(), 9 * u, 16 * u,
        rng)
    dist = v.depth[at]
    ok = np.isfinite(dist)
    if ok.any():
        near = np.percentile(dist[ok], 45)
        ok &= (dist < near) & (rng.random(len(P)) < 0.5)
        ok &= v.what[at] != WATER
        c.strokes(P[ok], np.repeat(
            205 + 40 * rng.random((int(ok.sum()), 1)), 3, 1),
            (0.7 + 0.9 * rng.random(int(ok.sum()))) * u, rng)
    m = np.clip(grey(c.picture(size, 0)) / 255.0, 0.2, 1)
    dens += (-np.log(m) * (0.7 + 0.5 * tooth))[..., None] \
        * np.array([1.0, 0.9, 0.75])
    a = paper * np.exp(-np.maximum(dens, 0))
    # light on the rough paper
    gy, gx = np.gradient(ndimage.gaussian_filter(tooth, 0.7 * k))
    return a * (1 - 0.013 * np.clip((gx + gy) * k * 2, -1.5, 1.5)
                )[..., None]


def meadow(v, a, lit, u, rng):
    """Flowers and tufts on the near ground, in the loose
    rhythm of a pattern."""
    from PIL import Image, ImageDraw
    d = v.depth * v.unit
    k = np.flatnonzero((v.what == GROUND) & (d < 45.0)
                       & (v.form[:, 2] > 0.8))
    if k.size < 50:
        return a
    k = k[rng.permutation(k.size)]
    p = v.places(k)[:, :2] * v.unit
    c = np.floor(p / 0.34).astype(np.int64)
    c -= c.min(0)
    _, i = np.unique(c[:, 0] * (c[:, 1].max() + 1) + c[:, 1],
                     return_index=True)
    k, p = k[i], p[i]
    # in groups: more here, fewer there
    n = np.sin(p[:, 0] * 0.55 + 1.3) + np.sin(
        p[:, 1] * 0.47 + 0.4 * p[:, 0]) + 0.7 * rng.random(
            len(p))
    s = a.shape[1] / float(v.W)
    f = 2.0                      # drawn finer, then reduced
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im = im.resize((int(a.shape[1] * f), int(a.shape[0] * f)),
                   Image.BICUBIC)
    g = ImageDraw.Draw(im)
    y, x = np.divmod(k, v.W)
    x, y = (x + 0.5) * s * f, (y + 0.5) * s * f
    r = v.px * s * f / d[k]      # pixels for a metre
    dark = lit.ravel()[k] < 0.5
    o = np.argsort(-d[k])
    col = hexa("fdf6dc", "f2d25a", "e9a9b4", "f7f0e6", "c9b3dc")
    pick = np.minimum((np.abs(np.sin(p[:, 0] * 0.21) * 3.2
                              + rng.random(len(p)))), 4).astype(
                                  int)
    fade = smooth01(d[k], 45.0, 25.0)
    for j in o.tolist():
        q = int(np.clip(y[j], 0, im.size[1] - 1))
        base = np.array(im.getpixel((int(np.clip(
            x[j], 0, im.size[0] - 1)), q)), float)
        if n[j] < 0.0:
            continue
        h = r[j] * rng.uniform(0.05, 0.12)
        t = mix(base, base * [0.80, 0.88, 0.84], fade[j])
        t = tuple(int(b) for b in t)
        for b in (-0.45, 0.0, 0.45):
            w = 0.09 * h
            g.polygon([(x[j] + b * 0.4 * h - w, y[j]),
                       (x[j] + b * 0.4 * h + w, y[j]),
                       (x[j] + b * h, y[j] - h)], fill=t)
        if n[j] > 0.35:
            b = r[j] * rng.uniform(0.018, 0.034)
            t = mix(base, col[pick[j]] * (
                [0.62, 0.70, 0.86] if dark[j] else 1.0), fade[j])
            g.ellipse([x[j] - 1.25 * b, y[j] - h - 0.8 * b,
                       x[j] + 1.25 * b, y[j] - h + 0.8 * b],
                      fill=tuple(int(q) for q in t))
    im = im.resize((a.shape[1], a.shape[0]), Image.LANCZOS)
    return np.asarray(im, float)


def planes(v, pic, lit, size, u, rng):
    """Hodler: large calm planes, rhythm of parallel bands, a
    clear contour; no strokes."""
    H, W = v.H, v.W
    sky = (v.what == 0).reshape(H, W)
    a = quiet(strong(pic, 1.08), v, 1.6 * u)
    # foliage as large rounded masses
    tree = (v.what == TREE).reshape(H, W)
    if tree.any():
        w = tree.astype(float)
        n = np.maximum(ndimage.gaussian_filter(w, 6 * u), 1e-3)
        b = np.dstack([ndimage.gaussian_filter(
            a[..., k] * w, 6 * u) / n for k in range(3)])
        a = np.where(tree[..., None], mix(a, b, 0.85), a)
    y = grey(a)
    # tones in broad steps with soft passages
    q = wobble(ndimage.gaussian_filter(y, 0.9 * u), 0.8 * u,
               9 * u, rng)
    t = steps(q, 24.0, 0.09) + 3.0
    f = np.where(sky, 1.0, t / np.maximum(y, 1.0))
    a = a * np.clip(f, 0.6, 1.5)[..., None]
    # shadows blue, lights warm
    d = smooth01(150 - grey(a), 0, 70)[..., None] * ~sky[
        ..., None]
    a = mix(a, a * np.array([0.90, 0.98, 1.06]), d)
    # bands across the meadows, as wide as they are far
    g = ((v.what == GROUND) & (v.form[:, 2] > 0.93)).reshape(H, W)
    z = np.log(np.maximum(np.where(np.isfinite(v.depth),
                                   v.depth, 1.0), 1e-6)
               ).reshape(H, W)
    b = np.sin(z * 11.0 + 0.9 * soft_noise((H, W), 60 * u, rng))
    b = smooth01(b, -0.25, 0.25) - 0.5
    g = ndimage.gaussian_filter(g.astype(float), 3 * u)
    # not on the meadow right in front
    d = np.where(np.isfinite(v.depth), v.depth, 0.0).reshape(
        H, W) * v.unit
    g = g * smooth01(d, 25.0, 90.0)
    a = a * (1 + (0.09 * b * g)[..., None]
             * np.array([1.0, 0.7, -0.6]))
    a = ndimage.gaussian_filter(a, (0.5 * u, 0.5 * u, 0))
    a = to_size(a, size)
    e = to_size(outlines(v, max(1.0, 2.8 * u)), size)
    a = put_lines(a, np.clip(e, 0, 1), "1a3f80", 0.85)
    a = meadow(v, a, lit, u, rng)
    # thin paint on canvas
    k = size[0] / float(W)
    sh = (size[1], size[0])
    n = soft_noise(sh, 0.8 * k, rng)
    return a * (1 + 0.010 * n + 0.012 * soft_noise(
        sh, 14 * k, rng))[..., None]


KIRCHNER = hexa(
    "14163c", "232a72", "2f4fb0", "4f86cc", "8fc0dc", "1a5f5c",
    "1f8f7c", "5cb890", "7fae3c", "bccb48", "ecdf6a", "f2a640",
    "dc5f3c", "8a2348", "c8437c", "e884a8", "f4bcc4", "8f6cb8",
    "b9a4d6", "f4e6cc")


# the meadow from the shade to the light
SLOPES = hexa("1c4a78", "17706f", "2f8f5a", "74b045", "b4c942",
              "e6d24e", "f2a95c")


def sweeps(v, u, rng):
    """Brush lines along the slope, at even heights: close
    where it is steep, wide where it is gentle."""
    H, W = v.H, v.W
    m = (v.what == GROUND).reshape(H, W) * 1.0
    if not m.any():
        return m
    z = v.level.reshape(H, W)

    def smooth(a, r):
        return ndimage.gaussian_filter(a * m, r) / np.maximum(
            ndimage.gaussian_filter(m, r), 1e-3)
    gy, gx = np.gradient(z)
    d = np.hypot(gx, gy)
    # not across the edges of a form
    dp = np.log(np.maximum(np.where(m > 0, v.depth.reshape(
        H, W), 1.0), 1e-6))
    ey, ex = np.gradient(dp)
    d = np.where(np.hypot(ex, ey) > 0.08 / u, np.median(
        d[m > 0]), d)
    d = np.maximum(d, 1e-7)
    near = np.exp(smooth(np.log(d), 2.5 * u))
    wide = np.exp(smooth(np.log(d), 22 * u))
    o = np.log2(wide * 38.0 * u)
    lo = np.floor(o)
    # no lines where the ground is level
    calm = smooth01(np.log(wide), *np.log(
        np.percentile(wide[m > 0], (1, 12)) + [1e-8, 2e-8]))
    pr = soft_noise((H, W), 34 * u, rng)
    pr = smooth01(pr, -0.7, 0.9)
    out = np.zeros((H, W))
    for i in (0, 1):
        q = 2.0 ** (lo + i)
        f = (z - z[m > 0].min()) / q
        f = np.abs(f - np.rint(f)) * q / near
        w = (0.5 + 1.5 * pr) * u
        a = 1 - smooth01(f / np.maximum(w, 0.3), 0.55, 1.35)
        # one spacing gives way to the next
        t = o - lo
        out = np.maximum(out, a * smooth01(
            t if i else 1 - t, 0.1, 0.5))
    out *= m * calm * smooth01(pr, 0.0, 0.35)
    return ndimage.gaussian_filter(out, 0.45 * u)


def facets(v, pic, Z, lit, size, u, rng):
    """Kirchner: angular planes of flat strong colour, heavy
    dark contours."""
    from scipy.spatial import cKDTree
    H, W = v.H, v.W
    sky = v.what == 0
    a = quiet(strong(pic, 1.3), v, 2.0 * u, 1)
    # the ground: every plane is a side of a hill, from the blue
    # shade through the greens to the yellow light
    land = v.meadow.reshape(H, W)
    t = ndimage.gaussian_filter(v.tone.reshape(H, W), 2.0 * u)
    t = 3.3 + 1.6 * v.relief * t
    t = mix(0.10 + 0.40 * t, t, smooth01(v.cast.reshape(H, W), 0.2,
                                  0.8))
    t = t + 0.18 * soft_noise((H, W), 60 * u, rng)
    t = np.clip(t, 0, len(SLOPES) - 1.0)
    hill = np.dstack([np.interp(t, np.arange(len(SLOPES)),
                                SLOPES[:, i]) for i in range(3)])
    a = mix(a, hill, (0.9 * land)[..., None])
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    # slanting planes: distances are longer along the slant
    s = 1.0 / (15.0 * u)
    p = (0.80 * xx - 0.60 * yy) * s * 0.55
    q = (0.60 * xx + 0.80 * yy) * s
    calm = sky | (v.what == WATER)
    big = np.where(calm, 0.42, 1.0).reshape(H, W)
    big = mix(big, 0.6, land)
    f = np.dstack([p * big, q * big, 3.0 * Z, a[..., 0] / 46.0,
                   a[..., 1] / 46.0, a[..., 2] / 46.0])
    f = f.reshape(-1, 6)
    n = int(np.clip(W * H / (520.0 * u * u), 200, 9000))
    seed = rng.choice(W * H, n, replace=False)
    cent = f[seed]
    for _ in range(2):
        _, own = cKDTree(cent).query(f, workers=-1)
        cnt = np.maximum(np.bincount(own, minlength=n), 1)
        cent = np.column_stack([np.bincount(
            own, f[:, k], n) / cnt for k in range(6)])
    col = np.column_stack([np.bincount(
        own, a.reshape(-1, 3)[:, k], n) / cnt for k in range(3)])
    # every plane takes a colour of the palette, not always the
    # nearest one
    w = np.array([0.75, 1.0, 0.65])
    # neighbours lean the same way, so the planes join
    px = np.clip(np.bincount(own, xx.ravel(), n) / cnt, 0,
                 W - 1).astype(int)
    py = np.clip(np.bincount(own, yy.ravel(), n) / cnt, 0,
                 H - 1).astype(int)
    lean = np.column_stack([soft_noise((H, W), 34 * u, rng)[
        py, px] for _ in range(3)])
    sk = np.bincount(own, calm, n) / cnt > 0.5
    c2 = col + np.where(sk, 9.0, 21.0)[:, None] * lean
    _, near = cKDTree(KIRCHNER * w).query(c2 * w, k=1)
    flat = mix(KIRCHNER[near], col, 0.30)
    flat = np.where(sk[:, None], mix(KIRCHNER[near], col, 0.6),
                    flat)
    # the land takes the colour of its slope, not a chance one
    ld = np.bincount(own, land.ravel(), n) / cnt
    th = np.rint(np.bincount(own, t.ravel(), n) / cnt).astype(int)
    flat = mix(flat, mix(SLOPES[th], col, 0.35), smooth01(
        ld, 0.15, 0.6)[:, None])
    ids = own.reshape(H, W)
    b = flat[ids]
    # dark lines also between planes of very different tone
    y = grey(b)
    e2 = (ndimage.maximum_filter(y, 3)
          - ndimage.minimum_filter(y, 3))
    e2 = smooth01(e2, 62, 110) * ~sky.reshape(H, W)
    e2 = ndimage.gaussian_filter(e2, 0.5 * u)
    e = outlines(v, max(2.0, 4.6 * u))
    b = ndimage.median_filter(b, (3, 3, 1))
    # dark sweeps along the slopes draw the form
    q = sweeps(v, u, rng) * np.sqrt(land) * min(1.0, v.relief)
    b = mix(b, b * [0.34, 0.50, 0.62] + [4, 10, 26],
            (0.7 * q)[..., None])
    a = to_size(b, size)
    # the ground of the canvas shows through dry paint
    k = size[0] / float(W)
    sh = (size[1], size[0])
    dry = 0.5 * soft_noise(sh, 1.6 * k, rng) + ndimage.\
        gaussian_filter(rng.standard_normal(sh),
                        (1.0 * k, 9 * k)) * 9 * k * 0.5
    a = a * (1 + 0.035 * np.clip(dry, -2, 2))[..., None]
    e = np.clip(to_size(wobble(np.maximum(e, 0.55 * e2), 0.8 * u,
                               5 * u, rng), size), 0, 1)
    return put_lines(a, e, "10122e", 0.95)


PAPER = np.array([247.0, 244.0, 234.0])


def pencil(v, pic, F, Z, slack, size, u, rng, m):
    """Hatching that follows the light, sketched contours, the
    grain of the paper."""
    H, W = v.H, v.W
    y = grey(quiet(pic, v, 1.5 * u, 1))
    sky = v.what == 0
    lo, hi = np.percentile(y[~sky.reshape(H, W)], (2, 95)) \
        if (~sky).any() else (60.0, 230.0)
    tone = np.clip((hi - y) / max(hi - lo, 1.0), 0, 1)
    tone = np.where(sky.reshape(H, W), 0.55 * np.clip(
        (236 - y) / 90.0, 0, 1), tone).ravel()
    k = min(2.0 * size[0] / W, 3.0)
    an = np.arctan2(F[..., 1], F[..., 0])
    tree = (v.what == TREE)
    ink = hexa(m["ink"])[0]
    lead = np.array([52.0, 51.0, 54.0])
    out = np.ones((size[1], size[0], 3))

    def field(a, share):
        # hatching at a set slant that leans to the form
        c = mix(np.cos(2 * a), np.cos(2 * an), share)
        s = mix(np.sin(2 * a), np.sin(2 * an), share)
        q = 0.5 * np.arctan2(s, c)
        q = q + 0.10 * soft_noise((H, W), 30 * u, rng)
        q = np.where(tree.reshape(H, W), q + 0.9 * soft_noise(
            (H, W), 3.5 * u, rng), q)
        return np.dstack([np.cos(q), np.sin(q)])
    for step, length, low, a, share, press in (
            (3.6, 30, 0.10, -0.95, 0.45, 0.42),
            (3.4, 22, 0.42, 0.0, 1.0, 0.52),
            (3.2, 17, 0.66, -1.9, 0.25, 0.66)):
        P, col, z, at = stroke_layer(
            pic, field(a, share), Z, slack, step * u, length * u,
            rng)
        t = tone[at]
        ok = t > low + 0.10 * (rng.random(len(P)) - 0.5)
        P, at, t = P[ok], at[ok], t[ok]
        # short curly strokes in the leaves
        q = np.where(tree[at], 0.35, 1.0)[:, None, None]
        P = P[:, 3:4] + (P - P[:, 3:4]) * q
        d = press * (0.55 + 0.45 * rng.random(len(P))) * np.clip(
            0.45 + (t - low) / (1.02 - low), 0.4, 1.1)
        c0 = np.tile(lead, (len(P), 1))
        if v.map is not None:
            # a map is drawn with the coloured pencil
            q = v.map[at][:, None]
            c0 = mix(c0, v.pig[at], smooth01(q, 0.05, 0.45))
            d = np.maximum(d, 0.75 * v.map[at])
        c = Canvas(np.full(pic.shape, 255.0), k)
        c.strokes(P, mix(255.0, c0, d[:, None]), (
            0.62 + 0.5 * rng.random(len(P))) * u, rng)
        out *= c.picture(size, 0) / 255.0
    if v.map is not None:
        # strokes also where the light is full
        P, col, z, at = stroke_layer(
            pic, field(0.0, 1.0), Z, slack, 2.8 * u, 24 * u, rng)
        q = v.map[at]
        ok = rng.random(len(P)) < 1.4 * q
        c = Canvas(np.full(pic.shape, 255.0), k)
        c.strokes(P[ok], mix(255.0, v.pig[at][ok], (
            0.25 + 0.5 * q[ok])[:, None]), 0.95 * u, rng)
        out *= c.picture(size, 0) / 255.0
    # contours, searched for with two or three lines
    e = outlines(v, max(1.0, 1.0 * u))
    for a, p in ((0.9, 0.85), (2.6, 0.45), (4.0, 0.25)):
        q = to_size(wobble(e, a * u, 26 * u, rng), size)
        out *= 1 - (p * np.clip(q, 0, 1))[..., None] * (
            1 - lead / 255.0)
    # lead stays on the hills of the paper
    r = size[0] / float(W)
    sh = (size[1], size[0])
    tooth = 0.65 * soft_noise(sh, 0.8 * r, rng) \
        + 0.35 * soft_noise(sh, 2.0 * r, rng)
    d = -np.log(np.clip(out, 0.02, 1))
    d *= np.clip(1.0 + 0.42 * tooth, 0.15, 1.9)[..., None]
    return PAPER * np.exp(-d) * (1 + 0.006 * tooth)[..., None]


def dark_ink(m):
    """For hachures and contours."""
    if m["name"] == "pencil":
        return hexa("35332f")[0]
    if m["name"] == "points":
        return hexa("dfe6ea")[0]
    return 0.6 * hexa(m["tree"][1])[0]


def gather(v, g, things, rng):
    """Points for the point cloud: the scanned ones of trees and
    houses, others spread on the ground, on walls and roofs.
    -> places (n, 3), kind, distance between them"""
    P, w, s = [], [], []

    def add(p, what, gap):
        if len(p):
            P.append(p)
            w.append(np.full(len(p), what, np.int8))
            s.append(np.full(len(p), gap) if np.isscalar(gap)
                     else gap)
    for p, k, c in zip(things.P, things.w, things.s):
        j = max(1, int(np.ceil(len(p) / 3.0e6)))
        add(p[::j], k[0], c[::j] / 1.5 * np.sqrt(j))
    for V, F, what, _ in things.meshes:
        A, B, C = (np.asarray(V, float)[np.asarray(F)[:, i]]
                   for i in range(3))
        a = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1)
        if not a.sum() > 0:
            continue
        gap = max(0.35 / v.unit, np.sqrt(a.sum() / 9.0e5))
        n = rng.poisson(a / gap ** 2)
        k = np.repeat(np.arange(len(a)), n)
        r = rng.random((len(k), 2))
        r = np.where(r.sum(1)[:, None] > 1, 1 - r, r)
        add(A[k] + r[:, :1] * (B - A)[k] + r[:, 1:] * (
            C - A)[k], what, gap)
        # edges a little closer, so that houses stay sharp
        for a0, b0 in ((A, B), (B, C), (C, A)):
            d = np.linalg.norm(b0 - a0, axis=1)
            k = np.repeat(np.arange(len(d)), np.minimum(
                rng.poisson(0.5 * d / gap), 400))
            add(a0[k] + rng.random((len(k), 1)) * (
                b0 - a0)[k], what, gap)
    j, i = np.nonzero(g.ok)
    n = max(1, min(4, int(2.4e6 / max(1, len(j)))))
    j, i = np.tile(j, n), np.tile(i, n)
    k = np.flatnonzero(rng.random(len(j)) < min(
        1.0, 2.4e6 / max(1, len(j))))
    x = g.x0 + (i[k] + rng.random(len(k))) * g.cell
    y = g.y0 + (j[k] + rng.random(len(k))) * g.cell
    add(np.column_stack([x, y, g.at(g.full, x, y)]), GROUND,
        g.cell / np.sqrt(n))
    # near ground, the land around and water: as the eye sees it
    z = np.where(np.isfinite(v.depth), v.depth, 0.0)
    wide = g.cell / np.sqrt(n) * v.px / np.maximum(z, 1e-9)
    q = np.where(v.what == GROUND, np.where(
        v.far, 0.40, 0.30 * smooth01(wide, 1.5, 5.0)), 0.0)
    q = np.where(v.what == WATER, 0.09, q)
    # near trees and houses would fall apart into single points
    wide = 0.5 / v.unit * v.px / np.maximum(z, 1e-9)
    q = np.where((v.what == TREE) | (v.what == HOUSE),
                 0.5 * smooth01(wide, 1.5, 6.0), q)
    k = np.flatnonzero(rng.random(q.size) < q)
    d = v.D[k] + (rng.random((len(k), 1)) - 0.5) * v.r / v.px \
        + (rng.random((len(k), 1)) - 0.5) * v.u / v.px
    add(v.o + d * z[k][:, None], 0, 1.4 * z[k] / v.px)
    return np.concatenate(P), np.concatenate(w), \
        np.concatenate(s)


def as_points(v, pic, lit, m, size, stroke, rng):
    """The scene as a point cloud, the points partly
    transparent, with the edges darkened by depth (as the eye
    dome lighting of point cloud viewers)."""
    P, w, gap = v.cloud
    W, H = size
    x, y, z = v.project(P)
    s = W / float(v.W)
    ok = (z > 1e-6) & (x >= 0) & (y >= 0) & (x < v.W) & (y < v.H)
    x, y, z, w, gap = x[ok], y[ok], z[ok], w[ok], gap[ok]
    at = y.astype(int) * v.W + x.astype(int)
    white = m["name"].endswith("white")
    ground = hexa("f8f7f3" if white else "0b0f16")[0]
    # what lies behind shines through a little
    front = v.depth[at]
    back = z - front
    t = np.where(w == TREE, 6.0 / v.unit, 1.0 / v.unit) \
        + 0.012 * z
    see = np.where(back < t, 1.0, 0.10 * np.exp(
        -back / (60.0 / v.unit + 0.05 * z)))
    see = np.where(np.isfinite(front), see, 0.8)
    same = (w == v.what[at]) | (w == 0)
    c = pic.reshape(-1, 3)[at]
    k = np.flatnonzero(~same)
    if k.size:
        q = np.full((k.size, 3), 0.0)
        for i, name in ((GROUND, "ground"), (TREE, "tree"),
                        (HOUSE, "house"), (WATER, "water")):
            a, b = hexa(*m[name])
            q[w[k] == i] = mix(b, a, 0.35)
        c[k] = q
    # leaves: darker inside, lighter on top; every point differs
    i = w == TREE
    deep = np.clip(back / np.maximum(t, 1e-9), 0, 1)
    c = c * np.where(i, 1.12 - 0.5 * deep, 1.0)[:, None]
    c = c * (1 + 0.10 * rng.standard_normal(len(c)))[:, None]
    if not white:
        c = 1.12 * c + 6
    # size of the points, in pixels of the picture
    r = 0.95 * gap * v.px * s / z * stroke
    lo = 1.15 * W / 2400.0 * stroke
    a = np.clip((r / lo) ** 2, 0.10, 1.0) * see
    r = np.clip(r, lo, W / 2400.0 * stroke * np.where(
        w == 0, 1.5, np.where(w == GROUND, 1.7, 2.6)))
    a = a * (1 - 0.35 * v.air[at])
    # the ground is a veil, trees and houses stand out of it
    a = a * np.where(w == GROUND, 0.42 if white else 0.36, 1.0)
    a = a * np.where(w == TREE, 0.75, 1.0)
    a = a * np.where(w == 0, np.where(
        v.what[at] == WATER, 0.8, np.where(
            v.far[at] & (v.what[at] == GROUND), 0.38, 1.0)), 1.0)
    # a scanner gets no answer from water
    a = a * ~((w == GROUND) & (v.what[at] == WATER))
    X = x * s
    Y = y * s
    col = np.zeros((H * W, 3))
    den = np.zeros(H * W)
    # discs, by size
    kind = np.maximum(1, np.rint(2 * r)).astype(int)
    for n in np.unique(kind):
        k = np.flatnonzero(kind == n)
        h = (n - 1) / 2.0
        o = np.arange(n) - h
        for dy in o:
            for dx in o:
                if dx * dx + dy * dy > (0.5 * n + 0.15) ** 2:
                    continue
                i = np.floor(X[k] + dx).astype(int)
                j = np.floor(Y[k] + dy).astype(int)
                q = (i >= 0) & (j >= 0) & (i < W) & (j < H)
                i, b = j[q] * W + i[q], k[q]
                den += np.bincount(i, a[b], H * W)
                for e in range(3):
                    col[:, e] += np.bincount(
                        i, a[b] * c[b, e], H * W)
    col /= np.maximum(den, 1e-9)[:, None]
    cov = (1 - np.exp(-1.5 * den)).reshape(H, W)
    col = col.reshape(H, W, 3)
    # edges by depth
    d = np.log2(np.where(np.isfinite(v.depth), v.depth,
                         np.nanmax(np.where(np.isfinite(
                             v.depth), v.depth, 0)) * 1.5)
                ).reshape(v.H, v.W)
    e = np.zeros(d.shape)
    for q in (1, 2, 4):
        for dy, dx in ((0, q), (0, -q), (q, 0), (-q, 0)):
            e += np.clip(d - np.roll(d, (dy, dx), (0, 1)),
                         0, 0.12) / q
    e = np.exp(-5.5 * e)
    col = col * to_size(e, size)[..., None]
    b = np.linspace(0, 1, H)[:, None, None]
    back = np.broadcast_to(ground * (1 - 0.03 * b) if white
                           else ground * (0.8 + 0.7 * b),
                           col.shape)
    return np.clip(mix(back, col, cov[..., None]), 0, 255)


def draw_lines(a, cover, ink, wet, u, rng, bleed=1.3):
    """Lines of an analysis with the brush: bleeding in the
    watercolour, with the texture of the paint in the others."""
    if wet:
        run = ndimage.gaussian_filter(cover, 5.0 * u)
        grain = 1 + 0.25 * soft_noise(cover.shape, 1.6 * u, rng)
        d = (0.85 * cover + bleed * run) * grain
        return a * np.exp(-d[..., None] * -np.log(
            (ink + 12.0) / 267.0))
    y = grey(a)
    t = np.clip(y / np.maximum(ndimage.gaussian_filter(
        y, 5 * u), 1.0), 0.6, 1.5)
    return mix(a, np.clip(ink * t[..., None], 0, 255),
               (0.9 * cover)[..., None])


def overlay(L):
    """Paintings of one scene on top of each other. L: (painting,
    the scene in its colours unpainted, share, colour of the paper
    if it is a drawing).
    Colours are mixed by share; strokes, washes and contours of
    all of them stay."""
    n = len(L)
    # a drawing gives lines, not colour
    w = [q[2] * (1.0 if q[3] is None else 0.0) for q in L]
    if sum(w) <= 0:
        w = [q[2] for q in L]
    base = sum((c / sum(w)) * q[1] for c, q in zip(w, L))
    r = 0.0
    much = {1: 1.0, 2: 1.0, 3: 0.88}.get(n, 0.78)
    for a, scene, share, paper in L:
        drawing = paper is not None and np.mean(paper) > 128
        under = np.maximum(scene if paper is None else paper,
                           6.0)
        q = np.log(np.maximum(a, 6.0)) - np.log(under)
        q = np.clip(q, -2.2, 1.0)
        if drawing and n > 1:
            # on dark paint the pencil presses less
            q = q * (0.3 + 0.7 * smooth01(grey(base), 60, 190))[
                ..., None]
        if paper is not None and not drawing:
            # points of light: the painting glows in them
            q = np.clip(grey(a) / 120.0, 0, 1)[..., None]
            q = -1.15 * (1 - q) + 0.18 * q
        r = r + much * min(1.0, n * share) * q
    # lights do not burn out where several are bright
    r = np.where(r > 0, 0.75 * r, r)
    return np.clip(np.exp(np.log(np.maximum(base, 6.0)) + r), 0,
                   255)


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
        a = settle(plant(a, v, m, u * size[0] / W, rng), v, m,
                   u * size[0] / W, rng)
        return np.clip(a + 2.2 * paper[..., None], 0, 255)
    if style.startswith("points"):
        return as_points(v, pic, lit, m, size, stroke, rng)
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
    elif style == "pencil":
        a = pencil(v, pic, F, Z, slack, size, u, rng, m)
        a = settle(plant(a, v, m, u * size[0] / W, rng), v, m,
                   u * size[0] / W, rng)
        return np.clip(a, 0, 255)
    elif style == "Kirchner":
        a = facets(v, pic, Z, lit, size, u, rng)
    elif style.startswith("Turner"):
        a = watercolour(v, pic, F, size, u, rng)
        a = settle(plant(a, v, m, u * size[0] / W, rng), v, m,
                   u * size[0] / W, rng)
        return np.clip(a, 0, 255)
    elif style == "Hodler":
        a = planes(v, pic, lit, size, u, rng)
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
    a = settle(plant(a, v, m, u * size[0] / W, rng), v, m,
               u * size[0] / W, rng)
    return np.clip(a + 1.6 * paper[..., None], 0, 255)


# ------------------------------------------- colours of an image

def to_lab(c):
    """0-255 sRGB -> L a b, by Ottosson's Oklab times 100."""
    q = np.asarray(c, float) / 255.0
    q = np.where(q > 0.04045, ((q + 0.055) / 1.055) ** 2.4,
                 q / 12.92)
    m = q @ np.array([[0.4122214708, 0.2119034982, 0.0883024619],
                      [0.5363325363, 0.6806995451, 0.2817188376],
                      [0.0514459929, 0.1073969566, 0.6299787005]])
    return 100.0 * np.cbrt(m) @ np.array([
        [0.2104542553, 1.9779984951, 0.0259040371],
        [0.7936177850, -2.4285922050, 0.7827717662],
        [-0.0040720468, 0.4505937099, -0.8086757660]])


def from_lab(c):
    q = np.asarray(c, float) / 100.0
    q = (q @ np.array([[1.0, 1.0, 1.0],
                       [0.3963377774, -0.1055613458, -0.0894841775],
                       [0.2158037573, -0.0638541728,
                        -1.2914855480]])) ** 3
    q = q @ np.array([[4.0767416621, -1.2684380046, -0.0041960863],
                      [-3.3077115913, 2.6097574011, -0.7034186147],
                      [0.2309699292, -0.3413193965, 1.7076147010]])
    q = np.clip(q, 0, 1)
    return 255.0 * np.where(q > 0.0031308, 1.055 * q ** (1 / 2.4)
                            - 0.055, 12.92 * q)


def picture_colours(name):
    """Colours of the image on an input (n, 3), or None."""
    path = str(globals().get(name) or "").strip().strip('"')
    if not path:
        return None
    if not os.path.isfile(path):
        warn("'{}': there is no file {}.".format(name, path))
        return None
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        im = Image.open(path)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            paper = Image.new("RGBA", im.size, (255, 255, 255, 255))
            im = Image.alpha_composite(paper, im)
        im = im.convert("RGB")
        im.thumbnail((400, 400))
        return np.asarray(im, float).reshape(-1, 3)
    except Exception as e:
        warn("'{}': the image could not be read ({}).".format(
            name, e))
        return None


TABLE = 25                       # steps of the colour table


def colour_table(pic, target):
    """Where every colour goes, so that the picture gets the
    colours of 'target' as often as they are there: transport
    along many directions. -> shift of L a b on a raster of RGB"""
    rng = np.random.default_rng(7)
    A = pic.reshape(-1, 3)
    A = to_lab(A[rng.integers(0, len(A), 24000)])
    B = to_lab(target[rng.integers(0, len(target), 24000)])
    X = A.copy()
    for k in range(40):
        q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        a, b = X @ q, B @ q
        d = np.zeros_like(a)
        for i in range(3):
            o = np.argsort(a[:, i], kind="stable")
            d[o, i] = np.sort(b[:, i]) - a[o, i]
        X += 0.5 * d @ q.T
    move = X - A
    # light and dark carry the form: they follow only by half
    move[:, 0] *= 0.55
    n = TABLE
    v = np.linspace(0, 255, n)
    R, G, C = np.meshgrid(v, v, v, indexing="ij")
    at = to_lab(np.column_stack([R.ravel(), G.ravel(), C.ravel()]))
    # the shift of a colour is the mean of its neighbours, so no
    # edges appear; colours that are not there follow the nearest
    use = rng.integers(0, len(A), 5000)
    P, M = A[use], move[use]
    out = np.empty_like(at)
    for s in range(0, len(at), 1500):
        d = ((at[s:s + 1500, None] - P[None]) ** 2).sum(2)
        near = np.partition(d, 40, axis=1)[:, 40:41]
        w = np.exp(-d / (2 * np.maximum(near, 9.0)))
        out[s:s + 1500] = (w @ M) / np.maximum(
            w.sum(1), 1e-30)[:, None]
    return out.reshape(n, n, n, 3)


def recolour(pic, table, much):
    """The colours of the picture moved by the table."""
    if much <= 0:
        return pic
    out = np.empty(pic.shape)
    f = (TABLE - 1) / 255.0
    for s in range(0, len(pic), 200):
        c = pic[s:s + 200].reshape(-1, 3)
        q = (np.clip(c, 0, 255) * f).T
        d = np.column_stack([ndimage.map_coordinates(
            table[..., k], q, order=1) for k in range(3)])
        out[s:s + 200] = from_lab(to_lab(c) + much * d).reshape(
            -1, pic.shape[1], 3)
    return out
