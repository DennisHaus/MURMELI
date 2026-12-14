

DESCRIPTIONS = {
    "terrain": "Terrain: mesh, Brep or point cloud (List Access).",
    "viewpoint": "Viewpoint(s) in plan (List Access).",
    "eye": "Eye height above the terrain in m (default 1.6).",
    "target": (
        "Height above ground that must be visible, in m\n"
        "(default 0). 1.6 = can I see a person standing\n"
        "there?"),
    "radius": "Maximum view distance in model units (0 = all).",
    "obstacles": (
        "Buildings, walls or tree volumes that block the view\n"
        "(List Access, GeometryBase)."),
    "cell": (
        "Raster size in model units (0 = automatic, about\n"
        "200 cells on the longer side)."),
    "mesh": (
        "Terrain coloured: grey = hidden, yellow to red =\n"
        "seen from one to all viewpoints."),
    "visible_crv": "Outlines of the visible area.",
    "visible_area": "Visible area in m2.",
    "count": "Number of viewpoints that see each raster point.",
}
OUTPUT_NAMES = ["mesh", "visible_crv", "visible_area", "count",
                "info"]


def view_count(Hblock, zz, observers, target, radius_cells):
    """How many observers see each cell (line of sight)."""
    ny, nx = zz.shape
    J, I = np.mgrid[0:ny, 0:nx]
    H = np.where(np.isnan(Hblock), -np.inf, Hblock)
    goal = np.where(np.isnan(zz), np.nan, zz + target)
    count = np.zeros(zz.shape, dtype=np.int32)
    for i_o, (oj, oi, oz) in enumerate(observers):
        stage(i_o, len(observers), "viewpoint {} of {}".format(
            i_o + 1, len(observers)))
        dj, di = J - oj, I - oi
        n = int(max(np.abs(dj).max(), np.abs(di).max())) + 1
        blocked = np.zeros(zz.shape, dtype=bool)
        with np.errstate(invalid="ignore"):
            for k in range(1, n):
                t = k / float(n)
                sj = np.clip(np.rint(oj + dj * t), 0, ny - 1)
                si = np.clip(np.rint(oi + di * t), 0, nx - 1)
                sj, si = sj.astype(np.int64), si.astype(np.int64)
                own = (sj == J) & (si == I)
                line = oz + (goal - oz) * t
                blocked |= (H[sj, si] > line + 1e-6) & ~own
        vis = ~blocked & ~np.isnan(zz)
        if radius_cells > 0:
            vis &= np.hypot(dj, di) <= radius_cells
        count += vis.astype(np.int32)
    return count


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    mesh = load_surface("terrain")
    pts = load_points("viewpoint")
    if mesh is None or not pts:
        remark("Connect 'terrain' and one or more viewpoints.")
        out["info"] = "Connect terrain and viewpoints."
        return out
    s = m_per_unit()
    g = Grid(mesh.GetBoundingBox(True), get_opt("cell", 0.0, float))
    zz = g.sample(mesh)
    H = zz.copy()
    obst = load_mesh("obstacles")
    if obst is not None:
        H = np.fmax(H, g.sample(obst))
    eye = get_opt("eye", 1.6, float) / s
    target = get_opt("target", 0.0, float) / s
    radius = get_opt("radius", 0.0, float)
    obs = []
    for p in pts:
        j, i = g.index_of(p.X, p.Y)
        if g.inside(j, i) and not np.isnan(zz[j, i]):
            obs.append((j, i, zz[j, i] + eye))
        else:
            warn("A viewpoint lies outside the terrain.")
    if not obs:
        return out
    cnt = view_count(H, zz, obs, target, radius / g.cell)
    vis = cnt > 0
    t = cnt / float(len(obs))
    rgb = ramp(t, [(0, (150, 150, 150)), (0.01, (250, 220, 90)),
                   (1, (220, 70, 40))])
    rgb[np.isnan(zz)] = GRAY
    out["mesh"] = grid_mesh(g, zz, rgb)
    zc = corner_heights(zz)
    out["visible_crv"] = region_curves(g, vis, zc, None, True)
    out["visible_area"] = round(float(vis.sum()) * (g.cell * s) ** 2,
                                1)
    ok = ~np.isnan(zz)
    out["count"] = cnt[ok].tolist()
    total = ok.sum() * (g.cell * s) ** 2
    out["info"] = "{} viewpoint(s), visible {:,.0f} of {:,.0f} " \
        "m2".format(len(obs), out["visible_area"], total)
    return out


safe_run(main, "Viewshed", DESCRIPTIONS)
