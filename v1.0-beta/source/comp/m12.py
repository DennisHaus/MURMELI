

DESCRIPTIONS = {
    "geo": "Geometry to move (List Access, GeometryBase).",
    "mode": (
        "Which point goes to 0/0/0:\n"
        "0 = centre of the bounding box (default)\n"
        "1 = mean of all points / vertices\n"
        "2 = lower left corner of the bounding box\n"
        "3 = every object on its own, straight down or up,\n"
        "    until its lowest point lies at 'height'"),
    "z": (
        "Mode 0 to 2: True = also move in z (default), False =\n"
        "only in x and y."),
    "height": (
        "Mode 3: height of the lowest point of every object\n"
        "(default 0)."),
    "split": (
        "Mode 3: True = split every mesh into its separate\n"
        "parts first, each is moved on its own (default\n"
        "False)."),
    "moved": "Moved geometry.",
    "vector": (
        "Vector that was applied, in mode 3 one for each\n"
        "object. Use it with Move for other geometry."),
}
OUTPUT_NAMES = ["moved", "vector", "info"]


def points_of(g):
    if isinstance(g, rg.PointCloud):
        return pts_to_np(g.GetPoints())
    if isinstance(g, rg.Mesh):
        return pts_to_np(g.Vertices.ToPoint3dArray())
    p = to_point(g)
    if p is not None:
        return np.array([[p.X, p.Y, p.Z]])
    bb = g.GetBoundingBox(True)
    return np.array([[bb.Min.X, bb.Min.Y, bb.Min.Z],
                     [bb.Max.X, bb.Max.Y, bb.Max.Z]])


def each_down(geos):
    """Every object to the same height -> moved, vectors"""
    target = get_opt("height", 0.0, float)
    items = []
    for g in geos:
        parts = None
        if get_opt("split", False, bool) and isinstance(g, rg.Mesh):
            parts = g.SplitDisjointPieces()
        items += list(parts) if parts else [g]
    moved, vectors = [], []
    for g in items:
        p = to_point(g)
        low = p.Z if p is not None else g.GetBoundingBox(True).Min.Z
        v = rg.Vector3d(0, 0, target - low)
        vectors.append(v)
        if p is not None:
            moved.append(rg.Point3d(p.X, p.Y, target))
            continue
        d = g.Duplicate()
        d.Translate(v)
        moved.append(d)
    return moved, vectors, target


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    geos = resolve(raw_items("geo"))
    if not geos:
        remark("Connect geometry to 'geo'.")
        out["info"] = "Connect geometry."
        return out
    mode = get_opt("mode", 0, int)
    if mode == 3:
        out["moved"], out["vector"], h = each_down(geos)
        out["info"] = "{} object(s) moved to z = {:g}".format(
            len(out["moved"]), h)
        return out
    pts = np.vstack([points_of(g) for g in geos])
    if mode == 1:
        c = pts.mean(0)
    elif mode == 2:
        c = pts.min(0)
    else:
        c = (pts.min(0) + pts.max(0)) / 2.0
    if not get_opt("z", True, bool):
        c[2] = 0.0
    v = rg.Vector3d(-c[0], -c[1], -c[2])
    moved = []
    for g in geos:
        if isinstance(g, rg.Point3d):
            moved.append(g + v)
            continue
        d = g.Duplicate()
        d.Translate(v)
        moved.append(d)
    out["moved"] = moved
    out["vector"] = v
    out["info"] = "moved by {:.3f}, {:.3f}, {:.3f}".format(
        v.X, v.Y, v.Z)
    return out


safe_run(main, "Shift", DESCRIPTIONS)
