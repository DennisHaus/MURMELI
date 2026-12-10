

DESCRIPTIONS = {
    "measured": (
        "Measured terrain: point cloud or mesh, e.g. an\n"
        "aligned scan (List Access, GeometryBase)."),
    "reference": (
        "Reference terrain: mesh, Brep or point cloud\n"
        "(List Access, GeometryBase)."),
    "mode": (
        "0 = vertical difference (default, signed: + above)\n"
        "1 = shortest distance in 3D (signed by height)"),
    "limit": (
        "Colour range: +/- this value in model units is full\n"
        "red / blue (0 = automatic, 95 % of the values)."),
    "cell": "Cell size for the volumes (0 = automatic).",
    "result": "Measured terrain coloured by deviation.",
    "values": "Deviation of every point / vertex in m.",
    "mean": "Mean deviation in m (systematic offset).",
    "rms": "Root mean square deviation in m.",
    "max_abs": "Largest deviation in m.",
    "above": "Volume where measured is above the reference, m3.",
    "below": "Volume where measured is below the reference, m3.",
    "histogram": "Share of points per 10 % of the range, -..+.",
    "legend": "Legend of the colours.",
}
OUTPUT_NAMES = ["result", "values", "mean", "rms", "max_abs",
                "above", "below", "histogram", "legend", "info"]


def reference_height(name, xy):
    """Reference z at xy, plus a point sample for 3D distance."""
    xyz, _ = load_cloud(name)
    if xyz is not None:
        lo, hi = xyz[:, :2].min(0), xyz[:, :2].max(0)
        ras = Raster(lo, hi, auto_res(xyz), 4000000).from_points(xyz)
        z = ras.sample(ras.filled(), xy)
        r, c = ras.ij(xy)
        outside = (r < -0.5) | (c < -0.5) | (r > ras.ny - 0.5) | \
            (c > ras.nx - 0.5)
        z[outside] = np.nan
        return z, xyz
    m = load_mesh(name, True)
    if m is None:
        return None, None
    V, T = mesh_tris(m)
    z = TriIndex(V, T).height_at(xy)
    cen = (V[T[:, 0]] + V[T[:, 1]] + V[T[:, 2]]) / 3.0
    return z, np.vstack([V, cen])


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    xyz, colors = load_cloud("measured")
    mesh = None
    if xyz is None:
        mesh = load_mesh("measured", True)
        if mesh is not None:
            xyz = pts_to_np(mesh.Vertices.ToPoint3dArray())
    if xyz is None:
        remark("Connect 'measured' and 'reference'.")
        out["info"] = "Connect both terrains."
        return out
    zr, rpts = reference_height("reference", xyz[:, :2])
    if zr is None:
        remark("Connect a reference terrain.")
        out["info"] = "Connect a reference."
        return out
    s = m_per_unit()
    d = xyz[:, 2] - zr
    if get_opt("mode", 0, int) == 1:
        from scipy.spatial import cKDTree
        dist, _ = cKDTree(rpts).query(xyz)
        d = np.where(np.isnan(d), np.nan, np.sign(d) * dist)
    ok = ~np.isnan(d)
    if not ok.any():
        error("The two terrains do not overlap in plan.")
        return out
    dm = d * s
    v = dm[ok]
    lim = get_opt("limit", 0.0, float) * s
    if lim <= 0:
        lim = float(np.quantile(np.abs(v), 0.95)) or 1e-6
    t = np.clip(dm / lim, -1, 1)
    rgb = ramp((np.nan_to_num(t) + 1) / 2, PAL_DIV)
    rgb[~ok] = GRAY
    argb = (0xFF000000 | (rgb[:, 0].astype(np.int64) << 16) |
            (rgb[:, 1].astype(np.int64) << 8) |
            rgb[:, 2].astype(np.int64))
    argb = argb.astype(np.uint32).view(np.int32)
    if mesh is None:
        cols = System.Array[sd.Color](
            [sd.Color.FromArgb(int(a)) for a in argb.tolist()])
        out["result"] = make_cloud(xyz, cols)
    else:
        m = mesh.DuplicateMesh()
        m.VertexColors.SetColors(System.Array[sd.Color](
            [sd.Color.FromArgb(int(a)) for a in argb.tolist()]))
        out["result"] = m
    out["values"] = [round(float(x), 4) if x == x else None
                     for x in dm.tolist()]
    out["mean"] = round(float(v.mean()), 4)
    out["rms"] = round(float(np.sqrt((v ** 2).mean())), 4)
    out["max_abs"] = round(float(np.abs(v).max()), 4)
    cell = get_opt("cell", 0.0, float)
    if cell <= 0:
        cell = auto_res(xyz[ok])
    up, down = cloud_volume_signed(xyz[ok], d[ok], cell)
    out["above"] = round(up * s ** 3, 3)
    out["below"] = round(down * s ** 3, 3)
    h, _ = np.histogram(np.clip(v, -lim, lim), bins=20,
                        range=(-lim, lim))
    out["histogram"] = [round(100.0 * x / v.size, 2) for x in h]
    out["legend"] = legend_ramp(
        "deviation", -lim, lim, "m", PAL_DIV,
        ["red = below, blue = above the reference"])
    out["info"] = "\n".join([
        "{:,} of {:,} points compared".format(int(ok.sum()),
                                              xyz.shape[0]),
        "mean {:+.4f} m, rms {:.4f} m, max {:.4f} m".format(
            out["mean"], out["rms"], out["max_abs"]),
        "above {:,.3f} m3, below {:,.3f} m3".format(out["above"],
                                                    out["below"]),
    ])
    return out


def cloud_volume_signed(xyz, dz, res):
    ix = np.floor(xyz[:, 0] / res).astype(np.int64)
    iy = np.floor(xyz[:, 1] / res).astype(np.int64)
    key = (ix - ix.min()) * (iy.max() - iy.min() + 1) + \
        (iy - iy.min())
    _, inv = np.unique(key, return_inverse=True)
    mean = np.bincount(inv, weights=dz) / np.bincount(inv)
    a = res * res
    return float(mean[mean > 0].sum() * a), \
        float(-mean[mean < 0].sum() * a)


safe_run(main, "Deviation", DESCRIPTIONS)
