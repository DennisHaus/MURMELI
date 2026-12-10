

DESCRIPTIONS = dict(IMPORT_DESCRIPTIONS)
DESCRIPTIONS.update(ORTHO_DESCRIPTIONS)
DESCRIPTIONS.update({
    "pct": (
        "Share of points to keep in percent (default 0.1).\n"
        "Grids are thinned by rows and columns: 1 % keeps\n"
        "every 10th row and column, 0.1 % every 32nd. A\n"
        "swissALTI3D 2 m tile has 250'000 points, a 0.5 m\n"
        "tile 4 million."),
    "build": (
        "True = also build a mesh from the grid (default).\n"
        "Works for regular grids such as swissALTI3D."),
    "mesh": "Terrain mesh from the grid.",
})
OUTPUT_NAMES = ["cloud", "mesh", "shift", "info"]


def read_xyz(f):
    rows = []
    with open(f, "r", errors="ignore") as fh:
        for line in fh:
            parts = line.replace(",", " ").replace(";", " ").split()
            if len(parts) < 3:
                continue
            try:
                rows.append((float(parts[0]), float(parts[1]),
                             float(parts[2])))
            except ValueError:
                continue
    return np.array(rows, dtype=np.float64).reshape(-1, 3)


def grid_to_mesh(xyz):
    """Regular grid points -> quad mesh (None if not a grid)."""
    xs = np.unique(np.round(xyz[:, 0], 6))
    ys = np.unique(np.round(xyz[:, 1], 6))
    if xs.size < 2 or ys.size < 2 or xs.size * ys.size > 4e7:
        return None
    if xs.size * ys.size > 1.5 * xyz.shape[0]:
        return None
    ix = np.searchsorted(xs, np.round(xyz[:, 0], 6))
    iy = np.searchsorted(ys, np.round(xyz[:, 1], 6))
    z = np.full((ys.size, xs.size), np.nan)
    z[iy, ix] = xyz[:, 2]
    X, Y = np.meshgrid(xs, ys)
    ok = ~np.isnan(z)
    v = np.column_stack([X.ravel(), Y.ravel(),
                         np.nan_to_num(z).ravel()])
    idx = np.arange(z.size).reshape(z.shape)
    q = ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]
    f = np.column_stack([idx[:-1, :-1][q], idx[:-1, 1:][q],
                         idx[1:, 1:][q], idx[1:, :-1][q]])
    m = build_mesh(v, f)
    m.Vertices.CullUnused()
    return m


def thin_grid(xyz, pct):
    """Every k-th row and column of a regular grid; every n-th
    point if it is not a grid."""
    if pct >= 100:
        return xyz
    k = max(1, int(round(math.sqrt(100.0 / pct))))
    xs = np.unique(np.round(xyz[:, 0], 3))
    ys = np.unique(np.round(xyz[:, 1], 3))
    if xs.size * ys.size > 1.5 * xyz.shape[0] or xs.size < 2:
        return xyz[keep_every(xyz.shape[0], pct)]
    dx = float(np.median(np.diff(xs)))
    dy = float(np.median(np.diff(ys)))
    ix = np.rint((xyz[:, 0] - xs[0]) / dx).astype(np.int64)
    iy = np.rint((xyz[:, 1] - ys[0]) / dy).astype(np.int64)
    return xyz[(ix % k == 0) & (iy % k == 0)]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    files = file_list("path")
    if not files:
        remark("Connect one or more .xyz files to 'path'.")
        out["info"] = "Connect a file."
        return out
    parts = []
    for f in files:
        if not os.path.exists(f):
            warn("File not found: {}".format(f))
            continue
        parts.append(read_xyz(f))
    xyz = np.vstack(parts) if parts else np.zeros((0, 3))
    if xyz.shape[0] == 0:
        warn("No points read.")
        out["info"] = "No points."
        return out
    n_all = xyz.shape[0]
    pct = min(100.0, max(0.001, get_opt("pct", 0.1, float)))
    xyz = thin_grid(xyz, pct)
    origin = get_origin(xyz[:, :2].min(0))
    loc = to_model(xyz, origin)
    colors, how = None, "none"
    want = globals().get("ortho")
    if isinstance(want, (list, tuple)):
        want = want[0] if want else None
    if want is None or bool(want):
        try:
            sc_rgb = sidecar_colors(files, xyz[:, 0], xyz[:, 1])
        except Exception as e:
            sc_rgb = None
            warn("Saved orthophotos not read: {}".format(e))
        if sc_rgb is not None:
            colors = rgb_colors(*sc_rgb)
            how = "SWISSIMAGE saved with the download"
    if colors is None and get_opt("ortho", False, bool):
        if in_switzerland(xyz[:, 0], xyz[:, 1]):
            try:
                ph = ortho_for(xyz[:, 0], xyz[:, 1],
                               max(0.05, get_opt("pixel", 0.25,
                                                 float)))
                rgb = ph.colors_at(xyz[:, 0], xyz[:, 1])
                colors = rgb_colors(*rgb)
                how = "SWISSIMAGE orthophoto, {:.2f} m".format(ph.px)
            except Exception as e:
                warn("Orthophoto failed: {}".format(e))
        else:
            warn("The points are not in LV95; no orthophoto.")
    out["cloud"] = make_cloud(loc, colors)
    if get_opt("build", True, bool):
        out["mesh"] = grid_to_mesh(loc)
        if out["mesh"] is None:
            remark("Points are not a regular grid; no mesh built.")
        elif colors is not None:
            try:
                m = out["mesh"]
                P = pts_to_np(m.Vertices.ToPoint3dArray())
                E = P[:, 0] * m_per_unit() + origin[0]
                N = P[:, 1] * m_per_unit() + origin[1]
                m.VertexColors.SetColors(
                    rgb_colors(*ph.colors_at(E, N)))
            except Exception as e:
                warn("Mesh colours failed: {}".format(e))
    out["shift"] = rg.Point3d(*origin.tolist())
    out["info"] = "\n".join([
        "{} file(s), {:,} of {:,} points ({:g} %)".format(
            len(files), xyz.shape[0], n_all, pct),
        "colours: {}".format(how),
        "origin: {:.0f} / {:.0f}".format(origin[0], origin[1]),
    ])
    return out


safe_run(main, "XYZ", DESCRIPTIONS)
