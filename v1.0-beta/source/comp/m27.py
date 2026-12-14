

DESCRIPTIONS = {
    "terrain": (
        "Point cloud (e.g. LAS/LAZ import) or mesh / Brep\n"
        "(List Access, GeometryBase)."),
    "outline": (
        "Closed outline(s) of the model in plan (List\n"
        "Access). Empty = the whole terrain."),
    "scale": (
        "Scale denominator: 500 means 1:500 (default 500)."),
    "px": "Printer build width in mm (default 245).",
    "py": "Printer build depth in mm (default 245).",
    "pz": "Printer build height in mm (default 245).",
    "zex": (
        "Vertical exaggeration (default 1). 2 = heights\n"
        "doubled, common for flat sites."),
    "base": (
        "Thickness in mm below the lowest point (positive)\n"
        "or behind the deepest cavity (negative), default 10."),
    "rim": (
        "Negatives: height of a 3 mm wide rim around every\n"
        "tile, in mm above the highest edge, so a casting\n"
        "does not run off (default 15, 0 = no rim)."),
    "positive": (
        "Positive tiles in mm, one build plate each, in a\n"
        "row along x."),
    "negative": (
        "Negative tiles (moulds) in mm, cavity up, on a\n"
        "second row of plates in front of the positives."),
    "preview": "All tiles in the model, at model scale and place.",
    "cuts": "Tile borders in the model (for plans and labels).",
    "ids": "Tile names: row and column, e.g. r1c2.",
    "heights": (
        "Print height of every positive tile in mm (the\n"
        "moulds are listed in 'info')."),
}
OUTPUT_NAMES = ["positive", "negative", "preview", "cuts", "ids",
                "heights", "info"]
MARGIN = 2.5        # mm free border on the build plate
RES = 0.5           # mm print raster (finer than a 0.4 nozzle)
RIM_W = 3.0         # mm rim width of the negatives
GAP = 20.0          # mm between the plates in the layout


def fix_diagonals(mask):
    """Fill cells so no two cells touch only at a corner."""
    m = mask.copy()
    for _ in range(20):
        a = m[:-1, :-1] & m[1:, 1:] & ~m[:-1, 1:] & ~m[1:, :-1]
        b = m[:-1, 1:] & m[1:, :-1] & ~m[:-1, :-1] & ~m[1:, 1:]
        if not (a.any() or b.any()):
            break
        m[:-1, 1:] |= a
        m[1:, :-1] |= a
        m[:-1, :-1] |= b
        m[1:, 1:] |= b
    return m


def node_heights(t, lo, nx, ny, c):
    """Terrain z at grid nodes (model units, NaN = no data)."""
    xs = lo[0] + np.arange(nx + 1) * c
    ys = lo[1] + np.arange(ny + 1) * c
    X, Y = np.meshgrid(xs, ys)
    xy = np.column_stack([X.ravel(), Y.ravel()])
    if t.kind == "mesh":
        z = TriIndex(t.xyz, triangles(t.faces)).height_at(xy)
        return z.reshape(ny + 1, nx + 1)
    pts = t.xyz
    ras = Raster((lo[0] - c / 2, lo[1] - c / 2),
                 (xs[-1] + c / 2, ys[-1] + c / 2), c,
                 max_cells=10 ** 9)
    r, q = ras.ij(pts[:, :2])
    ok = (r >= 0) & (q >= 0) & (r < ras.ny) & (q < ras.nx)
    ras.from_points(pts[ok])
    z = ras.z[:ny + 1, :nx + 1]
    have = ~np.isnan(z)
    near = ndimage.binary_closing(have, iterations=3) | have
    if (~have).any() and have.any():
        idx = ndimage.distance_transform_edt(
            ~have, return_distances=False, return_indices=True)
        z = np.where(near & ~have, z[idx[0], idx[1]], z)
    return z


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t = load_terrain()
    if t is None:
        remark("Connect a point cloud or mesh to 'terrain'.")
        out["info"] = "Connect a terrain."
        return out
    s = m_per_unit()
    scale = max(1.0, get_opt("scale", 500.0, float))
    f = s * 1000.0 / scale                      # mm per model unit
    px = get_opt("px", 245.0, float)
    py = get_opt("py", 245.0, float)
    pz = get_opt("pz", 245.0, float)
    margin = MARGIN
    res = RES
    zex = get_opt("zex", 1.0, float) or 1.0
    base = max(0.2, get_opt("base", 10.0, float))
    mode = 2
    rim = max(0.0, get_opt("rim", 15.0, float))
    rim_w = RIM_W
    c = res / f                                 # cell, model units

    polys = []
    pts_xy = t.xyz[:, :2]
    for crv in load_curves("outline"):
        if crv.IsClosed:
            polys.append(curve_polyline(crv, c))
    if polys:
        allp = np.vstack(polys)
        lo, hi = allp[:, :2].min(0), allp[:, :2].max(0)
    else:
        lo, hi = pts_xy.min(0), pts_xy.max(0)
    nx = max(1, int(math.ceil((hi[0] - lo[0]) / c)))
    ny = max(1, int(math.ceil((hi[1] - lo[1]) / c)))
    if (nx + 1) * (ny + 1) > 30e6:
        error("{:,} grid points: the model is too large at this "
              "scale. Use a larger scale denominator.".format(
                  (nx + 1) * (ny + 1)))
        return out
    z = node_heights(t, lo, nx, ny, c)
    cen_x = lo[0] + (np.arange(nx) + 0.5) * c
    cen_y = lo[1] + (np.arange(ny) + 0.5) * c
    CX, CY = np.meshgrid(cen_x, cen_y)
    cells = np.column_stack([CX.ravel(), CY.ravel()])
    mask = np.ones(ny * nx, dtype=bool)
    if polys:
        mask[:] = False
        for p in polys:
            mask ^= in_poly(cells, p)
    mask = mask.reshape(ny, nx)
    have = ~np.isnan(z)
    mask &= have[:-1, :-1] & have[:-1, 1:] & have[1:, 1:] & \
        have[1:, :-1]
    if not mask.any():
        error("No terrain inside the outline.")
        return out
    used = np.zeros(z.shape, dtype=bool)
    used[:-1, :-1] |= mask
    used[:-1, 1:] |= mask
    used[1:, 1:] |= mask
    used[1:, :-1] |= mask
    zmin = float(np.nanmin(np.where(used, z, np.nan)))
    zp = (np.nan_to_num(z, nan=zmin) - zmin) * f * zex + base
    top = float(zp[used].max())
    H = top + base                               # mould thickness

    tw = int((px - 2 * margin) // res)
    td = int((py - 2 * margin) // res)
    if tw < 2 or td < 2:
        error("Printer bed too small.")
        return out
    rows = int(math.ceil(ny / float(td)))
    cols = int(math.ceil(nx / float(tw)))
    pos, neg, prev, cuts, ids, hts = [], [], [], [], [], []
    hneg = []
    to_model = 1.0 / f

    def back(V, x0m, y0m):
        """Print coordinates (mm) -> model place and scale."""
        P = V.copy()
        P[:, 0] = x0m + (P[:, 0] - margin) * to_model
        P[:, 1] = y0m + (P[:, 1] - margin) * to_model
        P[:, 2] = zmin + (P[:, 2] - base) * to_model / zex
        return P
    for r in range(rows):
        for q in range(cols):
            stage(r * cols + q, rows * cols, "tile {} of {}".format(
                r * cols + q + 1, rows * cols))
            j0, i0 = r * td, q * tw
            j1, i1 = min(ny, j0 + td), min(nx, i0 + tw)
            tm = fix_diagonals(mask[j0:j1, i0:i1])
            if not tm.any():
                continue
            ztile = zp[j0:j1 + 1, i0:i1 + 1]
            x0m, y0m = lo[0] + i0 * c, lo[1] + j0 * c
            name = "r{}c{}".format(r + 1, q + 1)
            depth = (j1 - j0) * res
            if mode in (0, 2):
                V, F = heightfield_solid(margin, margin, res, ztile,
                                         0.0, tm)
                Vp = V.copy()
                Vp[:, 0] += len(ids) * (px + GAP)
                pos.append(build_mesh(Vp, F))
                prev.append(build_mesh(back(V, x0m, y0m), F))
            if mode in (1, 2):
                zb = ztile.copy()
                if rim > 0:
                    nodes = np.zeros(ztile.shape, dtype=bool)
                    nodes[:-1, :-1] |= tm
                    nodes[:-1, 1:] |= tm
                    nodes[1:, 1:] |= tm
                    nodes[1:, :-1] |= tm
                    dist = ndimage.distance_transform_edt(
                        np.pad(nodes, 1))
                    inner = dist[1:-1, 1:-1] * res
                    ring = nodes & (inner <= rim_w)
                    zb[ring] = base - rim
                V, F = heightfield_solid(margin, margin, res, H, zb,
                                         tm)
                Vf = V.copy()
                Vf[:, 1] = 2 * margin + depth - V[:, 1]
                Vf[:, 2] = H - V[:, 2]
                # negatives on a second row of plates, so they
                # never sit inside the positives
                Vf[:, 0] += len(ids) * (px + GAP)
                Vf[:, 1] -= py + GAP
                neg.append(build_mesh(Vf, F))
                if mode == 1:
                    prev.append(build_mesh(back(V, x0m, y0m), F))
            if mode in (1, 2):
                h_tile = H - float(zb[~np.isnan(zb)].min())
            xa, ya = x0m, y0m
            xb, yb = lo[0] + i1 * c, lo[1] + j1 * c
            cuts.append(rg.PolylineCurve([
                rg.Point3d(xa, ya, zmin), rg.Point3d(xb, ya, zmin),
                rg.Point3d(xb, yb, zmin), rg.Point3d(xa, yb, zmin),
                rg.Point3d(xa, ya, zmin)]))
            ids.append(name)
            th = float(ztile[~np.isnan(ztile)].max())
            hts.append(round(th, 1))
            hneg.append(round(h_tile, 1))
    out.update(positive=pos, negative=neg, preview=prev, cuts=cuts,
               ids=ids, heights=hts)
    if max(hts + hneg) > pz:
        warn("Highest tile is {:.0f} mm, the printer takes {:.0f} "
             "mm. Use a smaller scale, less 'zex' or a taller "
             "printer.".format(max(hts + hneg), pz))
    out["info"] = "\n".join([
        "scale 1:{:g}, {:.4g} mm per model unit, zex {:g}".format(
            scale, f, zex),
        "model {:.0f} x {:.0f} mm, {} tile(s) ({} x {})".format(
            nx * res, ny * res, len(ids), rows, cols),
        "heights up to {:.1f} mm, moulds {:.1f} mm (printer "
        "{:.0f} mm)".format(max(hts), max(hneg), pz),
        "terrain: {}".format(t.kind),
        "positives and negatives; print with Export G-code",
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Print Tiles", DESCRIPTIONS)
