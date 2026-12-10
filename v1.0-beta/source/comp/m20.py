import re
# ======================================================= tooltips

DESCRIPTIONS = {
    "terrain": (
        "Terrain to analyse: meshes, Breps, surfaces, SubDs,\n"
        "blocks or IDs. Several pieces allowed.\n"
        "Settings: List Access, Type Hint GeometryBase."),
    "obstacles": (
        "Optional buildings, walls or tree volumes that cast\n"
        "shadows in the sun analysis.\n"
        "Settings: List Access, Type Hint GeometryBase."),
    "cell": (
        "Raster size in model units (0 = automatic, about\n"
        "200 cells on the longer side). Smaller = finer,\n"
        "but slower."),
    "mode": (
        "Colors shown on the mesh:\n"
        "0 = elevation   1 = slope (default)   2 = aspect\n"
        "3 = hillshade   4 = sun hours   5 = irradiation\n"
        "6 = multidirectional hillshade (four lights)\n"
        "7 = Swiss relief (Imhof: light, haze, warm/cool)\n"
        "8 = sky view (soft light from the open sky)"),
    "north": (
        "Direction of north in degrees, counterclockwise\n"
        "from +Y (default 0 = +Y is north)."),
    "sun": (
        "True = compute sunshine duration and irradiation\n"
        "(turned on automatically for mode 4 and 5)."),
    "place": (
        "Place for the sun: a city name (Zuerich, Bern,\n"
        "Basel, Geneve, Lugano, Chur, Sion, Davos, Muenchen,\n"
        "Wien, Tokyo, Kyoto ... see 'info' for all), or\n"
        "\"lat, lon\" in degrees. Default Zuerich."),
    "date_from": (
        "Start date: \"MM-DD\" (e.g. \"06-21\") or \"DD.MM\"\n"
        "(e.g. \"21.06\"). Default: summer solstice."),
    "date_to": (
        "End date (same format). Empty = single day.\n"
        "Long periods are sampled with up to 12 days."),
    "step": "Time step of the sun calculation in minutes.",
    "contour": "Contour interval in model units (0 = off).",
    "arrows": (
        "Spacing of the downhill arrows in model units\n"
        "(0 = automatic, about 30 across; -1 = off)."),
    "arrow_crv": (
        "Downhill arrows on the terrain: shaft and head,\n"
        "longer where the slope is steeper."),
    "mesh": "Analysis mesh, colored by the selected mode.",
    "values": "Values of the displayed mode, one per point.",
    "points": "Raster points on the terrain (match the lists).",
    "slope": "Slope angle in degrees per point.",
    "slope_pct": "Slope in percent per point (45 deg = 100 %).",
    "aspect": (
        "Slope orientation in compass degrees per point\n"
        "(0 = north, 90 = east, 180 = south, 270 = west,\n"
        "-1 = flat)."),
    "sun_hours": (
        "Average direct sunshine hours per day, including\n"
        "terrain and obstacle shadows."),
    "irradiation": (
        "Clear-sky solar irradiation over the whole period\n"
        "in kWh/m2 (estimate, no clouds)."),
    "sun_vecs": "Sun direction vectors used (towards the sun).",
    "contours": "Contour lines of the terrain.",
    "legend": "Legend and statistics of the displayed mode.",
    "info": "Summary of the analysis.",
}

OUTPUT_NAMES = ["mesh", "values", "points", "slope", "slope_pct",
           "aspect", "sun_hours", "irradiation", "sun_vecs",
           "contours", "arrow_crv", "legend", "info"]

# name: (latitude, longitude, UTC offset of standard time)
PLACES = {
    "Zuerich": (47.377, 8.540, 1),
    "Bern": (46.948, 7.447, 1),
    "Basel": (47.560, 7.588, 1),
    "Geneve": (46.204, 6.143, 1),
    "Lausanne": (46.520, 6.633, 1),
    "Luzern": (47.050, 8.309, 1),
    "Lugano": (46.004, 8.951, 1),
    "Locarno": (46.171, 8.799, 1),
    "St. Gallen": (47.424, 9.377, 1),
    "Chur": (46.850, 9.532, 1),
    "Sion": (46.233, 7.360, 1),
    "Davos": (46.802, 9.836, 1),
    "Zermatt": (46.020, 7.749, 1),
    "Andermatt": (46.636, 8.594, 1),
    "Neuchatel": (46.990, 6.930, 1),
    "Fribourg": (46.806, 7.162, 1),
    "Winterthur": (47.500, 8.724, 1),
    "Thun": (46.758, 7.628, 1),
    "Interlaken": (46.686, 7.863, 1),
    "Glarus": (47.040, 9.068, 1),
    "Schaffhausen": (47.697, 8.635, 1),
    "Aarau": (47.392, 8.044, 1),
    "Kandersteg": (46.495, 7.674, 1),
    "Thusis": (46.697, 9.440, 1),
    "Blatten": (46.420, 7.820, 1),
    "Schaenis": (47.159, 9.046, 1),
    "Samedan": (46.534, 9.872, 1),
    "Brig": (46.316, 7.988, 1),
    "Muenchen": (48.137, 11.576, 1),
    "Wien": (48.208, 16.373, 1),
    "Innsbruck": (47.269, 11.404, 1),
    "Bregenz": (47.503, 9.747, 1),
    "Salzburg": (47.809, 13.055, 1),
    "Stuttgart": (48.776, 9.183, 1),
    "Freiburg": (47.999, 7.842, 1),
    "Berlin": (52.520, 13.405, 1),
    "Hamburg": (53.551, 9.994, 1),
    "Milano": (45.464, 9.190, 1),
    "Como": (45.808, 9.085, 1),
    "Torino": (45.070, 7.687, 1),
    "Roma": (41.903, 12.496, 1),
    "Venezia": (45.441, 12.316, 1),
    "Paris": (48.857, 2.352, 1),
    "Lyon": (45.764, 4.836, 1),
    "Strasbourg": (48.573, 7.752, 1),
    "Amsterdam": (52.370, 4.895, 1),
    "Kopenhagen": (55.676, 12.568, 1),
    "Oslo": (59.914, 10.752, 1),
    "Stockholm": (59.329, 18.069, 1),
    "Barcelona": (41.385, 2.173, 1),
    "Madrid": (40.417, -3.704, 1),
    "London": (51.507, -0.128, 0),
    "Lisboa": (38.722, -9.139, 0),
    "Athina": (37.984, 23.728, 2),
    "Tokyo": (35.676, 139.650, 9),
    "Kyoto": (35.012, 135.768, 9),
    "Osaka": (34.694, 135.502, 9),
    "Sapporo": (43.062, 141.354, 9),
    "Kanazawa": (36.561, 136.656, 9),
    "Fukuoka": (33.590, 130.402, 9),
    "Naoshima": (34.460, 133.996, 9),
    "Seoul": (37.567, 126.978, 9),
    "Shanghai": (31.230, 121.474, 8),
    "Hong Kong": (22.319, 114.169, 8),
    "Singapore": (1.352, 103.820, 8),
    "Sydney": (-33.869, 151.209, 10),
    "New York": (40.713, -74.006, -5),
    "Los Angeles": (34.052, -118.244, -8),
    "Mexico City": (19.433, -99.133, -6),
    "Sao Paulo": (-23.551, -46.633, -3),
}


def plain(t):
    t = str(t).strip().lower()
    for a, b in (("ü", "ue"), ("ö", "oe"), ("ä", "ae"), ("é", "e"),
                 ("è", "e"), ("â", "a"), ("ã", "a"), ("ç", "c"),
                 ("ß", "ss")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]", "", t)


def find_place(txt):
    """-> (name, lat, lon, tz) or None."""
    txt = str(txt or "").strip() or "Zuerich"
    m = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*[,; ]\s*"
                 r"(-?\d+(?:\.\d+)?)\s*$", txt)
    if m:
        la, lo = float(m.group(1)), float(m.group(2))
        return ("{:.3f}, {:.3f}".format(la, lo), la, lo,
                round(lo / 15.0))
    key = plain(txt)
    alias = {"zurich": "zuerich", "geneva": "geneve",
             "genf": "geneve", "munich": "muenchen",
             "munchen": "muenchen", "vienna": "wien",
             "lucerne": "luzern", "milan": "milano",
             "rome": "roma", "copenhagen": "kopenhagen",
             "lisbon": "lisboa", "athens": "athina",
             "venice": "venezia", "turin": "torino",
             "sion": "sion", "sitten": "sion"}
    key = alias.get(key, key)
    for name, (la, lo, tz) in PLACES.items():
        if plain(name) == key:
            return (name, la, lo, tz)
    for name, (la, lo, tz) in PLACES.items():
        if plain(name).startswith(key) and key:
            return (name, la, lo, tz)
    return None


CUM_DAYS = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273,
            304, 334]


# ============================================================ sun

def parse_date(s, default):
    """'MM-DD', 'DD.MM', 'MM/DD' or day number -> day of year."""
    if s is None:
        return default
    s = str(s).strip()
    if not s:
        return default
    try:
        if "." in s:
            parts = [p for p in s.split(".") if p]
            d, m = int(parts[0]), int(parts[1])
        elif "-" in s or "/" in s:
            parts = s.replace("/", "-").split("-")
            m, d = int(parts[-2]), int(parts[-1])
        else:
            return max(1, min(365, int(float(s))))
        m = max(1, min(12, m))
        return max(1, min(365, CUM_DAYS[m - 1] + d))
    except Exception:
        return default


def sun_position(doy, hour, lat, lon, tz):
    """Solar altitude and azimuth in degrees (NOAA)."""
    g = 2 * math.pi / 365.0 * (doy - 1 + (hour - 12) / 24.0)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g)
                    - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g)
                    - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g)
           + 0.070257 * math.sin(g)
           - 0.006758 * math.cos(2 * g)
           + 0.000907 * math.sin(2 * g)
           - 0.002697 * math.cos(3 * g)
           + 0.00148 * math.sin(3 * g))
    tst = hour * 60.0 + eqt + 4.0 * lon - 60.0 * tz
    ha = math.radians(tst / 4.0 - 180.0)
    la = math.radians(lat)
    cz = (math.sin(la) * math.sin(dec)
          + math.cos(la) * math.cos(dec) * math.cos(ha))
    cz = max(-1.0, min(1.0, cz))
    alt = 90.0 - math.degrees(math.acos(cz))
    az = math.degrees(math.atan2(
        math.sin(ha),
        math.cos(ha) * math.sin(la)
        - math.tan(dec) * math.cos(la))) + 180.0
    return alt, az % 360.0


def clear_sky_dni(alt):
    """Direct normal irradiance (W/m2), Meinel clear-sky."""
    zen = 90.0 - alt
    am = 1.0 / (math.cos(math.radians(zen))
                + 0.50572 * (96.07995 - zen) ** -1.6364)
    return 1361.0 * 0.7 ** (am ** 0.678)


def shifted(a, oj, oi):
    """a shifted so that out[j, i] = a[j + oj, i + oi]."""
    ny, nx = a.shape
    out = np.full(a.shape, np.nan)
    if abs(oj) >= ny or abs(oi) >= nx:
        return out
    dj0, dj1 = max(0, -oj), min(ny, ny - oj)
    di0, di1 = max(0, -oi), min(nx, nx - oi)
    out[dj0:dj1, di0:di1] = a[dj0 + oj:dj1 + oj,
                              di0 + oi:di1 + oi]
    return out


def shadow_mask(base, H, cell, sx, sy, sz, hrange):
    """Cells shaded by higher terrain/obstacles towards the sun."""
    hyp = math.hypot(sx, sy)
    shade = np.zeros(base.shape, dtype=bool)
    if hyp < 1e-9 or hrange <= 0:
        return shade
    ux, uy = sx / hyp, sy / hyp
    tan_alt = sz / hyp
    ny, nx = base.shape
    d = 1.0
    last = None
    with np.errstate(invalid="ignore"):
        while d * cell * tan_alt <= hrange and d < nx + ny:
            oj = int(round(uy * d))
            oi = int(round(ux * d))
            if (oj, oi) != last:
                last = (oj, oi)
                hs = shifted(H, oj, oi)
                rise = math.hypot(oj, oi) * cell * tan_alt
                shade |= hs > base + rise + 1e-6
            d = d + 1.0 if d < 64 else d * 1.03
    return shade


def date_days(d_from, d_to):
    if d_to >= d_from:
        return list(range(d_from, d_to + 1))
    return list(range(d_from, 366)) + list(range(1, d_to + 1))


def sun_analysis(zz, H, g, slope, dzdx, dzdy, o):
    """-> hours/day, period kWh/m2, vectors, days, samples."""
    days = date_days(o["d_from"], o["d_to"])
    k = max(1, int(math.ceil(len(days) / 12.0)))
    samples = days[::k]
    dt = o["step"] / 60.0
    nrm = np.sqrt(dzdx ** 2 + dzdy ** 2 + 1.0)
    nxv, nyv, nzv = -dzdx / nrm, -dzdy / nrm, 1.0 / nrm
    sky = (1.0 + np.cos(np.radians(slope))) / 2.0
    hrange = float(np.nanmax(H) - np.nanmin(zz))
    hours = np.zeros(zz.shape)
    irr = np.zeros(zz.shape)
    vecs = []
    for doy in samples:
        t = dt / 2.0
        while t < 24.0:
            alt, az = sun_position(doy, t, o["lat"], o["lon"],
                                   o["tz"])
            if alt > 0.5:
                maz = math.radians(az - o["north"])
                ca = math.cos(math.radians(alt))
                sx = math.sin(maz) * ca
                sy = math.cos(maz) * ca
                sz = math.sin(math.radians(alt))
                vecs.append(rg.Vector3d(sx, sy, sz))
                with np.errstate(invalid="ignore"):
                    cosi = nxv * sx + nyv * sy + nzv * sz
                    shade = shadow_mask(zz, H, g.cell, sx, sy,
                                        sz, hrange)
                    lit = (cosi > 0) & ~shade
                dni = clear_sky_dni(alt)
                dhi = 0.15 * dni * sz
                hours += lit * dt
                beam = dni * np.clip(np.nan_to_num(cosi), 0, None)
                irr += (beam * lit + dhi * sky) * dt
            t += dt
    n = len(samples)
    hours /= n
    total = irr / n / 1000.0 * len(days)
    nan = np.isnan(zz)
    hours[nan] = np.nan
    total[nan] = np.nan
    return hours, total, vecs, len(days), n


# =========================================================== main

def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t_mesh = load_surface("terrain")
    if t_mesh is None:
        remark("Connect your topography to 'terrain'.")
        out["info"] = "Connect a terrain."
        return out

    mode = get_opt("mode", 1, int)
    north = get_opt("north", 0.0, float)
    do_sun = get_opt("sun", False, bool) or mode in (4, 5)
    g = Grid(t_mesh.GetBoundingBox(True),
             get_opt("cell", 0.0, float))
    if g.raised:
        warn("'cell' raised to {:.3f} to keep the raster "
             "manageable.".format(g.cell))
    zz = g.sample(t_mesh)
    ok = ~np.isnan(zz)
    if ok.sum() < 9:
        error("The terrain could not be sampled from above.")
        return out

    slope, aspect, dzdx, dzdy = slope_aspect(zz, g.cell, north)
    slope_pct = np.tan(np.radians(slope)) * 100.0

    # hillshade, light from compass NW at 45 deg
    maz = math.radians(315.0 - north)
    lx = math.sin(maz) * math.cos(math.radians(45))
    ly = math.cos(maz) * math.cos(math.radians(45))
    lz = math.sin(math.radians(45))
    nrm = np.sqrt(dzdx ** 2 + dzdy ** 2 + 1.0)
    shade = np.clip((-dzdx * lx - dzdy * ly + lz) / nrm, 0, 1)

    hours = irr = None
    info_sun = "sun: off (set 'sun' to True)"
    if do_sun:
        H = zz.copy()
        obst = load_mesh("obstacles")
        if obst is not None:
            oz = g.sample(obst)
            H = np.fmax(H, oz)
        d_from = parse_date(globals().get("date_from"), 172)
        d_to = parse_date(globals().get("date_to"), d_from)
        pl_ = find_place(globals().get("place"))
        if pl_ is None:
            warn("Place '{}' not found; Zuerich is used. Places: "
                 "{}".format(globals().get("place"),
                             ", ".join(PLACES)))
            pl_ = ("Zuerich",) + PLACES["Zuerich"]
        o = {"lat": pl_[1], "lon": pl_[2], "tz": pl_[3],
             "north": north, "d_from": d_from, "d_to": d_to,
             "step": max(5, get_opt("step", 30, int))}
        hours, irr, vecs, ndays, nsamp = sun_analysis(
            zz, H, g, slope, dzdx, dzdy, o)
        out["sun_hours"] = values_list(hours, ok, 2)
        out["irradiation"] = values_list(irr, ok, 1)
        out["sun_vecs"] = vecs
        info_sun = ("sun at {}: {} day(s), {} sampled, {} "
                    "positions, obstacles: {}".format(
                        pl_[0], ndays, nsamp, len(vecs),
                        "yes" if obst is not None else "no"))

    # display
    if mode == 1:
        vals = slope
        t, lo, hi = norm01(slope, 0.0, 45.0)
        rgb = ramp(t, PAL_SLOPE)
        leg = legend_ramp("slope", 0.0, 45.0, "deg", PAL_SLOPE, [
            "steepest {:.1f} deg, 45 deg and more in indigo".format(
                float(np.nanmax(slope)))])
    elif mode == 2:
        vals = aspect
        h = np.where(aspect >= 0, aspect / 360.0, 0.0)
        rgb = ramp(h, PAL_ASPECT)
        rgb[aspect < 0] = (226, 220, 204)
        leg = legend_classes("aspect", [
            (ramp(np.array([k / 8.0]), PAL_ASPECT)[0], n)
            for k, n in enumerate(["N", "NE", "E", "SE", "S", "SW",
                                   "W", "NW"])] +
            [((226, 220, 204), "flat")])
    elif mode == 3:
        vals = shade
        rgb = ramp(shade, PAL_SHADE)
        leg = legend_ramp("hillshade", 0.0, 1.0, "", PAL_SHADE,
                          ["light from the north-west at 45 deg"])
    elif mode == 6:
        vals = multidirectional(dzdx, dzdy, aspect, north)
        rgb = ramp(vals, PAL_SHADE)
        leg = legend_ramp("multidirectional hillshade", 0.0, 1.0,
                          "", PAL_SHADE,
                          ["light from W, NW, N and SW at 30 deg, "
                           "weighted by aspect (USGS)"])
    elif mode == 7:
        rgb, vals = swiss_relief(zz, dzdx, dzdy, aspect, g.cell,
                                 north)
        leg = legend_ramp("Swiss relief shading", 0.0, 1.0, "",
                          PAL_SWISS, ["after Imhof: north-west "
                                      "light, aerial perspective"])
    elif mode == 8:
        vals = sky_view(zz, g.cell)
        v_ = vals[~np.isnan(vals)]
        lo_, hi_ = (np.percentile(v_, 2), np.percentile(v_, 99.5)) \
            if v_.size else (0.6, 1.0)
        t = np.clip((vals - lo_) / max(hi_ - lo_, 1e-6), 0, 1)
        rgb = ramp(np.nan_to_num(t, nan=1.0), PAL_SKY)
        leg = legend_ramp("sky view factor", lo_, hi_, "",
                          PAL_SKY, ["share of the open sky seen "
                                    "from each point"])
    elif mode == 4 and hours is not None:
        vals = hours
        t, lo, hi = norm01(hours)
        rgb = ramp(t, PAL_SUN)
        leg = legend_ramp("sun hours per day", lo, hi, "h",
                          PAL_SUN)
    elif mode == 5 and irr is not None:
        vals = irr
        t, lo, hi = norm01(irr)
        rgb = ramp(t, PAL_HEAT)
        leg = legend_ramp("irradiation, clear sky", lo, hi,
                          "kWh/m2", PAL_HEAT)
    else:
        vals = zz
        t, lo, hi = norm01(zz)
        rgb = ramp(t, PAL_ELEV)
        leg = legend_ramp("elevation", lo, hi, "", PAL_ELEV)

    sp = get_opt("arrows", 0.0, float)
    if sp >= 0:
        with np.errstate(invalid="ignore", divide="ignore"):
            gn = np.hypot(dzdx, dzdy)
            ux, uy = -dzdx / gn, -dzdy / gn
        mag = np.where(slope >= 0.5, np.clip(slope / 35.0, 0, 1),
                       np.nan)
        size = max(g.xs[-1] - g.xs[0], g.ys[-1] - g.ys[0])
        arr, used = arrow_field(g.xs, g.ys, zz, ux, uy, mag, sp,
                                lift=size * 0.002)
        out["arrow_crv"] = arr
    out["mesh"] = grid_mesh(g, zz, rgb)
    out["values"] = values_list(vals, ok, 3)
    pts, _ = cell_points(g, zz)
    out["points"] = pts
    out["slope"] = values_list(slope, ok, 2)
    out["slope_pct"] = values_list(slope_pct, ok, 2)
    out["aspect"] = values_list(aspect, ok, 1)
    minor, major = contours(t_mesh, get_opt("contour", 0.0,
                                            float))
    out["contours"] = minor + major
    out["legend"] = leg

    s = m_per_unit()
    area = ok.sum() * (g.cell * s) ** 2
    out["info"] = "\n".join([
        "raster: {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
        "area: {:,.1f} m2".format(area),
        "elevation: {:.2f} - {:.2f}".format(
            float(np.nanmin(zz)), float(np.nanmax(zz))),
        "slope: mean {:.1f} deg, max {:.1f} deg".format(
            float(np.nanmean(slope)), float(np.nanmax(slope))),
        info_sun,
    ])
    return out


safe_run(main, "Slope", DESCRIPTIONS)
