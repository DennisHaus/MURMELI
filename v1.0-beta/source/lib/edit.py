

# ======================================================= editing

COMMON_DESCRIPTIONS.update({
    "terrain": (
        "Terrain to edit: point cloud (e.g. from the LAS/LAZ\n"
        "import), mesh, Brep, surface or block. Several\n"
        "pieces allowed. The output has the same type.\n"
        "Settings: List Access, Type Hint GeometryBase."),
    "refine": (
        "Meshes only: finest edge length where the terrain\n"
        "changes, in model units. Coarse meshes are\n"
        "subdivided there so the form shows.\n"
        "0 = automatic (default), -1 = off."),
    "inside": (
        "Where the slope lies:\n"
        "False = the curve or radius is the outline of the\n"
        "    full form, the slope lies outside (default)\n"
        "True = the slope lies inside and meets the\n"
        "    existing terrain exactly at the curve."),
    "result": "Edited terrain, same type as the input.",
    "cut": "Cut volume in m3.",
    "fill": "Fill volume in m3.",
    "net": "Fill minus cut in m3 (positive = material needed).",
    "info": "Summary of the operation.",
})
OUTPUT_NAMES = ["result", "cut", "fill", "net", "info"]
MAX_TRIS = 3000000

# ======================================================= terrain

class Terrain(object):
    """Point cloud or mesh, held as numpy arrays."""

    def __init__(self):
        self.kind = None
        self.xyz = None
        self.colors = None       # .NET Color[] for clouds
        self.faces = None        # (k, 4) for meshes
        self.argb = None         # vertex colors for meshes
        self.edit = None         # all True (kept for old code)


def mesh_arrays(m):
    xyz = pts_to_np(m.Vertices.ToPoint3dArray())
    try:
        f = np.array(list(m.Faces.ToIntArray(False)),
                     dtype=np.int64).reshape(-1, 4)
    except Exception:
        f = np.array([[x.A, x.B, x.C, x.D] for x in m.Faces],
                     dtype=np.int64)
    argb = None
    if m.VertexColors.Count == m.Vertices.Count:
        argb = np.array([c.ToArgb() for c in m.VertexColors],
                        dtype=np.int64)
    return xyz, f, argb


def load_terrain(name="terrain"):
    """Read an input into a Terrain object."""
    items = one_state(resolve(raw_items(name)), name)
    t = Terrain()
    clouds = [g for g in items if isinstance(g, rg.PointCloud)]
    pts = [p for p in (to_point(g) for g in items) if p is not None]
    if clouds or pts:
        t.kind = "cloud"
        xyzs = [pts_to_np(c.GetPoints()) for c in clouds]
        if pts:
            xyzs.append(np.array([[p.X, p.Y, p.Z] for p in pts]))
        t.xyz = np.vstack(xyzs)
        if len(clouds) == 1 and not pts and clouds[0].ContainsColors:
            t.colors = clouds[0].GetColors()
        elif clouds and all(c.ContainsColors for c in clouds) \
                and not pts:
            cols = []
            for c in clouds:
                cols += list(c.GetColors())
            t.colors = System.Array[sd.Color](cols)
        t.edit = np.ones(t.xyz.shape[0], dtype=bool)
        return t
    ms = []
    for g in items:
        ms += to_meshes(g, True)
    ms = [m for m in ms if usable(m)]
    if not ms:
        return None
    t.kind = "mesh"
    t.xyz, t.faces, t.argb = mesh_arrays(join_meshes(ms))
    t.edit = np.ones(t.xyz.shape[0], dtype=bool)
    return t


def prepare_edit(t):
    """Old interface: every point is edited."""
    t.edit = np.ones(t.xyz.shape[0], dtype=bool)
    return "all points"


# ================================================ mesh refinement

def _overlap(lo, hi, regions):
    """Triangles (bbox lo/hi) touching any region rectangle."""
    if regions is None:
        return np.ones(lo.shape[0], dtype=bool)
    hit = np.zeros(lo.shape[0], dtype=bool)
    for x0, y0, x1, y1 in regions:
        hit |= ((lo[:, 0] <= x1) & (hi[:, 0] >= x0)
                & (lo[:, 1] <= y1) & (hi[:, 1] >= y0))
    return hit


def refine_where(V, T, op, max_len, regions, z_tol, argb=None,
                 iters=12):
    """Subdivide long triangles where 'op' changes the terrain.

    A triangle is split when it is longer than max_len, touches
    a region and the operation changes z at one of seven sample
    points (corners, side centres, centre), or when a whole
    region fits inside it."""
    for _ in range(iters):
        p0, p1, p2 = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
        lo = np.minimum(np.minimum(p0, p1), p2)[:, :2]
        hi = np.maximum(np.maximum(p0, p1), p2)[:, :2]
        ln = np.max(np.stack([
            np.hypot(*(p0 - p1)[:, :2].T),
            np.hypot(*(p1 - p2)[:, :2].T),
            np.hypot(*(p2 - p0)[:, :2].T)], 1), axis=1)
        cand = (ln > max_len) & _overlap(lo, hi, regions)
        if not cand.any():
            break
        ci = np.flatnonzero(cand)
        q0, q1, q2 = p0[ci], p1[ci], p2[ci]
        S = np.vstack([q0, q1, q2, (q0 + q1) / 2, (q1 + q2) / 2,
                       (q2 + q0) / 2, (q0 + q1 + q2) / 3])
        dz = np.abs(op(S) - S[:, 2]).reshape(7, -1)
        mark_c = (dz > z_tol).any(axis=0)
        if regions is not None:
            # a small region inside one big triangle
            for x0, y0, x1, y1 in regions:
                mark_c |= ((lo[ci, 0] <= x0) & (hi[ci, 0] >= x1)
                           & (lo[ci, 1] <= y0) & (hi[ci, 1] >= y1))
        if not mark_c.any():
            break
        mark = np.zeros(T.shape[0], dtype=bool)
        mark[ci[mark_c]] = True
        if T.shape[0] + 3 * int(mark.sum()) > MAX_TRIS:
            warn("Mesh refinement stopped at {:,} triangles. "
                 "Set 'refine' larger.".format(T.shape[0]))
            break
        V, T, argb = split_tris(V, T, mark, argb)
    return V, T, argb


# ========================================================= volume

def cloud_volume(xyz, dz, res):
    """Cut/fill of a point cloud: mean change per cell (all
    points in the cell count, also unchanged ones)."""
    if not (np.abs(dz) > 1e-9).any():
        return 0.0, 0.0
    ix = np.floor(xyz[:, 0] / res).astype(np.int64)
    iy = np.floor(xyz[:, 1] / res).astype(np.int64)
    key = (ix - ix.min()) * (iy.max() - iy.min() + 1) \
        + (iy - iy.min())
    uniq, inv = np.unique(key, return_inverse=True)
    mean = np.bincount(inv, weights=dz) / np.bincount(inv)
    a = res * res
    return (float(-mean[mean < 0].sum() * a),
            float(mean[mean > 0].sum() * a))


def mesh_volume(xyz, tris, dz):
    a, b, c = xyz[tris[:, 0]], xyz[tris[:, 1]], xyz[tris[:, 2]]
    area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1])
                  - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / 2
    dm = dz[tris].mean(axis=1)
    v = area * dm
    return float(-v[v < 0].sum()), float(v[v > 0].sum())


# =============================================== shared helpers

def get_inside():
    return bool(get_opt("inside", False, bool))


LEVEL_DESC = (
    "False (default) = 'h' is added to the terrain: the\n"
    "form follows the slope, e.g. 4 m higher everywhere.\n"
    "True = 'h' is a height to cut and fill to, e.g. 400\n"
    "(m a.s.l. in swisstopo models): the result is level,\n"
    "joined to the terrain by an embankment of 'sa'.")


def get_level():
    """-> (level mode, h) ; h None if level mode lacks h."""
    lv = bool(get_opt("level", False, bool))
    if not lv:
        return False, None
    h = get_opt("h", None, float)
    if h is None:
        error("With level = True, set 'h' to the height to cut "
              "and fill to, e.g. 400.")
    return True, h


def level_pad(t, h, slope):
    """Reach of an embankment down/up to the level h."""
    z = t.xyz[:, 2]
    dz = max(abs(h - float(z.min())), abs(h - float(z.max())))
    return dz / max(slope, 1e-6)


def ramp_profile(d_out, L, inside_mode, size):
    """Share of the full height (0..1) for relative forms.

    d_out: distance outside the outline (negative inside).
    size: inner extent (radius, half width) for inside mode."""
    if not inside_mode:
        return cos_ramp(d_out, L)
    Li = L if size <= 0 else min(L, size)
    return cos_ramp(d_out + Li, Li)


def pad_rect(lo, hi, pad):
    return (lo[0] - pad, lo[1] - pad, hi[0] + pad, hi[1] + pad)


def curves_rect(polys, pad):
    if not polys:
        return None
    lo = np.min([p[:, :2].min(0) for p in polys], axis=0)
    hi = np.max([p[:, :2].max(0) for p in polys], axis=0)
    return [pad_rect(lo, hi, pad)]


# ===================================================== absolute

ABS_DESCRIPTIONS = {
    "sa": (
        "Slope angle in degrees of the embankment that\n"
        "connects the new level to the terrain (default 33)."),
    "d": (
        "Maximum reach of the embankment from the form in\n"
        "model units (0 = unlimited)."),
    "mode": (
        "0 = cut and fill (default)\n"
        "1 = cut only (only remove material)\n"
        "2 = fill only (only add material)"),
}


def absolute(z, target, e, slope, reach, mode, sel=None):
    """Bring z to 'target' with embankments of 'slope'.

    e = horizontal distance from the form (0 inside)."""
    act = np.ones(z.shape[0], dtype=bool) if sel is None \
        else sel.copy()
    if reach > 0:
        act &= e <= reach
    act &= ~np.isnan(target)
    zn = z.copy()
    up = target + slope * e
    lo = target - slope * e
    if mode in (0, 1):
        zn = np.where(act, np.minimum(zn, up), zn)
    if mode in (0, 2):
        zn = np.where(act, np.maximum(zn, lo), zn)
    return zn


def absolute_inside(z, target, di, slope, mode):
    """Level inside a form; the slope lies inside and meets the
    terrain at the outline. di = distance inside (< 0 outside)."""
    act = (di > 0) & ~np.isnan(target)
    tgt = np.clip(np.nan_to_num(target), z - slope * np.maximum(
        di, 0.0), z + slope * np.maximum(di, 0.0))
    if mode == 1:
        tgt = np.minimum(z, tgt)
    elif mode == 2:
        tgt = np.maximum(z, tgt)
    return np.where(act, tgt, z)


def abs_params():
    sa = min(89.0, max(1.0, get_opt("sa", 33.0, float)))
    reach = max(0.0, get_opt("d", 0.0, float))
    mode = get_opt("mode", 0, int)
    if mode not in (0, 1, 2):
        mode = 0
    return sa, math.tan(math.radians(sa)), reach, mode


MODE_NAMES = ["cut and fill", "cut only", "fill only"]


# ===================================================== run helper

def run_operation(op, label, detail=None, regions=None):
    """Load terrain, apply op(xyz) -> new z, build outputs.

    detail: finest length the form needs (for mesh refinement).
    regions: rectangles (x0, y0, x1, y1) where op acts, or None
    for everywhere."""
    out = dict.fromkeys(OUTPUT_NAMES)
    out["info"] = ""
    t = load_terrain()
    if t is None:
        remark("Connect a point cloud or mesh to 'terrain'.")
        out["info"] = "Connect a terrain."
        return out
    s = m_per_unit()
    s3 = s ** 3
    globals()["BASE_XYZ"] = t.xyz
    globals()["TERRAIN"] = t
    if callable(regions):
        regions = regions(t)
    if callable(detail):
        detail = detail(t)
    note = ""
    if t.kind == "mesh":
        tris = triangles(t.faces)
        xyz = t.xyz
        argb = t.argb
        ref = get_opt("refine", 0.0, float)
        max_len = ref if ref > 0 else (detail if ref == 0 else None)
        n0 = tris.shape[0]
        if max_len:
            xyz, tris, argb = refine_where(
                xyz, tris, op, max_len, regions,
                max(tol(), 1e-6), argb)
        znew = op(xyz)
        dz = znew - xyz[:, 2]
        new = xyz.copy()
        new[:, 2] = znew
        cut, fill = mesh_volume(xyz, tris, dz)
        if tris.shape[0] != n0:
            f4 = np.column_stack([tris, tris[:, 2]])
            note = " (refined from {:,} triangles)".format(n0)
        else:
            f4 = t.faces
        out["result"] = build_mesh(new, f4, argb)
        count = "{:,} vertices{}".format(new.shape[0], note)
    else:
        znew = op(t.xyz)
        dz = znew - t.xyz[:, 2]
        new = t.xyz.copy()
        new[:, 2] = znew
        cut, fill = cloud_volume(t.xyz, dz, auto_res(t.xyz))
        out["result"] = make_cloud(new, t.colors)
        count = "{:,} points".format(t.xyz.shape[0])

    out["cut"] = round(cut * s3, 3)
    out["fill"] = round(fill * s3, 3)
    out["net"] = round((fill - cut) * s3, 3)
    moved = int((np.abs(dz) > 1e-9).sum())
    out["info"] = "\n".join([
        label,
        "terrain: {} {}".format(t.kind, count),
        "changed: {:,}".format(moved),
        "cut {:,.2f} m3, fill {:,.2f} m3, net {:+,.2f} m3".format(
            max(0.0, out["cut"]), max(0.0, out["fill"]),
            out["net"] + 0.0),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    if moved == 0:
        if t.kind == "cloud":
            warn("Nothing changed. Check that the form lies on "
                 "the terrain in plan, and its size against the "
                 "point spacing ({:.2f}).".format(
                     auto_res(t.xyz) / 2.0))
        else:
            warn("Nothing changed. Check that the form lies on "
                 "the terrain in plan.")
    return out


# ================================================ slope direction

COMMON_DESCRIPTIONS.update({
    "slope": (
        "True = orient along the terrain: wave crests and\n"
        "tile rows follow the contour lines (perpendicular\n"
        "to the slope), stamps face downhill. 'angle' then\n"
        "turns them further. False = fixed direction\n"
        "(default)."),
})


class SlopeFrame(object):
    """Smoothed terrain for slope-following orientation.

    u(xy): distance along the fall line (grows downhill),
           scaled by the mean gradient, so crests at equal u
           follow the contour lines.
    v(xy): distance along the mean contour direction.
    aspect(xy): downhill direction in radians."""

    def __init__(self, base, smooth_len):
        lo = base[:, :2].min(0)
        hi = base[:, :2].max(0)
        cell = max(auto_res(base), smooth_len / 8.0)
        self.ras = Raster(lo, hi, cell, 2000000).from_points(base)
        zf = self.ras.filled()
        sig = max(0.5, smooth_len / self.ras.cell / 2.0)
        self.zs = ndimage.gaussian_filter(zf, sig, mode="nearest")
        gy, gx = np.gradient(self.zs, self.ras.cell)
        self.gx, self.gy = gx, gy
        ok = ~np.isnan(self.ras.z)
        mag = np.hypot(gx, gy)[ok] if ok.any() else np.hypot(gx, gy)
        self.g = float(np.median(mag)) if mag.size else 0.0
        mx = -float(np.mean(gx[ok])) if ok.any() else 1.0
        my = -float(np.mean(gy[ok])) if ok.any() else 0.0
        n = math.hypot(mx, my) or 1.0
        self.down = (mx / n, my / n)
        self.z0 = float(np.nanmax(self.zs))
        self.flat = self.g < 1e-3

    def u(self, xy):
        z = self.ras.sample(self.zs, xy)
        return (self.z0 - z) / max(self.g, 1e-3)

    def v(self, xy):
        dx, dy = self.down
        return -xy[:, 0] * dy + xy[:, 1] * dx

    def aspect(self, xy):
        gx = self.ras.sample(self.gx, xy)
        gy = self.ras.sample(self.gy, xy)
        return np.arctan2(-gy, -gx)


def slope_frame(smooth_len):
    key = "SLOPE_FRAME_{:.6g}".format(smooth_len)
    if key not in globals():
        base = globals().get("BASE_XYZ")
        globals()[key] = SlopeFrame(base, smooth_len)
        if globals()[key].flat:
            warn("The terrain is almost flat; 'slope' has little "
                 "effect.")
    return globals()[key]
