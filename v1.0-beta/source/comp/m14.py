

DESCRIPTIONS = {
    "terrain": (
        "Terrain: mesh, Brep, surface or point cloud (List\n"
        "Access). From a cloud only the ground points, see\n"
        "Ground Filter: a df has one height per place."),
    "res": (
        "Cell size in model units. 0 = automatic: about 300\n"
        "cells along the longer side, never finer than the\n"
        "points of a cloud. Docofossor gets slow above 250 000\n"
        "cells; at most 1 million are made."),
    "df_in": (
        "The 'df' of a Docofossor component, to bring the\n"
        "changed terrain back: see 'mesh_back'. List Access,\n"
        "Type Hint float."),
    "df": (
        "Docofossor list: 10 header values (nc, nr, ox, oy,\n"
        "cx, cy, 0, 0, gx, gy), then the z-values from the\n"
        "lower left corner, row by row, x first."),
    "nc": "Number of columns.",
    "nr": "Number of rows.",
    "mesh": "The grid of 'df' as a mesh, to check the result.",
    "mesh_back": "The mesh of 'df_in', at its coordinates.",
}
OUTPUT_NAMES = ["df", "nc", "nr", "mesh", "mesh_back", "info"]
MOST = 1000000


def grid_of(x0, y0, cx, cy, z):
    """Heights (rows, columns) -> mesh"""
    ny, nx = z.shape
    X, Y = np.meshgrid(x0 + np.arange(nx) * cx,
                       y0 + np.arange(ny) * cy)
    V = np.column_stack([X.ravel(), Y.ravel(), z.ravel()])
    k = np.arange(z.size).reshape(ny, nx)
    F = np.column_stack([k[:-1, :-1].ravel(), k[:-1, 1:].ravel(),
                         k[1:, 1:].ravel(), k[1:, :-1].ravel()])
    return build_mesh(V, F)


def back(d):
    """A df list -> mesh, words; None when it is no df"""
    try:
        d = np.array([float(v) for v in d])
    except (TypeError, ValueError):
        warn("'df_in' holds something else than numbers.")
        return None, ""
    if d.size < 14 or not np.isfinite(d[:10]).all():
        warn("'df_in' is no Docofossor list.")
        return None, ""
    nc, nr = int(round(d[0])), int(round(d[1]))
    if nc < 2 or nr < 2 or d.size != 10 + nc * nr or \
            d[4] <= 0 or d[5] <= 0:
        warn("'df_in' does not fit its header: {} x {} cells need "
             "{} values after the first 10, there are {}. Is the "
             "input set to List Access?".format(
                 nc, nr, nc * nr, d.size - 10))
        return None, ""
    m = grid_of(d[2], d[3], d[4], d[5], d[10:].reshape(nr, nc))
    return m, "back: {} x {} cells of {:g}".format(nc, nr, d[4])


def spacing_of(P):
    """Usual distance between the points of a cloud, in plan"""
    w = np.maximum(np.ptp(P[:, :2], axis=0), 1e-9)
    # share of the box that holds points at all
    c = math.sqrt(w[0] * w[1] / max(len(P) / 8.0, 1.0))
    q = np.floor((P[:, :2] - P[:, :2].min(0)) / c).astype(np.int64)
    n = np.unique(q[:, 0] * (q[:, 1].max() + 1) + q[:, 1]).size
    return math.sqrt(n * c * c / len(P))


def heights_of_points(P, x0, y0, cell, nx, ny):
    """Points -> heights in the corners of the grid, linear
    between the points"""
    from scipy.interpolate import LinearNDInterpolator
    o = P[:, :2].min(0)
    Q = P - [o[0], o[1], 0.0]
    if len(Q) > 400000:
        # many points: the mean of every half cell first
        c = cell / 2.0
        k = np.floor(Q[:, :2] / c).astype(np.int64)
        k = k[:, 1] * (k[:, 0].max() + 1) + k[:, 0]
        _, i, n = np.unique(k, return_inverse=True,
                            return_counts=True)
        i = i.ravel()
        Q = np.column_stack([np.bincount(i, Q[:, a]) / n
                             for a in range(3)])
    X, Y = np.meshgrid(x0 - o[0] + np.arange(nx) * cell,
                       y0 - o[1] + np.arange(ny) * cell)
    return LinearNDInterpolator(Q[:, :2], Q[:, 2])(X, Y)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    L = []
    d = get_list("df_in")
    if d:
        out["mesh_back"], t = back(d)
        if t:
            L.append(t)
    t = load_terrain()
    if t is None:
        if not d:
            remark("Connect a terrain, or a df to 'df_in'.")
            L.append("Connect a terrain.")
        out["info"] = "\n".join(L)
        return out
    lo, hi = t.xyz[:, :2].min(0), t.xyz[:, :2].max(0)
    w = hi - lo
    if len(t.xyz) < 3 or w.min() <= 0:
        error("The terrain has no area in plan.")
        return out
    ask = get_opt("res", 0.0, float)
    cell = ask if ask > 0 else float(w.max()) / 300.0
    if t.kind == "cloud":
        s = spacing_of(t.xyz)
        if ask <= 0:
            cell = max(cell, s)
        elif ask < 0.7 * s:
            remark("The points lie about {:.2f} apart: a finer 'res' "
                   "adds cells, no detail.".format(s))
    if cell > w.min() / 2.0:
        cell = float(w.min()) / 2.0
        warn("'res' is too large for this terrain: {:.3g} is used."
             .format(cell))
    if (w[0] / cell + 1) * (w[1] / cell + 1) > MOST:
        cell = math.sqrt(w[0] * w[1] / (0.98 * MOST))
        warn("Cell size raised to {:.3g}: at most 1 million cells."
             .format(cell))
    cell = float(cell if ask > 0 else "{:.2g}".format(cell))
    # only cells that lie on the terrain: no row beyond its edge
    nx = int(math.floor(w[0] / cell + 1e-6)) + 1
    ny = int(math.floor(w[1] / cell + 1e-6)) + 1
    show_progress(0.3, "heights")
    # a hair inside, so that the edge itself is found
    e = 1e-6 * cell
    if t.kind == "mesh":
        z = raster_heights(t.xyz, triangles(t.faces), lo[0] + e,
                           lo[1] + e, cell * (1 - 2e-6), nx, ny)
    else:
        z = heights_of_points(t.xyz, lo[0] + e, lo[1] + e,
                              cell * (1 - 2e-6), nx, ny)
    gap = np.isnan(z)
    if gap.all():
        error("The terrain could not be sampled from above.")
        return out
    if gap.any():
        # a df is a full rectangle: outside goes on level
        i = ndimage.distance_transform_edt(
            gap, return_distances=False, return_indices=True)
        z = z[i[0], i[1]]
        if gap.mean() > 0.02:
            warn("{:.0f} % of the cells lie outside the terrain and "
                 "take the height of its nearest edge: a df is "
                 "always a full rectangle. A rectangular cut-out "
                 "(Mesh Clipper) avoids that.".format(
                     100 * gap.mean()))
    if nx * ny > 250000:
        remark("{:,} cells: Docofossor will be slow. A larger 'res' "
               "helps.".format(nx * ny))
    x0, y0 = float(lo[0]), float(lo[1])
    out["df"] = [nx, ny, x0, y0, cell, cell, 0.0, 0.0, x0, y0] + \
        z.ravel().tolist()
    out["nc"], out["nr"] = nx, ny
    out["mesh"] = grid_of(x0, y0, cell, cell, z)
    L.insert(0, "{} x {} = {:,} cells of {:.4g}".format(
        nx, ny, nx * ny, cell))
    L.append("z {:.2f} to {:.2f}".format(float(z.min()),
                                        float(z.max())))
    if gap.any():
        L.append("{:,} cells outside the terrain filled".format(
            int(gap.sum())))
    out["info"] = "\n".join(L)
    return out


safe_run(main, "Mesh > df", DESCRIPTIONS)
