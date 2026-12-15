

DESCRIPTIONS = {
    "states": (
        "Terrain of every phase in order, first = today\n"
        "(meshes, Breps or clouds; List Access). E.g. results\n"
        "of the design tools, one per phase."),
    "times": (
        "Year (or date) of every phase, e.g. 2027, 2030,\n"
        "2040 (default 0, 1, 2 ...)."),
    "at": (
        "Moments to output, in the units of 'times' (List\n"
        "Access; default: the phases). In between, the\n"
        "terrain is blended in a straight line."),
    "cell": (
        "Raster size in model units (0 = automatic, about\n"
        "300 cells on the longer side)."),
    "phases": (
        "Terrain at every 'at' moment, coloured by the change\n"
        "since today: red cut, blue fill. For Section,\n"
        "Space-Time Stack, Hachures 'states'."),
    "at_times": "The moment of every output terrain.",
    "cut": "Earth cut from one phase to the next, in m3.",
    "fill": "Earth filled from one phase to the next, in m3.",
    "net": "Fill minus cut per phase, in m3 (+ = brought in).",
    "changes": (
        "Outline of the area that changes from one phase to\n"
        "the next (one branch per step)."),
    "film": (
        "For Export Video: cut and fill growing over the\n"
        "years."),
    "legend": "Legend of the colours.",
}
OUTPUT_NAMES = ["phases", "at_times", "cut", "fill", "net",
                "changes", "film", "legend", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    items = resolve(raw_items("states"))
    surfs = []
    for gm in items:
        m = surface_of([gm], quiet=True)
        if m is not None:
            surfs.append(m)
    if len(surfs) < 2:
        remark("Connect two or more terrains to 'states': today "
               "and the phases of the design.")
        out["info"] = "Connect phases."
        return out
    tl, date0 = parse_times(get_list("times"), len(surfs))
    order = np.argsort(tl, kind="stable")
    surfs = [surfs[k] for k in order]
    tl = [tl[k] for k in order]
    tris = [mesh_tris(m) for m in surfs]
    V = np.vstack([v for v, _ in tris])
    lo, hi = V[:, :2].min(0), V[:, :2].max(0)
    cell = get_opt("cell", 0.0, float)
    if cell <= 0:
        cell = float(max(hi - lo)) / 300.0
    g = WGrid(lo, hi, cell, 400000)
    Z = []
    for k, (v, t) in enumerate(tris):
        stage(k, len(tris), "phase {} of {}".format(k + 1,
                                                    len(tris)))
        Z.append(raster_heights(v, t, g.xs[0], g.ys[0], g.cell,
                                g.nx, g.ny))
    Z = np.array(Z)
    # gaps: keep the phase before (or after, for today)
    for k in range(1, len(Z)):
        Z[k] = np.where(np.isnan(Z[k]), Z[k - 1], Z[k])
    for k in range(len(Z) - 2, -1, -1):
        Z[k] = np.where(np.isnan(Z[k]), Z[k + 1], Z[k])
    ok = ~np.isnan(Z[0])
    s = m_per_unit()
    a = (g.cell * s) ** 2
    cut, fill, net, changes = [], [], [], []
    tol = max(1e-3 / s, float(np.nanstd(Z[0])) * 1e-4)
    w0 = {"g": g, "ok": ok}
    for k in range(len(Z) - 1):
        d = np.nan_to_num(Z[k + 1] - Z[k]) * s
        c_ = max(0.0, float(-d[d < 0].sum()) * a)
        f_ = max(0.0, float(d[d > 0].sum()) * a)
        cut.append(round(c_, 2))
        fill.append(round(f_, 2))
        net.append(round(f_ - c_, 2))
        wk = dict(w0, zz=Z[k + 1], idx=TriIndex(*tris[k + 1]))
        F = ndimage.gaussian_filter(
            (np.abs(d) > tol * s).astype(float), 0.8)
        F[~ok] = np.nan
        changes.append(smooth_curves(wk, F, 0.5, rounds=2,
                                     min_len=4))
    at = []
    for v in get_list("at"):
        try:
            at.append(float(v))
        except Exception:
            pass
    if not at:
        at = list(tl)
    tl_a = np.asarray(tl, float)
    top = max(float(np.nanmax(np.abs(Z - Z[0]))), 1e-9)
    meshes = []
    for t in at:
        if t <= tl_a[0]:
            zt = Z[0]
        elif t >= tl_a[-1]:
            zt = Z[-1]
        else:
            k = int(np.searchsorted(tl_a, t, "right") - 1)
            f = (t - tl_a[k]) / max(tl_a[k + 1] - tl_a[k], 1e-12)
            zt = (1 - f) * Z[k] + f * Z[k + 1]
        rgb = cf_rgb(zt - Z[0], top)
        meshes.append(grid_mesh(g, np.where(ok, zt, np.nan), rgb))
    out["phases"] = meshes
    out["at_times"] = at
    out["cut"], out["fill"], out["net"] = cut, fill, net
    out["changes"] = tree_of(changes)
    wf = {"g": g, "ok": ok, "zz": Z[0]}
    out["film"] = grid_film(
        wf, "phases", "days" if date0 else "", tl,
        [Z[k] - Z[0] for k in range(len(Z))], PAL_CF, -top, top,
        top * 0.02, date0=date0)
    out["legend"] = legend_ramp("change since today", -top * s,
                                top * s, "m", PAL_CF,
                                ["red = cut, blue = fill"])
    summary("{} phases".format(len(Z)))
    lines = ["{} phases, {:g} to {:g}".format(len(Z), tl[0], tl[-1])]
    for k in range(len(cut)):
        lines.append("phase {} -> {}: cut {:,.0f} m3, fill {:,.0f}"
                     " m3, net {:+,.0f} m3".format(
                         k, k + 1, cut[k], fill[k], net[k]))
    lines.append("raster {} x {}, cell {:.3f}".format(g.nx, g.ny,
                                                       g.cell))
    out["info"] = "\n".join(lines)
    return out


safe_run(main, "Phases", DESCRIPTIONS)
