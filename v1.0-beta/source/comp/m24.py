

DESCRIPTIONS = {
    "existing": (
        "Existing terrain: mesh, Brep or point cloud\n"
        "(List Access, GeometryBase)."),
    "design": (
        "New terrain, e.g. the result of a Design tool\n"
        "(List Access, GeometryBase)."),
    "cell": (
        "Raster size in model units (0 = automatic, about\n"
        "400 cells on the longer side)."),
    "cut": "Cut volume in m3 (new below existing).",
    "fill": "Fill volume in m3 (new above existing).",
    "net": "Fill minus cut in m3 (positive = material needed).",
    "cut_area": "Area of cut in m2.",
    "fill_area": "Area of fill in m2.",
    "mesh": "Difference mesh: red = cut, blue = fill.",
    "zero": "Lines where both terrains have the same height.",
    "legend": "Legend of the colours.",
}
OUTPUT_NAMES = ["cut", "fill", "net", "cut_area", "fill_area",
                "mesh", "zero", "legend", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    a = load_surface("existing")
    b = load_surface("design")
    if a is None or b is None:
        remark("Connect 'existing' and 'design'.")
        out["info"] = "Connect both terrains."
        return out
    bb = a.GetBoundingBox(True)
    bb.Union(b.GetBoundingBox(True))
    cell = get_opt("cell", 0.0, float)
    if cell <= 0:
        cell = max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y) / 400.0
    g = Grid(bb, cell, 600000)
    za, zb = g.sample(a), g.sample(b)
    d = zb - za
    both = ~np.isnan(d)
    s = m_per_unit()
    c2 = (g.cell * s) ** 2
    dm = np.where(both, d, 0.0) * s
    out["cut"] = round(float(-dm[dm < 0].sum()) * c2, 3)
    out["fill"] = round(float(dm[dm > 0].sum()) * c2, 3)
    out["net"] = round(out["fill"] - out["cut"], 3)
    out["cut_area"] = round(float((dm < -1e-9).sum()) * c2, 2)
    out["fill_area"] = round(float((dm > 1e-9).sum()) * c2, 2)
    lim = float(np.abs(dm).max()) or 1.0
    rgb = ramp((dm / lim + 1.0) / 2.0, PAL_DIV)
    rgb[~both] = GRAY
    out["mesh"] = grid_mesh(g, np.where(both, zb, np.nan), rgb)
    zero = []
    if (d[both] > 0).any() and (d[both] < 0).any():
        dmesh = grid_mesh(g, np.where(both, d, np.nan))
        pl = rg.Plane(rg.Point3d(0, 0, 0), rg.Vector3d.ZAxis)
        zf = np.where(np.isnan(zb), za, zb)
        cut = rg.Intersect.Intersection.MeshPlane(dmesh, pl)
        for p in cut or []:
            xy = np.array([[q.X, q.Y] for q in p])
            r = (xy[:, 1] - g.ys[0]) / g.cell
            c = (xy[:, 0] - g.xs[0]) / g.cell
            zz = ndimage.map_coordinates(np.nan_to_num(zf), [r, c],
                                         order=1, mode="nearest")
            zero.append(rg.PolylineCurve(
                [rg.Point3d(x, y, z) for (x, y), z in
                 zip(xy.tolist(), zz.tolist())]))
    out["zero"] = zero
    out["legend"] = legend_ramp("cut and fill", -lim, lim, "m",
                                PAL_DIV, ["red = cut, blue = fill"])
    out["info"] = "\n".join([
        "cut {:,.2f} m3 on {:,.1f} m2".format(out["cut"],
                                              out["cut_area"]),
        "fill {:,.2f} m3 on {:,.1f} m2".format(out["fill"],
                                               out["fill_area"]),
        "net {:+,.2f} m3, cell {:.3f}".format(out["net"], g.cell),
    ])
    if g.raised:
        warn("'cell' raised to {:.3f}.".format(g.cell))
    return out


safe_run(main, "Cut & Fill", DESCRIPTIONS)
