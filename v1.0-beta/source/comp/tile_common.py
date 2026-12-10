

TILE_DESCRIPTIONS = {
    "sample": (
        "Small 3D extract of a topography: mesh, surface,\n"
        "Brep or point cloud. Its position does not matter,\n"
        "only its shape (List Access, GeometryBase)."),
    "sx": "Scale in x of the sample (default 1).",
    "sy": "Scale in y of the sample (default 1).",
    "sz": (
        "Scale in z, the height (default 1). Negative values\n"
        "turn the relief upside down."),
    "angle": (
        "Rotation in degrees, counterclockwise (default 0).\n"
        "With slope = True: added to the slope direction."),
    "mirror": (
        "Mirror the sample:\n"
        "0 = no   1 = in x   2 = in y   3 = in x and y"),
    "base": (
        "Which height of the sample counts as zero:\n"
        "0 = lowest point, only adds material (default)\n"
        "1 = mean, cut and fill balance out\n"
        "2 = highest point, only removes material"),
    "crv": (
        "Closed outline(s) of the region. Empty = whole\n"
        "terrain (List Access)."),
    "s": (
        "Transition width at the outline in model units\n"
        "(default 0 = hard edge). Lies outside the curve,\n"
        "or inside with inside = True."),
    "inside": (
        "False = full effect up to the curve, the\n"
        "transition lies outside (default).\n"
        "True = the transition lies inside and the terrain\n"
        "is unchanged at the curve."),
}


class HeightTile(object):
    """Relief of a sample as a height grid (relative heights)."""

    def __init__(self, items, base, mirror):
        clouds = [g for g in items if isinstance(g, rg.PointCloud)]
        pts = [p for p in (to_point(g) for g in items)
               if p is not None]
        meshes = []
        for g in items:
            meshes += to_meshes(g, True)
        if clouds or pts:
            xyzs = [pts_to_np(c.GetPoints()) for c in clouds]
            if pts:
                xyzs.append(np.array([[p.X, p.Y, p.Z]
                                      for p in pts]))
            xyz = np.vstack(xyzs)
            lo, hi = xyz[:, :2].min(0), xyz[:, :2].max(0)
            cell = max(hi[0] - lo[0], hi[1] - lo[1]) / 160.0
            cell = max(cell, auto_res(xyz) / 2.0)
            ras = Raster(lo, hi, cell, 400000).from_points(xyz)
        elif meshes:
            m = join_meshes(meshes)
            bb = m.GetBoundingBox(True)
            lo = (bb.Min.X, bb.Min.Y)
            hi = (bb.Max.X, bb.Max.Y)
            cell = max(hi[0] - lo[0], hi[1] - lo[1]) / 160.0
            ras = Raster(lo, hi, cell, 400000).from_mesh(m)
        else:
            raise ValueError("no usable sample geometry")
        self.valid = ~np.isnan(ras.z)
        if not self.valid.any():
            raise ValueError("sample could not be seen from above")
        h = ras.filled()
        ref = [np.nanmin(ras.z), np.nanmean(ras.z),
               np.nanmax(ras.z)][base if base in (0, 1, 2) else 0]
        h = h - ref
        if mirror in (1, 3):
            h = h[:, ::-1]
        if mirror in (2, 3):
            h = h[::-1, :]
        self.h = h
        self.w = (ras.nx - 1) * ras.cell or ras.cell
        self.d = (ras.ny - 1) * ras.cell or ras.cell
        self.ny, self.nx = h.shape

    def at(self, u, v):
        """Height at tile coordinates u, v in 0..1."""
        r = np.clip(v, 0, 1) * (self.ny - 1)
        c = np.clip(u, 0, 1) * (self.nx - 1)
        return ndimage.map_coordinates(self.h, [r, c], order=1,
                                       mode="nearest")


def tile_params():
    sx = get_opt("sx", 1.0, float) or 1.0
    sy = get_opt("sy", 1.0, float) or 1.0
    sz = get_opt("sz", 1.0, float)
    ang = math.radians(get_opt("angle", 0.0, float))
    mirror = get_opt("mirror", 0, int)
    base = get_opt("base", 0, int)
    return sx, sy, sz, ang, mirror, base


def load_tile(mirror, base):
    items = resolve(raw_items("sample"))
    if not items:
        remark("Connect a small topography to 'sample'.")
        return None
    try:
        return HeightTile(items, base, mirror)
    except ValueError as e:
        error("Sample: {}.".format(e))
        return None


def no_change(label):
    def op(xyz):
        return xyz[:, 2]
    return run_operation(op, label)
