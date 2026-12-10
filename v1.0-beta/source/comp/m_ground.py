

DESCRIPTIONS = {
    "cloud": "Point cloud(s) (List Access, GeometryBase).",
    "cell": (
        "Cell size in m (default 1). About the point spacing\n"
        "of the ground, larger for sparse data."),
    "window": (
        "Largest object to remove in m, e.g. the biggest\n"
        "building footprint (default 20)."),
    "slope": (
        "Steepest terrain slope as ratio (0.15 = 15 %,\n"
        "default). Raise it in steep terrain, so slopes are\n"
        "not taken for objects."),
    "dh": (
        "Height tolerance in m (default 0.3): points this\n"
        "close to the ground surface count as ground."),
    "ground": "Ground points (colours kept).",
    "other": "All other points.",
    "classes": (
        "Class per point of the input: 2 = ground,\n"
        "1 = other (LAS convention)."),
}
OUTPUT_NAMES = ["ground", "other", "classes", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    xyz, colors = load_cloud("cloud")
    if xyz is None:
        remark("Connect a point cloud to 'cloud'.")
        out["info"] = "Connect a point cloud."
        return out
    s = m_per_unit()
    g = ground_filter(
        xyz, get_opt("cell", 1.0, float) / s,
        get_opt("window", 20.0, float) / s,
        get_opt("slope", 0.15, float),
        get_opt("dh", 0.3, float) / s)
    a, b = np.flatnonzero(g), np.flatnonzero(~g)
    out["ground"] = make_cloud(xyz[a], colors, a)
    out["other"] = make_cloud(xyz[b], colors, b)
    out["classes"] = np.where(g, 2, 1).tolist()
    out["info"] = "{:,} ground, {:,} other ({:.0f} % ground)".format(
        a.size, b.size, 100.0 * a.size / max(1, xyz.shape[0]))
    return out


safe_run(main, "Ground", DESCRIPTIONS)
