

DESCRIPTIONS = {
    "geo": "Objects to move (List Access, GeometryBase).",
    "z": "Target height of the lowest point (default 0).",
    "split": (
        "True = split each mesh into its separate parts\n"
        "first, so every part is moved on its own."),
    "moved": "Moved objects.",
}
OUTPUT_NAMES = ["moved", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    geos = resolve(raw_items("geo"))
    if not geos:
        remark("Connect objects to 'geo'.")
        out["info"] = "Connect objects."
        return out
    target = get_opt("z", 0.0, float)
    items = []
    for g in geos:
        if get_opt("split", False, bool) and isinstance(g, rg.Mesh):
            parts = g.SplitDisjointPieces()
            items += list(parts) if parts else [g]
        else:
            items.append(g)
    moved = []
    for g in items:
        if isinstance(g, rg.Point3d):
            moved.append(rg.Point3d(g.X, g.Y, target))
            continue
        d = g.Duplicate()
        bb = d.GetBoundingBox(True)
        d.Translate(rg.Vector3d(0, 0, target - bb.Min.Z))
        moved.append(d)
    out["moved"] = moved
    out["info"] = "{} object(s) moved to z = {:g}".format(
        len(moved), target)
    return out


safe_run(main, "Shift Z", DESCRIPTIONS)
