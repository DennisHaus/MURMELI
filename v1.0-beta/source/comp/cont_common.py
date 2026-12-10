

CONT_DESCRIPTIONS = {
    "terrain": (
        "Terrain: mesh, Brep, surface or point cloud\n"
        "(List Access, GeometryBase)."),
    "step": "Height step between contours in model units.",
    "base": (
        "Height that every contour step counts from\n"
        "(default 0), e.g. 0.5 for lines at 0.5, 1.5, 2.5."),
    "major": "Every n-th contour is a major one (default 5).",
    "minor": "Minor contour lines.",
    "majors": "Major contour lines.",
    "heights": "Height of every contour (minor, then major).",
}


def contour_levels(mesh, step, base, major):
    """-> list of (height, is_major, [polyline points])."""
    bb = mesh.GetBoundingBox(True)
    k = int(math.ceil((bb.Min.Z - base) / step))
    out = []
    cut = rg.Intersect.Intersection.MeshPlane
    while base + k * step <= bb.Max.Z:
        z = base + k * step
        pl = rg.Plane(rg.Point3d(0, 0, z), rg.Vector3d.ZAxis)
        lines = [p for p in (cut(mesh, pl) or [])
                 if p is not None and p.Count > 1]
        out.append((z, major > 0 and k % major == 0, lines))
        k += 1
    return out


def contour_main(refine):
    out = dict.fromkeys(OUTPUT_NAMES)
    mesh = load_surface("terrain")
    if mesh is None:
        remark("Connect a terrain to 'terrain'.")
        out["info"] = "Connect a terrain."
        return out
    bb = mesh.GetBoundingBox(True)
    step = get_opt("step", 0.0, float)
    if step <= 0:
        step = max((bb.Max.Z - bb.Min.Z) / 20.0, 1e-6)
        remark("No 'step' given, using {:.3g}.".format(step))
    n_lv = (bb.Max.Z - bb.Min.Z) / step
    if n_lv > 2000:
        error("'step' gives {:.0f} contours. Use a larger "
              "step.".format(n_lv))
        return out
    base = get_opt("base", 0.0, float)
    major = get_opt("major", 5, int)
    smooth = get_opt("smooth", 0.0, float) if refine else 0.0
    simp = get_opt("simplify", 0.0, float) if refine else 0.0
    minor, majors, hmin, hmaj = [], [], [], []
    for z, is_major, lines in contour_levels(mesh, step, base,
                                             major):
        crvs = [rg.PolylineCurve(p) for p in lines]
        if refine:
            j = rg.Curve.JoinCurves(crvs, tol() * 10)
            crvs = list(j) if j else crvs
            crvs = [refine_curve(c, smooth, simp) for c in crvs]
        for c in crvs:
            if c is None:
                continue
            (majors if is_major else minor).append(c)
            (hmaj if is_major else hmin).append(round(z, 6))
    out["minor"] = minor
    out["majors"] = majors
    out["heights"] = hmin + hmaj
    out["info"] = "{} minor, {} major contours, step {:g}".format(
        len(minor), len(majors), step)
    return out


def refine_curve(c, smooth, simp):
    pl = None
    ok, pl = c.TryGetPolyline()
    if not ok:
        return c
    pts = list(pl)
    closed = c.IsClosed
    if smooth > 0 and len(pts) > 4:
        p = rg.Polyline(pts)
        for _ in range(int(max(1, min(20, smooth)))):
            p.Smooth(0.5)
        pts = list(p)
        if closed:
            pts[-1] = pts[0]
    if simp > 0:
        p = rg.Polyline(pts)
        p.ReduceSegments(simp)
        pts = list(p)
    if smooth > 0 and len(pts) > 3:
        if closed:
            crv = rg.Curve.CreateInterpolatedCurve(
                pts[:-1], 3, rg.CurveKnotStyle.ChordPeriodic)
        else:
            crv = rg.Curve.CreateInterpolatedCurve(pts, 3)
        if crv is not None:
            return crv
    return rg.PolylineCurve(pts)
