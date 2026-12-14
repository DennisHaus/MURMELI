

DESCRIPTIONS = dict(SEC_DESCRIPTIONS)
DESCRIPTIONS["crv"] = (
    "Section line(s) or curve(s) in plan; their height does\n"
    "not matter (List Access).")
OUTPUT_NAMES = ["section", "profile", "cloud", "band", "film",
                "length", "zmin", "zmax", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    items = resolve(raw_items("terrain"))
    crvs = load_curves("crv")
    if not items or not crvs:
        remark("Connect 'terrain' and one or more curves to 'crv'.")
        out["info"] = "Connect terrain and curves."
        return out
    groups = split_states(items)
    fs = state_samplers(groups)
    if not fs:
        error("'terrain' holds no mesh, Brep or point cloud.")
        return out
    V = np.vstack([f.V for f in fs])
    lo, hi = V.min(0), V.max(0)
    size = float(max(hi[:2] - lo[:2]))
    polys = [curve_polyline(c, size / 2000.0) for c in crvs]
    step = get_opt("step", 0.0, float)
    if step <= 0:
        step = max(sum(np.hypot(*np.diff(p[:, :2], axis=0).T).sum()
                       for p in polys) / len(polys) / 1000.0, 1e-6)
    org = load_points("origin")
    ox = org[0].X if org else hi[0] + 0.1 * size
    oy = org[0].Y if org else lo[1]
    gap = (hi[2] - lo[2]) * 1.5 + 0.05 * size
    times, date0 = parse_times(get_list("times"), len(fs))
    res = state_sections(fs, polys, step, ox, oy, gap, times,
                         date0)
    out["band"] = tree_of(res["band"])
    if len(fs) > 1:
        out["section"] = tree_of(res["section"])
        out["profile"] = tree_of(res["profile"])
        out["film"] = res["film"]
        for k in ("length", "zmin", "zmax"):
            out[k] = res[k]
        out["info"] = ("{} states x {} cut(s), step {:.3g}\n"
                       "one branch per cut, one item per state"
                       ).format(len(fs), len(polys), step)
        summary("{} states".format(len(fs)))
        return out
    sec, prof, L, z0, z1 = section_outputs(fs[0], polys, step,
                                           ox, oy, gap)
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
