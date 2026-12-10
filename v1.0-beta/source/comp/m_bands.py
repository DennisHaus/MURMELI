

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update({
    "model": (
        "0 = ponds: depressions filled with the runoff\n"
        "    (fast)\n"
        "1 = flood: shallow water flowing over the terrain\n"
        "    (slow, about a minute per run)"),
    "runs": "Number of runs (default 12 for ponds, 6 for flood).",
    "rain_min": "Rain of the lightest run in mm (default 10).",
    "rain_max": "Rain of the heaviest run in mm (default 120).",
    "wet_min": (
        "Share of the rain that runs off on dry ground\n"
        "(default 0.3)."),
    "wet_max": "Same on wet ground (default 1.0).",
    "depth": "Water from this depth counts as wet, in m (0.02).",
    "mesh": (
        "Your terrain coloured by how often it is wet: pale\n"
        "= once, indigo = in every run."),
    "ever": "Outer envelope: wet in at least one run.",
    "always": "Inner envelope: wet in every run.",
    "bands": (
        "Lines where 25, 50 and 75 % of the runs are wet\n"
        "(tree, one branch per share)."),
    "share": (
        "Area in m2 that is wet in at least 1, 25, 50, 75\n"
        "and 100 % of the runs."),
    "legend": "Legend of the colours, for the Legend component.",
})
OUTPUT_NAMES = ["mesh", "ever", "always", "bands", "share",
                "legend", "info"]
PAL_FREQ = [(0.0, (190, 208, 212)), (0.35, (118, 152, 178)),
            (0.7, (44, 80, 126)), (1.0, (24, 32, 66))]
PAPER = (236, 230, 212)


def pond_depth(w, rain, coeff, lab, area_of):
    """Depth raster of the filled ponds for one rain."""
    zz, s = w["zz"], w["s"]
    basins = w["basins"]
    nb = len(basins)
    inflow = {b["id"]: area_of.get(b["id"], 0.0) * rain / 1000.0
              * coeff for b in basins}
    flat = w["basin_lab"].ravel()
    dm = np.zeros(zz.shape)
    for b in basins:
        vin = inflow[b["id"]]
        stored = min(vin, b["vol"])
        over = vin - stored
        cells = np.flatnonzero(b["mask"].ravel())
        ex = basin_exit(w["recv"], flat, b["id"], cells)
        dest = int(lab[ex]) if ex >= 0 else 0
        if 0 < dest <= nb and dest != b["id"]:
            inflow[dest] += over
        lev = fill_basin(zz, b["mask"], w["cell_m2"], s, stored,
                         b["level"])
        wet = ~np.isnan(lev)
        dm[wet] = (lev[wet] - zz[wet]) * s
    return dm


def run_set(n, rmin, rmax, wmin, wmax):
    """Rain and wetness of every run: rain evenly from light to
    heavy, wetness shuffled so all pairs occur."""
    rng = np.random.default_rng(11)
    rains = np.linspace(rmin, rmax, n)
    wets = np.linspace(wmin, wmax, n)[rng.permutation(n)]
    return list(zip(rains.tolist(), wets.tolist()))


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    model = 1 if get_opt("model", 0, int) == 1 else 0
    w = water_setup(route=(model == 0),
                    max_cells=1000000 if model == 0 else 8000)
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok, s = w["g"], w["ok"], w["s"]
    n = max(2, get_opt("runs", 12 if model == 0 else 6, int))
    if model == 1 and n > 12:
        warn("Flood with {} runs takes long; consider fewer."
             .format(n))
    rmin = max(0.1, get_opt("rain_min", 10.0, float))
    rmax = max(rmin, get_opt("rain_max", 120.0, float))
    wmin = min(1.0, max(0.0, get_opt("wet_min", 0.3, float)))
    wmax = min(1.0, max(wmin, get_opt("wet_max", 1.0, float)))
    thr = max(1e-4, get_opt("depth", 0.02, float))
    runs = run_set(n, rmin, rmax, wmin, wmax)
    count = np.zeros(w["zz"].shape)
    if model == 0:
        nb = len(w["basins"])
        lab = catchment_labels(w["recv"], w["order"],
                               w["basin_lab"], nb)
        labs, cnt = np.unique(lab[ok.ravel()], return_counts=True)
        area_of = dict(zip(labs.tolist(),
                           (cnt * w["cell_m2"]).tolist()))
        for rain, wet in runs:
            count += pond_depth(w, rain, wet, lab, area_of) >= thr
    else:
        step = 300.0
        for rain, wet in runs:
            r_ = design_storm(rain, 1.0, step / 3600.0, 1)
            ri = [x / (step / 3600.0) for x in r_]
            infil = np.full(w["zz"].shape, 20.0 * (1.0 - wet) + 0.5)
            res = flood(w["zz"] * s, g.cell * s, ri, step,
                        len(ri) * step + 1800.0, infil,
                        np.full(w["zz"].shape, 0.05), [])
            count += res["hmax"] >= thr
    F = count / float(n)
    F[~ok] = np.nan

    def col(v):
        rgb = ramp(np.clip((v - 0.5 / n) / (1 - 0.5 / n), 0, 1),
                   PAL_FREQ).astype(float)
        rgb[v < 0.5 / n] = PAPER
        return rgb
    rgbg = col(np.nan_to_num(F))
    out["mesh"] = colored_terrain_rgb(w, rgbg)
    out["ever"] = smooth_curves(w, F, 0.5 / n, rounds=2, min_len=4)
    out["always"] = smooth_curves(w, F, 1.0 - 0.5 / n, rounds=2,
                                  min_len=4)
    out["bands"] = tree_of([smooth_curves(w, F, q, rounds=2,
                                          min_len=4)
                            for q in (0.25, 0.5, 0.75)])
    a = w["cell_m2"]
    sh = [round(float((F[ok] >= q - 1e-9).sum()) * a, 1)
          for q in (1.0 / n, 0.25, 0.5, 0.75, 1.0)]
    out["share"] = sh
    out["legend"] = legend_ramp(
        "wet in ... of {} runs".format(n), 1.0 / n * 100, 100.0,
        "%", PAL_FREQ, ["rain {:g}-{:g} mm, runoff {:g}-{:g}"
                        .format(rmin, rmax, wmin, wmax)])
    out["info"] = "\n".join([
        "{} runs ({}), rain {:g}-{:g} mm".format(
            n, "ponds" if model == 0 else "flood", rmin, rmax),
        "ever wet {:,.0f} m2, always wet {:,.0f} m2".format(
            sh[0], sh[4]),
        "half of the runs or more: {:,.0f} m2".format(sh[2]),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Bands", DESCRIPTIONS)
