

DESCRIPTIONS = {
    "cloud": "Point cloud(s) (List Access, GeometryBase).",
    "cell": (
        "Cell size in m (default 0 = automatic: 4.5 x the\n"
        "point spacing, 1 m for swissSURFACE3D). Larger for\n"
        "noisy data; smaller keeps small ground forms but\n"
        "takes more low plants for ground."),
    "window": (
        "Largest object to remove in m, e.g. the longest side\n"
        "of the biggest building (default 40). Too small:\n"
        "roofs of large buildings stay ground. Too large:\n"
        "small hills may be cut off in flat terrain."),
    "slope": (
        "Terrain slope allowed everywhere, as ratio (0.15 =\n"
        "15 %, default). Where the terrain is steeper, the\n"
        "limit rises with it, so steep hillsides stay ground.\n"
        "Lower it to catch low objects (cars, hedges) on flat\n"
        "ground."),
    "dh": (
        "Height tolerance in m (default 0.3): points this close\n"
        "to the ground surface count as ground (more on\n"
        "slopes). Raise it for rough ground or noisy scans,\n"
        "lower it to drop grass and low plants."),
    "ground": "Ground points (colours kept).",
    "other": "Vegetation, buildings and other objects.",
    "noise": (
        "Points far below their neighbours (multipath, holes\n"
        "in the scan); neither ground nor objects."),
    "terrain": (
        "The ground surface as a mesh (DTM), filled below\n"
        "buildings and trees. For contours, water and sections\n"
        "of the bare ground."),
    "classes": (
        "Class per point of the input: 2 = ground, 1 = other,\n"
        "7 = noise (LAS convention)."),
}
OUTPUT_NAMES = ["ground", "other", "noise", "terrain", "classes",
                "info"]


def dtm_mesh(inf, max_cells=1000000):
    """Grid mesh of the ground surface where there are data."""
    dtm, ok, cell = inf["dtm"], inf["ok"], inf["cell"]
    near = ndimage.binary_dilation(ok, iterations=2)
    st = max(1, int(math.ceil(math.sqrt(dtm.size /
                                        float(max_cells)))))
    z = dtm[::st, ::st]
    m = near[::st, ::st]
    ny, nx = z.shape
    X = inf["x0"] + (np.arange(nx) * st + 0.5) * cell
    Y = inf["y0"] + (np.arange(ny) * st + 0.5) * cell
    XX, YY = np.meshgrid(X, Y)
    V = np.column_stack([XX.ravel(), YY.ravel(), z.ravel()])
    idx = np.arange(nx * ny).reshape(ny, nx)
    q = m[:-1, :-1] & m[:-1, 1:] & m[1:, 1:] & m[1:, :-1]
    F = np.column_stack([idx[:-1, :-1][q], idx[:-1, 1:][q],
                         idx[1:, 1:][q], idx[1:, :-1][q]])
    if F.shape[0] == 0:
        return None
    return build_mesh(V, F)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    xyz, colors = load_cloud("cloud")
    if xyz is None:
        remark("Connect a point cloud to 'cloud'.")
        out["info"] = "Connect a point cloud."
        return out
    s = m_per_unit()
    show_progress(0.2, "ground filter")
    inf = {}
    g = ground_filter(
        xyz, get_opt("cell", 0.0, float) / s,
        max(0.1, get_opt("window", 40.0, float)) / s,
        max(0.0, get_opt("slope", 0.15, float)),
        max(0.0, get_opt("dh", 0.3, float)) / s, info=inf)
    noise = inf.get("noise", np.zeros(g.size, bool))
    a = np.flatnonzero(g)
    b = np.flatnonzero(~g & ~noise)
    c = np.flatnonzero(noise)
    out["ground"] = make_cloud(xyz[a], colors, a)
    out["other"] = make_cloud(xyz[b], colors, b)
    if c.size:
        out["noise"] = make_cloud(xyz[c], colors, c)
    show_progress(0.8, "ground surface")
    out["terrain"] = dtm_mesh(inf)
    out["classes"] = np.where(g, 2, np.where(noise, 7, 1)).tolist()
    n = max(1, xyz.shape[0])
    summary("{:.0f} % ground".format(100.0 * a.size / n))
    out["info"] = "\n".join([
        "{:,} ground ({:.0f} %), {:,} other, {:,} noise".format(
            a.size, 100.0 * a.size / n, b.size, c.size),
        "cell {:.3g} m, window {:g} m, slope from {:g}".format(
            inf["cell"] * s, get_opt("window", 40.0, float),
            get_opt("slope", 0.15, float)),
    ])
    return out


safe_run(main, "Ground", DESCRIPTIONS)
