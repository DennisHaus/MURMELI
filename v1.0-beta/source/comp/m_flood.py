

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update(SURF_DESCRIPTIONS)
COVER_TEXT = "\n".join("{} = {} ({:g} mm/h, n {:g})".format(
    k, n, f, r) for k, ((n, f), r) in enumerate(zip(COVERS,
                                                     ROUGHNESS)))
DESCRIPTIONS.update({
    "states": (
        "The water at six moments of the event, each as the\n"
        "terrain coloured by depth: for Space-Time Stack."),
    "state_times": "Time of every state in hours.",
    "film": (
        "For Export Video: the water depth every 5 minutes,\n"
        "blended smoothly in between."),
    "state_edges": (
        "The longest shoreline of every state (one curve\n"
        "per state): the 'edges' of Space-Time Stack."),
    "rain": (
        "Rain in mm (default 50, or 0 when 'inflow' is\n"
        "connected: a river alone)."),
    "inflow": (
        "Curve(s) across the river where it enters the site,\n"
        "e.g. a line over the channel at the upstream edge\n"
        "(List Access). The water of 'discharge' enters there\n"
        "for the whole simulated time."),
    "discharge": (
        "River flow in m3/s at every 'inflow' curve (one\n"
        "value for all, or one per curve; default 5 m3/s).\n"
        "Mean flow of a brook 0.1-1, a small river 5-50,\n"
        "a flood several times the mean. River Network\n"
        "gives the mean flow in the same order."),
    "field": (
        "Water depth and flow direction and speed over time,\n"
        "for Currents (streamlines of the water)."),
    "hours": "Duration of the rain in hours (default 1).",
    "storm": (
        "0 = even rain\n"
        "1 = thunderstorm, peak in the first third (default)"),
    "series": (
        "Own rain in mm per 5 minutes (List Access).\n"
        "Replaces rain, hours and storm."),
    "after": "Hours simulated after the rain (default 1).",
    "cover": ("Cover outside the zones (default 0), with\n"
              "infiltration and roughness:\n" + COVER_TEXT),
    "zones": "Closed curves with another cover (List Access).",
    "zone_cover": "Cover number for every zone (List Access).",
    "gauges": (
        "Points where depth and flow are recorded over time\n"
        "(List Access)."),
    "show": (
        "Time to show in hours from the start\n"
        "(default -1 = the deepest water of the whole event)."),
    "cell": (
        "Raster size in model units (0 = automatic, about\n"
        "20'000 cells). Smaller = finer but much slower."),
    "mesh": "Your terrain coloured by water depth at 'show'.",
    "water": "Outlines of water deeper than 2 cm at 'show'.",
    "depth_max": "Deepest water of the event in m.",
    "speed_max": "Fastest flow of the event in m/s.",
    "times": "Times of the stored pictures in hours.",
    "gauge": (
        "Per gauge point: 'hours depth flow' lines (depth in\n"
        "m, flow in m3/s), one branch per point."),
    "balance": (
        "Rain, infiltrated, flowed off and left on the site,\n"
        "in m3."),
    "legend": "Legend of the colours.",
})
OUTPUT_NAMES = ["mesh", "water", "depth_max", "speed_max", "times",
                "gauge", "balance", "states", "state_times",
                "state_edges", "film", "field", "legend", "info"]
N_STATES = 6         # states for the Space-Time Stack
FRAME_S = 300.0      # one picture every 5 minutes


def inflow_source(w):
    """Inflow per cell in m/s from 'inflow' curves and
    'discharge'. -> (array or None, total m3/s)"""
    crvs = load_curves("inflow")
    if not crvs:
        return None, 0.0
    qs = []
    for v in get_list("discharge"):
        try:
            qs.append(max(0.0, float(v)))
        except Exception:
            pass
    if not qs:
        qs = [5.0]
    g, ok, s = w["g"], w["ok"], w["s"]
    X, Y = np.meshgrid(g.xs, g.ys)
    xy = np.column_stack([X.ravel(), Y.ravel()])
    src = np.zeros(ok.shape)
    total = 0.0
    a2 = (g.cell * s) ** 2
    for k, c in enumerate(crvs):
        q = qs[k] if k < len(qs) else qs[-1]
        poly = curve_polyline(c, g.cell / 2.0)
        d, _ = seg_nearest(xy, poly)
        near = (d.reshape(ok.shape) <= g.cell * 0.75) & ok
        if not near.any():
            # the curve misses the raster: nearest wet cell
            d2 = np.where(ok, d.reshape(ok.shape), np.inf)
            near = d2 == d2.min()
        src[near] += q / (near.sum() * a2)
        total += q
    return src, total


def sim_key(w, rain_i, after_h, infil, rough, gauges, src=None):
    import hashlib
    hs = hashlib.md5()
    if src is not None:
        hs.update(np.asarray(src, float).tobytes())
    hs.update(np.nan_to_num(w["zz"]).tobytes())
    hs.update(np.asarray(rain_i, float).tobytes())
    hs.update(np.asarray([after_h, w["g"].cell]).tobytes())
    hs.update(infil.tobytes())
    hs.update(rough.tobytes())
    hs.update(str(gauges).encode())
    return "murmeli_flood_" + hs.hexdigest()


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    import scriptcontext as sc
    w = water_setup(route=False, max_cells=20000)
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok, s = w["g"], w["ok"], w["s"]
    step_h = FRAME_S / 3600.0
    series = []
    for v in get_list("series"):
        try:
            series.append(max(0.0, float(v)))
        except Exception:
            pass
    if series:
        rain = series
    else:
        dur = max(step_h, get_opt("hours", 1.0, float))
        src0 = load_curves("inflow")
        rain = design_storm(max(0.0, get_opt(
            "rain", 0.0 if src0 else 50.0, float)),
                            dur, step_h, get_opt("storm", 1, int))
    rain_i = [r / step_h for r in rain]            # mm/h
    after = max(0.0, get_opt("after", 1.0, float))
    t_end = (len(rain) * step_h + after) * 3600.0
    cov = get_opt("cover", 0, int)
    infil, nz = cover_param(w, [f for _, f in COVERS], cov)
    rough, _ = cover_param(w, ROUGHNESS, cov)
    gauges, gpts = [], []
    for p in load_points("gauges"):
        j, i = g.index_of(p.X, p.Y)
        if g.inside(j, i):
            gauges.append((j, i))
            gpts.append(p)
    src, q_in = inflow_source(w)
    key = sim_key(w, rain_i, after, infil, rough, gauges, src)
    res = sc.sticky.get(key)
    cached = res is not None
    if not cached:
        frames = list(np.arange(FRAME_S, t_end + 1e-6, FRAME_S))
        res = flood(w["zz"] * s, g.cell * s, rain_i, FRAME_S, t_end,
                    infil, rough, frames, gauges, source=src)
        for k_ in [k_ for k_ in list(sc.sticky.keys())
                   if str(k_).startswith("murmeli_flood_")]:
            sc.sticky.pop(k_, None)
        sc.sticky[key] = res
    if not res["balance"].get("complete", True):
        warn("Stopped at {:.2f} h (too many steps). Use a larger "
             "'cell' or a shorter time.".format(res["t"] / 3600.0))
    show = get_opt("show", -1.0, float)
    if show < 0 or not res["frames"]:
        h = res["hmax"]
        label = "maximum of the event"
    else:
        k = min(len(res["frames"]) - 1,
                max(0, int(round(show / step_h)) - 1))
        tk, h = res["frames"][k]
        label = "{:.2f} h".format(tk / 3600.0)
    top = max(0.05, float(np.percentile(res["hmax"][ok], 99.5)))

    def col(v):
        rgb = ramp(np.clip(v / top, 0, 1), PAL_WATER)
        rgb[v < 0.02] = GRAY
        return rgb
    out["mesh"] = colored_terrain(w, h, col)
    f = np.where(ok, h, np.nan)
    out["water"] = smooth_curves(w, f, 0.02, rounds=2, min_len=6)
    fr = res["frames"]
    if fr:
        pick = sorted(set(np.linspace(0, len(fr) - 1, min(
            N_STATES, len(fr))).round().astype(int).tolist()))
        sts, stt, ste = [], [], []
        for k_ in pick:
            tk, hk = fr[k_]
            sts.append(colored_terrain(w, hk, col))
            stt.append(round(tk / 3600.0, 3))
            cr = smooth_curves(w, np.where(ok, hk, np.nan), 0.02,
                               rounds=2, min_len=6)
            ste.append(max(cr, key=lambda c: c.GetLength())
                       if cr else None)
        out.update(states=sts, state_times=stt, state_edges=ste)
    if fr:
        out["film"] = film_publish({
            "name": "flood", "unit": "min", "t0": 0.0,
            "t1": fr[-1][0] / 60.0, "legend": None,
            "layers": [{
                "type": "grid", "x0": g.xs[0], "y0": g.ys[0],
                "cell": g.cell,
                "z": np.where(ok, w["zz"], np.nan).astype(
                    np.float32),
                "times": [0.0] + [t_ / 60.0 for t_, _ in fr],
                "values": [np.zeros_like(fr[0][1],
                                         dtype=np.float32)] +
                [np.where(ok, h_, 0).astype(np.float32)
                 for _, h_ in fr],
                "pal": PAL_WATER, "lo": 0.0, "hi": top,
                "cut": 0.02, "alpha": 0.92}]})
    vf = res.get("vframes") or []
    if fr and len(vf) == len(fr):
        pick = sorted(set(np.linspace(0, len(fr) - 1, min(
            60, len(fr))).round().astype(int).tolist()))
        out["field"] = field_publish({
            "name": "flood flow", "unit": "m/s", "kind": "flow",
            "x0": float(g.xs[0]), "y0": float(g.ys[0]),
            "cell": float(g.cell), "s": s,
            "z": np.where(ok, w["zz"], np.nan).astype(np.float32),
            "values": res["vmax"].astype(np.float32),
            "signed": False,
            "times": [fr[k_][0] / 3600.0 for k_ in pick],
            "h": [fr[k_][1].astype(np.float32) for k_ in pick],
            "vx": [vf[k_][0] for k_ in pick],
            "vy": [vf[k_][1] for k_ in pick]})
    out["depth_max"] = round(float(res["hmax"].max()), 3)
    out["speed_max"] = round(float(res["vmax"].max()), 2)
    out["times"] = [round(t_ / 3600.0, 3) for t_, _ in
                    res["frames"]]
    gl = []
    for ser in res["gauges"]:
        step = max(1, len(ser) // 400)
        gl.append(["{:.3f} {:.3f} {:.4f}".format(t_ / 3600.0, d_, q_)
                   for t_, d_, q_ in ser[::step]])
    out["gauge"] = tree_of(gl)
    b = res["balance"]
    out["balance"] = (["inflow {:.1f}".format(b.get("inflow", 0))]
                      if q_in else []) + [
                      "rain {:.1f}".format(b["rain"]),
                      "infiltrated {:.1f}".format(b["infiltrated"]),
                      "flowed off {:.1f}".format(b["outflow"]),
                      "on the site {:.1f}".format(b["stored"])]
    out["legend"] = legend_ramp("water depth", 0.0, top, "m",
                                PAL_WATER,
                                ["grey = dry or under 2 cm"])
    out["info"] = "\n".join([
        "rain {:.0f} mm in {:.2f} h, simulated {:.2f} h".format(
            sum(rain), len(rain) * step_h, t_end / 3600.0) + (
            ", river {:g} m3/s".format(q_in) if q_in else ""),
        "showing: {}".format(label),
        "deepest {:.2f} m, fastest {:.2f} m/s".format(
            out["depth_max"], out["speed_max"]),
        "rain {:,.0f} m3: infiltrated {:,.0f}, flowed off {:,.0f},"
        " left {:,.0f}".format(b["rain"], b["infiltrated"],
                               b["outflow"], b["stored"]),
        "raster {} x {}, cell {:.3f}; {}".format(
            g.nx, g.ny, g.cell, "from memory" if cached else
            "{:,} steps".format(res["steps"])),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Flood", DESCRIPTIONS)
