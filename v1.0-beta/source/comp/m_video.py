import re
import zlib
import struct
import tempfile

DESCRIPTIONS = {
    "films": (
        "'film' outputs of MURMELI components (Traces, Flow\n"
        "Lines, Flood, Erosion, Hachures), List Access. The\n"
        "first is drawn first, later ones on top."),
    "terrain": (
        "Ground under the films: mesh, Brep or cloud (List\n"
        "Access). Needed for the perspective."),
    "area": "Area of the video as a curve (default: all films).",
    "view": "0 = from the top (default), 1 = perspective.",
    "camera": (
        "Perspective: name of a Named View in Rhino. Empty =\n"
        "the Perspective viewport; if there is none, a view\n"
        "from the south-west."),
    "base": (
        "Ground: 0 = paper with hillshade (default), 1 = the\n"
        "terrain's own colours, 2 = white."),
    "seconds": "Length of the video in seconds (default 10).",
    "fps": "Frames per second (default 25).",
    "width": (
        "Width in pixels (default 1920). The height follows\n"
        "the area (top) or is 16:9 (perspective)."),
    "title": "Title in the corner (default: the film names).",
    "stamp": "True = title, time and scale bar (default).",
    "frame": (
        "Still at this point of the video, 0 = start, 1 =\n"
        "end (default 0.5). Written as PNG to 'preview'."),
    "png": "True = also save every frame as PNG.",
    "folder": "Target folder (default: Desktop).",
    "name": "File name without extension (default from films).",
    "export": "Connect a Button. Pressing it renders the video.",
    "file": "Path of the video.",
    "preview": "Path of the still (PNG).",
    "frames": "Number of frames of the video.",
}
OUTPUT_NAMES = ["file", "preview", "frames", "info"]
PAPER = np.array([241.0, 236.0, 222.0])
INK = np.array([24.0, 26.0, 34.0])


# ------------------------------------------------------- cameras

class Cam(object):
    """Maps world points to pixels (x right, y down) + depth."""

    def __init__(self, W, H):
        self.W, self.H = W, H

    def top(self, x0, y0, x1, y1):
        self.kind = "top"
        self.x0, self.y1 = x0, y1
        self.pix = (x1 - x0) / self.W
        return self

    def persp(self, loc, tgt, lens):
        self.kind = "persp"
        f = np.asarray(tgt, float) - np.asarray(loc, float)
        f /= np.linalg.norm(f)
        r = np.cross(f, [0.0, 0.0, 1.0])
        if np.linalg.norm(r) < 1e-9:
            r = np.array([1.0, 0.0, 0.0])
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        self.loc, self.f, self.r, self.u = np.asarray(loc, float), \
            f, r, u
        fov = 2 * math.atan(36.0 / 2.0 / lens)
        self.fpx = (self.W / 2.0) / math.tan(fov / 2.0)
        return self

    def project(self, P):
        P = np.asarray(P, float).reshape(-1, 3)
        if self.kind == "top":
            return np.column_stack([
                (P[:, 0] - self.x0) / self.pix,
                (self.y1 - P[:, 1]) / self.pix, -P[:, 2]])
        d = P - self.loc
        z = d @ self.f
        z = np.where(np.abs(z) < 1e-9, 1e-9, z)
        return np.column_stack([
            self.W / 2.0 + self.fpx * (d @ self.r) / z,
            self.H / 2.0 - self.fpx * (d @ self.u) / z, z])

    def px_per_unit(self, depth):
        if self.kind == "top":
            return 1.0 / self.pix
        return self.fpx / np.maximum(depth, 1e-9)


def find_camera(name):
    """(location, target, lens) from Rhino, or None."""
    try:
        doc = Rhino.RhinoDoc.ActiveDoc
        if doc is None:
            return None
        vp = None
        if name:
            idx = doc.NamedViews.FindByName(name)
            if idx >= 0:
                vp = doc.NamedViews[idx].Viewport
            else:
                warn("Named View '{}' not found.".format(name))
        if vp is None:
            v = doc.Views.Find("Perspective", False)
            vp = v.ActiveViewport if v else None
        if vp is None or not vp.IsPerspectiveProjection:
            return None
        lc, tg = vp.CameraLocation, vp.CameraTarget
        return ((lc.X, lc.Y, lc.Z), (tg.X, tg.Y, tg.Z),
                vp.Camera35mmLensLength)
    except Exception:
        return None


def default_camera(lo, hi):
    c = (lo + hi) / 2.0
    diag = float(np.linalg.norm(hi[:2] - lo[:2]))
    lens = 50.0
    fov = 2 * math.atan(18.0 / lens)
    d = 0.5 * diag / math.tan(fov / 2.0)
    az, el = math.radians(210.0), math.radians(32.0)
    loc = c + d * np.array([math.sin(az) * math.cos(el),
                            math.cos(az) * math.cos(el),
                            math.sin(el)])
    return tuple(loc), tuple(c), lens


# ----------------------------------------------------- the ground

def ground_buffer(cam, terr):
    """Per pixel: world xyz, normal, depth, colour, mask."""
    W, H = cam.W, cam.H
    gb = {"mask": np.zeros((H, W), bool)}
    if terr is None:
        if cam.kind == "top":
            X = cam.x0 + (np.arange(W) + 0.5) * cam.pix
            Y = cam.y1 - (np.arange(H) + 0.5) * cam.pix
            XX, YY = np.meshgrid(X, Y)
            gb["P"] = np.dstack([XX, YY, np.zeros_like(XX)])
            gb["N"] = np.dstack([np.zeros_like(XX),
                                 np.zeros_like(XX),
                                 np.ones_like(XX)])
            gb["depth"] = np.zeros((H, W))
            gb["mask"][:] = True
            gb["rgb"] = None
        return gb
    V, T, rgb = terr
    S = cam.project(V)
    # vertex normals
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    fn = np.cross(b - a, c - a)
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, T[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    vn[vn[:, 2] < 0] *= -1
    attr = np.hstack([V, vn] + ([rgb] if rgb is not None else []))
    Vs = np.column_stack([S[:, 0], S[:, 1], -S[:, 2]])
    zb, A = raster_heights(Vs, T, 0.5, 0.5, 1.0, W, H, attr=attr)
    # rows of the raster run down the screen already (y down)
    m = ~np.isnan(zb)
    gb["mask"] = m
    gb["P"] = A[..., 0:3]
    N = A[..., 3:6]
    N /= np.maximum(np.linalg.norm(N, axis=2), 1e-12)[..., None]
    gb["N"] = N
    gb["depth"] = np.where(m, -zb, np.inf)
    gb["rgb"] = A[..., 6:9] if rgb is not None else None
    return gb


def base_image(gb, base):
    H, W = gb["mask"].shape
    img = np.full((H, W, 3), 255.0)
    m = gb["mask"]
    if base == 2:
        img[m] = 255.0
        return img
    L = np.array([-0.5, 0.5, 0.707])
    L /= np.linalg.norm(L)
    sh = np.clip(gb["N"] @ L, 0, 1) / L[2]
    if base == 1 and gb.get("rgb") is not None:
        col = gb["rgb"]
    else:
        col = np.broadcast_to(PAPER, (H, W, 3))
    lit = col * (0.58 + 0.42 * np.clip(sh, 0, 1.4))[..., None]
    img[m] = np.clip(lit[m], 0, 255)
    return img


# -------------------------------------------------------- drawing

def splat_buf(A, C, xs, ys, rad, rgb, alpha):
    """Soft discs (anti-aliased) into coverage A (H*W,) and
    colour C (H*W, 3); overlaps keep the strongest."""
    n = xs.size
    if n == 0:
        return
    W = splat_buf.W
    H = A.size // W
    rad = np.broadcast_to(np.asarray(rad, float), (n,))
    alpha = np.broadcast_to(np.asarray(alpha, float), (n,))
    rgb = np.broadcast_to(np.asarray(rgb, float), (n, 3))
    R = int(math.ceil(float(rad.max()))) + 1
    bx = np.floor(xs).astype(np.int64)
    by = np.floor(ys).astype(np.int64)
    I, V, K = [], [], []
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            px, py = bx + dx, by + dy
            d = np.hypot(px + 0.5 - xs, py + 0.5 - ys)
            cov = np.clip(rad + 0.5 - d, 0, 1) * alpha
            ok = (cov > 0.01) & (px >= 0) & (py >= 0) & \
                (px < W) & (py < H)
            if ok.any():
                I.append(py[ok] * W + px[ok])
                V.append(cov[ok])
                K.append(np.flatnonzero(ok))
    if not I:
        return
    I = np.concatenate(I)
    V = np.concatenate(V)
    K = np.concatenate(K)
    o = np.argsort(V, kind="stable")
    I, V, K = I[o], V[o], K[o]
    keep = V >= A[I]
    A[I[keep]] = V[keep]
    C[I[keep]] = rgb[K[keep]]


def footprint(img, xs, ys, rad):
    """Pixels, coverage and sample index of soft discs, sorted
    by coverage (assigning in this order keeps the maximum)."""
    H, W = img.shape[:2]
    rad = np.broadcast_to(np.asarray(rad, float), xs.shape)
    R = int(math.ceil(float(rad.max()))) + 1 if xs.size else 1
    bx = np.floor(xs).astype(np.int64)
    by = np.floor(ys).astype(np.int64)
    I, V, K = [], [], []
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            px, py = bx + dx, by + dy
            d = np.hypot(px + 0.5 - xs, py + 0.5 - ys)
            cov = np.clip(rad + 0.5 - d, 0, 1)
            ok = (cov > 0.01) & (px >= 0) & (py >= 0) & \
                (px < W) & (py < H)
            I.append(py[ok] * W + px[ok])
            V.append(cov[ok])
            K.append(np.flatnonzero(ok))
    I, V, K = (np.concatenate(a) if a else np.zeros(0, int)
               for a in (I, V, K))
    o = np.argsort(V, kind="stable")
    return I[o], V[o], K[o]


def composite(img, A, C, alpha=1.0):
    H, W = img.shape[:2]
    a = (A * alpha).reshape(H, W, 1)
    img *= 1.0 - a
    img += C.reshape(H, W, 3) * a


def splat(img, xs, ys, rad, rgb, alpha):
    H, W = img.shape[:2]
    A = np.zeros(H * W)
    C = np.zeros((H * W, 3))
    splat_buf.W = W
    splat_buf(A, C, xs, ys, rad, rgb, alpha)
    composite(img, A, C)


def dense(S, step=0.6):
    """Screen polyline (k, 3) -> samples every 'step' px, with
    the fraction along each sample's segment."""
    seg = np.hypot(*np.diff(S[:, :2], axis=0).T)
    n = np.maximum(1, np.ceil(seg / step).astype(int))
    i = np.repeat(np.arange(seg.size), n)
    f = np.concatenate([np.arange(k) / float(k) for k in n])
    return i, f


def visible(cam, gb, S, tol):
    """Screen samples not hidden behind the ground."""
    if cam.kind == "top":
        return np.ones(S.shape[0], bool)
    H, W = gb["mask"].shape
    xi = np.clip(S[:, 0].astype(int), 0, W - 1)
    yi = np.clip(S[:, 1].astype(int), 0, H - 1)
    return S[:, 2] <= gb["depth"][yi, xi] + tol


# --------------------------------------------------------- layers

class GridLayer(object):
    def __init__(self, L, cam, gb):
        self.L = L
        P = gb["P"]
        self.m = gb["mask"]
        self.r = (P[..., 1] - L["y0"]) / L["cell"]
        self.c = (P[..., 0] - L["x0"]) / L["cell"]

    def draw(self, img, t):
        L = self.L
        ts = L["times"]
        k = int(np.searchsorted(ts, t, "right")) - 1
        k = min(max(k, 0), len(ts) - 1)
        if k < len(ts) - 1 and ts[k + 1] > ts[k]:
            f = (t - ts[k]) / (ts[k + 1] - ts[k])
            f = min(max(f, 0.0), 1.0)
            v = (1 - f) * L["values"][k] + f * L["values"][k + 1]
        else:
            v = L["values"][k]
        m = self.m
        val = ndimage.map_coordinates(
            np.nan_to_num(v), [self.r[m], self.c[m]], order=1,
            mode="constant", cval=np.nan)
        lo, hi = L["lo"], L["hi"]
        gam = L.get("gamma")
        if gam:
            ref = max(abs(lo), abs(hi), 1e-12)
            val = np.sign(val) * np.abs(val / ref) ** gam * ref
        rgb = ramp(np.clip((val - lo) / max(hi - lo, 1e-12), 0, 1),
                   L["pal"]).astype(float)
        cut = L.get("cut")
        a = np.full(val.shape, float(L.get("alpha", 0.9)))
        if cut is not None:
            a *= np.clip((np.abs(val) - cut) / max(abs(cut), 1e-9)
                         * 2, 0, 1)
        a[np.isnan(val)] = 0.0
        img[m] = img[m] * (1 - a[:, None]) + rgb * a[:, None]


class TrackLayer(object):
    def __init__(self, L, cam, gb):
        self.L = L
        self.cam, self.gb = cam, gb
        X = L["xyz"]                                 # (m, K, 3)
        m, K = X.shape[:2]
        S = cam.project(X.reshape(-1, 3)).reshape(m, K, 3)
        self.S = S
        # speed per particle and step (for colour 'speed')
        X = L["xyz"]
        d = np.linalg.norm(np.diff(X, axis=1), axis=2)
        ts = np.asarray(L["times"], float)
        dt = np.maximum(np.diff(ts), 1e-12)
        v = d / dt[None, :]
        v = np.concatenate([v[:, :1], v], axis=1)
        top = np.nanpercentile(v, 95) if np.isfinite(v).any() else 1
        self.v = np.clip(np.nan_to_num(v / max(top, 1e-12)), 0, 1)
        self.ppu = float(np.nanmedian(cam.px_per_unit(
            S[..., 2][~np.isnan(S[..., 2])]))) if cam.kind != \
            "top" else 1.0 / cam.pix

    def draw(self, img, t):
        L = self.L
        ts = np.asarray(L["times"], float)
        tail = float(L.get("tail", 0.0))
        S = self.S
        size = max(1.2, L.get("size", 0.0) * self.ppu)
        if tail <= 0:
            k = int(np.searchsorted(ts, t, "right"))
            P = S[:, :k].reshape(-1, 3)
            tt = np.repeat(ts[None, :k], S.shape[0], 0).ravel()
            ok = ~np.isnan(P[:, 0])
            P, tt = P[ok], tt[ok]
            vis = visible(self.cam, self.gb, P, 1e9)
            rgb = ramp(tt / max(ts[-1], 1e-9), L["pal"])
            splat(img, P[vis, 0], P[vis, 1], size * 0.6, rgb[vis],
                  0.9)
            return
        n = 24
        samp = np.linspace(t - tail, t, n)
        by_speed = L.get("color") == "speed"
        for j, tsm in enumerate(samp):
            if tsm < ts[0]:
                continue
            fi = np.interp(tsm, ts, np.arange(ts.size))
            i0 = int(math.floor(fi))
            i1 = min(i0 + 1, ts.size - 1)
            fr = fi - i0
            P = S[:, i0] * (1 - fr) + S[:, i1] * fr
            ok = ~np.isnan(P[:, 0])
            P = P[ok]
            age = (j + 1) / float(n)
            if by_speed:
                rgb = ramp(self.v[ok, i1], L["pal"])
            else:
                rgb = ramp(np.array([tsm / max(ts[-1], 1e-9)]),
                           L["pal"])[0]
            r = size * (0.35 + 0.65 * age) * (1.5 if j == n - 1
                                               else 1.0)
            splat(img, P[:, 0], P[:, 1], r * 0.6, rgb,
                  0.15 + 0.85 * age ** 1.5)


class LineLayer(object):
    """'lines' (grow / flow) and 'strokes' (on / off)."""

    def __init__(self, L, cam, gb):
        self.L = L
        xs, ys, tv, wv, sv, part = [], [], [], [], [], []
        strokes = L["type"] == "strokes"
        for k, P in enumerate(L["pts"]):
            P = np.asarray(P, float)
            if P.shape[0] < 2:
                continue
            S = cam.project(P)
            i, f = dense(S, 0.8)
            Q = S[i] * (1 - f[:, None]) + S[i + 1] * f[:, None]
            vis = visible(cam, gb, Q, 0.02 * float(np.nanmedian(
                np.abs(Q[:, 2]))) + 1e-6)
            ppu = cam.px_per_unit(Q[:, 2])
            if strokes:
                frac = (i + f) / float(P.shape[0] - 1)
                w = L["width"][k] * ppu * (1 - L.get("taper", 0.5)
                                           * 0.9 * frac)
                tvv = np.full(Q.shape[0], L["t_on"][k])
                sv.append(np.full(Q.shape[0], L["t_off"][k]))
            else:
                T = np.asarray(L["tv"][k], float)
                tvv = T[i] * (1 - f) + T[i + 1] * f
                seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
                cum = np.concatenate([[0], np.cumsum(seg)])
                sv.append(cum[i] * (1 - f) + cum[i + 1] * f)
                w = L.get("width", 0.0) * ppu
            xs.append(Q[vis, 0])
            ys.append(Q[vis, 1])
            tv.append(tvv[vis])
            wv.append(np.maximum(np.broadcast_to(w, tvv.shape)[vis],
                                 0.7))
            sv[-1] = sv[-1][vis]
        cat = lambda a: np.concatenate(a) if a else np.zeros(0)
        self.x, self.y, self.t = cat(xs), cat(ys), cat(tv)
        self.w, self.s = cat(wv), cat(sv)

    def buffers(self, img):
        H, W = img.shape[:2]
        splat_buf.W = W
        return np.zeros(H * W), np.zeros((H * W, 3))

    def draw(self, img, t):
        L = self.L
        rgb = np.asarray(L.get("rgb", INK), float)
        if L["type"] == "strokes" and np.isfinite(self.s).all() \
                and (self.s < 1e17).any():
            # states: one cached picture per state, cross-faded
            if not hasattr(self, "groups"):
                self.groups = {}
                keys = np.unique(np.column_stack([self.t, self.s]),
                                 axis=0)
                for t_on, t_off in keys.tolist():
                    sel = (self.t == t_on) & (self.s == t_off)
                    A, C = self.buffers(img)
                    splat_buf(A, C, self.x[sel], self.y[sel],
                              self.w[sel] / 2.0, rgb, 1.0)
                    self.groups[(t_on, t_off)] = (A, C)
            fade = L.get("fade", 0.0)
            for (t_on, t_off), (A, C) in self.groups.items():
                if fade > 0:
                    a = min(max((t - t_on) / fade + 1, 0), 1) * \
                        min(max((t_off - t) / fade, 0), 1)
                else:
                    a = 1.0 if t_on <= t < t_off else 0.0
                if a > 0.01:
                    composite(img, A, C, a)
            return
        if L["type"] == "lines" and L.get("style") == "flow":
            if not hasattr(self, "faint"):
                self.faint = self.buffers(img)
                splat_buf(self.faint[0], self.faint[1], self.x,
                          self.y, self.w / 2.0, rgb, 1.0)
            composite(img, self.faint[0], self.faint[1], 0.18)
            if not hasattr(self, "foot"):
                self.foot = footprint(img, self.x, self.y,
                                      self.w / 2.0 + 0.2)
            I, V, K = self.foot
            per = L.get("period", 1.0)
            ph = (self.s - L.get("speed", 1.0) * t) / per
            dash = ((ph - np.floor(ph)) < 0.45)[K]
            H, W = img.shape[:2]
            A = np.zeros(H * W)
            A[I[dash]] = V[dash] * 0.95
            a = A.reshape(H, W, 1)
            img *= 1.0 - a
            img += rgb * a
            return
        # growing lines and engraved strokes: add what is new
        if not hasattr(self, "acc") or t < self.t_done:
            self.acc = self.buffers(img)
            self.t_done = -np.inf
        new = (self.t > self.t_done) & (self.t <= t)
        if new.any():
            splat_buf(self.acc[0], self.acc[1], self.x[new],
                      self.y[new], self.w[new] / 2.0, rgb, 1.0)
        self.t_done = t
        composite(img, self.acc[0], self.acc[1], 0.92)


class ProfileLayer(object):
    """'profiles': a section changing from state to state (from
    Section): the ground filled grey, the profile line in the
    terrain colours, the first state as a thin grey line."""

    def __init__(self, L, cam, gb):
        self.L = L
        self.cam = cam
        self.s = np.asarray(L["s"], float)
        self.Z = np.asarray(L["z"], float)
        self.ts = np.asarray(L["times"], float)
        rgb = L.get("rgb")
        self.C = None if rgb is None else np.asarray(rgb, float)
        self.first = None

    def at(self, t):
        ts = self.ts
        if t <= ts[0] or len(ts) == 1:
            return self.Z[0], None if self.C is None else self.C[0]
        if t >= ts[-1]:
            return self.Z[-1], None if self.C is None else \
                self.C[-1]
        k = int(np.searchsorted(ts, t, "right") - 1)
        f = (t - ts[k]) / max(ts[k + 1] - ts[k], 1e-12)
        z = (1 - f) * self.Z[k] + f * self.Z[k + 1]
        c = None if self.C is None else \
            (1 - f) * self.C[k] + f * self.C[k + 1]
        return z, c

    def screen(self, z, s=None):
        L = self.L
        s = self.s if s is None else s
        e = L.get("exag", 1.0)
        P = np.column_stack([L["x0"] + s,
                             L["y0"] + (z - L["zb"]) * e,
                             np.zeros_like(z)])
        return self.cam.project(P)

    def line(self, img, z, rgb, width):
        ok = ~np.isnan(z)
        if ok.sum() < 2:
            return
        S = self.screen(np.where(ok, z, 0.0))
        i, f = dense(S[:, :2], 0.6)
        good = ok[i] & ok[i + 1]
        Q = S[i] * (1 - f[:, None]) + S[i + 1] * f[:, None]
        col = np.asarray(rgb, float)
        if col.ndim == 2:
            col = col[i] * (1 - f[:, None]) + col[i + 1] * f[:, None]
            col = col[good]
        splat(img, Q[good, 0], Q[good, 1], width / 2.0, col, 1.0)

    def draw(self, img, t):
        H, W = img.shape[:2]
        z, c = self.at(t)
        ok = ~np.isnan(z)
        if ok.sum() < 2:
            return
        S = self.screen(np.where(ok, z, 0.0))
        base = self.screen(np.full(1, self.L["zb"]),
                           self.s[:1])[0, 1]
        cols = np.arange(W) + 0.5
        o = np.argsort(S[:, 0])
        sx, sy = S[o, 0], S[o, 1]
        yp = np.interp(cols, sx, sy, left=np.nan, right=np.nan)
        okc = np.interp(cols, sx, ok[o].astype(float),
                        left=0, right=0) > 0.5
        rows = (np.arange(H) + 0.5)[:, None]
        fill = (rows >= yp[None, :]) & (rows <= base) & okc[None, :]
        img[fill] = img[fill] * 0.25 + np.array([206.0, 206, 200]) \
            * 0.75
        if self.first is None:
            self.first = self.Z[0]
        w = max(2.0, W / 480.0)
        self.line(img, self.first, (150, 150, 150), w * 0.5)
        if c is not None:
            self.line(img, z, c, w * 3.2)
            self.line(img, z, INK, w * 0.6)
        else:
            self.line(img, z, INK, w * 1.6)


class CloudLayer(object):
    """'clouds': one point cloud per time (e.g. the recording of
    Astra 2 Scan), each in its own colours until the next one.
    Painted far to near, dots sized by the point density."""

    def __init__(self, L, cam, gb):
        self.L, self.cam, self.gb = L, cam, gb
        self.k, self.cur = None, None

    def prepare(self, k):
        if self.k == k:
            return self.cur
        P = np.asarray(self.L["xyz"][k], float)
        S = self.cam.project(P)
        ok = np.isfinite(S).all(1)
        if self.cam.kind != "top":
            ok &= S[:, 2] > 0
        S = S[ok]
        c = self.L["rgb"][k]
        rgb = np.full((S.shape[0], 3), 40.0) if c is None else \
            np.asarray(c, float)[ok]
        b = 1
        if S.shape[0]:
            tol = 0.02 * float(np.median(np.abs(S[:, 2]))) + 1e-6
            vis = visible(self.cam, self.gb, S, tol)
            S, rgb = S[vis], rgb[vis]
        if S.shape[0]:
            span = (np.ptp(S[:, 0]) + 1) * (np.ptp(S[:, 1]) + 1)
            b = int(np.clip(math.ceil(math.sqrt(span / S.shape[0])),
                            1, 4))
            o = np.argsort(-S[:, 2], kind="stable")
            S, rgb = S[o], rgb[o]
        self.k, self.cur = k, (S, rgb, b)
        return self.cur

    def draw(self, img, t):
        ts = np.asarray(self.L["times"], float)
        if ts.size == 0:
            return
        k = int(np.searchsorted(ts, t, "right")) - 1
        S, rgb, b = self.prepare(min(max(k, 0), ts.size - 1))
        if S.shape[0] == 0:
            return
        H, W = img.shape[:2]
        x0 = np.floor(S[:, 0] - b / 2.0 + 0.5).astype(np.int64)
        y0 = np.floor(S[:, 1] - b / 2.0 + 0.5).astype(np.int64)
        for dy in range(b):
            for dx in range(b):
                x, y = x0 + dx, y0 + dy
                ok = (x >= 0) & (y >= 0) & (x < W) & (y < H)
                img[y[ok], x[ok]] = rgb[ok]


class ImageLayer(object):
    """Pictures from above that fade into each other: rgb = list
    of (ny, nx, 3), first row in the south, over the rectangle
    x0, y0, x1, y1."""

    def __init__(self, L, cam, gb):
        self.L = L
        P = gb["P"]
        m = gb["mask"]
        ny, nx = L["rgb"][0].shape[:2]
        x = (P[..., 0][m] - L["x0"]) / (L["x1"] - L["x0"])
        y = (P[..., 1][m] - L["y0"]) / (L["y1"] - L["y0"])
        ok = (x >= 0) & (x <= 1) & (y >= 0) & (y <= 1)
        self.at = np.flatnonzero(m.ravel())[ok]
        self.rc = [y[ok] * ny - 0.5, x[ok] * nx - 0.5]
        # shade of the ground, so that it does not look flat
        n = np.array([-0.5, 0.5, 0.707])
        n /= np.linalg.norm(n)
        sh = np.clip(gb["N"][m][ok] @ n, 0, 1) / n[2]
        self.sh = (0.68 + 0.32 * np.clip(sh, 0, 1.25))[:, None]
        self.keep = {}

    def one(self, k):
        if k not in self.keep:
            if len(self.keep) > 2:
                self.keep.clear()
            c = self.L["rgb"][k]
            self.keep[k] = np.stack([ndimage.map_coordinates(
                c[..., j].astype(float), self.rc, order=1,
                mode="nearest") for j in range(3)], -1)
        return self.keep[k]

    def draw(self, img, t):
        ts = self.L["times"]
        k = min(max(int(np.searchsorted(ts, t, "right")) - 1, 0),
                len(ts) - 1)
        c = self.one(k)
        if k < len(ts) - 1:
            f = (t - ts[k]) / float(ts[k + 1] - ts[k])
            # each year stands for a while, then fades
            f = min(max((f - 0.35) / 0.65, 0.0), 1.0)
            f = f * f * (3 - 2 * f)
            if f > 0:
                c = c * (1 - f) + self.one(k + 1) * f
        img.reshape(-1, 3)[self.at] = np.clip(c * self.sh, 0, 255)


LAYERS = {"images": ImageLayer, "grid": GridLayer,
          "tracks": TrackLayer,
          "lines": LineLayer, "strokes": LineLayer,
          "profiles": ProfileLayer, "clouds": CloudLayer}


# ------------------------------------------------------- text, io

def find_font(size):
    try:
        from PIL import ImageFont
    except Exception:
        return None
    for f in ("/System/Library/Fonts/Helvetica.ttc",
              "/Library/Fonts/Arial.ttf",
              "C:/Windows/Fonts/arial.ttf",
              "/usr/share/fonts/truetype/liberation/"
              "LiberationSans-Regular.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default()
    except Exception:
        return None


def stamp_text(img8, lines, cam, s):
    """Title, time and scale bar on a uint8 image."""
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return img8
    H, W = img8.shape[:2]
    fs = max(12, int(W / 70))
    font = find_font(fs)
    small = find_font(int(fs * 0.8))
    im = Image.fromarray(img8)
    d = ImageDraw.Draw(im)
    x, y = int(fs * 1.4), int(fs * 1.2)
    for k, t in enumerate(lines):
        d.text((x, y), t, fill=(24, 26, 34),
               font=font if k == 0 else small)
        y += int(fs * (1.5 if k == 0 else 1.2))
    if cam.kind == "top":
        span = W * cam.pix * s / 5.0
        e = 10 ** math.floor(math.log10(max(span, 1e-9)))
        bar = max(n * e for n in (1, 2, 5) if n * e <= span)
        bl = bar / s / cam.pix
        bx, by = W - int(fs * 1.4) - bl, H - int(fs * 1.6)
        for q in range(4):
            a = bx + bl * q / 4.0
            d.rectangle([a, by, a + bl / 4.0, by + fs * 0.35],
                        fill=(24, 26, 34) if q % 2 == 0
                        else (255, 255, 255), outline=(24, 26, 34))
        d.text((bx + bl, by - fs * 1.1), "{:g} m".format(bar),
               fill=(24, 26, 34), font=small, anchor="ra")
    return np.asarray(im)


def write_png(path, img8):
    H, W = img8.shape[:2]
    raw = b"".join(b"\x00" + img8[j].tobytes() for j in range(H))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2,
                                            0, 0, 0)))
        fh.write(chunk(b"IDAT", zlib.compress(raw, 6)))
        fh.write(chunk(b"IEND", b""))


def film_time(f, t):
    """Time stamp; films with 'date0' count days from it."""
    if f.get("date0"):
        import datetime
        d = datetime.date.fromisoformat(f["date0"]) + \
            datetime.timedelta(days=int(round(t)))
        return d.strftime("%d.%m.%Y")
    return fmt_time(t, f.get("unit", ""))


def fmt_time(t, unit):
    if unit == "min" and t >= 60:
        return "{:d} h {:02d} min".format(int(t // 60),
                                          int(round(t % 60)))
    if unit == "years":
        return "{:.0f} years".format(t)
    if unit == "year":
        return "{:.0f}".format(t)
    if unit in ("", "rel"):
        return "{:.0f} %".format(100 * t)
    return "{:.1f} {}".format(t, unit)


# ----------------------------------------------------------- main

def film_ground(films):
    """Without 'terrain': the ground the film was computed on
    (water and erosion films carry their height raster)."""
    for f in films:
        cands = ([f["ground"]] if f.get("ground") else []) + \
            [L for L in f["layers"] if L["type"] == "grid"]
        for L in cands:
            z = L.get("z")
            if z is None:
                continue
            z = np.asarray(z, float)
            k = max(1, int(math.ceil(math.sqrt(z.size / 400000.0))))
            zs = z[::k, ::k]
            ny, nx = zs.shape
            st = k * L["cell"]
            X, Y = np.meshgrid(L["x0"] + np.arange(nx) * st,
                               L["y0"] + np.arange(ny) * st)
            V = np.column_stack([X.ravel(), Y.ravel(), zs.ravel()])
            idx = np.arange(nx * ny).reshape(ny, nx)
            ok = ~np.isnan(zs)
            q = ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]
            a, b = idx[:-1, :-1][q], idx[:-1, 1:][q]
            c, d = idx[1:, 1:][q], idx[1:, :-1][q]
            T = np.vstack([np.column_stack([a, b, c]),
                           np.column_stack([a, c, d])])
            V[np.isnan(V[:, 2]), 2] = float(np.nanmin(zs))
            if T.shape[0]:
                return (V, T, None)
    return None


def film_bounds(films):
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for f in films:
        for L in f["layers"]:
            if L["type"] == "grid":
                v = L["values"][0]
                x1 = L["x0"] + (v.shape[1] - 1) * L["cell"]
                y1 = L["y0"] + (v.shape[0] - 1) * L["cell"]
                lo[:2] = np.minimum(lo[:2], [L["x0"], L["y0"]])
                hi[:2] = np.maximum(hi[:2], [x1, y1])
                z = L.get("z")
                if z is not None and np.isfinite(z).any():
                    lo[2] = min(lo[2], float(np.nanmin(z)))
                    hi[2] = max(hi[2], float(np.nanmax(z)))
                else:
                    lo[2], hi[2] = min(lo[2], 0.0), max(hi[2], 0.0)
            elif L["type"] == "images":
                lo[:2] = np.minimum(lo[:2], [L["x0"], L["y0"]])
                hi[:2] = np.maximum(hi[:2], [L["x1"], L["y1"]])
                lo[2], hi[2] = min(lo[2], 0.0), max(hi[2], 0.0)
            elif L["type"] == "clouds":
                for P in L["xyz"]:
                    P = np.asarray(P, float)
                    if P.size:
                        lo = np.minimum(lo, P.min(0))
                        hi = np.maximum(hi, P.max(0))
            elif L["type"] == "tracks":
                X = L["xyz"].reshape(-1, 3)
                X = X[~np.isnan(X[:, 0])]
                if X.size:
                    lo, hi = np.minimum(lo, X.min(0)), \
                        np.maximum(hi, X.max(0))
            else:
                for P in L["pts"]:
                    P = np.asarray(P)
                    lo, hi = np.minimum(lo, P.min(0)), \
                        np.maximum(hi, P.max(0))
    return lo, hi


def render(films, layers, cam, gb, base, tv, stamp, title, s):
    img = base_image(gb, base)
    for f, ls in zip(films, layers):
        tf = f["t0"] + (f["t1"] - f["t0"]) * tv
        for lay in ls:
            lay.draw(img, tf)
    img8 = np.clip(np.rint(img), 0, 255).astype(np.uint8)
    if stamp:
        f = films[0]
        tf = f["t0"] + (f["t1"] - f["t0"]) * tv
        img8 = stamp_text(img8, [title, film_time(f, tf)], cam, s)
    return img8


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    films = film_load(get_list("films"))
    if not films:
        remark("Connect 'film' outputs of MURMELI components.")
        out["info"] = "Connect films."
        return out
    s = m_per_unit()
    flat = all(f.get("flat") for f in films)
    if any(f.get("flat") for f in films) and not flat:
        warn("Section films are drawings: export them on their "
             "own, not with map films.")
        films = [f for f in films if not f.get("flat")]
    t = None if flat else load_terrain("terrain")
    terr = None
    if t is not None:
        if t.kind == "mesh":
            V, T = t.xyz, triangles(t.faces)
        else:
            m = load_surface("terrain")
            V, T = mesh_tris(m)
        rgb = None
        if t.kind == "mesh" and t.argb is not None:
            a = np.asarray(t.argb, np.int64) & 0xFFFFFFFF
            rgb = np.column_stack([(a >> 16) & 255, (a >> 8) & 255,
                                   a & 255]).astype(float)
        terr = (V, T, rgb)
    if terr is None and not flat:
        terr = film_ground(films)
    lo, hi = film_bounds(films)
    if terr is not None:
        lo = np.minimum(lo, terr[0].min(0))
        hi = np.maximum(hi, terr[0].max(0))
    ar = load_curves("area")
    if ar:
        bb = ar[0].GetBoundingBox(True)
        lo[:2], hi[:2] = [bb.Min.X, bb.Min.Y], [bb.Max.X, bb.Max.Y]
    if not np.isfinite(lo).all():
        error("The films are empty.")
        return out
    if flat:
        # a drawing: a margin and at least a 16:9 frame
        dx, dy = hi[0] - lo[0], hi[1] - lo[1]
        m = 0.06 * max(dx, dy)
        lo[:2] -= m
        hi[:2] += m
        dy2 = (hi[0] - lo[0]) * 9 / 16.0
        if hi[1] - lo[1] < dy2:
            c = (hi[1] + lo[1]) / 2.0
            lo[1], hi[1] = c - dy2 / 2, c + dy2 / 2
    view = 1 if get_opt("view", 0, int) == 1 and not flat else 0
    W = max(160, get_opt("width", 1920, int)) // 2 * 2
    if view == 0:
        dx, dy = hi[0] - lo[0], hi[1] - lo[1]
        H = int(round(W * dy / max(dx, 1e-9))) // 2 * 2
        if H > 2160:
            W = int(W * 2160.0 / H) // 2 * 2
            H = 2160
        cam = Cam(W, max(H, 2)).top(lo[0], lo[1], hi[0], hi[1])
    else:
        if terr is None:
            error("The perspective needs a 'terrain'.")
            return out
        H = int(round(W * 9 / 16.0)) // 2 * 2
        c = find_camera(str(globals().get("camera") or "").strip())
        if c is None:
            c = default_camera(lo, hi)
        cam = Cam(W, H).persp(*c)
    gb = ground_buffer(cam, terr)
    layers = [[LAYERS[L["type"]](L, cam, gb) for L in f["layers"]
               if L["type"] in LAYERS] for f in films]
    base = min(max(get_opt("base", 0, int), 0), 2)
    stamp = get_opt("stamp", True, bool)
    title = str(globals().get("title") or "").strip() or \
        " + ".join(f.get("name", "") for f in films)
    secs = max(0.5, get_opt("seconds", 10.0, float))
    fps = min(60, max(1, get_opt("fps", 25, int)))
    nfr = int(round(secs * fps))
    out["frames"] = nfr
    fr = min(1.0, max(0.0, get_opt("frame", 0.5, float)))
    still = render(films, layers, cam, gb, base, fr, stamp, title, s)
    folder = str(globals().get("folder") or "").strip() or \
        os.path.join(os.path.expanduser("~"), "Desktop")
    fname = str(globals().get("name") or "").strip() or \
        re.sub(r"[^\w\- ]+", "", "_".join(
            f.get("name", "film") for f in films)).replace(" ", "-")
    fname += "_" + ("top" if view == 0 else "perspective")
    pdir = folder if os.path.isdir(folder) else tempfile.gettempdir()
    prev = free_path(os.path.join(pdir, fname + "_still.png"))
    write_png(prev, still)
    out["preview"] = prev
    head = "{} x {} px, {} frames ({:g} s at {} fps), {}".format(
        W, cam.H, nfr, secs, fps, "top" if view == 0 else
        "perspective")
    if not get_opt("export", False, bool):
        out["info"] = head + "\nstill: " + prev + \
            "\npress 'export' to render the video"
        return out
    if not os.path.isdir(folder):
        error("Set 'folder' to an existing folder.")
        return out
    path = free_path(os.path.join(folder, fname + ".mp4"))
    if os.path.basename(path) != fname + ".mp4":
        remark("{}.mp4 is open elsewhere; written as {}.".format(
            fname, os.path.basename(path)))
    pngdir = None
    if get_opt("png", False, bool):
        pngdir = os.path.join(folder, fname + "_frames")
        os.makedirs(pngdir, exist_ok=True)
    import imageio_ffmpeg
    wr = imageio_ffmpeg.write_frames(
        path, (W, cam.H), fps=fps, codec="libx264",
        pix_fmt_out="yuv420p", macro_block_size=2,
        output_params=["-crf", "18", "-preset", "veryfast"])
    try:
        wr.send(None)
        for k in range(nfr):
            show_progress(k / float(nfr), "frame {} of {}".format(
                k + 1, nfr))
            tv = k / float(max(nfr - 1, 1))
            img8 = render(films, layers, cam, gb, base, tv, stamp,
                          title, s)
            wr.send(np.ascontiguousarray(img8))
            if pngdir:
                fn_k = "{}_{:05d}.png".format(fname, k)
                write_png(os.path.join(pngdir, fn_k), img8)
    finally:
        try:
            wr.close()
        except Exception:
            pass
    out["file"] = path
    out["info"] = head + "\nwritten: " + path + \
        "\ntime: {:.1f} s".format(time.time() - T0)
    return out


safe_run(main, "Export Video", DESCRIPTIONS)
