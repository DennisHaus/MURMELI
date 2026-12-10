

DESCRIPTIONS = {
    "terrain": (
        "Terrain: mesh, Brep, surface or point cloud\n"
        "(List Access, GeometryBase)."),
    "res": (
        "Cell size in model units (0 = automatic, about\n"
        "300 cells on the longer side)."),
    "df": (
        "Docofossor list: 10 header values (nc, nr, ox, oy,\n"
        "cx, cy, 0, 0, gx, gy) followed by the z-values,\n"
        "starting bottom left, x first."),
    "nc": "Number of columns.",
    "nr": "Number of rows.",
    "mesh": "The sampled grid as a mesh, to check the result.",
}
OUTPUT_NAMES = ["df", "nc", "nr", "mesh", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t = load_terrain()
    if t is None:
        remark("Connect a terrain to 'terrain'.")
        out["info"] = "Connect a terrain."
        return out
    lo, hi = t.xyz[:, :2].min(0), t.xyz[:, :2].max(0)
    cell = get_opt("res", 0.0, float)
    if cell <= 0:
        cell = max(hi[0] - lo[0], hi[1] - lo[1]) / 300.0
    ras = Raster(lo, hi, cell, max_cells=4000000)
    if t.kind == "mesh":
        ras.from_mesh(build_mesh(t.xyz, t.faces))
    else:
        ras.from_points(t.xyz)
    if np.isnan(ras.z).all():
        error("The terrain could not be sampled.")
        return out
    nanc = int(np.isnan(ras.z).sum())
    z = ras.filled()
    ox, oy = ras.x0, ras.y0
    head = [ras.nx, ras.ny, ox, oy, ras.cell, ras.cell, 0.0, 0.0,
            ox, oy]
    out["df"] = head + z.ravel().tolist()
    out["nc"] = ras.nx
    out["nr"] = ras.ny
    X, Y = np.meshgrid(ras.xs(), ras.ys())
    v = np.column_stack([X.ravel(), Y.ravel(), z.ravel()])
    idx = np.arange(z.size).reshape(z.shape)
    f = np.column_stack([idx[:-1, :-1].ravel(),
                         idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(),
                         idx[1:, :-1].ravel()])
    out["mesh"] = build_mesh(v, f)
    out["info"] = "{} x {} cells, cell {:.3f}{}".format(
        ras.nx, ras.ny, ras.cell,
        ", {} empty cells filled".format(nanc) if nanc else "")
    if ras.cell > cell * 1.001:
        warn("Cell size raised to {:.3f} to stay below 4 million "
             "cells.".format(ras.cell))
    return out


safe_run(main, "Mesh > df", DESCRIPTIONS)
