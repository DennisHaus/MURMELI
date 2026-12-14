import csv
import io
import datetime

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update({
    "compare": (
        "Second terrain on the same site, e.g. the design\n"
        "(optional). It runs through the same days."),
    "station": (
        "MeteoSwiss station abbreviation: SMA Zuerich-\n"
        "Fluntern, BER Bern, BAS Basel, GVE Geneve, LUG\n"
        "Lugano, CHU Chur, DAV Davos, SIO Sion, THU Thusis,\n"
        "GLA Glarus ... (automatic, precipitation and\n"
        "manual stations). Needs internet."),
    "start": "First day, YYYY-MM-DD (default: one year back).",
    "end": "Last day, YYYY-MM-DD (default: the latest data).",
    "table": (
        "Path of a CSV file with a date column and a daily\n"
        "precipitation column (; , or tab), e.g. exported\n"
        "from the Klimakalender."),
    "rain": "Daily rain in mm as a list (optional).",
    "pet": (
        "Potential evaporation in mm/day at midsummer\n"
        "(default 3.5); it follows the season down to about\n"
        "a tenth in winter."),
    "storage": (
        "Water the soil can hold before it is saturated, mm\n"
        "(default 120; sand ~60, loam ~150, peat ~300)."),
    "decay": (
        "TOPMODEL m in mm (default 25): small = the soil\n"
        "drains fast and dries out between rains."),
    "mesh": (
        "Your terrain coloured by the share of days it was\n"
        "saturated: paper = never, indigo = always."),
    "difference": (
        "'compare' minus 'terrain' in days saturated:\n"
        "indigo = wetter with the project, ochre = drier."),
    "days": "Days with data in the period.",
    "saturated": "Saturated share of the site, day by day (%).",
    "runoff": "Surface runoff of the site, day by day (mm).",
    "dates": "The days (YYYY-MM-DD).",
    "states": (
        "One mesh per period: share of the days of that week,\n"
        "month or year the ground was saturated (weeks up to\n"
        "90 days, months up to 5 years, then years)."),
    "state_dates": "Period of every state (e.g. 2026-03).",
    "states_compare": "The same periods for 'compare'.",
    "film": (
        "Daily wetness of the terrain for Export Video:\n"
        "the saturated ground grows and shrinks with the\n"
        "rain; the video shows the date."),
    "film_compare": "The same film for 'compare'.",
    "legend": (
        "Colour ramp with labels for the plan:\n"
        "share of days saturated, 0 to 100 %."),
})
OUTPUT_NAMES = ["mesh", "difference", "states", "state_dates",
                "states_compare", "film", "film_compare", "days",
                "saturated", "runoff", "dates", "legend", "info"]
MAX_FRAMES = 180
PAL_DAYS = [(0.0, (238, 232, 214)), (0.15, (190, 208, 212)),
            (0.45, (118, 152, 178)), (0.75, (44, 80, 126)),
            (1.0, (24, 32, 66))]
PAL_DIFF = [(0.0, (196, 140, 60)), (0.5, (241, 236, 222)),
            (1.0, (31, 45, 82))]
COLLS = ("ch.meteoschweiz.ogd-smn", "ch.meteoschweiz.ogd-smn-precip",
         "ch.meteoschweiz.ogd-nime")
STAC = "https://data.geo.admin.ch/api/stac/v1/collections/"


def http_text(url):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent":
                                               "MURMELI"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def parse_date(t):
    t = t.strip().strip('"')
    for f in ("%d.%m.%Y %H:%M", "%d.%m.%Y", "%Y-%m-%d",
              "%Y-%m-%d %H:%M", "%Y%m%d", "%Y-%m-%dT%H:%M:%S",
              "%d/%m/%Y"):
        n = len(datetime.datetime(2000, 1, 1).strftime(f))
        try:
            return datetime.datetime.strptime(t[:n], f).date()
        except Exception:
            pass
    return None


def parse_series(text, prefer=("rre150d0", "rka150d0", "rhs150d0")):
    """CSV text -> {date: mm}. Finds the date column and the
    precipitation column by their names."""
    first = text.split("\n", 1)[0]
    sep = max((";", ",", "\t"), key=first.count)
    rows = list(csv.reader(io.StringIO(text), delimiter=sep))
    if len(rows) < 2:
        return {}
    head = [h.strip().lower() for h in rows[0]]
    keys = ("date", "datum", "time", "zeit", "tag")
    dc = next((k for k, h in enumerate(head)
               if any(w in h for w in keys)), 0)
    pc = next((k for k, h in enumerate(head) for p in prefer
               if h.startswith(p)), None)
    if pc is None:
        pc = next((k for k, h in enumerate(head) if any(
            w in h for w in ("prec", "nieder", "rain", "regen",
                             "rre", "rka", "mm"))), None)
    if pc is None:
        pc = 1 if len(head) > 1 else None
    if pc is None:
        return {}
    out = {}
    for r in rows[1:]:
        if len(r) <= max(dc, pc):
            continue
        d = parse_date(r[dc])
        try:
            v = float(r[pc].replace(",", ".")) if r[pc].strip() \
                not in ("", "-") else None
        except Exception:
            v = None
        if d is not None and v is not None and v >= 0:
            out[d] = v
    return out


def station_series(sta):
    """Daily precipitation of a MeteoSwiss station (open data,
    STAC API): historical and recent files joined."""
    import json
    sta = sta.strip().lower()
    errs = []
    for coll in COLLS:
        try:
            item = json.loads(http_text(STAC + coll + "/items/" +
                                        sta))
        except Exception as e:
            errs.append(coll.split(".")[-1])
            continue
        hrefs = [a["href"] for k, a in item.get("assets",
                                                {}).items()
                 if "_d_historical" in k or "_d_recent" in k]
        series = {}
        for h in sorted(hrefs):
            try:
                series.update(parse_series(http_text(h)))
            except Exception:
                pass
        if series:
            return series, coll.split(".")[-1]
    raise ValueError("station '{}' not found ({})".format(
        sta.upper(), ", ".join(errs)))


def pet_of(d, summer):
    """Seasonal potential evaporation, mm/day."""
    doy = d.timetuple().tm_yday
    return summer * max(0.08, 0.5 - 0.5 * math.cos(
        2 * math.pi * (doy - 15) / 365.0)) ** 1.2


def period_of(d, n_days):
    if n_days <= 90:
        y, w_, _ = d.isocalendar()
        return "{}-W{:02d}".format(y, w_)
    if n_days <= 5 * 366:
        return "{}-{:02d}".format(d.year, d.month)
    return str(d.year)


def run_balance(twi, ok, days, rain, pet_s, smax, m):
    """TOPMODEL, daily. -> share of days saturated per cell,
    saturated share and runoff per day, states per period,
    frames of daily wetness."""
    lam = float(np.nanmean(twi[ok]))
    tv = twi[ok]
    D = 0.5 * smax                  # mean saturation deficit
    q0 = 8.0                        # drainage at saturation, mm/d
    sat_days = np.zeros(tv.size)
    shares, runs = [], []
    per, per_lab, cur, cur_n, cur_lab = [], [], None, 0, None
    every = max(1, int(math.ceil(len(days) / float(MAX_FRAMES))))
    frames = []
    for k, (d, p) in enumerate(zip(days, rain)):
        if k % 50 == 0:
            stage(k, len(days), "day {} of {}".format(k + 1,
                                                    len(days)))
        Di = D + m * (lam - tv)
        sat = Di <= 0
        f = float(sat.mean())
        rs = p * f
        inf = p - rs
        et = pet_of(d, pet_s) * min(1.0, max(0.15, 1.0 - D / smax))
        qb = q0 * math.exp(-D / m)
        D = min(smax, max(0.0, D + et + qb - inf))
        Di = D + m * (lam - tv)
        sat = Di <= 0
        sat_days += sat
        shares.append(round(100.0 * float(sat.mean()), 2))
        runs.append(round(rs, 2))
        lab = period_of(d, len(days))
        if lab != cur_lab:
            if cur is not None:
                per.append(cur / cur_n)
                per_lab.append(cur_lab)
            cur, cur_n, cur_lab = np.zeros(tv.size), 0, lab
        cur += sat
        cur_n += 1
        if k % every == 0 or k == len(days) - 1:
            # wetness 1 = saturated, 0 = deficit of 2 m or more
            frames.append((k, np.clip(1.0 - Di / (2.0 * m), 0, 1)
                           .astype(np.float32)))
    if cur is not None:
        per.append(cur / cur_n)
        per_lab.append(cur_lab)
    out = np.full(twi.shape, np.nan)
    out[ok] = sat_days / max(len(days), 1)
    return out, shares, runs, (per, per_lab, frames)


def full(ok, v):
    a = np.full(ok.shape, np.nan)
    a[ok] = v
    return a


def make_states(w, per):
    return [colored_terrain_rgb(w, ramp(np.clip(np.nan_to_num(
        full(w["ok"], v)), 0, 1), PAL_DAYS).astype(float))
        for v in per]


def make_film(w, frames, days, name):
    g, ok = w["g"], w["ok"]
    return film_publish({
        "name": name, "unit": "days", "t0": 0.0,
        "t1": float(len(days) - 1), "legend": None,
        "date0": days[0].isoformat(),
        "layers": [{
            "type": "grid", "x0": g.xs[0], "y0": g.ys[0],
            "cell": g.cell, "times": [float(k) for k, _ in frames],
            "z": np.where(ok, w["zz"], np.nan).astype(np.float32),
            "values": [np.where(ok, np.nan_to_num(full(ok, v)), 0)
                       .astype(np.float32) for _, v in frames],
            "pal": PAL_DAYS, "lo": 0.0, "hi": 1.0, "cut": 0.2,
            "alpha": 0.9}]})


def twi_of(w):
    g, s = w["g"], w["s"]
    cm = g.cell * s
    tb = np.maximum(tan_slope(w["zz"], g.cell), 0.005)
    twi = wetness_index(w["acc"].reshape(w["zz"].shape), cm, tb)
    for b in w["basins"]:
        twi[b["mask"]] = np.nanpercentile(twi[w["ok"]], 99)
    twi[~w["ok"]] = np.nan
    return twi


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup()
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok = w["g"], w["ok"]
    # ---- the rain
    series, src = {}, ""
    rl = [float(v) for v in get_list("rain")
          if v is not None and str(v).strip() != ""]
    path = str(globals().get("table") or "").strip().strip('"')
    sta = str(globals().get("station") or "").strip()
    if rl:
        base = datetime.date(2000, 1, 1)
        series = {base + datetime.timedelta(k): v
                  for k, v in enumerate(rl)}
        src = "list of {} days".format(len(rl))
    elif path:
        if not os.path.isfile(path):
            error("CSV not found: {}".format(path))
            return out
        with open(path, encoding="utf-8", errors="replace") as fh:
            series = parse_series(fh.read())
        src = os.path.basename(path)
    elif sta:
        import scriptcontext as sc
        key = "murmeli_rain_" + sta.lower()
        series = sc.sticky.get(key) or {}
        if not series:
            try:
                series, coll = station_series(sta)
            except Exception as e:
                error("MeteoSwiss data not loaded: {}".format(e))
                return out
            sc.sticky[key] = series
        src = "MeteoSwiss {}".format(sta.upper())
    else:
        remark("Give 'station', 'table' or 'rain'.")
        out["info"] = "No rain data."
        return out
    if not series:
        error("No daily precipitation found in the data.")
        return out
    alld = sorted(series)
    d1 = parse_date(str(globals().get("end") or "")) or alld[-1]
    d0 = parse_date(str(globals().get("start") or "")) or \
        (d1 - datetime.timedelta(364) if not rl else alld[0])
    days = [d for d in alld if d0 <= d <= d1]
    if len(days) < 2:
        error("No data between {} and {} ({} to {} available)."
              .format(d0, d1, alld[0], alld[-1]))
        return out
    rain = [series[d] for d in days]
    pet_s = max(0.0, get_opt("pet", 3.5, float))
    smax = max(5.0, get_opt("storage", 120.0, float))
    m = max(1.0, get_opt("decay", 25.0, float))
    twi = twi_of(w)
    F, shares, runs, (per, plab, frames) = run_balance(
        twi, ok, days, rain, pet_s, smax, m)
    hide_once(["states", "states_compare"])
    out["states"] = make_states(w, per)
    out["state_dates"] = plab
    out["film"] = make_film(w, frames, days, "wetness")
    out["mesh"] = colored_terrain_rgb(w, ramp(np.clip(
        np.nan_to_num(F), 0, 1), PAL_DAYS).astype(float))
    lines = []
    w2 = water_setup(name="compare", grid=g)
    if w2 is not None:
        F2, sh2, rn2, (per2, _, fr2) = run_balance(
            twi_of(w2), w2["ok"], days, rain, pet_s, smax, m)
        out["states_compare"] = make_states(w2, per2)
        out["film_compare"] = make_film(w2, fr2, days,
                                        "wetness compare")
        dF = np.nan_to_num(F2) - np.nan_to_num(F)
        lim = max(float(np.nanpercentile(np.abs(dF), 99)), 0.02)
        out["difference"] = colored_terrain_rgb(
            w2, ramp(np.clip(0.5 + dF / (2 * lim), 0, 1),
                     PAL_DIFF).astype(float))
        lines.append("compare: saturated on average {:.1f} % "
                     "of the days (terrain {:.1f} %)".format(
                         float(np.mean(sh2)),
                         float(np.mean(shares))))
    out["days"] = len(days)
    out["saturated"] = shares
    out["runoff"] = runs
    out["dates"] = [d.isoformat() for d in days]
    out["legend"] = legend_ramp(
        "saturated, share of the days", 0.0, 100.0, "%",
        PAL_DAYS, ["{} to {}, {}".format(days[0], days[-1], src)])
    tot = sum(rain)
    out["info"] = "\n".join([
        "{}: {} days, {} to {}, rain {:,.0f} mm".format(
            src, len(days), days[0], days[-1], tot),
        "saturated share: mean {:.1f} %, max {:.1f} %".format(
            float(np.mean(shares)), float(np.max(shares))),
        "surface runoff {:,.0f} mm of {:,.0f} mm".format(
            sum(runs), tot),
    ] + lines + [
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Wetness over Time", DESCRIPTIONS)
