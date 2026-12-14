

DESCRIPTIONS = {
    "cloud": (
        "Point cloud(s) or points to clip (List Access,\n"
        "Type Hint GeometryBase)."),
    "clip": (
        "Clipping geometry (List Access, GeometryBase):\n"
        "closed mesh, closed Brep, box or SubD = solid,\n"
        "clipped in 3D (inside / outside the volume);\n"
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


def as_brep(g):
    """Boxes, extrusions and surfaces -> Brep (else g)."""
    if isinstance(g, (rg.Box, rg.BoundingBox)):
        return g.ToBrep()
    if isinstance(g, rg.Extrusion):
        return g.ToBrep()
    if isinstance(g, rg.Surface):
        return rg.Brep.CreateFromSurface(g)
    return g


def split_kinds(items):
    """-> closed curves, solids, open surfaces (meshes).

    A Brep is a solid when Rhino calls it closed (IsSolid);
    its render mesh comes in one piece per face and is never
    'closed' itself, so the test is made on the Brep. A mesh
    is welded first, so a closed STL counts as a solid."""
    curves, solids, opens, leaky = [], [], [], 0
    for g in items:
        if isinstance(g, rg.Curve):
            if g.IsClosed:
                curves.append(g)
            continue
        g = as_brep(g)
        if g is None:
            continue
        if isinstance(g, rg.Brep):
            ms = [m for m in to_meshes(g, False)
                  if m is not None and m.IsValid]
            if not ms:
                continue
            m = join_meshes(ms)
            if g.IsSolid:
                solids.append(m)
            else:
                opens.append(m)
                if g.Faces.Count > 1:
                    leaky += 1
            continue
        for m in to_meshes(g, False):
            if m is None or not m.IsValid:
                continue
            if not m.IsClosed:
                w = m.DuplicateMesh()
                try:
                    w.Vertices.CombineIdentical(True, True)
                    w.Compact()
                except Exception:
                    pass
                if w.IsClosed:
                    m = w
            (solids if m.IsClosed else opens).append(m)
    return curves, solids, opens, leaky


def classify(xyz, items):
    """-> boolean 'inside' mask and a description."""
    curves, solids, opens, leaky = split_kinds(items)
    ins = np.zeros(xyz.shape[0], dtype=bool)
    kinds = []
    if curves:
        size = max(np.ptp(xyz[:, 0]), np.ptp(xyz[:, 1]), 1e-6)
        for c in curves:
            poly = curve_polyline(c, size / 2000.0)
            near = bbox_near(xyz[:, :2], poly, 0.0)
            if near.any():
                ins[near] |= in_poly(xyz[near, :2], poly)
        kinds.append("{} outline(s), in plan".format(len(curves)))
    for m in solids:
        # one test per solid: overlapping solids stay inside
        V, T = mesh_tris(m)
        if T.shape[0] == 0:
            continue
        lo, hi = V.min(0), V.max(0)
        near = np.flatnonzero(
            np.all((xyz >= lo) & (xyz <= hi), axis=1) & ~ins)
        if near.size:
            ins[near] = TriIndex(V, T).inside_solid(xyz[near])
    if solids:
        kinds.append("{} solid(s), in 3D".format(len(solids)))
    if opens:
        V, T = mesh_tris(join_meshes(opens))
        b = TriIndex(V, T).below_surface(xyz)
        ins |= b == 1
        kinds.append("{} surface(s), below = inside".format(
            len(opens)))
    if leaky:
        warn("{} polysurface(s) are not closed and were used as "
             "surfaces (below = inside). Join or cap them to "
             "clip by volume.".format(leaky))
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
