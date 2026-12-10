

DESCRIPTIONS = {
    "cloud": (
        "Point cloud(s) or points to clip (List Access,\n"
        "Type Hint GeometryBase)."),
    "clip": (
        "Clipping geometry (List Access, GeometryBase):\n"
        "closed mesh, Brep, box or SubD = solid;\n"
        "closed curves = outline in plan (vertical prism);\n"
        "open mesh or surface = split above / below."),
    "flip": "True = swap the two outputs.",
    "inside": (
        "Points inside the solid / inside the outline /\n"
        "below the surface."),
    "outside": "All other points.",
    "n_in": "Number of points in 'inside'.",
    "n_out": "Number of points in 'outside'.",
}
OUTPUT_NAMES = ["inside", "outside", "n_in", "n_out", "info"]


def classify(xyz, items):
    """-> boolean 'inside' mask and a description."""
    curves = [g for g in items if isinstance(g, rg.Curve)
              and g.IsClosed]
    meshes = []
    for g in items:
        if isinstance(g, rg.Curve):
            continue
        meshes += to_meshes(g, False)
    meshes = [m for m in meshes if m is not None and m.IsValid]
    ins = np.zeros(xyz.shape[0], dtype=bool)
    kinds = []
    if curves:
        size = max(np.ptp(xyz[:, 0]), np.ptp(xyz[:, 1]), 1e-6)
        for c in curves:
            poly = curve_polyline(c, size / 2000.0)
            near = bbox_near(xyz[:, :2], poly, 0.0)
            if near.any():
                ins[near] |= in_poly(xyz[near, :2], poly)
        kinds.append("{} outline(s)".format(len(curves)))
    solids = [m for m in meshes if m.IsClosed]
    opens = [m for m in meshes if not m.IsClosed]
    if solids:
        V, T = mesh_tris(join_meshes(solids))
        lo, hi = V.min(0), V.max(0)
        near = np.all((xyz >= lo) & (xyz <= hi), axis=1)
        if near.any():
            ins[near] |= TriIndex(V, T).inside_solid(xyz[near])
        kinds.append("{} solid(s)".format(len(solids)))
    if opens:
        V, T = mesh_tris(join_meshes(opens))
        b = TriIndex(V, T).below_surface(xyz)
        ins |= b == 1
        kinds.append("{} surface(s), below = inside".format(
            len(opens)))
    return ins, ", ".join(kinds)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    xyz, colors = load_cloud("cloud")
    items = resolve(raw_items("clip"))
    if xyz is None:
        remark("Connect a point cloud to 'cloud'.")
        out["info"] = "Connect a point cloud."
        return out
    if not items:
        remark("Connect a clipping geometry to 'clip'.")
        out["info"] = "Connect a clipping geometry."
        return out
    ins, kind = classify(xyz, items)
    if not kind:
        error("'clip' needs a closed curve, a mesh, a Brep or a "
              "surface.")
        out["info"] = "Unsupported clipping geometry."
        return out
    if get_opt("flip", False, bool):
        ins = ~ins
    a = np.flatnonzero(ins)
    b = np.flatnonzero(~ins)
    out["inside"] = make_cloud(xyz[a], colors, a)
    out["outside"] = make_cloud(xyz[b], colors, b)
    out["n_in"] = int(a.size)
    out["n_out"] = int(b.size)
    out["info"] = "\n".join([
        "clip: " + kind,
        "inside {:,}, outside {:,} of {:,} points".format(
            a.size, b.size, xyz.shape[0]),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Point Clipper", DESCRIPTIONS)
