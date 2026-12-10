

DESCRIPTIONS = {
    "mesh": (
        "Terrain to clip: meshes or Breps (List Access,\n"
        "Type Hint GeometryBase)."),
    "clip": (
        "Outline: closed curve(s), or a box, Brep or mesh\n"
        "whose outline in plan is used. Any shape, also\n"
        "rotated or concave (List Access)."),
    "base": (
        "Height of the flat bottom in model units. Empty:\n"
        "bottom of a box/solid clip, otherwise the lowest\n"
        "point minus 'thick'."),
    "thick": (
        "Material below the lowest terrain point when\n"
        "'base' is empty (default 5 % of the size)."),
    "solid": "True = close to a solid with walls and bottom.",
    "clipped": (
        "Clipped terrain, closed to a solid if 'solid' is\n"
        "True (ready for STL export)."),
    "surface": "Clipped terrain surface only (open).",
    "outside": "The part of the terrain outside the outline.",
    "volume": "Volume of the solid in m3.",
}
OUTPUT_NAMES = ["clipped", "surface", "outside", "volume", "info"]


def outlines(items, size):
    """Closed polylines in plan (numpy) and an optional base z."""
    polys, zlo = [], None
    for g in items:
        if isinstance(g, rg.Curve):
            if g.IsClosed:
                p = curve_polyline(g, size / 1000.0)
                p[:, 2] = 0.0
                polys.append(p)
            continue
        for m in to_meshes(g, False):
            try:
                outs = m.GetOutlines(rg.Plane.WorldXY)
            except Exception:
                outs = None
            for pl in outs or []:
                p = np.array([[q.X, q.Y, 0.0] for q in pl])
                if np.linalg.norm(p[0] - p[-1]) > 1e-9:
                    p = np.vstack([p, p[:1]])
                polys.append(p)
            bb = m.GetBoundingBox(True)
            zlo = bb.Min.Z if zlo is None else min(zlo, bb.Min.Z)
    return polys, zlo


def wall_mesh(polys, z0, z1):
    """Vertical ribbon along every outline, as splitter."""
    m = rg.Mesh()
    for p in polys:
        k0 = m.Vertices.Count
        for q in p[:-1]:
            m.Vertices.Add(q[0], q[1], z0)
            m.Vertices.Add(q[0], q[1], z1)
        n = p.shape[0] - 1
        for i in range(n):
            a = k0 + 2 * i
            b = k0 + 2 * ((i + 1) % n)
            m.Faces.AddFace(a, b, b + 1, a + 1)
    m.Normals.ComputeNormals()
    return m


def inside_any(xy, polys):
    res = np.zeros(xy.shape[0], dtype=bool)
    for p in polys:
        res ^= in_poly(xy, p)  # even-odd: holes stay holes
    return res


def piece_inside(m, polys):
    V, T = mesh_tris(m)
    if T.shape[0] == 0:
        return False
    cen = (V[T[:, 0]] + V[T[:, 1]] + V[T[:, 2]]) / 3.0
    return inside_any(cen[:, :2], polys).mean() > 0.5


def close_solid(surf, zb):
    """Walls from the naked edges down to zb, and a bottom that
    is a flat copy of the surface itself, so concave outlines
    and holes close exactly."""
    m = surf.DuplicateMesh()
    m.Vertices.CombineIdentical(True, True)
    m.Faces.CullDegenerateFaces()
    m.UnifyNormals()
    bottom = m.DuplicateMesh()
    for i in range(bottom.Vertices.Count):
        v = bottom.Vertices[i]
        bottom.Vertices.SetVertex(i, v.X, v.Y, zb)
    bottom.Flip(True, True, True)
    loops = m.GetNakedEdges() or []
    walls = rg.Mesh()
    for pl in loops:
        pts = [(q.X, q.Y, q.Z) for q in pl]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            k = walls.Vertices.Count
            walls.Vertices.Add(a[0], a[1], a[2])
            walls.Vertices.Add(b[0], b[1], b[2])
            walls.Vertices.Add(b[0], b[1], zb)
            walls.Vertices.Add(a[0], a[1], zb)
            walls.Faces.AddFace(k, k + 1, k + 2, k + 3)
    m.Append(walls)
    m.Append(bottom)
    m.Vertices.CombineIdentical(True, True)
    m.Faces.CullDegenerateFaces()
    m.Vertices.CullUnused()
    m.UnifyNormals()
    m.Normals.ComputeNormals()
    if m.IsClosed and m.Volume() < 0:
        m.Flip(True, True, True)
    return m


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    terrain = load_mesh("mesh", True)
    items = resolve(raw_items("clip"))
    if terrain is None:
        remark("Connect a terrain mesh to 'mesh'.")
        out["info"] = "Connect a mesh."
        return out
    tb = terrain.GetBoundingBox(True)
    size = max(tb.Max.X - tb.Min.X, tb.Max.Y - tb.Min.Y, 1e-6)
    polys, zclip = outlines(items, size)
    if not polys:
        remark("Connect a closed curve, box, Brep or mesh to "
               "'clip'.")
        out["info"] = "Connect an outline."
        return out

    dz = tb.Max.Z - tb.Min.Z + size
    splitter = wall_mesh(polys, tb.Min.Z - dz, tb.Max.Z + dz)
    try:
        pieces = terrain.Split(splitter)
    except Exception:
        pieces = None
    if not pieces:
        pieces = [terrain]
    V, T = mesh_tris(terrain)
    cen = (V[T[:, 0]] + V[T[:, 1]] + V[T[:, 2]]) / 3.0
    frac = inside_any(cen[:, :2], polys).mean()
    if frac == 0:
        warn("The terrain does not overlap the outline.")
        out["outside"] = terrain
        out["info"] = "No overlap."
        return out
    ins, outs = rg.Mesh(), rg.Mesh()
    for p in pieces:
        (ins if piece_inside(p, polys) else outs).Append(p)
    if len(pieces) == 1 and frac < 1.0:
        warn("The mesh could not be split exactly at the outline; "
             "whole faces were kept instead. Check that the mesh "
             "is valid.")
        keep = inside_any(cen[:, :2], polys)
        ins = build_mesh(V, np.column_stack([T[keep], T[keep, 2]]))
        outs = build_mesh(V, np.column_stack([T[~keep],
                                              T[~keep, 2]]))
        ins.Vertices.CullUnused()
        outs.Vertices.CullUnused()
    ins.Vertices.CombineIdentical(True, True)
    ins.Normals.ComputeNormals()
    out["surface"] = ins
    out["outside"] = outs if outs.Faces.Count else None

    lines = ["outline: {} loop(s), {} piece(s) after split".format(
        len(polys), len(pieces))]
    if get_opt("solid", True, bool):
        ib = ins.GetBoundingBox(True)
        base = get_opt("base", None, float)
        if base is None:
            if zclip is not None and zclip < ib.Min.Z:
                base = zclip
            else:
                th = get_opt("thick", 0.05 * size, float)
                base = ib.Min.Z - max(th, tol())
        if base >= ib.Min.Z:
            warn("'base' is above the lowest terrain point; "
                 "the solid will be invalid there.")
        solid = close_solid(ins, base)
        out["clipped"] = solid
        if solid.IsClosed:
            vol = solid.Volume() * m_per_unit() ** 3
            out["volume"] = round(vol, 4)
            lines.append("solid: closed, {:,.3f} m3, base "
                         "{:.3f}".format(vol, base))
        else:
            warn("The solid is not fully closed. Check the "
                 "terrain for holes or overlapping faces.")
            lines.append("solid: NOT closed")
    else:
        out["clipped"] = ins
    lines.append("time: {:.1f} s".format(time.time() - T0))
    out["info"] = "\n".join(lines)
    return out


safe_run(main, "Mesh Clipper", DESCRIPTIONS)
