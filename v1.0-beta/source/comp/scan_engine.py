# ================================================= scan engine
# Handheld scanning, plain numpy: the camera is followed from
# frame to frame against the scans taken so far (projective point
# to plane fit), all scans are then fitted to each other at once,
# and merged. Lengths in mm, camera x right, y down, z forward.

def coarse(z, k):
    """Mean over k x k pixels; blocks with gaps or a jump in
    depth are left out."""
    if k <= 1:
        return z.astype(np.float32)
    h, w = z.shape[0] // k, z.shape[1] // k
    s = np.zeros((h, w), np.float32)
    n = np.zeros((h, w), np.float32)
    lo = np.full((h, w), np.inf, np.float32)
    hi = np.zeros((h, w), np.float32)
    q = max(1, k // 4)             # 4 x 4 samples are enough
    for i in range(0, k, q):
        for j in range(0, k, q):
            a = z[i:h * k:k, j:w * k:k]
            ok = a > 0             # False for NaN too
            a = np.where(ok, a, 0.0)
            s += a
            n += ok
            lo = np.minimum(lo, np.where(ok, a, np.inf))
            hi = np.maximum(hi, a)
    full = len(range(0, k, q)) ** 2
    m = s / np.maximum(n, 1)
    bad = (n < 0.6 * full) | (hi - lo > 4.0 + 0.012 * m)
    return np.where(bad, np.nan, m)


def scale_cam(cam, k):
    """Focal lengths and centre for blocks of k pixels."""
    fx, fy, cx, cy = cam
    return (fx / k, fy / k, (cx + 0.5) / k - 0.5,
            (cy + 0.5) / k - 0.5)


def grid_points(z, cam):
    fx, fy, cx, cy = cam
    h, w = z.shape
    x = ((np.arange(w, dtype=np.float32) - cx) / fx)[None]
    y = ((np.arange(h, dtype=np.float32) - cy) / fy)[:, None]
    return np.dstack([x * z, y * z, z]).astype(np.float32)


def normals_of(G, r=2):
    """Normals of a point grid, towards the camera."""
    a = np.full(G.shape, np.nan, np.float32)
    b = np.full(G.shape, np.nan, np.float32)
    a[:, r:-r] = G[:, 2 * r:] - G[:, :-2 * r]
    b[r:-r] = G[2 * r:] - G[:-2 * r]
    # no normals across an edge
    z = G[:, :, 2]
    a[np.abs(a[:, :, 2]) > 6.0 + 0.03 * z] = np.nan
    b[np.abs(b[:, :, 2]) > 6.0 + 0.03 * z] = np.nan
    n = np.cross(a, b)
    with np.errstate(all="ignore"):
        n = n / np.sqrt((n * n).sum(2))[:, :, None]
    n[(n * G).sum(2) > 0] *= -1
    return n.astype(np.float32)


def rigid_inv(T):
    M = np.eye(4)
    M[:3, :3] = T[:3, :3].T
    M[:3, 3] = -T[:3, :3].T @ T[:3, 3]
    return M


def straight(T):
    """Takes rounding out of a position: a true rotation."""
    U, _, Vt = np.linalg.svd(T[:3, :3])
    M = np.eye(4)
    M[:3, :3] = U @ Vt
    M[:3, 3] = T[:3, 3]
    return M


def small_move(x):
    """4x4 from a small turn (rad) and shift."""
    a = float(np.linalg.norm(x[:3]))
    M = np.eye(4)
    if a > 1e-12:
        k = x[:3] / a
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]],
                      [-k[1], k[0], 0]])
        M[:3, :3] += np.sin(a) * K + (1 - np.cos(a)) * (K @ K)
    M[:3, 3] = x[3:]
    return M


def apart(A, B):
    """Shift (mm) and turn (degrees) between two positions."""
    c = 0.5 * (np.trace(A[:3, :3].T @ B[:3, :3]) - 1.0)
    return (float(np.linalg.norm(A[:3, 3] - B[:3, 3])),
            float(np.degrees(np.arccos(min(1.0, max(-1.0, c))))))


def shape_fit(view, refs, T, dmax=5.0, m=6000):
    """How well the shape fits, not counting the table: share of
    the points off the main plane that lie on the other views.
    An even table fits nearly everywhere and proves nothing.
    -> share, number of points compared."""
    p, q = view.p[:m], view.q[:m]
    a = view.off[:m]
    p, q = p[a], q[a]
    seen = np.zeros(len(p), bool)
    good = np.zeros(len(p), bool)
    for ref in refs:
        M = rigid_inv(ref.T) @ T
        x = p @ M[:3, :3].T + M[:3, 3]
        ok, g, n = ref.look(x)
        # what the other view could not see is no evidence
        ok &= x[:, 2] < g[:, 2] + 3 * dmax
        r = np.abs(((x - g) * n).sum(1))
        seen |= ok
        good |= ok & (r < dmax) & (
            ((q @ M[:3, :3].T) * n).sum(1) > 0.7)
    k = int(seen.sum())
    return (good.sum() / float(k) if k else 0.0), k


def proven(view, refs, T, lim, fit):
    """Is this position believable?"""
    s, k = shape_fit(view, refs, T)
    return s > lim if k >= 150 else fit > 0.85


class View(object):
    """One depth image with its position (camera -> world)."""

    def __init__(self, z, cam, T, keep=False):
        w = z.shape[1]
        self.T = T
        k = max(1, int(round(w / 400.0)))
        self.cam = scale_cam(cam, k)
        self.g = grid_points(coarse(z, k), self.cam)
        self.n = normals_of(self.g)
        self.keep = keep
        self.z = self.rgb = None       # full size, kept scans
        self.zcam = cam
        self.busy = False
        self.pick()

    def pick(self, m=8000):
        """Points for the fits, spread over the image, with more
        weight on slopes: they fix the position sideways."""
        P = self.g.reshape(-1, 3)
        N = self.n.reshape(-1, 3)
        i = np.flatnonzero(np.isfinite(N[:, 0])
                           & np.isfinite(P[:, 2]))
        self.count = i.size
        rng = np.random.default_rng(1)
        if i.size > m:
            nn = N[i]
            mid = np.median(nn, axis=0)
            mid = mid / max(np.linalg.norm(mid), 1e-9)
            flat = np.abs(nn @ mid) > 0.985
            a, b = i[flat], i[~flat]
            nb = min(b.size, max(m // 2, m - a.size))
            na = min(a.size, m - nb)
            i = np.concatenate([
                rng.choice(a, na, replace=False),
                rng.choice(b, nb, replace=False)])
        i = rng.permutation(i)
        self.p = P[i].astype(np.float64)
        self.q = N[i].astype(np.float64)
        self.off = self.off_plane()

    def off_plane(self):
        """True for points off the main plane (the table)."""
        p, q = self.p, self.q
        best, out = 0, np.ones(len(p), bool)
        rng = np.random.default_rng(2)
        for i in rng.integers(0, max(1, len(p)), 60):
            if len(p) == 0:
                break
            k = (np.abs((p - p[i]) @ q[i]) < 6.0) \
                & (q @ q[i] > 0.95)
            if k.sum() > best:
                best, out = int(k.sum()), ~k
        if best > 50:
            for _ in range(3):         # the plane exactly
                c = p[~out].mean(0)
                n = np.linalg.eigh(np.cov((p[~out] - c).T))[1][:, 0]
                out = np.abs((p - c) @ n) > 6.0
        return out

    def look(self, q):
        """Surface point and normal of this view at the camera
        points q."""
        fx, fy, cx, cy = self.cam
        h, w = self.g.shape[:2]
        z = np.where(q[:, 2] > 50.0, q[:, 2], 50.0)
        u = np.rint(q[:, 0] / z * fx + cx)
        v = np.rint(q[:, 1] / z * fy + cy)
        ok = ((u >= 0) & (u < w) & (v >= 0) & (v < h)
              & (q[:, 2] > 50.0))
        i = np.where(ok, v * w + u, 0).astype(np.int64)
        g = self.g.reshape(-1, 3)[i]
        n = self.n.reshape(-1, 3)[i]
        ok &= np.isfinite(n[:, 0]) & np.isfinite(g[:, 2])
        return ok, g, n


def pair_fit(p, q, T, ref, dmax, nmin=0.8):
    """Matches of points p (normals q, position T) on 'ref'.
    -> world points, world normals, distances, weights, share
    seen, share fitting."""
    M = rigid_inv(ref.T) @ T
    a = p @ M[:3, :3].T + M[:3, 3]
    ok, g, n = ref.look(a)
    seen = int(ok.sum())
    if seen < 30:
        return None
    m = q @ M[:3, :3].T
    d = a - g
    r = (d * n).sum(1)
    ok &= (np.abs(r) < dmax) & ((d * d).sum(1) < 9 * dmax ** 2)
    ok &= (m * n).sum(1) > nmin
    if ok.sum() < 30:
        return None
    a, n, r = a[ok], n[ok].astype(np.float64), r[ok]
    R, t = ref.T[:3, :3], ref.T[:3, 3]
    w = (1.0 - (r / dmax) ** 2) ** 2
    return (a @ R.T + t, n @ R.T, r, w, seen / float(len(p)),
            ok.sum() / float(seen))


ARM = 200.0          # mm, brings turns and shifts to one scale


def align(view, refs, T, dists, it=5, m=4000):
    """Fits a view to others. Directions the shape does not fix
    (an even surface slides) keep the first guess.
    -> T, rms, share fitting, share seen, loose directions."""
    p, q = view.p[:m], view.q[:m]
    rms, fit, seen, loose = None, 0.0, 0.0, 0
    c = p.mean(0) if len(p) else np.zeros(3)
    for dmax in dists:
        for _ in range(it):
            A, b = np.zeros((6, 6)), np.zeros(6)
            W, S = 0.0, 0.0
            fits, seens = [], []
            cw = T[:3, :3] @ c + T[:3, 3]
            for ref in refs:
                f = pair_fit(p, q, T, ref, dmax)
                if f is None:
                    continue
                a, n, r, w, se, fi = f
                J = np.hstack([np.cross(a - cw, n) / ARM, n])
                A += (J * w[:, None]).T @ J
                b += J.T @ (w * r)
                W += w.sum()
                S += (w * r * r).sum()
                fits.append(fi)
                seens.append(se)
            if W < 60:
                return T, None, 0.0, 0.0, 6
            rms = float(np.sqrt(S / W))
            fit, seen = max(fits), max(seens)
            e, U = np.linalg.eigh(A / W)
            ok = e > 0.004
            loose = int((~ok).sum())
            x = -U[:, ok] @ ((U[:, ok].T @ (b / W)) / e[ok])
            x[:3] /= ARM
            L = np.linalg.norm(x[3:])
            if L > 60.0:
                x *= 60.0 / L
            C = np.eye(4)
            C[:3, 3] = cw
            D = np.eye(4)
            D[:3, 3] = -cw
            T = straight(C @ small_move(x) @ D @ T)
            if L < 0.01 and np.linalg.norm(x[:3]) < 2e-5:
                break
    return T, rms, fit, seen, loose


def optimise(views, dists=(12.0, 6.0, 3.0), it=5, near=10,
             m=900, tell=None):
    """All views fitted to each other at once: what is left of
    the error spreads over the whole round. The first view
    stays. -> rms (mm), number of pairs."""
    n = len(views)
    if n < 2:
        return None, 0
    rms, npair = None, 0
    steps = len(dists) * it
    for s in range(steps):
        dmax = dists[s // it]
        if s % it == 0:
            pairs = overlaps(views, near)
        H = np.zeros((6 * n, 6 * n))
        g = np.zeros(6 * n)
        W = S = 0.0
        npair = 0
        c = views[0].T[:3, :3] @ views[0].p.mean(0) \
            + views[0].T[:3, 3]
        for i, j in pairs:
            f = pair_fit(views[i].p[:m], views[i].q[:m],
                         views[i].T, views[j], dmax, 0.7)
            if f is None or f[5] < 0.15:
                continue
            a, nn, r, w, _, _ = f
            J = np.hstack([np.cross(a - c, nn) / ARM, nn])
            B = (J * w[:, None]).T @ J
            b = J.T @ (w * r)
            I, K = slice(6 * i, 6 * i + 6), slice(6 * j,
                                                  6 * j + 6)
            H[I, I] += B
            H[K, K] += B
            H[I, K] -= B
            H[K, I] -= B
            g[I] += b
            g[K] -= b
            W += w.sum()
            S += (w * r * r).sum()
            npair += 1
        if npair == 0:
            return None, 0
        rms = float(np.sqrt(S / W))
        H += np.eye(6 * n) * (1e-3 * W / n)
        x = np.zeros(6 * n)
        x[6:] = -np.linalg.solve(H[6:, 6:], g[6:])
        C, D = np.eye(4), np.eye(4)
        C[:3, 3], D[:3, 3] = c, -c
        for i in range(1, n):
            y = x[6 * i:6 * i + 6].copy()
            y[:3] /= ARM
            views[i].T = straight(
                C @ small_move(y) @ D @ views[i].T)
        if tell:
            tell((s + 1.0) / steps)
        if np.abs(x).max() < 0.004 and s < (len(dists) - 1) * it:
            continue
    return rms, npair


def overlaps(views, near):
    """Pairs of views that look at the same parts, for every
    view the best 'near' ones."""
    out = set()
    for i, v in enumerate(views):
        p = v.p[:200]
        if len(p) < 30:
            continue
        w = p @ v.T[:3, :3].T + v.T[:3, 3]
        q = v.q[:200] @ v.T[:3, :3].T
        sc = []
        for j, o in enumerate(views):
            if j == i:
                continue
            M = rigid_inv(o.T)
            a = w @ M[:3, :3].T + M[:3, 3]
            ok, g, n = o.look(a)
            ok &= np.abs(a[:, 2] - g[:, 2]) < 60.0
            ok &= ((q @ M[:3, :3].T) * n).sum(1) > 0.5
            s = float(ok.mean())
            if s > 0.12:
                sc.append((s, j))
        sc.sort(reverse=True)
        # half the closest, half spread over the others, so
        # that views across the round tie in too
        a = sc[:near // 2]
        b = sc[near // 2:]
        k = max(1, len(b) // max(1, near - len(a)))
        for _, j in a + b[::k][:near - len(a)]:
            out.add((i, j))
    return sorted(out)


# ------------------------------------------------- full images

def offsets(P, N, T, o, zo, camo, To, tol):
    """Distance of the surface in the depth image zo from the
    points P along their normals N (both camera of T).
    -> distance (NaN = none), True where P would hide what the
    other image sees."""
    M = (rigid_inv(To) @ T).astype(np.float32)
    q = P @ M[:3, :3].T + M[:3, 3]
    fx, fy, cx, cy = camo
    h, w = zo.shape
    with np.errstate(all="ignore"):
        u = np.rint(q[:, 0] / q[:, 2] * fx + cx)
        v = np.rint(q[:, 1] / q[:, 2] * fy + cy)
        ok = ((u >= 0) & (u < w) & (v >= 0) & (v < h)
              & (q[:, 2] > 50.0))
    u = np.where(ok, u, 0).astype(np.int64)
    v = np.where(ok, v, 0).astype(np.int64)
    zz = np.where(ok, zo[v, u], np.nan)
    g = np.column_stack([(u - cx) / fx * zz,
                         (v - cy) / fy * zz, zz])
    n = N @ M[:3, :3].T
    with np.errstate(all="ignore"):
        d = ((g - q) * n).sum(1)
        hides = zz - q[:, 2] > 12.0
        d[~(np.abs(d) < tol)] = np.nan
        # the other camera must see the same side
        d[(n * q).sum(1) > -0.15 * q[:, 2]] = np.nan
    return d, hides


def full_normals(v):
    """Normals of the coarse grid for every full pixel."""
    k = max(1, int(round(v.z.shape[1] / v.n.shape[1])))
    h, w = v.z.shape
    i = np.minimum(np.arange(h) // k, v.n.shape[0] - 1)
    j = np.minimum(np.arange(w) // k, v.n.shape[1] - 1)
    return v.n[i][:, j]


def sharpen(v, frames, tol=5.0):
    """Averages frames taken while the hand moved a little into
    the image of v: each is fitted first, then compared pixel by
    pixel."""
    ok = v.z > 0
    P = grid_points(v.z, v.zcam)[ok]
    N = full_normals(v)[ok]
    good = np.isfinite(N[:, 0])
    s = np.zeros(len(P), np.float32)
    c = np.ones(len(P), np.float32)
    used = 1
    for z, T in frames:
        f = View(z, v.zcam, T)
        if f.count < 200:
            continue
        T2, rms, fit, _, _ = align(f, [v], T, (6.0, 3.0, 2.0), 4)
        if rms is None or fit < 0.5:
            continue
        d, _ = offsets(P, N, v.T, None, z, v.zcam, T2, tol)
        k = np.isfinite(d)
        s[k] += d[k]
        c[k] += 1
        used += 1
    ray = P / P[:, 2:3]
    nr = (N * ray).sum(1)
    step = np.where(good & (np.abs(nr) > 0.15), s / c / nr, 0.0)
    zn = P[:, 2] + step
    # seen in one frame only: noise
    zn[(c < 0.4 * used) & good] = np.nan
    out = np.full(v.z.shape, np.nan, np.float32)
    out[ok] = zn
    v.z = out
    k = max(1, int(round(out.shape[1] / 400.0)))
    v.g = grid_points(coarse(out, k), v.cam)
    v.n = normals_of(v.g)
    v.pick()
    return used


class Cells(object):
    """Points averaged in small cubes, added view by view."""

    def __init__(self, cell):
        self.cell = cell
        self.key = np.zeros(0, np.int64)
        self.sum = np.zeros((0, 7))
        self.wait = []

    def add(self, P, C, w):
        k = np.floor(P / self.cell).astype(np.int64) + (1 << 20)
        k = (k[:, 0] << 42) | (k[:, 1] << 21) | k[:, 2]
        self.wait.append((k, np.column_stack(
            [P, C, np.ones(len(P))]) * w[:, None]))
        if sum(len(a) for a, _ in self.wait) > 4000000:
            self.pack()

    def pack(self):
        if not self.wait:
            return
        k = np.concatenate([self.key] + [a for a, _ in self.wait])
        s = np.vstack([self.sum] + [b for _, b in self.wait])
        self.wait = []
        self.key, inv = np.unique(k, return_inverse=True)
        inv = inv.ravel()
        self.sum = np.column_stack([
            np.bincount(inv, s[:, j], len(self.key))
            for j in range(7)])

    def points(self):
        self.pack()
        s = self.sum
        w = np.maximum(s[:, 6:], 1e-12)
        return s[:, :3] / w, np.clip(
            s[:, 3:6] / w, 0, 255).astype(np.uint8)


def merge(views, cell, tell=None, near=8, tol=4.0):
    """One cloud from all kept views: every point moves to the
    mean surface of the views that see it; points that stand in
    front of what others see, and points seen from the side,
    are left out."""
    vs = [v for v in views if v.keep and v.z is not None]
    out = Cells(cell)
    pairs = overlaps(vs, near)
    for i, v in enumerate(vs):
        ok = v.z > 0
        N = full_normals(v)[ok]
        P = grid_points(v.z, v.zcam)[ok]
        C = v.rgb[ok] if v.rgb is not None else \
            np.full((len(P), 3), 160, np.uint8)
        ray = P / np.sqrt((P * P).sum(1))[:, None]
        cos = -(N * ray).sum(1)
        k = cos > 0.2                  # not NaN, not grazing
        P, N, C, cos = P[k], N[k], C[k], cos[k]
        s = np.zeros(len(P), np.float32)
        c = np.ones(len(P), np.float32)
        hid = np.zeros(len(P), np.float32)
        js = [j for a, j in pairs if a == i]
        for j in js:
            o = vs[j]
            d, h = offsets(P, N, v.T, o, o.z, o.zcam, o.T, tol)
            f = np.isfinite(d)
            s[f] += d[f]
            c[f] += 1
            hid += h
        P = P + N * (s / c)[:, None]
        k = ~((hid >= 2) & (hid > c - 1))
        P, C, cos = P[k], C[k], cos[k]
        W = P.astype(np.float64) @ v.T[:3, :3].T + v.T[:3, 3]
        out.add(W, C, cos ** 2)
        if tell:
            tell((i + 1.0) / len(vs))
    return out.points()


# ------------------------------------------------- following

class Scanner(object):
    """Follows the camera and collects the scans.

    feed() gets every depth image. In stop mode a scan is taken
    when the camera is held still at a new place, or on demand;
    in continuous mode whenever it has moved on far enough."""

    STILL_S = 0.6                  # held still this long, s
    STILL = (6.0, 0.9)             # and moved less: mm, degrees
    NEW_STOP = (130.0, 12.0)       # next stop from here on
    NEW_MOVE = (70.0, 7.0)         # next view when moving
    NEW_AID = (100.0, 10.0)        # views only for following

    def __init__(self, cam, level=None, find=None, color=None,
                 clean=None, event=None):
        self.cam = cam             # fx, fy, cx, cy of the depth
        self.find = find           # finds a lost view: fn(views,
        self.level = level         # view) -> T or None
        self.color = color or (lambda z, rgb: None)
        self.clean = clean or (lambda z: z)
        self.event = event or (lambda name: None)
        self.lock = threading.RLock()
        self.views = []
        self.jobs = []
        self.L = np.eye(4)         # world -> table
        self.settings(False, True, 8, 1.0)
        self.status = "start"
        self.T = np.eye(4)
        self.step = np.eye(4)
        self.hist = []
        self.zold = []
        self.pend = None
        self.ask = False
        self.rms = self.all_rms = None
        self.loose = 0
        self.version = 0
        self.final = None
        self.final_version = -1
        self.progress = ""
        self.tried = 0.0
        self.alive = True
        self.fps = 0.0
        self.t_last = None
        self.error = None

    def settings(self, moving, on, frames, cell):
        self.moving, self.on = moving, on
        self.frames, self.cell = frames, cell

    def kept(self):
        return [v for v in self.views if v.keep]

    def nearest(self, T, only=None):
        """Views by distance from position T, closest first."""
        out = []
        for v in self.views:
            if only is not None and not only(v):
                continue
            a, b = apart(v.T, T)
            out.append((a / 100.0 + b / 10.0, a, b, v))
        out.sort(key=lambda t: t[0])
        return out

    # ---------------------------------------------- each frame

    def feed(self, z, rgb, now):
        """One depth image (mm, 0 or NaN = none); rgb: function
        that gives the colour image."""
        if self.t_last is not None:
            dt = max(now - self.t_last, 1e-3)
            self.fps = 0.9 * self.fps + 0.1 / dt if self.fps \
                else 1.0 / dt
        self.t_last = now
        v = View(z, self.cam, self.T.copy())
        if v.count < 300:
            self.say("no surface: hold the camera 0.6 to 1.5 m "
                     "away")
            return
        if not self.views:
            v.T = np.eye(4)
            with self.lock:
                self.views.append(v)
            self.T, self.status = np.eye(4), "ok"
            self.hist = [(now, self.T)]
        elif not self.follow(v, now):
            self.pend = None
            self.lost(v, z, now)
            if self.status != "ok":
                return
        self.hist = [h for h in self.hist
                     if now - h[0] < self.STILL_S + 0.4]
        self.hist.append((now, self.T))
        self.zold = []
        self.collect(v, z, rgb, now)

    def follow(self, v, now):
        """Position of the new frame from the views nearby."""
        if self.status != "ok":
            return False
        for guess, dists in (
                (straight(self.T @ self.step), (20.0, 8.0, 4.0)),
                (self.T, (60.0, 25.0, 8.0, 4.0))):
            with self.lock:
                refs = [t[3] for t in self.nearest(guess)[:3]]
            T, rms, fit, seen, loose = align(
                v, refs, guess, dists, 4, 3000)
            a, b = apart(T, self.T)
            if rms is not None and rms < 2.6 and fit > 0.5 \
                    and seen > 0.25 and a < 250 and b < 25 \
                    and proven(v, refs, T, 0.8, fit):
                self.step = rigid_inv(self.T) @ T
                self.T, v.T = T, T
                self.rms, self.loose = rms, loose
                return True
        return False

    def lost(self, v, z, now):
        """Looks for the way back: from the last position, from
        every scan, and once the camera is still by the whole
        shape."""
        if self.status == "ok":
            self.status = "lost"
            self.tried = now - 4.0     # first search in 2 s
            self.event("lost")
        self.step = np.eye(4)
        with self.lock:
            near = self.nearest(self.T)
        k = int(now * 7) % max(1, len(near))
        for i in {0, min(1, len(near) - 1), k}:
            ref = near[i][3]
            refs = [t[3] for t in self.nearest(ref.T)[:3]]
            T, rms, fit, seen, loose = align(
                v, refs, ref.T, (60.0, 25.0, 10.0, 4.0), 5, 2500)
            if rms is not None and rms < 2.2 and fit > 0.6 \
                    and seen > 0.35 and loose == 0 \
                    and proven(v, refs, T, 0.87, fit):
                return self.found(v, T, now)
        c = v.g[:, :, 2]
        self.zold = [(t, a) for t, a in self.zold
                     if now - t < self.STILL_S + 0.4]
        self.zold.append((now, c))
        t0, a = self.zold[0]
        still = now - t0 >= self.STILL_S and \
            np.nanmedian(np.abs(a - c)) < 3.0
        if self.find and still and (self.ask or
                                    now - self.tried > 6.0):
            self.say("looking for the position ...")
            T = self.find(self.views, v)
            self.tried = now
            if T is not None:
                with self.lock:
                    refs = [t[3] for t in self.nearest(T)[:4]]
                T, rms, fit, seen, loose = align(
                    v, refs, T, (15.0, 6.0, 3.0), 6)
                if rms is not None and rms < 2.2 and fit > 0.55 \
                        and seen > 0.3 \
                        and proven(v, refs, T, 0.85, fit):
                    return self.found(v, T, now)
        self.say("position lost: go back to where it was fine, "
                 "slowly")

    def found(self, v, T, now):
        self.T, v.T, self.status = T, T, "ok"
        self.hist = []
        self.event("found")

    def still(self, now):
        if not self.hist or now - self.hist[0][0] < self.STILL_S:
            return False
        for t, T in self.hist:
            a, b = apart(T, self.T)
            if now - t <= self.STILL_S and (
                    a > self.STILL[0] or b > self.STILL[1]):
                return False
        return True

    def far_from(self, lim, only=None):
        n = self.nearest(self.T, only)
        return all(a > lim[0] or b > lim[1]
                   for _, a, b, _ in n)

    def collect(self, v, z, rgb, now):
        """Decides if this frame starts, feeds or ends a scan."""
        if self.pend is not None:
            base, extra, want = self.pend
            a, b = apart(base.T, self.T)
            if a < 25.0 and b < 3.0 and len(extra) < want:
                extra.append((z.copy(), self.T))
            if a >= 25.0 or b >= 3.0 or len(extra) >= want:
                self.pend = None
                self.keep_view(base, extra)
            return
        new = False
        kept = lambda o: o.keep
        if self.ask:
            new, self.ask = True, False
        elif self.on and self.moving:
            new = self.far_from(self.NEW_MOVE, kept)
        elif self.on:
            new = self.still(now) and \
                self.far_from(self.NEW_STOP, kept)
        if new:
            zc = self.clean(np.where(z > 0, z, np.nan))
            v.z = zc.astype(np.float32)
            v.rgb = self.color(v.z, rgb())
            want = self.frames - 1
            if self.moving:
                want = min(want, 4)
            if len(self.jobs) > 6:
                want = 0           # the computer falls behind
            if want > 0:
                self.pend = (v, [], want)
            else:
                self.keep_view(v, [])
            self.say("hold still ..." if not self.moving else "")
            return
        if self.far_from(self.NEW_AID):
            with self.lock:
                self.views.append(v)       # to follow, no scan
        k = len(self.kept())
        if self.loose:
            self.say("the surface is too even here: put a few "
                     "objects around the model")
        elif self.moving:
            self.say("scanning" if self.on else "paused")
        elif not self.on:
            self.say("paused")
        elif self.far_from(self.NEW_STOP, kept):
            self.say("hold still for a scan")
        else:
            self.say("scan {} done, move on".format(k))

    def keep_view(self, v, extra):
        v.keep = True
        with self.lock:
            self.views.append(v)
            v.busy = True
            self.jobs.append(("sharpen", v, extra))
            self.version += 1
        self.event("taken")

    def say(self, text):
        self.message = text
    message = ""

    # ---------------------------------------------- background

    def work(self):
        """One waiting job; False when there is none."""
        with self.lock:
            if not self.jobs:
                return False
            job = self.jobs[0]
        try:
            if job[0] == "sharpen":
                self.job_sharpen(job[1], job[2])
            else:
                self.job_finish()
        except Exception as e:
            self.error = "{}: {}".format(type(e).__name__, e)
        finally:
            with self.lock:
                self.jobs.pop(0)
            self.progress = ""
        return True

    def job_sharpen(self, v, extra):
        if extra:
            sharpen(v, extra)
        with self.lock:
            refs = [t[3] for t in self.nearest(
                v.T, lambda o: o is not v)[:4]]
            first = v is self.views[0] or not refs
            n = len(self.kept())
        if not first:
            T, rms, fit, _, _ = align(v, refs, v.T,
                                      (6.0, 3.0, 2.0), 5)
            if rms is not None and fit > 0.5:
                v.T = T
        if n == 1:
            self.set_level(v)
        # now and then all views at once, so that a round closes
        if (not self.moving and n > 2) or n % 15 == 0:
            self.adjust((8.0, 4.0), 3)
        v.busy = False
        self.version += 1

    def adjust(self, dists, it, tell=None):
        with self.lock:
            vs = list(self.views)
        self.all_rms, self.pairs = optimise(vs, dists, it,
                                            tell=tell)

    def set_level(self, v):
        if self.level is None:
            return
        P = v.g.reshape(-1, 3)
        P = P[np.isfinite(P[:, 2])].astype(np.float64)
        P = P @ v.T[:3, :3].T + v.T[:3, 3]
        try:
            self.L = self.level(P, v.T)
        except Exception:
            self.L = np.eye(4)

    def job_finish(self):
        def tell(name):
            def f(x):
                self.progress = "{} {:.0%}".format(name, x)
            return f
        ver = self.version
        self.adjust((25.0, 12.0, 6.0, 3.0, 2.0), 5,
                    tell("fitting"))
        with self.lock:
            vs = list(self.views)
        P, C = merge(vs, self.cell, tell("merging"))
        self.final = [P, C]
        self.final_version = ver
        self.event("done")

    def finish(self):
        with self.lock:
            if self.pend is not None:
                base, extra, _ = self.pend
                self.pend = None
                self.keep_view(base, extra)
            if self.kept() and not any(
                    j[0] == "finish" for j in self.jobs):
                self.jobs.append(("finish",))

    def undo(self):
        with self.lock:
            for i in range(len(self.views) - 1, -1, -1):
                v = self.views[i]
                if v.keep:
                    v.keep = False     # still helps to follow
                    v.z = v.rgb = None
                    self.version += 1
                    return True
        return False

    def quick(self, cell=3.0):
        """Coarse cloud of the scans for the live display."""
        out = Cells(cell)
        with self.lock:
            vs = self.kept()
        for v in vs:
            z, rgb = v.z, v.rgb
            if z is None:
                continue
            P = v.g.reshape(-1, 3)
            k = max(1, int(round(z.shape[1] / v.g.shape[1])))
            if rgb is not None:
                h, w = v.g.shape[:2]
                C = rgb[k // 2::k, k // 2::k][:h, :w]
                C = C.reshape(-1, 3)
            else:
                C = np.full((len(P), 3), 160)
            ok = np.isfinite(v.n.reshape(-1, 3)[:, 0])
            ok &= np.isfinite(P[:, 2])
            W = P[ok] @ v.T[:3, :3].T + v.T[:3, 3]
            out.add(W, C[ok], np.ones(int(ok.sum())))
        return out.points()
