

DESCRIPTIONS = {
    "mesh": (
        "Meshes to check, e.g. the tiles of Print Tiles.\n"
        "Breps and SubDs are meshed first (List Access)."),
    "repair": (
        "0 = check only (default)\n"
        "1 = quick fix: fill holes, unify normals, remove\n"
        "    degenerate faces, weld\n"
        "2 = ShrinkWrap: one new closed mesh around the\n"
        "    geometry (Rhino 8); fixes almost everything but\n"
        "    smooths sharp detail below 'edge'"),
    "edge": (
        "ShrinkWrap target edge length in model units\n"
        "(0 = automatic, 1/200 of the object size)."),
    "offset": (
        "ShrinkWrap offset in model units (default 0). Small\n"
        "positive values close narrow gaps."),
    "ok": "True for every mesh that is ready to print.",
    "result": "The meshes, repaired if 'repair' is 1 or 2.",
    "naked": "Open edges (holes) as curves.",
    "nonmanifold": (
        "Edges shared by more than two faces, as lines."),
    "volume": "Volume of every closed mesh (model units^3).",
    "info": "What was found per mesh.",
}
OUTPUT_NAMES = ["ok", "result", "naked", "nonmanifold", "volume",
                "info"]


def check(m):
    """-> (ok, lines of text, naked curves, non-manifold lines)."""
    notes = []
    naked = [pl.ToPolylineCurve() for pl in (m.GetNakedEdges()
                                              or [])]
    nm = []
    te = m.TopologyEdges
    for k in range(te.Count):
        if len(te.GetConnectedFaces(k)) > 2:
            nm.append(rg.LineCurve(te.EdgeLine(k)))
    closed = m.IsClosed
    notes.append("closed: {}".format("yes" if closed else
                                     "NO, {} open edge loop(s)"
                                     .format(len(naked))))
    if nm:
        notes.append("non-manifold edges: {}".format(len(nm)))
    deg = 0
    try:
        deg = int(m.Faces.GetZeroAreaFaces()[1].Length) \
            if hasattr(m.Faces, "GetZeroAreaFaces") else 0
    except Exception:
        deg = 0
    try:
        par = rg.MeshCheckParameters.Defaults()
        log = Rhino.FileIO.TextLog()
        m.Check(log, par)
        deg = max(deg, int(par.DegenerateFaceCount))
        si = int(par.SelfIntersectingPairsCount)
        if si:
            notes.append("self-intersecting face pairs: {}"
                         .format(si))
    except Exception:
        si = 0
    if deg:
        notes.append("degenerate faces: {}".format(deg))
    vol = None
    if closed:
        try:
            vol = m.Volume()
            if vol < 0:
                notes.append("normals point inwards (flip)")
        except Exception:
            pass
    ok = closed and not nm and not si and (vol is None or vol > 0)
    if ok:
        notes.append("ready to print")
    return ok, notes, naked, nm, vol


def quick_fix(m):
    m = m.DuplicateMesh()
    try:
        m.Faces.CullDegenerateFaces()
    except Exception:
        pass
    m.Vertices.CombineIdentical(True, True)
    m.Weld(math.pi)
    try:
        m.FillHoles()
    except Exception:
        pass
    m.UnifyNormals()
    if m.IsClosed:
        try:
            if m.Volume() < 0:
                m.Flip(True, True, True)
        except Exception:
            pass
    m.Normals.ComputeNormals()
    m.Compact()
    return m


def shrink(m, edge, offset):
    p = rg.ShrinkWrapParameters()
    bb = m.GetBoundingBox(True)
    if edge <= 0:
        edge = bb.Diagonal.Length / 200.0
    for name, val in (("TargetEdgeLength", edge),
                      ("Offset", offset),
                      ("FillHolesInInputObjects", True),
                      ("SmoothingIterations", 1),
                      ("PolygonOptimization", 0)):
        try:
            setattr(p, name, val)
        except Exception:
            pass
    res = m.ShrinkWrap(p)
    if res is None:
        raise ValueError("ShrinkWrap returned nothing")
    res.Normals.ComputeNormals()
    return res


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    items = resolve(raw_items("mesh"))
    meshes = []
    for g in items:
        ms = to_meshes(g, True)
        if ms:
            meshes.append(join_meshes(ms) if len(ms) > 1 else ms[0])
    if not meshes:
        remark("Connect meshes to 'mesh'.")
        out["info"] = "Connect meshes."
        return out
    rep = get_opt("repair", 0, int)
    edge = get_opt("edge", 0.0, float)
    offset = get_opt("offset", 0.0, float)
    oks, res, naked, nm, vols, lines = [], [], [], [], [], []
    for k, m in enumerate(meshes):
        if rep == 1:
            m = quick_fix(m)
        elif rep == 2:
            try:
                m = shrink(m, edge, offset)
            except Exception as e:
                warn("ShrinkWrap failed on mesh {}: {}".format(k, e))
        ok, notes, nk, nml, vol = check(m)
        oks.append(ok)
        res.append(m)
        naked += nk
        nm += nml
        vols.append(round(vol, 6) if vol is not None else None)
        lines.append("mesh {}: {}".format(k, "; ".join(notes)))
    out.update(ok=oks, result=res, naked=naked, nonmanifold=nm,
               volume=vols)
    head = "{} of {} mesh(es) ready to print{}".format(
        sum(oks), len(oks),
        ["", " after quick fix", " after ShrinkWrap"][
            rep if rep in (0, 1, 2) else 0])
    out["info"] = "\n".join([head] + lines)
    if not all(oks):
        warn(head)
    return out


safe_run(main, "Print Check", DESCRIPTIONS)
