

DESCRIPTIONS = dict(SEC_DESCRIPTIONS)
DESCRIPTIONS.update({
    "line": (
        "Line (or curve) along which the sections are spaced.\n"
        "The sections cut across it at right angles."),
    "n": "Number of sections (default 10).",
    "dist": (
        "Spacing between sections in model units (default:\n"
        "line length divided by n)."),
    "cuts": "The section lines in plan.",
})
OUTPUT_NAMES = ["section", "profile", "cloud",
                "cuts", "length", "zmin",
                "zmax", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    mesh = load_surface("terrain")
    lines = load_curves("line")
    if mesh is None or not lines:
        remark("Connect 'terrain' and a line to 'line'.")
        out["info"] = "Connect terrain and a line."
        return out
    c = lines[0]
    bb = mesh.GetBoundingBox(True)
    size = max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y)
    p0, p1 = c.PointAtStart, c.PointAtEnd
    d = np.array([p1.X - p0.X, p1.Y - p0.Y])
    Ld = float(np.hypot(*d))
    if Ld < 1e-9:
        error("The line has no length in plan.")
        return out
    d /= Ld
    nrm = np.array([-d[1], d[0]])
    n = max(1, get_opt("n", 10, int))
    dist = get_opt("dist", 0.0, float)
    if dist <= 0:
        dist = Ld / n
    half = math.hypot(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y)
    polys, cuts = [], []
    for k in range(n):
        stage(k, n, "section {} of {}".format(k + 1, n))
        o = np.array([p0.X, p0.Y]) + d * (dist * (k + 0.5)
                                          if dist * n <= Ld + 1e-9
                                          else dist * k)
        a, b = o - nrm * half, o + nrm * half
        polys.append(np.array([[a[0], a[1], 0], [b[0], b[1], 0]]))
        cuts.append(rg.LineCurve(rg.Point3d(a[0], a[1], 0),
                                 rg.Point3d(b[0], b[1], 0)))
    step = get_opt("step", 0.0, float)
    if step <= 0:
        step = half * 2 / 1000.0
    org = load_points("origin")
    ox = org[0].X if org else bb.Max.X + 0.1 * size
    oy = org[0].Y if org else bb.Max.Y
    gap = (bb.Max.Z - bb.Min.Z) * 1.5 + 0.05 * size
    sec, prof, L, z0, z1 = section_outputs(sampler(mesh), polys,
                                           step, ox, oy, gap)
    depth = get_opt("depth", 1.0 / m_per_unit(), float)
    slabs = slab_clouds(polys, depth, step)
    if slabs is not None:
        out["cloud"] = tree_of(slabs)
    out["section"] = tree_of(sec)
    out["profile"] = tree_of(prof)
    out["cuts"] = cuts
    out["length"] = L
    out["zmin"] = z0
    out["zmax"] = z1
    out["info"] = "{} sections, spacing {:.3g}".format(n, dist)
    return out


safe_run(main, "Sections", DESCRIPTIONS)
