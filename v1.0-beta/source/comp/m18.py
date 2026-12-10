

DESCRIPTIONS = dict(SEC_DESCRIPTIONS)
DESCRIPTIONS["crv"] = (
    "Section line(s) or curve(s) in plan; their height does\n"
    "not matter (List Access).")
OUTPUT_NAMES = ["section", "profile", "cloud",
                "length", "zmin", "zmax",
                "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    mesh = load_surface("terrain")
    crvs = load_curves("crv")
    if mesh is None or not crvs:
        remark("Connect 'terrain' and one or more curves to 'crv'.")
        out["info"] = "Connect terrain and curves."
        return out
    bb = mesh.GetBoundingBox(True)
    size = max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y)
    polys = [curve_polyline(c, size / 2000.0) for c in crvs]
    step = get_opt("step", 0.0, float)
    if step <= 0:
        step = max(sum(np.hypot(*np.diff(p[:, :2], axis=0).T).sum()
                       for p in polys) / len(polys) / 1000.0, 1e-6)
    org = load_points("origin")
    ox = org[0].X if org else bb.Max.X + 0.1 * size
    oy = org[0].Y if org else bb.Min.Y
    gap = (bb.Max.Z - bb.Min.Z) * 1.5 + 0.05 * size
    sec, prof, L, z0, z1 = section_outputs(sampler(mesh), polys,
                                           step, ox, oy, gap)
    depth = get_opt("depth", 1.0 / m_per_unit(), float)
    slabs = slab_clouds(polys, depth, step)
    if slabs is not None:
        out["cloud"] = tree_of(slabs)
    out["section"] = tree_of(sec)
    out["profile"] = tree_of(prof)
    out["length"] = L
    out["zmin"] = z0
    out["zmax"] = z1
    out["info"] = "{} section(s), step {:.3g}".format(len(polys),
                                                       step)
    return out


safe_run(main, "Section", DESCRIPTIONS)
