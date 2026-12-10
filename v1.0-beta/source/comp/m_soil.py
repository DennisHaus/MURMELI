

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update(SURF_DESCRIPTIONS)
COVER_TEXT = "\n".join("{} = {} ({:g} mm/h)".format(k, n, f)
                       for k, (n, f) in enumerate(COVERS))
DESCRIPTIONS.update({
    "rain": "Rain in mm (default 50). 1 mm = 1 litre per m2.",
    "hours": "Duration of the rain in hours (default 2).",
    "storm": (
        "0 = even rain\n"
        "1 = thunderstorm: strong peak in the first third\n"
        "    (default)"),
    "series": (
        "Own rain in mm per time step (List Access), e.g.\n"
        "from a measured event. Replaces rain, hours, storm."),
    "step": "Time step in minutes (default 10).",
    "after": (
        "Hours simulated after the rain, while the ground\n"
        "drains (default 24)."),
    "depth": (
        "Soil depth in m (default 0.6). The soil stores\n"
        "about 15 % of its volume (150 mm per m)."),
    "state": (
        "Soil before the rain:\n"
        "0 = dry (summer, after a dry spell)\n"
        "1 = normal (default)\n"
        "2 = wet (after days of rain, snow melt)"),
    "cover": ("Cover outside the zones (default 0):\n"
              + COVER_TEXT),
    "zones": "Closed curves with another cover (List Access).",
    "zone_cover": "Cover number for every zone (List Access).",
    "show": (
        "Time to show on the terrain, in hours from the\n"
        "start (default: end of the rain)."),
    "mesh": (
        "Your terrain coloured by soil water at 'show':\n"
        "sand = dry, green = moist, blue = saturated,\n"
        "orange = water runs off the surface."),
    "wet_zones": "Outlines of the saturated ground at 'show'.",
    "times": "Time of every step in hours.",
    "saturated": "Saturated share of the site per step in %.",
    "runoff": "Surface runoff per step in m3.",
    "total": "Total surface runoff in m3.",
    "coeff": (
        "Runoff coefficient of this event (runoff / rain).\n"
        "Connect it to 'coeff' of Water Accumulation."),
    "legend": "Legend of the colours.",
})
OUTPUT_NAMES = ["mesh", "wet_zones", "times", "saturated",
                "runoff", "total", "coeff", "legend", "info"]
POROSITY = 0.15       # storage per m of soil (fraction)
M_DECAY = 25.0        # mm, how fast storage drops with the index


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup()
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok = w["g"], w["ok"]
    cm = g.cell * w["s"]
    dt_h = max(1.0, get_opt("step", 10.0, float)) / 60.0
    series = []
    for v in get_list("series"):
        try:
            series.append(max(0.0, float(v)))
        except Exception:
            pass
    if series:
        rain = series
    else:
        rain = design_storm(max(0.0, get_opt("rain", 50.0, float)),
                            max(dt_h, get_opt("hours", 2.0, float)),
                            dt_h, get_opt("storm", 1, int))
    n_rain = len(rain)
    after = max(0.0, get_opt("after", 24.0, float))
    rain = rain + [0.0] * int(round(after / dt_h))
    smax = max(1.0, get_opt("depth", 0.6, float) * 1000.0 * POROSITY)
    state = min(max(get_opt("state", 1, int), 0), 2)
    d0 = smax * [0.7, 0.4, 0.1][state]
    table = [f for _, f in COVERS]
    infil, nz = cover_param(w, table, get_opt("cover", 0, int))
    tb = tan_slope(w["zz"], g.cell)
    twi = wetness_index(w["acc"].reshape(w["zz"].shape), cm, tb)
    for b in w["basins"]:
        twi[b["mask"]] = float(np.nanmax(twi))
    twi[~ok] = np.nan
    lam = float(np.nanmean(twi))
    tw = np.where(ok, twi, lam)
    res = soil_water(tw, infil, rain, dt_h, smax, M_DECAY, d0)
    area = float(ok.sum()) * w["cell_m2"]
    times = [round((k + 1) * dt_h, 3) for k in range(len(rain))]
    sat_pct = [round(100.0 * float(r[0][ok].mean()), 1) for r in res]
    run_m3 = [round(float(r[1][ok].sum()) / 1000.0 * w["cell_m2"], 2)
              for r in res]
    total = sum(run_m3)
    rain_m3 = sum(rain) / 1000.0 * area
    show = get_opt("show", -1.0, float)
    k = n_rain - 1 if show < 0 else \
        min(len(res) - 1, max(0, int(round(show / dt_h)) - 1))
    sat, run, dm_after = res[k]
    dm_before = res[k - 1][2] if k > 0 else d0
    d = np.clip(dm_before + M_DECAY * (lam - tw), 0.0, smax)
    moist = 1.0 - d / smax                     # 0 dry .. 1 full
    rate = run / dt_h                          # mm/h runoff
    val = np.where(rate > 0.5, 2.0, moist)
    val[~ok] = 0.0

    def col(v):
        rgb = ramp(np.clip(v, 0, 1), [(0.0, (232, 214, 170)),
                                      (0.5, (170, 200, 120)),
                                      (0.85, (90, 160, 150)),
                                      (1.0, (40, 90, 170))])
        rgb[v > 1.5] = (235, 140, 50)
        return rgb
    out["mesh"] = colored_terrain(w, val, col)
    f = ndimage.gaussian_filter(sat.astype(float), 1.0)
    f[~ok] = np.nan
    out["wet_zones"] = smooth_curves(w, f, 0.5, rounds=2, min_len=6)
    out.update(times=times, saturated=sat_pct, runoff=run_m3,
               total=round(total, 2),
               coeff=round(total / max(rain_m3, 1e-9), 3))
    out["legend"] = legend_classes("soil water", [
        ((232, 214, 170), "dry"), ((170, 200, 120), "moist"),
        ((90, 160, 150), "wet"), ((40, 90, 170), "saturated"),
        ((235, 140, 50), "water running off")])
    out["info"] = "\n".join([
        "rain {:.0f} mm in {:.1f} h, then {:.0f} h".format(
            sum(rain), n_rain * dt_h, after),
        "soil {:.0f} mm storage, {} at the start".format(
            smax, ["dry", "normal", "wet"][state]),
        "runoff {:,.1f} m3 of {:,.1f} m3 rain (coeff {:.2f})"
        .format(total, rain_m3, out["coeff"]),
        "saturated: max {:.0f} % at {:.1f} h, {:.0f} % at the end"
        .format(max(sat_pct), times[int(np.argmax(sat_pct))],
                sat_pct[-1]),
        "showing {:.1f} h; {} cover zone(s)".format(times[k], nz),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
    ])
    return out


safe_run(main, "Soil Water", DESCRIPTIONS)
