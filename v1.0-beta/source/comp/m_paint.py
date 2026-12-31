
# ================================================= component

DESCRIPTIONS = {
    "terrain": (
        "Terrain: mesh, Brep or point cloud. In a cloud, what\n"
        "stands above the ground is painted as trees.\n"
        "Colours (SWISSIMAGE, analyses) come in with 'own'.\n"
        "Settings: List Access, Type Hint GeometryBase."),
    "trees": (
        "Trees, optional: point clouds, meshes, or points, one\n"
        "tree for each (Growth, Site Plan). List Access."),
    "houses": (
        "Houses, walls, bridges, optional: meshes, Breps or\n"
        "clouds. Meshes have sharp edges and look better near\n"
        "the camera. List Access."),
    "water": (
        "Water, optional: meshes (Flood, Flood Levels) or\n"
        "closed curves of lakes and rivers. List Access."),
    "around": (
        "Terrain of the surroundings, optional and coarse, for\n"
        "example swissALTI3D of a large area thinned to 20 or\n"
        "30 m: the mountains behind and their shadows. It may\n"
        "lie under 'terrain'. Without it the edge of the\n"
        "terrain fades into mist. List Access."),
    "view": (
        "0 = what the Rhino viewport shows, in perspective\n"
        "    (default)\n"
        "1 = bird's-eye view, from the south-west if 'eye' and\n"
        "    'look' are empty\n"
        "2 = first person, 1.7 m above the ground at 'eye'"),
    "camera": (
        "View 0: name of a Named View in Rhino. Empty (default)\n"
        "= the active viewport, else the Perspective one."),
    "eye": (
        "View 1: where the camera is. View 2: where you stand,\n"
        "the height is taken from the terrain. Empty = chosen\n"
        "for you."),
    "look": (
        "Where the camera looks. Empty = the middle of the\n"
        "terrain (view 1) or its highest point (view 2)."),
    "lens": (
        "Focal length in mm, as in the Rhino camera. Smaller =\n"
        "wider. 0 = the viewport's own, 35 for bird's-eye, 24\n"
        "for first person (default)."),
    "manner": (
        "0 light: soft, unpainted\n"
        "1 Segantini: threads of pure colour (default)\n"
        "2 Kirchner: angular planes, dark contours\n"
        "3 Turner: watercolour, blue morning\n"
        "4 Hodler: calm planes, blue contour, long clouds\n"
        "5 woodblock: flat colours, thin lines\n"
        "6 Turner: watercolour, red evening"),
    "manner2": (
        "A second manner to mix with the first, 0 to 6 as\n"
        "above. Empty = none (default)."),
    "blend": (
        "How much of the second manner, 0 to 1 (default 0.5)."),
    "blend_by": (
        "How the two are mixed:\n"
        "0 = patches (default): the colours are mixed, and the\n"
        "    two ways of painting change from place to place\n"
        "1 = distance: the first in front, the second far away\n"
        "2 = sky: the land in the first, the sky in the second\n"
        "3 = colours only: painted like the first, with the\n"
        "    colours of both"),
    "sun_dir": (
        "Direction of the sun in degrees from north, 90 = east,\n"
        "180 = south. Look towards it for glow, away from it\n"
        "for clear colours. Empty = as the manner; Kirchner and\n"
        "Hodler take it from the side."),
    "sun_alt": (
        "Height of the sun in degrees. 5 to 15 = long shadows,\n"
        "60 = noon in summer. Empty = as the manner."),
    "haze": (
        "Air between you and the far things. 0 = clear, 1 = as\n"
        "the manner (default), 3 = thick mist."),
    "clouds": (
        "Share of the sky with clouds, 0 to 1. Empty = as the\n"
        "manner."),
    "snow": (
        "Snow on the ground above this height, in model units,\n"
        "not on steep rock. Empty = no snow (default)."),
    "own": (
        "How much of the colours of terrain, trees and houses\n"
        "stays: 0 = only the palette of the manner, 1 = only\n"
        "their own (default 0.4). Without colours no effect."),
    "brush": (
        "Size of the strokes. 0.5 = fine, 2 = broad and more\n"
        "abstract (default 1)."),
    "seed": "Another number = other strokes and clouds (default 1).",
    "width": (
        "Width of the picture in pixels, 400 to 6000 (default\n"
        "2400 = 20 cm at 300 dpi). The strokes keep their size\n"
        "in the picture. Try with 1000 first, it is quicker."),
    "ratio": (
        "Width divided by height (default 1.6). 1 = square,\n"
        "3 = panorama, 0.7 = upright."),
    "folder": "Target folder (default: Desktop).",
    "name": "File name without extension (default: the manner).",
    "show": (
        "True (default) = the picture opens in the picture\n"
        "viewer of the computer when it is done."),
    "render": (
        "Connect a Button. Pressing it paints the picture, in\n"
        "about 5 to 30 seconds."),
    "picture": "Path of the picture (PNG).",
}
OUTPUT_NAMES = ["picture", "info"]
NAMES = ["Light", "Segantini", "Kirchner", "Turner blue",
         "Hodler", "Woodblock", "Turner red"]
RASTER_CELLS = 1500000
MAX_POINTS = 1500000


def rgb_of(colors):
    if colors is None or len(colors) == 0:
        return None
    v = np.array([c.ToArgb() for c in colors], dtype=np.int64)
    return rgb_from(v)


def rgb_from(v):
    if v is None:
        return None
    v = np.asarray(v, dtype=np.int64)
    return np.stack([(v >> 16) & 255, (v >> 8) & 255, v & 255],
                    1).astype(float)


def raster_of(V, T, rgb, most):
    """Mesh as Ground; the raster is as fine as the mesh."""
    lo, hi = V.min(0), V.max(0)
    w = np.maximum(hi[:2] - lo[:2], 1e-9)
    cell = math.sqrt(w[0] * w[1] / min(
        most, max(6.0 * len(T), 40000.0)))
    nx, ny = [max(4, int(q / cell)) for q in w]
    r = raster_heights(V, T, lo[0] + 0.5 * cell, lo[1]
                       + 0.5 * cell, cell, nx, ny, attr=rgb)
    z, col = r if rgb is not None else (r, None)
    if np.isnan(z).all():
        return None
    if col is not None:
        for k in range(3):
            col[..., k] = _fill_holes(np.nan_to_num(
                col[..., k]), ~np.isnan(z))
    return Ground(lo[0], lo[1], cell, z, col)


def crown_normals(g, P):
    """Trees are lit by the form of the whole crown."""
    s = ndimage.gaussian_filter(np.maximum(g.top, g.full), 2.0)
    gy, gx = np.gradient(s, g.cell)
    n = np.dstack([-gx, -gy, np.full(gx.shape, 0.8)])
    n /= np.linalg.norm(n, axis=2)[..., None]
    k, _ = g.index(P[:, 0], P[:, 1])
    return n.reshape(-1, 3)[k]


def on_triangles(V, T, rgb, step, most, rng):
    """Points spread evenly over triangles, with normals."""
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    n = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(n, axis=1)
    total = float(area.sum())
    if total <= 0:
        return None
    m = int(min(most, max(200, 1.6 * total / step ** 2)))
    i = np.searchsorted(np.cumsum(area) / total, rng.random(m))
    i = np.minimum(i, len(T) - 1)
    u, w = rng.random((m, 1)), rng.random((m, 1))
    f = u + w > 1
    u, w = np.where(f, 1 - u, u), np.where(f, 1 - w, w)
    P = a[i] + u * (b[i] - a[i]) + w * (c[i] - a[i])
    N = n[i] / np.maximum(2 * area[i], 1e-30)[:, None]
    col = None if rgb is None else rgb[T[i, 0]]
    return P, N, col, 1.9 * math.sqrt(total / m)


def tree_forms(g, pts, unit, rng):
    """A crown of points for every tree point."""
    n = len(pts)
    m = int(min(900, max(60, 700000 // n)))
    h = (11.0 + 5.0 * rng.random(n)) / unit
    r = h * (0.17 + 0.08 * rng.random(n))
    j = np.repeat(np.arange(n), m)
    t = rng.random(j.size) ** 1.35
    a = 2 * math.pi * rng.random(j.size)
    # spruce: a cone of branches in tiers, a short stem
    w = r[j] * (1 - t) ** 0.85 * (
        0.78 + 0.45 * np.mod(-t * 7.0 + 0.3 * rng.random(
            n)[j], 1.0))
    w *= 0.75 + 0.25 * rng.random(j.size)
    z0 = g.at(g.full, pts[:, 0], pts[:, 1])
    P = np.column_stack([
        pts[j, 0] + w * np.cos(a), pts[j, 1] + w * np.sin(a),
        z0[j] + h[j] * (0.12 + 0.88 * t)])
    N = np.column_stack([np.cos(a), np.sin(a), 0.9 * t])
    N /= np.linalg.norm(N, axis=1)[:, None]
    return P, N, float(np.median(r)) * 0.2


class Things(object):
    """All points of trees, houses and water."""

    def __init__(self):
        self.P, self.N, self.w, self.s = [], [], [], []
        self.c, self.count = [], {}
        self.meshes, self.lakes = [], []

    def add(self, P, N, what, size, col):
        if P is None or not len(P):
            return
        n = len(P)
        self.P.append(P)
        self.N.append(N)
        self.w.append(np.full(n, what, np.int8))
        self.s.append(np.full(n, float(size)))
        self.c.append(np.full((n, 3), np.nan)
                      if col is None else col)
        self.count[what] = self.count.get(what, 0) + n


def spacing(P):
    w = np.maximum(np.ptp(P[:, :2], axis=0), 1e-9)
    # not over the holes: only squares with points
    n = max(1, int(math.sqrt(len(P) / 6.0)))
    k = np.floor((P[:, :2] - P[:, :2].min(0)) / w * n * 0.99999)
    full = np.unique(k[:, 0] * n + k[:, 1]).size
    return math.sqrt(w[0] * w[1] * full / float(n * n) / len(P))


def read_things(name, what, g, things, unit, rng):
    step = g.cell * 1.2
    pts, curves = [], []
    for x in resolve(raw_items(name)):
        if x is None:
            continue
        if isinstance(x, rg.PointCloud):
            P = pts_to_np(x.GetPoints())
            c = rgb_of(x.GetColors()) if x.ContainsColors \
                else None
            k = max(1, int(math.ceil(len(P) / float(
                MAX_POINTS))))
            P, c = P[::k], None if c is None else c[::k]
            if len(P) < 3:
                continue
            g.add_top(P)
            things.add(P, crown_normals(g, P), what,
                       1.5 * spacing(P), c)
            continue
        p = to_point(x)
        if p is not None:
            pts.append((p.X, p.Y, p.Z))
            continue
        if isinstance(x, rg.Curve):
            curves.append(x)
            continue
        for m in to_meshes(x, True):
            if not usable(m):
                continue
            V, F, argb = mesh_arrays(m)
            r = on_triangles(V, triangles(F), rgb_from(argb),
                             step, 700000, rng)
            if r is None:
                continue
            P, N, c, size = r
            if what != WATER:
                g.add_top(P)
            if what == TREE:
                things.add(P, N, what, size, c)
            else:
                things.meshes.append((V, triangles(F), what,
                                      rgb_from(argb)))
                things.count[what] = things.count.get(
                    what, 0) + len(F)
    if pts and what == TREE:
        P, N, size = tree_forms(g, np.array(pts), unit, rng)
        g.add_top(P)
        things.add(P, N, what, size, None)
    for x in curves:
        water_in(x, what, g, things)


def water_in(crv, what, g, things):
    """A closed curve becomes a sheet of water."""
    if what != WATER or not crv.IsClosed:
        return
    poly = np.asarray(curve_polyline(crv, 2.0 * g.cell))
    lo, hi = poly.min(0), poly.max(0)
    ny, nx = g.z.shape
    x = g.x0 + (np.arange(nx) + 0.5) * g.cell
    y = g.y0 + (np.arange(ny) + 0.5) * g.cell
    x = x[(x > lo[0]) & (x < hi[0])]
    y = y[(y > lo[1]) & (y < hi[1])]
    if not x.size or not y.size:
        return
    X, Y = np.meshgrid(x, y)
    xy = np.column_stack([X.ravel(), Y.ravel()])
    xy = xy[in_poly(xy, poly)]
    if not len(xy):
        return
    shore = g.at(g.full, poly[:, 0], poly[:, 1])
    a, b = np.percentile(shore, (10, 90))
    if b - a < 0.12 * float(np.ptp(poly[:, :2], axis=0).max()):
        # a lake: level, the ground below it goes down
        h = float(np.percentile(shore, 30))
        k, _ = g.index(xy[:, 0], xy[:, 1])
        for q in (g.z, g.top, g.full):
            f = q.ravel()
            f[k] = np.minimum(f[k], h - 0.3 * g.cell)
            q[...] = f.reshape(q.shape)
        # the shore right beside it is not higher than the water
        m = np.zeros(g.z.shape, bool)
        m.ravel()[k] = True
        m = ndimage.binary_dilation(m, iterations=2) & ~m
        for q in (g.z, g.full):
            q[m] = np.minimum(q[m], h - 0.02 * g.cell)
        things.lakes.append((poly, h))
        things.count[WATER] = things.count.get(WATER, 0) + 1
        return
    z = g.at(g.full, xy[:, 0], xy[:, 1]) + 0.35 * g.cell
    N = np.zeros((len(xy), 3))
    N[:, 2] = 1.0
    things.add(np.column_stack([xy, z]), N, WATER,
               1.5 * g.cell, None)


def rhino_camera(name):
    """(eye, look, lens) of the viewport, or None."""
    try:
        d = Rhino.RhinoDoc.ActiveDoc
        if d is None:
            return None
        vp = None
        if name:
            i = d.NamedViews.FindByName(name)
            if i >= 0:
                vp = d.NamedViews[i].Viewport
            else:
                warn("Named View '{}' not found.".format(name))
        if vp is None and d.Views.ActiveView is not None:
            vp = d.Views.ActiveView.ActiveViewport
        if vp is None or not vp.IsPerspectiveProjection:
            v = d.Views.Find("Perspective", False)
            vp = v.ActiveViewport if v else None
        if vp is None or not vp.IsPerspectiveProjection:
            return None
        a, b = vp.CameraLocation, vp.CameraDirection
        return ((a.X, a.Y, a.Z), (a.X + b.X, a.Y + b.Y,
                                  a.Z + b.Z),
                float(vp.Camera35mmLensLength))
    except Exception:
        return None


def one_point(name):
    p = load_points(name)
    return None if not p else np.array([p[0].X, p[0].Y, p[0].Z],
                                       float)


def choose_camera(view, g, unit, ratio):
    """-> eye, look, lens, words"""
    lens = max(0.0, get_opt("lens", 0.0, float))
    eye, look = one_point("eye"), one_point("look")
    ny, nx = g.z.shape
    mid = np.array([g.x0 + 0.5 * nx * g.cell,
                    g.y0 + 0.5 * ny * g.cell, 0.0])
    if view == 0:
        c = rhino_camera(str(globals().get("camera")
                             or "").strip())
        if c is not None:
            return (np.array(c[0]), np.array(c[1]),
                    lens or c[2], "Rhino viewport")
        remark("No perspective viewport found: bird's-eye view.")
        view = 1

    def ground(p):
        return float(g.at(g.full, p[:1], p[1:2])[0])
    mid[2] = ground(mid)
    if view == 1:
        lens = lens or 35.0
        if look is None:
            look = mid
        if eye is None:
            size = math.hypot(nx, ny) * g.cell
            d = 0.4 * size * lens / 18.0
            a, e = math.radians(215.0), math.radians(24.0)
            way = np.array([math.sin(a) * math.cos(e),
                            math.cos(a) * math.cos(e),
                            math.sin(e)])
            # back until all of the terrain is in the picture
            x = g.x0 + np.array([0, 0.5, 1]) * nx * g.cell
            y = g.y0 + np.array([0, 0.5, 1]) * ny * g.cell
            X, Y = [q.ravel() for q in np.meshgrid(x, y)]
            Q = np.column_stack([X, Y, g.at(g.full, X, Y)])
            for _ in range(60):
                eye = look + d * way
                # a little sky above
                to = look + np.array([0, 0, 0.05 * d])
                u, w, z = View(100, max(8, int(100 / ratio)),
                               eye, to, lens).project(Q)
                h = 100 / ratio
                if (z > 0).all() and u.min() > 2 and u.max() < 98 \
                        and w.min() > 0.02 * h \
                        and w.max() < 1.02 * h:
                    break
                d *= 1.06
            look = to
        return eye, look, lens, "bird's-eye view"
    lens = lens or 24.0
    if eye is None:
        eye = mid.copy()
        remark("'eye' is empty: standing in the middle of the "
               "terrain.")
    j = g.index(eye[:1], eye[1:2])
    if j[1][0]:
        warn("'eye' lies outside the terrain.")
    eye = np.array([eye[0], eye[1], ground(eye) + 1.7 / unit])
    if look is None:
        k = int(np.argmax(g.z))
        look = np.array([g.x0 + (k % nx + 0.5) * g.cell,
                         g.y0 + (k // nx + 0.5) * g.cell, 0.0])
        if np.hypot(*(look - eye)[:2]) < 5 * g.cell:
            look = mid + [1.0, 1.0, 0.0]
        look[2] = eye[2] + 0.12 * np.hypot(*(look - eye)[:2])
    elif look[2] < ground(look):
        look = np.array([look[0], look[1],
                         ground(look) + 1.7 / unit])
    return eye, look, lens, "first person"


def open_picture(path):
    try:
        import sys
        if sys.platform == "darwin":
            import subprocess
            subprocess.Popen(["open", path])
        else:
            os.startfile(path)
    except Exception:
        remark("The picture could not be opened by itself: "
               + path)


def scene(unit, rng):
    """Ground and things from the inputs, or None."""
    t = load_terrain()
    if t is None:
        return None
    things = Things()
    if t.kind == "cloud":
        if len(t.xyz) < 50:
            warn("The cloud has too few points.")
            return None
        show_progress(0.05, "ground of the cloud")
        c = CloudGround(t.xyz, 0.0, 2, unit)
        k = max(1, int(math.ceil(len(t.xyz) / 3.0e6)))
        P = t.xyz[::k]
        high = np.zeros(len(P), bool)
        for s in range(0, len(P), 1000000):
            q = P[s:s + 1000000]
            high[s:s + 1000000] = c.high(q, *c.corners(q))
        rgb = rgb_of(t.colors)
        col = None
        if rgb is not None:
            rgb = rgb[::k]
            i, _ = c.corners(P[~high])
            n = np.bincount(i[:, 0], minlength=len(c.V))
            col = np.column_stack([np.bincount(
                i[:, 0], rgb[~high, a], len(c.V))
                / np.maximum(n, 1) for a in range(3)])
            # vertices without a point take the mean
            col[n == 0] = col[n > 0].mean(0)
        g = raster_of(c.V, c.T, col, RASTER_CELLS)
        P = P[high]
        if g is not None and len(P) > 10:
            m = max(1, int(math.ceil(len(P) / float(
                MAX_POINTS))))
            P = P[::m]
            g.add_top(P)
            things.add(P, crown_normals(g, P), TREE,
                       1.5 * max(spacing(P), 0.6 * g.cell),
                       None if rgb is None else rgb[high][::m])
    else:
        show_progress(0.05, "terrain")
        g = raster_of(t.xyz, triangles(t.faces),
                      rgb_from(t.argb), RASTER_CELLS)
    if g is None:
        warn("No terrain could be made from this input.")
        return None
    for name, what in (("trees", TREE), ("houses", HOUSE),
                       ("water", WATER)):
        read_things(name, what, g, things, unit, rng)
    a = load_terrain("around")
    if a is not None:
        if a.kind == "cloud":
            c = CloudGround(a.xyz, 0.0, 0, unit)
            a = raster_of(c.V, c.T, None, RASTER_CELLS)
        else:
            a = raster_of(a.xyz, triangles(a.faces), None,
                          RASTER_CELLS)
        if a is not None:
            g.set_around(a)
    return g, things


def between(a, b, t):
    """Palette between two manners; painted like the first."""
    m = dict(a)

    def colour(p, q):
        return "{:02x}{:02x}{:02x}".format(*[int(round(c)) for c in
                                             mix(hexa(p)[0],
                                                 hexa(q)[0], t)])
    for k, p in a.items():
        q = b[k]
        if k == "name":
            continue
        if isinstance(p, str):
            m[k] = colour(p, q)
        elif isinstance(p, tuple) and isinstance(p[0], str):
            m[k] = tuple(colour(x, y) for x, y in zip(p, q))
        elif k != "sun":
            m[k] = mix(p, q, t)
    # the short way round for the sun
    d = (b["sun"][0] - a["sun"][0] + 180) % 360 - 180
    m["sun"] = (a["sun"][0] + t * d,
                mix(a["sun"][1], b["sun"][1], t))
    return m


def share_of(v, how, t, rng):
    """0-1 per pixel: where the second manner paints."""
    H, W = v.H, v.W
    sky = (v.what == 0).reshape(H, W)
    if how == 2:
        return ndimage.gaussian_filter(sky.astype(float),
                                       W / 700.0)
    n = (soft_noise((H, W), W / 22.0, rng)
         + 0.45 * soft_noise((H, W), W / 90.0, rng))
    if how == 1:
        z = np.log(np.where(sky, np.nan, np.maximum(
            v.depth.reshape(H, W), 1e-6)))
        if np.isnan(z).all():
            return np.ones((H, W))
        a, b = np.nanpercentile(z, (3, 97))
        q = np.where(sky, 1.0, (z - a) / max(b - a, 1e-6))
        q = np.nan_to_num(q, nan=1.0) + 0.05 * n
        return smooth01(q, 1 - t - 0.16, 1 - t + 0.16)
    cut = np.quantile(n, 1 - t) if 0 < t < 1 else (
        -99.0 if t >= 1 else 99.0)
    return smooth01(n, cut - 0.35, cut + 0.35)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    if not resolve(raw_items("terrain")):
        remark("Connect a terrain and a Button to 'render'.")
        out["info"] = "Connect a terrain, then press 'render'."
        return out
    import scriptcontext as sc
    key = "murmeli_painted_" + str(COMP.InstanceGuid)
    if not get_opt("render", False, bool):
        last = sc.sticky.get(key)
        if last:
            out["picture"], out["info"] = last
        else:
            out["info"] = "Press 'render' to paint the picture."
        return out
    folder = str(globals().get("folder") or "").strip() or \
        os.path.join(os.path.expanduser("~"), "Desktop")
    if not os.path.isdir(folder):
        error("Set 'folder' to an existing folder.")
        return out
    unit = m_per_unit()
    rng = np.random.default_rng(abs(get_opt("seed", 1, int)))
    r = scene(unit, rng)
    if r is None:
        return out
    g, things = r
    last = len(MANNERS) - 1
    i = min(last, max(0, get_opt("manner", 1, int)))
    m = dict(MANNERS[i])
    title = NAMES[i]
    j = get_opt("manner2", -1, int)
    part = min(1.0, max(0.0, get_opt("blend", 0.5, float)))
    how = min(3, max(0, get_opt("blend_by", 0, int)))
    m2 = None
    if 0 <= j <= last and j != i and part > 0:
        b = MANNERS[j]
        title += " + " + NAMES[j]
        if how in (0, 3):
            c = dict(m)
            m = between(c, b, part)
            if how == 0:
                m2 = dict(m, name=b["name"])
        else:
            m2 = dict(b)
    W1 = min(6000, max(400, get_opt("width", 2400, int)))
    ratio = min(6.0, max(0.25, get_opt("ratio", 1.6, float)))
    H1 = int(round(W1 / ratio))
    # the scene is seen smaller; the strokes are drawn in full
    area = 1600000.0 if i == 0 and m2 is None else 700000.0
    W = int(min(W1, math.sqrt(area * ratio)))
    H = max(8, int(round(W / ratio)))
    view = min(2, max(0, get_opt("view", 0, int)))
    eye, look, lens, words = choose_camera(view, g, unit, ratio)
    az = m["sun"][0]
    if i in (2, 4):
        # light from the side models the planes
        f = look - eye
        az = math.degrees(math.atan2(f[0], f[1])) + 105.0
    az = get_opt("sun_dir", az, float)
    alt = min(89.0, max(1.5, get_opt("sun_alt", m["sun"][1],
                                     float)))
    sun = sun_vector(az, alt)
    haze = m["haze"] * max(0.0, get_opt("haze", 1.0, float))
    cl = min(1.0, max(0.0, get_opt("clouds", m["clouds"],
                                   float)))
    own = min(1.0, max(0.0, get_opt("own", 0.4, float)))
    brush = min(6.0, max(0.25, get_opt("brush", 1.0, float)))

    show_progress(0.2, "looking")
    v = View(W, H, eye, look, lens)
    v.see_ground(g)
    if g.around is not None:
        show_progress(0.3, "the land around")
        v.see_ground(g.around, True)
    for q in things.meshes:
        v.see_mesh(*q)
    for q in things.lakes:
        v.see_lake(*q)
    if things.P:
        show_progress(0.35, "trees and houses")
        P, N = np.vstack(things.P), np.vstack(things.N)
        w, s = np.concatenate(things.w), np.concatenate(things.s)
        c = np.vstack(things.c)
        v.see_points(*v.leaves(P, N, w, s, c, rng))
    v.trim()
    if not (v.what > 0).any():
        warn("The camera does not see the terrain. Turn the "
             "viewport or set 'eye' and 'look'.")
    show_progress(0.45, "light and shadow")
    snow = get_opt("snow", None, float)
    seed = int(rng.integers(1 << 30))

    def one(p):
        # the same clouds and patches for both
        r = np.random.default_rng(seed)
        pic, lit = light_scene(v, g, p, sun, haze, own, snow, cl,
                               r, max(g.z.shape))
        return paint(v, pic, lit, p, sun, (W1, H1), brush, r,
                     show_progress)
    a = one(m)
    if m2 is not None:
        show_progress(0.7, "the second manner")
        q = to_size(share_of(v, how, part, rng), (W1, H1))
        a = mix(a, one(m2), np.clip(q, 0, 1)[..., None])
    show_progress(0.95, "saving")
    from PIL import Image
    name = str(globals().get("name") or "").strip() or \
        "MURMELI " + title
    path = os.path.join(folder, name + ".png")
    n = 2
    while os.path.exists(path):
        path = os.path.join(folder, "{} {}.png".format(name, n))
        n += 1
    Image.fromarray(np.rint(a).astype(np.uint8)).save(
        path, dpi=(300, 300))
    q = things.count
    out["picture"] = path
    out["info"] = "\n".join([
        "{}, {} x {} px, {}".format(title, W1, H1, words),
        "sun {:.0f} deg from north, {:.0f} deg high".format(
            az % 360, alt),
        "ground raster {:.3g}; points or faces: trees {:,}, "
        "houses {:,}, waters {:,}".format(g.cell, q.get(TREE, 0),
                            q.get(HOUSE, 0), q.get(WATER, 0)),
        "time: {:.1f} s".format(time.time() - T0),
        path])
    sc.sticky[key] = (path, out["info"])
    if get_opt("show", True, bool):
        open_picture(path)
    return out


safe_run(main, "Painted View", DESCRIPTIONS)
