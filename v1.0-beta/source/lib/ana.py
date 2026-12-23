# ===================================================== analysis

import warnings
from Grasshopper import DataTree
from Grasshopper.Kernel.Data import GH_Path

MAX_CELLS = 250000
# ========================================================= raster

class Grid(object):
    """Regular raster of cell centers over a bounding box."""

    def __init__(self, bbox, cell, max_cells=MAX_CELLS):
        w = max(bbox.Max.X - bbox.Min.X, 1e-9)
        d = max(bbox.Max.Y - bbox.Min.Y, 1e-9)
        if cell <= 0:
            cell = max(w, d) / 200.0
        self.raised = False
        if (w / cell) * (d / cell) > max_cells:
            cell = math.sqrt(w * d / max_cells)
            self.raised = True
        self.cell = cell
        self.nx = max(2, int(math.ceil(w / cell)))
        self.ny = max(2, int(math.ceil(d / cell)))
        cx = (bbox.Min.X + bbox.Max.X) / 2.0
        cy = (bbox.Min.Y + bbox.Max.Y) / 2.0
        x0 = cx - (self.nx - 1) / 2.0 * cell
        y0 = cy - (self.ny - 1) / 2.0 * cell
        self.xs = x0 + np.arange(self.nx) * cell
        self.ys = y0 + np.arange(self.ny) * cell
        self.top = bbox.Max.Z + bbox.Diagonal.Length + 10.0

    def sample(self, mesh):
        """Topmost mesh height at every cell (NaN = miss)."""
        rh = globals().get("raster_heights")
        if rh is not None:
            V, T = mesh_tris(mesh)
            return rh(V, T, self.xs[0], self.ys[0], self.cell,
                      self.nx, self.ny)
        z = np.full((self.ny, self.nx), np.nan)
        mb = mesh.GetBoundingBox(True)
        top = max(self.top, mb.Max.Z + 1.0)
        ray_fn = rg.Intersect.Intersection.MeshRay
        down = -rg.Vector3d.ZAxis
        xs = self.xs.tolist()
        ys = self.ys.tolist()
        eps = self.cell
        for j, y in enumerate(ys):
            if y < mb.Min.Y - eps or y > mb.Max.Y + eps:
                continue
            for i, x in enumerate(xs):
                if x < mb.Min.X - eps or x > mb.Max.X + eps:
                    continue
                ray = rg.Ray3d(rg.Point3d(x, y, top), down)
                t = ray_fn(mesh, ray)
                if t >= 0:
                    z[j, i] = top - t
        return z

    def index_of(self, x, y):
        i = int(round((x - self.xs[0]) / self.cell))
        j = int(round((y - self.ys[0]) / self.cell))
        return j, i

    def inside(self, j, i):
        return 0 <= j < self.ny and 0 <= i < self.nx


def fill_edges(zz, passes=2):
    """Extend values into NaN neighbors (for gradients)."""
    z = zz.copy()
    for _ in range(passes):
        nan = np.isnan(z)
        if not nan.any():
            break
        p = np.pad(z, 1, constant_values=np.nan)
        s = np.stack([p[:-2, 1:-1], p[2:, 1:-1],
                      p[1:-1, :-2], p[1:-1, 2:]])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = np.nanmean(s, axis=0)
        z[nan] = m[nan]
    return z


def slope_aspect(zz, cell, north=0.0):
    """Slope (deg), compass aspect (deg, -1 = flat), gradients."""
    zf = fill_edges(zz)
    with np.errstate(invalid="ignore"):
        dzdy, dzdx = np.gradient(zf, cell)
    nan = np.isnan(zz)
    dzdx[nan] = np.nan
    dzdy[nan] = np.nan
    slope = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
    az = np.degrees(np.arctan2(-dzdx, -dzdy))
    az = (az + north) % 360.0
    with np.errstate(invalid="ignore"):
        az[slope < 0.5] = -1.0
    az[nan] = np.nan
    return slope, az, dzdx, dzdy


def corner_heights(zz):
    p = np.pad(zz, 1, constant_values=np.nan)
    s = np.stack([p[:-1, :-1], p[:-1, 1:],
                  p[1:, :-1], p[1:, 1:]])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.nanmean(s, axis=0)


def box_mean(zz, r):
    """NaN-aware mean in a (2r+1) square window."""
    ok = ~np.isnan(zz)
    v = np.where(ok, zz, 0.0)
    c = ok.astype(float)

    def integral(a):
        s = np.zeros((a.shape[0] + 1, a.shape[1] + 1))
        s[1:, 1:] = a.cumsum(0).cumsum(1)
        return s

    sv, sc = integral(v), integral(c)
    ny, nx = zz.shape
    j = np.arange(ny)
    i = np.arange(nx)
    j0 = np.clip(j - r, 0, ny)[:, None]
    j1 = np.clip(j + r + 1, 0, ny)[:, None]
    i0 = np.clip(i - r, 0, nx)[None, :]
    i1 = np.clip(i + r + 1, 0, nx)[None, :]

    def window(s):
        return s[j1, i1] - s[j0, i1] - s[j1, i0] + s[j0, i0]

    with np.errstate(invalid="ignore", divide="ignore"):
        m = window(sv) / window(sc)
    m[~ok] = np.nan
    return m


def boundary_loops(mask):
    """Closed loops of cell-corner indices around a region."""
    m = np.pad(mask, 1, constant_values=False)
    inner = m[1:-1, 1:-1]
    segs = []
    for j, i in np.argwhere(inner & ~m[:-2, 1:-1]).tolist():
        segs.append(((j, i), (j, i + 1)))
    for j, i in np.argwhere(inner & ~m[2:, 1:-1]).tolist():
        segs.append(((j + 1, i), (j + 1, i + 1)))
    for j, i in np.argwhere(inner & ~m[1:-1, :-2]).tolist():
        segs.append(((j, i), (j + 1, i)))
    for j, i in np.argwhere(inner & ~m[1:-1, 2:]).tolist():
        segs.append(((j, i + 1), (j + 1, i + 1)))
    adj = {}
    for a, b in segs:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    used = set()
    loops = []
    for a, b in segs:
        if (a, b) in used:
            continue
        used.add((a, b))
        used.add((b, a))
        loop = [a, b]
        cur = b
        while True:
            nxt = None
            for c in adj[cur]:
                if (cur, c) not in used:
                    nxt = c
                    break
            if nxt is None:
                break
            used.add((cur, nxt))
            used.add((nxt, cur))
            loop.append(nxt)
            if nxt == loop[0]:
                break
            cur = nxt
        loops.append(loop)
    return loops


def reduce_loop(loop):
    """Drop collinear corners of a closed integer loop."""
    pts = loop[:-1] if loop[0] == loop[-1] else loop
    n = len(pts)
    if n < 4:
        return loop
    keep = []
    for k in range(n):
        a, b, c = pts[k - 1], pts[k], pts[(k + 1) % n]
        d1 = (b[0] - a[0], b[1] - a[1])
        d2 = (c[0] - b[0], c[1] - b[1])
        if d1[0] * d2[1] - d1[1] * d2[0] != 0:
            keep.append(b)
    if len(keep) < 3:
        return loop
    return keep + [keep[0]]


def region_curves(g, mask, zc=None, level=None, smooth=True):
    """Outline curves of a cell region (flat or draped)."""
    x0 = g.xs[0] - g.cell / 2.0
    y0 = g.ys[0] - g.cell / 2.0
    out = []
    for loop in boundary_loops(mask):
        if level is not None:
            loop = reduce_loop(loop)
        pts = []
        for cj, ci in loop:
            if level is not None:
                z = level
            else:
                z = float(zc[cj, ci]) if zc is not None else 0.0
                if math.isnan(z):
                    z = 0.0
            pts.append(rg.Point3d(x0 + ci * g.cell,
                                  y0 + cj * g.cell, z))
        if len(pts) < 3:
            continue
        closed = loop[0] == loop[-1]
        if smooth and closed and len(pts) > 4:
            mids = []
            for k in range(len(pts) - 1):
                a, b = pts[k], pts[k + 1]
                mids.append((a + b) / 2.0)
            crv = rg.NurbsCurve.Create(True, 3, mids)
            if crv is not None:
                out.append(crv)
                continue
        out.append(rg.PolylineCurve(pts))
    return out


# ================================================= mesh building

def net_array(arr, net_type):
    """numpy struct data -> .NET array in one memory copy."""
    a = np.ascontiguousarray(arr)
    n = a.shape[0]
    out = System.Array.CreateInstance(net_type, n)
    if n == 0:
        return out
    h = GCHandle.Alloc(out, GCHandleType.Pinned)
    try:
        addr = h.AddrOfPinnedObject().ToInt64()
        ctypes.memmove(addr, a.ctypes.data, a.nbytes)
    finally:
        h.Free()
    return out


def color_array(rgb):
    c = np.asarray(rgb).reshape(-1, 3).astype(np.uint32)
    argb = np.uint32(0xFF000000) | (c[:, 0] << 16)
    argb = argb | (c[:, 1] << 8) | c[:, 2]
    vals = argb.view(np.int32).tolist()
    return System.Array[sd.Color](
        [sd.Color.FromArgb(v) for v in vals])


def build_mesh_rgb(verts, faces, rgb=None):
    """verts (n,3) float, faces (k,4) int (triangle: d = c)."""
    m = rg.Mesh()
    m.Vertices.UseDoublePrecisionVertices = True
    v = np.asarray(verts, dtype=np.float64).reshape(-1, 3)
    f = np.asarray(faces, dtype=np.int32).reshape(-1, 4)
    pa = net_array(v, rg.Point3d)
    fa = net_array(f, rg.MeshFace)
    try:
        add = m.Vertices.AddVertices.Overloads[
            IEnumerable[rg.Point3d]]
        add(pa)
    except Exception:
        for p in pa:
            m.Vertices.Add(p)
    try:
        m.Faces.AddFaces(fa)
    except Exception:
        for fc in fa:
            m.Faces.AddFace(fc)
    if rgb is not None:
        m.VertexColors.SetColors(color_array(rgb))
    m.Normals.ComputeNormals()
    m.Compact()
    return m


def grid_mesh(g, zz, rgb=None, lift=0.0):
    """Quad mesh through cell centers, optional vertex colors."""
    ny, nx = zz.shape
    X, Y = np.meshgrid(g.xs, g.ys)
    ok = ~np.isnan(zz)
    Z = np.where(ok, zz, 0.0) + lift
    v = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    idx = np.arange(nx * ny).reshape(ny, nx)
    q = ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]
    f = np.stack([idx[:-1, :-1][q], idx[:-1, 1:][q],
                  idx[1:, 1:][q], idx[1:, :-1][q]], 1)
    col = None if rgb is None else rgb.reshape(-1, 3)
    return build_mesh_rgb(v, f, col)


def cell_points(g, zz):
    ok = ~np.isnan(zz)
    X, Y = np.meshgrid(g.xs, g.ys)
    pts = [rg.Point3d(x, y, z) for x, y, z in
           zip(X[ok].tolist(), Y[ok].tolist(), zz[ok].tolist())]
    return pts, ok


def values_list(a, ok, digits=3):
    return [round(float(v), digits) for v in a[ok].tolist()]


def contours(mesh, interval, major=0):
    """Contour polylines of a mesh -> (minor, major)."""
    if interval <= 0:
        return [], []
    bb = mesh.GetBoundingBox(True)
    k = int(math.ceil(bb.Min.Z / interval))
    minor, majors = [], []
    cut = rg.Intersect.Intersection.MeshPlane
    while k * interval <= bb.Max.Z:
        z = k * interval
        pl = rg.Plane(rg.Point3d(0, 0, z), rg.Vector3d.ZAxis)
        crvs = [rg.PolylineCurve(p) for p in (cut(mesh, pl) or [])
                if p is not None and p.Count > 1]
        if major > 0 and k % major == 0:
            majors += crvs
        else:
            minor += crvs
        k += 1
    return minor, majors


def tree_of(lists):
    t = DataTree[System.Object]()
    for k, items in enumerate(lists):
        path = GH_Path(k)
        if not items:
            t.EnsurePath(path)
        for it in items:
            t.Add(it, path)
    return t


# ========================================================= colors

def ramp(t, stops):
    """Values 0..1 -> RGB uint8 along color stops."""
    t = np.clip(np.nan_to_num(t, nan=0.0), 0.0, 1.0)
    pos = [s[0] for s in stops]
    out = np.zeros(t.shape + (3,))
    for k in range(3):
        out[..., k] = np.interp(t, pos, [s[1][k] for s in stops])
    return out.astype(np.uint8)


def norm01(a, lo=None, hi=None):
    if lo is None:
        lo = float(np.nanmin(a))
    if hi is None:
        hi = float(np.nanmax(a))
    span = hi - lo if hi > lo else 1.0
    return (a - lo) / span, lo, hi


def hsv_rgb(h, s, v):
    """Arrays 0..1 -> RGB uint8."""
    h = np.nan_to_num(h) % 1.0
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return (np.stack([r, g, b], -1) * 255).astype(np.uint8)


def label_colors(lab):
    """Distinct colors per integer label (0 = gray)."""
    h = (lab * 0.61803398875) % 1.0
    rgb = hsv_rgb(h, np.full(lab.shape, 0.55),
                  np.full(lab.shape, 0.95))
    rgb[lab <= 0] = (200, 200, 200)
    return rgb


GRAY = (190, 190, 190)

# Hokusai: Prussian blue, indigo, paper, sage, ochre, vermilion
PAL_ELEV = [(0.0, (47, 74, 64)), (0.25, (120, 146, 116)),
            (0.5, (226, 216, 186)), (0.72, (196, 150, 86)),
            (0.88, (150, 62, 40)), (1.0, (246, 241, 228))]
PAL_SLOPE = [(0.0, (238, 229, 205)), (0.2, (190, 200, 168)),
             (0.42, (118, 152, 150)), (0.62, (205, 152, 78)),
             (0.82, (164, 64, 40)), (1.0, (31, 45, 82))]
PAL_SUN = [(0.0, (22, 32, 62)), (0.3, (44, 80, 126)),
           (0.55, (152, 180, 190)), (0.78, (236, 224, 196)),
           (1.0, (228, 168, 76))]
PAL_HEAT = [(0.0, (31, 45, 82)), (0.3, (88, 128, 146)),
            (0.55, (230, 220, 192)), (0.78, (206, 146, 70)),
            (1.0, (168, 52, 36))]
PAL_ASPECT = [(0.0, (31, 45, 82)), (0.125, (52, 92, 134)),
              (0.25, (140, 176, 190)), (0.375, (150, 172, 128)),
              (0.5, (214, 170, 92)), (0.625, (186, 92, 52)),
              (0.75, (128, 62, 74)), (0.875, (72, 56, 96)),
              (1.0, (31, 45, 82))]
PAL_SHADE = [(0.0, (34, 34, 42)), (1.0, (244, 236, 218))]
PAL_WATER = [(0.0, (245, 245, 240)), (0.3, (170, 210, 235)),
             (0.7, (50, 120, 200)), (1.0, (10, 30, 110))]
PAL_DIV = [(0.0, (190, 40, 40)), (0.5, (245, 245, 245)),
           (1.0, (40, 80, 190))]
PAL_TWI = [(0.0, (170, 120, 70)), (0.4, (220, 210, 140)),
           (0.7, (90, 170, 110)), (1.0, (30, 80, 170))]


def legend_line(title, lo, hi, unit):
    return "{}: {:.2f} - {:.2f} {}".format(title, lo, hi, unit)


# Legend text: readable, and the Legend component draws it.
#   line 1     title [unit]
#   ramp: ...  colour stops "t #rrggbb", range: lo hi
#   #rrggbb x  one class field with its label
#   other      notes, written small below
def hexc(rgb):
    return "#{:02x}{:02x}{:02x}".format(*[int(v) for v in rgb[:3]])


def sub_palette(pal, a, b):
    """Stops of 'pal' between a and b, rescaled to 0-1."""
    ts = sorted(set([a, b] + [p for p, _ in pal if a < p < b]))
    cols = ramp(np.array(ts), pal)
    return [((t - a) / (b - a), tuple(int(v) for v in c))
            for t, c in zip(ts, cols)]


def legend_ramp(title, lo, hi, unit, pal, notes=()):
    head = title + (" [{}]".format(unit) if unit else "")
    stops = ", ".join("{:g} {}".format(round(p, 4), hexc(c))
                      for p, c in pal)
    return "\n".join([head, "ramp: " + stops,
                      "range: {:.6g} {:.6g}".format(lo, hi)]
                     + list(notes))


def legend_classes(title, items, unit="", notes=()):
    """items: (rgb, label)."""
    head = title + (" [{}]".format(unit) if unit else "")
    return "\n".join([head] + ["{} {}".format(hexc(c), t)
                                for c, t in items] + list(notes))




# ========================================================= arrows

def arrow_field(xs, ys, zz, ux, uy, mag, sp, lift=0.0,
                max_n=4000, min_mag=0.04):
    """Arrows on a raster, in staggered rows 'sp' apart.

    ux, uy: direction per cell (unit), mag: 0-1 length factor
    (NaN = none). Each arrow is a shaft draped on zz and an open
    head. -> (list of PolylineCurve, spacing used)"""
    x0, y0 = xs[0], ys[0]
    cell = xs[1] - xs[0] if xs.size > 1 else 1.0
    W, D = xs[-1] - x0, ys[-1] - y0
    if sp <= 0:
        sp = max(W, D) / 30.0
    while (W / sp + 1) * (D / (0.866 * sp) + 1) > max_n:
        sp *= 1.2
    zf = np.where(np.isnan(zz), np.nanmean(zz), zz)

    def at(grid, x, y):
        return ndimage.map_coordinates(
            grid, [(y - y0) / cell, (x - x0) / cell], order=1,
            mode="nearest")
    pts = []
    row = 0
    y = y0 + sp / 2
    while y < ys[-1]:
        x = x0 + sp / 2 + (sp / 2 if row % 2 else 0.0)
        while x < xs[-1]:
            pts.append((x, y))
            x += sp
        y += 0.866 * sp
        row += 1
    if not pts:
        return [], sp
    P = np.array(pts)
    m = at(np.nan_to_num(mag, nan=-1.0), P[:, 0], P[:, 1])
    dx = at(np.nan_to_num(ux), P[:, 0], P[:, 1])
    dy = at(np.nan_to_num(uy), P[:, 0], P[:, 1])
    n = np.hypot(dx, dy)
    keep = (m >= min_mag) & (n > 1e-6)
    P, m, dx, dy, n = P[keep], m[keep], dx[keep], dy[keep], n[keep]
    dx, dy = dx / n, dy / n
    L = sp * 0.82 * (0.3 + 0.7 * np.clip(m, 0, 1))
    out = []
    ts = np.linspace(-0.5, 0.5, 5)
    for k in range(P.shape[0]):
        sx = P[k, 0] + dx[k] * L[k] * ts
        sy = P[k, 1] + dy[k] * L[k] * ts
        sz = at(zf, sx, sy) + lift
        out.append(rg.PolylineCurve([rg.Point3d(a, b, c) for a, b, c
                                     in zip(sx, sy, sz)]))
        h = 0.3 * L[k]
        tip = (sx[-1], sy[-1], sz[-1])
        ca, sa = math.cos(0.45), math.sin(0.45)
        hd = []
        for sgn in (1, -1):
            bx = -dx[k] * ca - sgn * -dy[k] * sa
            by = -dy[k] * ca + sgn * -dx[k] * sa
            hx, hy = tip[0] + bx * h, tip[1] + by * h
            hz = float(at(zf, np.array([hx]), np.array([hy]))[0])
            hd.append(rg.Point3d(hx, hy, hz + lift))
        out.append(rg.PolylineCurve([hd[0], rg.Point3d(*tip),
                                     hd[1]]))
    return out, sp


# ======================================================= shadings

def hillshade_dir(dzdx, dzdy, az_deg, alt_deg, north=0.0):
    a = math.radians(az_deg - north)
    lx = math.sin(a) * math.cos(math.radians(alt_deg))
    ly = math.cos(a) * math.cos(math.radians(alt_deg))
    lz = math.sin(math.radians(alt_deg))
    nrm = np.sqrt(dzdx ** 2 + dzdy ** 2 + 1.0)
    return np.clip((-dzdx * lx - dzdy * ly + lz) / nrm, 0, 1)


def multidirectional(dzdx, dzdy, aspect, north=0.0):
    """USGS multidirectional oblique-weighted hillshade (Mark
    1992): light from 225, 270, 315 and 360 deg at 30 deg, each
    weighted by how much the slope faces across it."""
    tot = np.zeros(dzdx.shape)
    wsum = np.zeros(dzdx.shape)
    asp = np.where(aspect < 0, 0.0, aspect)
    for az in (225.0, 270.0, 315.0, 360.0):
        wgt = np.sin(np.radians(asp - az)) ** 2 + 0.05
        tot += wgt * hillshade_dir(dzdx, dzdy, az, 30.0, north)
        wsum += wgt
    # flat ground light grey (0.8), as in a printed relief
    return np.clip(tot / wsum / math.sin(math.radians(30.0)) * 0.8,
                   0, 1)


def sky_view(zz, cell, dirs=16, radius=None):
    """Sky-view factor 0-1: the share of the sky seen from each
    cell (open ridges 1, narrow valleys low). Soft, diffuse light
    without a direction (Zaksek et al. 2011)."""
    ny, nx = zz.shape
    z = np.where(np.isnan(zz), np.nanmean(zz), zz)
    R = radius or max(4, min(60, max(ny, nx) // 6))
    dist = sorted(set(int(round(1.35 ** k)) for k in range(0, 40)
                      if 1.35 ** k <= R))
    J, I = np.mgrid[0:ny, 0:nx].astype(float)
    svf = np.zeros(z.shape)
    for k in range(dirs):
        a = 2 * math.pi * k / dirs
        dx, dy = math.cos(a), math.sin(a)
        hmax = np.zeros(z.shape)
        for d in dist:
            zd = ndimage.map_coordinates(
                z, [J + dy * d, I + dx * d], order=1,
                mode="nearest")
            hmax = np.maximum(hmax, (zd - z) / (d * cell))
        svf += 1.0 - np.sin(np.arctan(hmax))
    out = svf / dirs
    out[np.isnan(zz)] = np.nan
    return out


PAL_SKY = [(0.0, (38, 42, 60)), (0.55, (150, 150, 148)),
           (1.0, (250, 246, 236))]
PAL_SWISS = [(0.0, (62, 74, 112)), (0.45, (176, 178, 176)),
             (0.75, (232, 226, 206)), (1.0, (255, 248, 226))]
PAL_SWISS_TINT = [(0.0, (168, 190, 150)), (0.5, (222, 212, 172)),
                  (1.0, (246, 242, 232))]


def swiss_relief(zz, dzdx, dzdy, aspect, cell, north=0.0):
    """Shaded relief in the manner of Imhof: north-west light,
    the multidirectional fill, a little sky light, cooler and
    hazier low down, brighter and crisper higher up (aerial
    perspective), warm light and blue-grey shadows."""
    hs = hillshade_dir(dzdx, dzdy, 315.0, 45.0, north) / \
        math.sin(math.radians(45.0)) * 0.8
    md = multidirectional(dzdx, dzdy, aspect, north)
    sv = sky_view(zz, cell, dirs=8)
    sh = 0.55 * hs + 0.3 * md + 0.15 * np.nan_to_num(sv, nan=1)
    e = (zz - np.nanmin(zz)) / max(np.nanmax(zz) - np.nanmin(zz),
                                   1e-9)
    e = np.nan_to_num(e)
    contrast = 0.55 + 0.45 * e
    sh = np.clip(0.7 + (sh - 0.7) * contrast * 1.8, 0, 1)
    rgb = ramp(sh, PAL_SWISS).astype(float)
    tint = ramp(e, PAL_SWISS_TINT).astype(float)
    return np.clip(rgb * 0.72 + tint * 0.28 + 0 * sh[..., None],
                   0, 255), sh
