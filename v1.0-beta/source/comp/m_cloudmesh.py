

DESCRIPTIONS = {
    "cloud": "Point cloud(s) (List Access, GeometryBase).",
    "mode": (
        "0 = grid (default): regular, light, best for\n"
        "    analysis and printing\n"
        "1 = TIN: triangles through the lowest points,\n"
        "    keeps edges and detail"),
    "cell": (
        "Cell size in model units (0 = automatic: about\n"
        "twice the point spacing)."),
    "fill": "Grid: fill holes up to this many cells (default 3).",
    "max_edge": (
        "TIN: longest allowed triangle edge in model units\n"
        "(0 = 3 x cell). Prevents triangles across gaps."),
    "colors": "True = vertex colours from the cloud (default).",
    "mesh": "Terrain mesh.",
    "count": "Number of faces.",
}
OUTPUT_NAMES = ["mesh", "count", "info"]


def pick_colors(colors, idx):
    if colors is None:
        return None
    sub = subset_colors(colors, np.asarray(idx))
    return np.array([c.ToArgb() for c in sub], dtype=np.int64)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t = load_terrain("cloud")
    if t is None or t.kind != "cloud":
        remark("Connect a point cloud to 'cloud'.")
        out["info"] = "Connect a point cloud."
        return out
    gi = np.arange(t.xyz.shape[0])
    P = t.xyz
    res = get_opt("cell", 0.0, float)
    if res <= 0:
        res = auto_res(P)
    use_col = get_opt("colors", True, bool) and t.colors is not None
    lo = P[:, :2].min(0)
    ix = np.floor((P[:, 0] - lo[0]) / res).astype(np.int64)
    iy = np.floor((P[:, 1] - lo[1]) / res).astype(np.int64)
    nx, ny = int(ix.max()) + 1, int(iy.max()) + 1
    key = iy * nx + ix
    if get_opt("mode", 0, int) == 1:
        from scipy.spatial import Delaunay
        order = np.lexsort((P[:, 2], key))
        first = np.ones(order.size, dtype=bool)
        first[1:] = key[order][1:] != key[order][:-1]
        sel = order[first]
        V = P[sel]
        tri = Delaunay(V[:, :2]).simplices
        me = get_opt("max_edge", 0.0, float) or 3.0 * res
        e = np.stack([V[tri[:, 0], :2] - V[tri[:, 1], :2],
                      V[tri[:, 1], :2] - V[tri[:, 2], :2],
                      V[tri[:, 2], :2] - V[tri[:, 0], :2]], 1)
        keep = np.linalg.norm(e, axis=2).max(1) <= me
        tri = tri[keep]
        F = np.column_stack([tri, tri[:, 2]])
        argb = pick_colors(t.colors, gi[sel]) if use_col else None
        m = build_mesh(V, F, argb)
        kind = "TIN, {:,} points".format(V.shape[0])
    else:
        n = nx * ny
        zs = np.bincount(key, weights=P[:, 2], minlength=n)
        cnt = np.bincount(key, minlength=n)
        with np.errstate(invalid="ignore", divide="ignore"):
            z = (zs / cnt).reshape(ny, nx)
        have = cnt.reshape(ny, nx) > 0
        fill = max(0, get_opt("fill", 3, int))
        if fill and (~have).any():
            dist, idx = ndimage.distance_transform_edt(
                ~have, return_indices=True)
            near = z[idx[0], idx[1]]
            z = np.where(~have & (dist <= fill), near, z)
        ok = ~np.isnan(z)
        X, Y = np.meshgrid(lo[0] + (np.arange(nx) + 0.5) * res,
                           lo[1] + (np.arange(ny) + 0.5) * res)
        V = np.column_stack([X.ravel(), Y.ravel(),
                             np.nan_to_num(z).ravel()])
        I = np.arange(n).reshape(ny, nx)
        q = ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]
        F = np.column_stack([I[:-1, :-1][q], I[:-1, 1:][q],
                             I[1:, 1:][q], I[1:, :-1][q]])
        argb = None
        if use_col:
            rep = np.full(n, -1, dtype=np.int64)
            rep[key[::-1]] = np.arange(key.size)[::-1]
            have_rep = rep >= 0
            argb = np.full(n, -1, dtype=np.int64)
            argb[have_rep] = pick_colors(t.colors, gi[rep[have_rep]])
            if fill:
                _, idx = ndimage.distance_transform_edt(
                    ~have, return_indices=True)
                near = (idx[0] * nx + idx[1]).ravel()
                argb = np.where(have_rep, argb, argb[near])
        m = build_mesh(V, F, argb)
        m.Vertices.CullUnused()
        kind = "grid {} x {}".format(nx, ny)
    out["mesh"] = m
    out["count"] = int(m.Faces.Count)
    out["info"] = "{}, cell {:.3g}, {:,} faces".format(
        kind, res, m.Faces.Count)
    return out


safe_run(main, "Cloud > Mesh", DESCRIPTIONS)
