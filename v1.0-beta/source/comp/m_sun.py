

DESCRIPTIONS = {
    "terrain": "Terrain: mesh, Brep or point cloud (List Access).",
    "trees": (
        "Trees that give shade: point clouds (class 3 to 5 of\n"
        "swissSURFACE3D), meshes, or points, one per tree (List\n"
        "Access)."),
    "houses": (
        "Houses and other solid things: meshes, Breps, or a\n"
        "cloud of class 6 (List Access)."),
    "around": (
        "Coarse terrain of the surroundings, 10 to 20 km wide,\n"
        "e.g. swissALTIRegio. In the Alps the mountains decide\n"
        "when the sun comes and goes (List Access)."),
    "days": (
        "Dates: 21.6., 21.6.2026 or 2026-06-21, one or several\n"
        "(List Access). Empty = 21.3., 21.6. and 21.12."),
    "moment": (
        "Time of day for the outlines in 'shadow', on the first\n"
        "day, e.g. 9:30 (default 15:00, clock time)."),
    "hours_from": (
        "Only the sun from this hour on counts (default 0)."),
    "hours_to": (
        "Only the sun up to this hour counts (default 24),\n"
        "e.g. 17 to 21 for the evening sun."),
    "step": (
        "Minutes between two positions of the sun (default 20).\n"
        "Smaller = more exact, slower."),
    "through": (
        "Part of the light that passes a crown: 0 = none, 0.2 =\n"
        "in leaf (default), 0.6 = bare branches in winter."),
    "tree_h": "Height of trees given as points, in m (default 12).",
    "place": (
        "A city (Zuerich, Bern, Chur, Sion, Muenchen, Wien,\n"
        "Tokyo, Kyoto ...) or latitude, longitude, e.g. 46.8,\n"
        "9.4. Empty = taken from the LV95 coordinates of the\n"
        "terrain; Zurich when it does not lie in Switzerland."),
    "zone": (
        "Clock time minus UTC in hours. Empty = Central Europe,\n"
        "1 in winter and 2 in summer; for a city elsewhere its\n"
        "standard time (Tokyo 9)."),
    "north": (
        "Direction of north in degrees, counterclockwise from\n"
        "+Y (default 0 = +Y is north). In LV95 leave it at 0."),
    "measure": (
        "0 = hours of sun (default). 1 = energy of a clear day\n"
        "in kWh/m2, which also depends on the slope."),
    "cell": (
        "Raster size in model units (0 = automatic, about 400\n"
        "cells on the longer side)."),
    "mesh": (
        "Terrain coloured by the mean of all days: dark blue =\n"
        "shade, ochre = sun."),
    "states": (
        "One coloured terrain per day, in the order of 'days'\n"
        "and in the same scale."),
    "values": (
        "Hours of sun (or energy) in every raster cell, the\n"
        "mean of all days."),
    "shadow": "Outlines of the shade at 'moment' on the first day.",
    "suns": (
        "Directions towards the sun on the first day, one for\n"
        "every step while it is up."),
    "film": (
        "The shade of the first day, for Export Video: dark\n"
        "where the direct sun does not come."),
    "legend": "Legend of the colours, for the Legend component.",
}
OUTPUT_NAMES = ["mesh", "states", "values", "shadow", "suns",
                "film", "legend", "info"]
PAL_NIGHT = [(0.0, (228, 168, 76)), (0.5, (74, 88, 120)),
             (1.0, (18, 26, 56))]


def clear_day(alt):
    """Direct light of a clear sky in W/m2 (Meinel)."""
    z = 90.0 - alt
    am = 1.0 / (math.cos(math.radians(z))
                + 0.50572 * (96.07995 - z) ** -1.6364)
    return 1361.0 * 0.7 ** (am ** 0.678)


# name: (latitude, longitude, UTC offset of standard time)
import re

CITY = {"zone": None}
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


def where_on_earth(bb):
    """-> latitude, longitude, how it is known, turn of the grid
    north against true north (degrees)"""
    s = str(globals().get("place") or "").replace(";", ",")
    q = []
    for t in s.split(","):
        try:
            q.append(float(t))
        except ValueError:
            pass
    if len(q) == 2 and abs(q[0]) <= 90 and abs(q[1]) <= 180:
        return q[0], q[1], "as given", 0.0
    if s.strip():
        c = find_place(s)
        if c is not None:
            CITY["zone"] = None if c[3] == 1 else float(c[3])
            return c[1], c[2], c[0], 0.0
        warn("'place' {} is not known. Write latitude, longitude, "
             "e.g. 46.8, 9.4, or one of: {}.".format(
                 s.strip(), ", ".join(PLACES)))
    u = m_per_unit()
    e = 0.5 * (bb.Min.X + bb.Max.X) * u
    n = 0.5 * (bb.Min.Y + bb.Max.Y) * u
    if 2.45e6 < e < 2.85e6 and 1.06e6 < n < 1.31e6:
        lon, lat = lv95_lonlat(e, n)
        return lat, lon, "from LV95", (lon - 7.43958) * math.sin(
            math.radians(46.95))
    return 47.38, 8.54, "Zurich, no place known", 0.0


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    mesh = load_surface("terrain")
    if mesh is None:
        remark("Connect a 'terrain'.")
        out["info"] = "Connect a terrain."
        return out
    u = m_per_unit()
    bb = mesh.GetBoundingBox(True)
    cell = get_opt("cell", 0.0, float)
    if cell <= 0:
        cell = max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y) / 400.0
    g = Grid(bb, cell)
    show_progress(0.02, "terrain")
    zz = g.sample(mesh)
    ok = ~np.isnan(zz)
    if ok.sum() < 9:
        warn("The terrain is too small for this raster.")
        return out
    show_progress(0.05, "trees and houses")
    solid, nh, single = tops_of("houses", g, zz)
    trees, nt, pts = tops_of("trees", g, zz)
    if len(pts):
        h = max(0.5, get_opt("tree_h", 12.0, float)) / u
        X, Y = np.meshgrid(g.xs, g.ys)
        for x, y, z in pts:
            j, i = g.index_of(x, y)
            if not g.inside(j, i) or not ok[j, i]:
                continue
            r = max(0.22 * h, 0.8 * g.cell)
            k = int(math.ceil(r / g.cell))
            a = (slice(max(0, j - k), j + k + 1),
                 slice(max(0, i - k), i + k + 1))
            d = np.hypot(X[a] - x, Y[a] - y) / r
            q = np.where(d <= 1, zz[j, i] + h * (
                0.55 + 0.45 * np.sqrt(np.clip(1 - d * d, 0, 1))),
                np.nan)
            trees[a] = np.fmax(trees[a], q)
            nt += 1
    # leaves below the ground, or low grass, give no shade
    trees = np.where(trees > np.nan_to_num(zz) + 0.8 / u, trees,
                     np.nan)
    A = around_raster("around", g)
    H = Horizon(g, zz, solid, trees, A, u)
    lat, lon, how, turn = where_on_earth(bb)
    north = get_opt("north", 0.0, float)

    days = []
    for t in get_list("days"):
        d = read_day(t)
        if d is None:
            warn("'{}' is not a date.".format(t))
        else:
            days.append(d)
    if not days:
        if get_list("days"):
            return out
        days = [read_day(t) for t in ("21.3.", "21.6.", "21.12.")]
    a0 = max(0.0, get_opt("hours_from", 0.0, float))
    a1 = min(24.0, get_opt("hours_to", 24.0, float))
    if a1 <= a0:
        warn("'hours_to' must be later than 'hours_from'.")
        return out
    dt = min(120.0, max(2.0, get_opt("step", 20.0, float))) / 60.0
    zone = get_opt("zone", CITY["zone"], float)
    leaf = min(1.0, max(0.0, get_opt("through", 0.2, float)))
    energy = get_opt("measure", 0, int) == 1
    if energy:
        f = ndimage.distance_transform_edt(
            ~ok, return_distances=False, return_indices=True)
        gy, gx = np.gradient(zz[f[0], f[1]], g.cell)
        n = np.sqrt(1 + gx * gx + gy * gy)

    def sun(d, h):
        z = zone_hours(d) if zone is None else zone
        alt, az = sun_at(d, h - z, lat, lon)
        return alt, (az - turn - north) % 360

    times = np.arange(a0 + dt / 2, a1, dt)
    jobs = [[(h,) + sun(d, h) for h in times] for d in days]
    jobs = [[q for q in L if q[1] > 0] for L in jobs]
    total = sum(len(L) for L in jobs)
    if not total:
        warn("The sun is not up in these hours.")
        return out
    V, k, first = [], 0, []
    for d, L in zip(days, jobs):
        S = np.zeros(zz.shape)
        for h, alt, az in L:
            k += 1
            show_progress(0.08 + 0.85 * k / total,
                          "{} {}".format(d.strftime("%d.%m."),
                                         clock(h)))
            q = H.light(alt, az, leaf)
            if d is days[0]:
                first.append((h, 1 - q))
            w = dt
            if energy:
                a, b = math.radians(alt), math.radians(az)
                c = (math.sin(a) - math.cos(a) * (
                    gx * math.sin(b) + gy * math.cos(b))) / n
                s = clear_day(alt)
                # and a little light from the whole sky
                q = q * np.clip(c, 0, 1) * s \
                    + 0.1 * s * math.sin(a)
                w = dt / 1000.0
            S += w * q
        V.append(np.where(ok, S, np.nan))
    show_progress(0.95, "colours")
    M = np.mean(V, axis=0)
    hi = max(float(np.nanmax(q)) for q in V)
    hi = max(hi, 1e-6)

    def coloured(S):
        rgb = ramp(S / hi, PAL_SUN)
        rgb[~ok] = GRAY
        return grid_mesh(g, zz, rgb)
    out["mesh"] = coloured(M)
    out["states"] = [coloured(S) for S in V]
    out["values"] = values_list(M, ok, 2)
    out["legend"] = legend_ramp(
        "energy of a clear day" if energy else "hours of sun",
        0, hi, "kWh/m2" if energy else "h", PAL_SUN)
    t = str(globals().get("moment") or "").strip()
    h = read_hour(t) if t else 15.0
    if h is None:
        warn("'moment' must be a time of day, e.g. 9:30.")
        h = 15.0
    alt, az = sun(days[0], h)
    said = "{} at {}: ".format(days[0].strftime("%d.%m.%Y"),
                               clock(h))
    if alt <= 0:
        said += "the sun is down"
        out["shadow"] = []
    else:
        q = (H.light(alt, az, 0.0) < 0.5) & ok
        out["shadow"] = region_curves(g, q, corner_heights(zz),
                                      None, True)
        said += "sun {:.1f} deg high, {:.0f} deg from north, " \
            "{:.0f} % of the site in shade".format(
                alt, (az + north) % 360,
                100.0 * q.sum() / ok.sum())
    out["suns"] = [rg.Vector3d(
        math.cos(math.radians(a)) * math.sin(math.radians(b)),
        math.cos(math.radians(a)) * math.cos(math.radians(b)),
        math.sin(math.radians(a))) for _, a, b in jobs[0]]
    if len(first) > 1:
        out["film"] = film_publish({
            "name": "Sun and shade " + days[0].strftime("%d.%m."),
            "unit": "h", "t0": float(first[0][0]),
            "t1": float(first[-1][0]), "legend": None,
            "layers": [{
                "type": "grid", "x0": float(g.xs[0]),
                "y0": float(g.ys[0]), "cell": float(g.cell),
                "times": [float(q[0]) for q in first],
                "z": np.where(ok, zz, np.nan).astype(np.float32),
                "values": [np.where(ok, q[1], 0).astype(
                    np.float32) for q in first],
                "pal": PAL_NIGHT, "lo": 0.0, "hi": 1.0,
                "cut": 0.08, "alpha": 0.62}]})
    lines = ["latitude {:.3f}, longitude {:.3f} ({})".format(
        lat, lon, how)]
    what = "kWh/m2" if energy else "h"
    for d, S, L in zip(days, V, jobs):
        lines.append("{}: mean {:.1f} {}, most {:.1f}; sun up "
                     "{} to {}".format(
                         d.strftime("%d.%m.%Y"),
                         float(np.nanmean(S)), what,
                         float(np.nanmax(S)),
                         clock(max(0, L[0][0] - dt / 2)) if L
                         else "-",
                         clock(L[-1][0] + dt / 2) if L else "-"))
    lines.append(said)
    lines.append("raster {} x {}, {:.3g} m; shade from {} house and "
                 "{} tree objects{}".format(
                     g.nx, g.ny, g.cell * u, nh, nt,
                     "" if A is None else ", and mountains"))
    if A is None:
        lines.append("no 'around': the shade of the mountains "
                     "outside the terrain is missing")
    lines.append("time: {:.1f} s".format(time.time() - T0))
    out["info"] = "\n".join(lines)
    summary("{:.1f} {}".format(float(np.nanmean(M)), what))
    return out


safe_run(main, "Sun and Shade", DESCRIPTIONS)
