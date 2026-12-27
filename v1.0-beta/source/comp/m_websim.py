
# ============================================ web simulation

DESCRIPTIONS = {
    "browse": (
        "True opens the web tool in a window beside Grasshopper\n"
        "(connect a Button). Close it like any window."),
    "site": (
        "Which tool: 0 River Pulse (default), 1 Groundwater,\n"
        "2 Debris Flow Simulator, 3 Released Rivers, 4 Swiss\n"
        "LiDAR Viewer, 5 Climate Data, 6 Water Retention.\n"
        "4 and 5 need LV95."),
    "terrain": (
        "Mesh, Brep or ground points, Z up, in the units of the\n"
        "model (List Access). LV95, shifted or local: the states\n"
        "come back where it lies. Change it and the simulation\n"
        "starts again."),
    "run": (
        "True = simulate and bring the states back, also after\n"
        "every change of the inputs. False (default) = only show\n"
        "the terrain in the window; press a button there to\n"
        "send states."),
    "until": (
        "How far to simulate (default 0 = automatic).\n"
        "River Pulse: hours of river time (3 x 'flood_h').\n"
        "Groundwater: the last years of weather (3).\n"
        "Debris Flow: seconds (until it stops).\n"
        "Released Rivers: years, at most 1000 (300).\n"
        "Climate Data: the last years (1).\n"
        "Water Retention: mm of rain (100)."),
    "count": (
        "Number of states, evenly spaced, plus the start\n"
        "(default 12, at most 100)."),
    "inflow": (
        "Where the river enters (List Access): a line across\n"
        "it, e.g. 'inflow' of River Network (its length is the\n"
        "width), or a point; the first one counts. Empty =\n"
        "lowest edge opposite the outlet. Debris Flow: closed\n"
        "curve or point where the material starts (empty = a\n"
        "steep place)."),
    "outflow": (
        "Released Rivers: where the river leaves, line or point,\n"
        "e.g. 'outflow' of River Network (empty = lowest edge)."),
    "discharge": (
        "Normal flow in m3/s, e.g. 'discharge' of River\n"
        "Network; the first value counts (default 0 = estimated\n"
        "from the size; Released Rivers 5). With 'peak' empty\n"
        "the flow in River Pulse stays constant."),
    "peak": (
        "River Pulse: flood peak in m3/s (default 0 = none if\n"
        "'discharge' is set, else estimated). Floods move most\n"
        "gravel."),
    "flood_h": (
        "River Pulse: duration of a flood in hours (default 24).\n"
        "The next one starts after 3 x this time."),
    "volume": "Debris Flow: released material in m3 (default 7000).",
    "intakes": (
        "Groundwater: points of springs or intakes (List\n"
        "Access); 'table' then tells what they yield. In LV95 the\n"
        "springs of the geological map are there already."),
    "solids": (
        "Walls, dams, blocks (List Access): meshes or Breps at\n"
        "their real height. They become part of the terrain; in\n"
        "River Pulse the river cannot erode them."),
    "protect": (
        "Lines (List Access) the river cannot erode (River\n"
        "Pulse) or cross (Released Rivers)."),
    "cell": (
        "Cell of the simulation in model units (default 0 =\n"
        "automatic). Half the cell takes several times as long.\n"
        "Debris Flow, LiDAR Viewer and Water Retention: set the\n"
        "resolution in the window."),
    "origin": (
        "LV95 coordinates of the model origin, e.g. 'shift' of\n"
        "an import, if the model was moved near 0, 0. Tells the\n"
        "tools where the terrain lies in Switzerland. Empty =\n"
        "the coordinates are taken as they are."),
    "window": (
        "1 = window of Rhino (default), 2 = window that stays\n"
        "on top, 0 = your web browser, if the window stays\n"
        "empty."),
    "states": (
        "The terrain at every moment, first = start: your own\n"
        "mesh at the same place, moved where the simulation\n"
        "changed it, coloured by water depth (Groundwater: by\n"
        "depth of the water table). For Section, Contours,\n"
        "Hachures and Space-Time Stack."),
    "water": (
        "The water surface at every moment as a mesh: river,\n"
        "ponds, debris, or the groundwater table below the\n"
        "terrain (List). Cut it together with 'states'."),
    "times": (
        "Time of every state: hours (River Pulse), years\n"
        "(Groundwater, Released Rivers), seconds (Debris Flow),\n"
        "mm of rain (Water Retention)."),
    "banks": (
        "Water edge of every state (tree: one branch per state;\n"
        "empty when dry). Groundwater: edge of the ground with\n"
        "the water table less than 0.5 m deep."),
    "limits": (
        "Tree of two branches: {0} edge of the ground that was\n"
        "ever wet, {1} edge of the ground that was always wet.\n"
        "Between them the water moves."),
    "wet_share": (
        "The last terrain coloured by how often it was wet:\n"
        "never, sometimes, always."),
    "change": (
        "The last terrain coloured by change: red = eroded,\n"
        "blue = deposited (empty if nothing moves)."),
    "eroded": "Eroded ground at every state in m3.",
    "deposited": "Deposited ground at every state in m3.",
    "film": (
        "For Export Video: erosion and deposition over time, or\n"
        "the water where the ground does not move."),
    "field": (
        "Change in height (last state) for Hachures and other\n"
        "tools that read fields."),
    "table": (
        "Numbers as text lines: Groundwater (rain, temperature,\n"
        "yield of the springs per day), Climate Data (rain and\n"
        "temperature per day), Water Retention (water held)."),
    "csv": (
        "Path of 'table' as a file: from Climate Data to 'table'\n"
        "of Wetness over Time."),
    "legend": "Legends of the colours.",
    "shift": (
        "For a place chosen in the window: suggested 'origin'.\n"
        "Nothing is moved by itself."),
}
OUTPUT_NAMES = ["states", "water", "times", "banks", "limits",
                "wet_share", "change", "eroded", "deposited",
                "film", "field", "table", "csv", "legend", "shift",
                "info"]
PAL_SHARE = [(0.0, (244, 241, 232)), (0.5, (150, 186, 206)),
             (1.0, (24, 62, 104))]
PAL_TABLE = [(0.0, (16, 60, 130)), (0.15, (90, 160, 210)),
             (0.5, (214, 214, 190)), (1.0, (196, 160, 104))]
PAL_DEBRIS = [(0.0, (238, 228, 204)), (0.4, (186, 142, 92)),
              (1.0, (92, 58, 36))]
WET_TABLE = 0.5         # m: water table that close = wet ground


class RasterZ(object):
    """Heights from a raster, in the place of a TriIndex."""

    def __init__(self, g, z):
        self.g, self.z = g, z

    def height_at(self, xy):
        return self.g.sample(self.z, xy)


def filled(z, ok):
    """Holes take the height of the nearest cell."""
    if ok.all():
        return z
    j, i = ndimage.distance_transform_edt(
        ~ok, return_distances=False, return_indices=True)
    return z[j, i]


def middle(name, w):
    """First line or point of an input -> (xy, width, closed
    curve or None)."""
    g = w["g"]
    items = raw_items(name)
    if not items:
        return None, 0.0, None
    crv = load_curves(name)
    pts = load_points(name) if not crv else []
    ring, width = None, 0.0
    if crv:
        P = curve_polyline(crv[0], g.cell)[:, :2]
        L = np.hypot(*np.diff(P, axis=0).T)
        c = np.r_[0.0, np.cumsum(L)]
        if crv[0].IsClosed:
            ring, xy = P, P[:-1].mean(0)
        else:
            m, width = c[-1] / 2.0, float(c[-1])
            xy = [np.interp(m, c, P[:, 0]),
                  np.interp(m, c, P[:, 1])]
    elif pts:
        xy = [pts[0].X, pts[0].Y]
    else:
        warn("'{}' needs a curve or a point.".format(name))
        return None, 0.0, None
    j, i = g.index_of(xy[0], xy[1])
    if not (g.inside(j, i) and w["ok"][j, i]):
        xy = nearest_inside(w, xy)
        if xy is None:
            warn("'{}' lies outside the terrain and is ignored."
                 .format(name))
            return None, 0.0, None
    if len(items) > 1 and name != "outflow":
        remark("Only the first of {} in '{}' is used.".format(
            len(items), name))
    return xy, width, ring


def low_edges(w):
    """Lowest cell on the edge, and the lowest one of the edge
    far from it: where a river probably leaves and enters."""
    g, ok = w["g"], w["ok"]
    rim = ok & ~ndimage.binary_erosion(ok)
    j, i = np.nonzero(rim)
    z, x, y = w["zz"][j, i], g.xs[i], g.ys[j]
    a = int(np.argmin(z))
    d = np.hypot(x - x[a], y - y[a])
    far = np.flatnonzero(d > 0.6 * d.max())
    b = far[int(np.argmin(z[far]))]
    return [x[b], y[b]], [x[a], y[a]]


def lv95_of(w, s):
    """LV95 of the first raster cell, None outside Switzerland."""
    g = w["g"]
    e, n = float(g.xs[0]) * s, float(g.ys[0]) * s
    p = load_points("origin")
    if p:
        e, n = e + p[0].X, n + p[0].Y
    if 2.45e6 < e < 2.85e6 and 1.05e6 < n < 1.32e6:
        return [e, n]
    return None


def scene_of(w, site):
    """What the page needs, in metres from the first cell."""
    g, s = w["g"], w["s"]
    x0, y0 = float(g.xs[0]), float(g.ys[0])

    def local(xy):
        return (np.asarray(xy, float).reshape(-1, np.shape(
            xy)[-1])[:, :2] - (x0, y0)) * s
    head = {"nx": g.nx, "ny": g.ny, "cell": g.cell * s,
            "at": [x0, y0], "lv": lv95_of(w, s)}
    xy, wide, ring = middle("inflow", w)
    if xy is not None:
        head["inlet"] = local(xy)[0].tolist()
        head["width"] = wide * s
        if ring is not None:
            head["start"] = np.round(local(ring[:-1]), 3).tolist()
    if site == 3:
        a, b = low_edges(w)
        out, _, _ = middle("outflow", w)
        if xy is None:
            head["inlet"] = local(a)[0].tolist()
        head["outlet"] = local(b if out is None else out)[0].tolist()
        if xy is None or out is None:
            remark("River from the lowest edges: set 'inflow' and "
                   "'outflow' if it runs elsewhere.")
    z = filled(w["zz"], w["ok"])
    w["raise"] = np.zeros(z.shape)
    n_out, soups = 0, []
    for m_ in resolve(raw_items("solids")):
        for q in to_meshes(m_):
            V, T = mesh_tris(q)
            top = raster_heights(V, T, g.xs[0], g.ys[0], g.cell,
                                 g.nx, g.ny)
            if np.isnan(top).all():
                n_out += 1
                continue
            if site == 0:
                P = np.column_stack([local(V), V[:, 2] * s])
                soups.append(np.round(P[T].reshape(-1), 4).tolist())
            else:
                w["raise"] = np.fmax(w["raise"], top - z)
    if soups:
        head["solids"] = soups
    if n_out:
        warn("{} of 'solids' lie beside the terrain or are smaller "
             "than a cell ({:.3g}): are they in the same "
             "coordinates?".format(n_out, g.cell))
    lines = []
    for c in load_curves("protect"):
        P = local(curve_polyline(c, 2.0 * g.cell))
        if P.shape[0] > 400:
            P = P[np.linspace(0, P.shape[0] - 1, 400).astype(int)]
        lines.append(np.round(P, 3).tolist())
    if lines:
        head["lines"] = lines
    pts = [[p.X, p.Y] for p in load_points("intakes")]
    if pts:
        head["points"] = np.round(local(pts), 3).tolist()
    return head, [(z + w["raise"]) * s, w["ok"].astype(np.float32)]


def nearest_inside(w, xy):
    """Nearest terrain cell, if it is close to the edge."""
    g, ok = w["g"], w["ok"]
    j, i = np.nonzero(ok)
    d = np.hypot(g.xs[i] - xy[0], g.ys[j] - xy[1])
    k = int(np.argmin(d))
    if d[k] > 0.05 * max(g.nx, g.ny) * g.cell:
        return None
    return [float(g.xs[i[k]]), float(g.ys[j[k]])]


def ground_of(head, num, s, org):
    """Terrain of a river chosen in the window, as a mesh on the
    cells of the simulation (LV95 minus origin)."""
    ny, nx = num.shape[1:]
    X, Y = np.meshgrid((np.arange(nx) + 0.5) * head["dx"],
                       (np.arange(ny) + 0.5) * head["dy"])
    o, a, b = [np.array(head[k], float) for k in ("o", "ux", "uy")]
    P = o + X.reshape(-1, 1) * a + Y.reshape(-1, 1) * b
    V = np.column_stack([(P - org[:2]) / s,
                         (num[0].reshape(-1) - org[2]) / s])
    k = np.arange(nx * ny).reshape(ny, nx)
    q = np.column_stack([k[:-1, :-1].ravel(), k[:-1, 1:].ravel(),
                         k[1:, 1:].ravel(), k[1:, :-1].ravel()])
    q = q[(num[1].reshape(-1)[q] > 0.5).all(1)]
    T = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    use = np.unique(T)
    new = np.zeros(nx * ny, np.int64)
    new[use] = np.arange(use.size)
    V, T = V[use], new[T]
    g = WGrid(V[:, :2].min(0), V[:, :2].max(0),
              max(head["dx"], head["dy"]) / s)
    zz = raster_heights(V, T, g.xs[0], g.ys[0], g.cell, g.nx, g.ny)
    return {"V": V, "T": T, "g": g, "zz": zz, "ok": ~np.isnan(zz),
            "s": s, "disp": (V, T), "raise": 0.0}


def surface_mesh(w, z, mask):
    """A raster surface as a light mesh (at most about 40,000
    cells); only where the mask is set."""
    g = w["g"]
    k = max(1, int(math.ceil(math.sqrt(z.size / 40000.0))))
    js, is_ = np.arange(0, g.ny, k), np.arange(0, g.nx, k)
    zz, m = z[np.ix_(js, is_)], mask[np.ix_(js, is_)]
    X, Y = np.meshgrid(g.xs[is_], g.ys[js])
    V = np.column_stack([X.ravel(), Y.ravel(), zz.ravel()])
    n = np.arange(m.size).reshape(m.shape)
    q = np.column_stack([n[:-1, :-1].ravel(), n[:-1, 1:].ravel(),
                         n[1:, 1:].ravel(), n[1:, :-1].ravel()])
    q = q[m.ravel()[q].all(1)]
    if not len(q):
        return None
    use = np.unique(q)
    new = np.zeros(m.size, np.int64)
    new[use] = np.arange(use.size)
    return build_mesh_rgb(V[use], new[q], None)


def save_table(rows, name):
    """The table as a file -> path."""
    import tempfile
    d = os.path.join(tempfile.gettempdir(), "murmeli_web")
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, "{}_{}.csv".format(name.lower().replace(
        " ", "_"), str(ghenv.Component.InstanceGuid)[:8]))
    with open(f, "w", encoding="utf-8") as h:
        h.write("\n".join(rows) + "\n")
    return f


UNITS = {"s": ("h", 3600.0), "a": ("years", 1.0),
         "sec": ("s", 1.0), "mm": ("mm of rain", 1.0),
         "none": ("", 1.0)}


def outputs_of(w, head, num, s, org):
    """All outputs from the states the page sent."""
    out = dict.fromkeys(OUTPUT_NAMES)
    g, ok = w["g"], w["ok"]
    # raster cells in the rows and columns of the simulation
    X, Y = np.meshgrid(g.xs, g.ys)
    o, a, b = [np.array(head[k], float) for k in ("o", "ux", "uy")]
    if head["kind"] == "gh":
        U, V_ = (X - g.xs[0]) * s - o[0], (Y - g.ys[0]) * s - o[1]
    else:
        dx_, dy_ = X * s + org[0] - o[0], Y * s + org[1] - o[1]
        U, V_ = dx_ * a[0] + dy_ * a[1], dx_ * b[0] + dy_ * b[1]
    rc = [V_ / head["dy"] - 0.5, U / head["dx"] - 0.5]

    def lift(q):
        return ndimage.map_coordinates(
            np.asarray(q, float), rc, order=1, mode="nearest")
    base, inside = num[0], num[1] > 0.5
    n = len(head["times"])
    zb = [num[2 + 3 * k] for k in range(n)]
    z0 = [num[3 + 3 * k] for k in range(n)]
    h = [np.where(inside, num[4 + 3 * k], 0.0) for k in range(n)]
    layer = head["layer"]
    hd = max(float(head.get("hd") or 0.0), 1e-4)
    unit, per = UNITS[head["unit"]]
    times = [round(t / per, 3) for t in head["times"]]
    H = [lift(q) for q in h]
    if layer == "table":
        # wet = the water table is near the surface
        F, lev = [WET_TABLE - q for q in H], 0.0
        top = max(2.0, float(np.percentile(np.stack(H)[:, ok], 95)))
        pal, seen, title = PAL_TABLE, None, "depth of water table"
        sign = -1.0
    else:
        seen = 2.0 * hd
        F, lev, sign = H, seen, 1.0
        v = np.concatenate([q[q > hd] for q in h])
        top = max(4.0 * seen, float(np.percentile(v, 98))) \
            if v.size else 1.0
        pal = PAL_DEBRIS if layer == "debris" else PAL_WATER
        title = "flow depth" if layer == "debris" else "water depth"
    sts, banks, chg, srf = [], [], [], []
    ground = filled(w["zz"], ok) + w["raise"]
    dz_last = None
    for k in range(n):
        show_progress(0.1 + 0.7 * k / n, "state {}".format(k + 1))
        dz = lift(np.where(inside, zb[k] - base, 0.0)) / s
        sts.append(terrain_with(w, dz + w["raise"], H[k], pal, 0.0,
                                top, grey_below=seen))
        z = ground + dz + sign * H[k] / s
        ws = {"g": g, "idx": RasterZ(g, z)}
        banks.append(smooth_curves(ws, np.where(ok, F[k], np.nan),
                                   lev, rounds=2, min_len=6))
        srf.append(surface_mesh(w, z, ok if layer == "table" else
                                ok & (H[k] > seen)))
        chg.append(lift(np.where(inside, zb[k] - z0[k], 0.0)))
        dz_last = dz + w["raise"]
    out["states"], out["times"], out["water"] = sts, times, srf
    out["banks"] = tree_of(banks)
    show_progress(0.85, "limits")
    # the first state is often still dry: it does not count
    use = np.stack(F[1:] if n > 2 else F)
    ws = {"g": g, "idx": RasterZ(g, filled(w["zz"], ok) + dz_last)}
    out["limits"] = tree_of([smooth_curves(
        ws, np.where(ok, q, np.nan), lev, rounds=2, min_len=6)
        for q in (use.max(0), use.min(0))])
    out["wet_share"] = terrain_with(
        w, dz_last, (use > lev).mean(0), PAL_SHARE, 0.0, 1.0)
    out["legend"] = legend_ramp(title, 0.0, top, "m", pal)
    d = [np.where(inside, p - q, 0.0) for p, q in zip(zb, z0)]
    moves = max(float(np.abs(q).max()) for q in d) > 1e-6
    info = ["{}: {} state{}{}".format(
        head.get("name", ""), n, "" if n == 1 else "s",
        ", {:g}-{:g} {}".format(times[0], times[-1], unit)
        if n > 1 else "")]
    if moves:
        lo = max(0.02, float(np.percentile(
            np.abs(chg[-1][ok]), 99.5)))
        out["change"] = terrain_with(w, dz_last, chg[-1], PAL_DIV,
                                     -lo, lo)
        a = head["dx"] * head["dy"]
        out["eroded"] = [round(float(np.abs(q[q < 0]).sum() * a), 2)
                         for q in d]
        out["deposited"] = [round(float(q[q > 0].sum() * a), 2)
                            for q in d]
        out["film"] = grid_film(
            w, "web simulation", unit, times, chg,
            [(0.0, (164, 64, 40)), (0.5, (241, 236, 222)),
             (1.0, (31, 45, 82))], -lo, lo, 0.03 * lo, gamma=0.5)
        out["field"] = field_publish({
            "name": "web change", "unit": "m", "signed": True,
            "x0": float(g.xs[0]), "y0": float(g.ys[0]),
            "cell": float(g.cell), "values": np.where(
                ok, chg[-1], np.nan).astype(np.float32),
            "z": np.where(ok, w["zz"], np.nan).astype(np.float32)})
        out["legend"] += "\n\n" + legend_ramp(
            "change", -lo, lo, "m", PAL_DIV)
        info.append("eroded {:,.0f} m3, deposited {:,.0f} m3".format(
            out["eroded"][-1], out["deposited"][-1]))
    elif n > 1:
        val = [top - q for q in H] if layer == "table" else H
        out["film"] = grid_film(
            w, "web simulation", unit, times, val,
            [(1.0 - t, c) for t, c in reversed(PAL_TABLE)]
            if layer == "table" else pal, 0.0, top,
            0.0 if layer == "table" else seen)
    info += [str(q) for q in head.get("info") or [] if q]
    info.append("simulation {} x {} cells of {:.3g} m".format(
        head["nx"], head["ny"], head["dx"]))
    info.append("Exploratory: for comparing designs")
    out["info"] = "\n".join(info)
    return out


def main():
    import hashlib
    import scriptcontext as sc
    out = dict.fromkeys(OUTPUT_NAMES)
    comp = ghenv.Component
    skey = "murmeli_web_" + str(comp.InstanceGuid)
    ses = sc.sticky.get(skey)
    if ses is None:
        ses = sc.sticky[skey] = {"rev": 0, "job": 0}
    site = min(len(SITES) - 1, max(0, get_opt("site", 0, int)))
    mode = min(2, max(0, get_opt("window", 1, int)))
    want = bool(get_opt("browse", False, bool))
    name = SITES[site][0]
    if ses.get("site", site) != site:
        # another tool: new address, and the old states go
        stop_link(ses)
        for k in ("out", "kind", "new", "got", "dig", "opened",
                  "seen", "error"):
            ses.pop(k, None)
        want = want or ses.get("form") is not None
    ses["site"] = site
    # ---- terrain -> page
    s = m_per_unit()
    w = None
    if raw_items("terrain"):
        w = water_setup(route=False, max_cells=250000)
    if w is not None:
        head, arrays = scene_of(w, site)
        if head["lv"] is None and site in (4, 5):
            warn("{} needs LV95: set 'origin' to the LV95 "
                 "coordinates of the model origin.".format(name))
        fl = max(0.1, get_opt("flood_h", 24.0, float))
        vals = [0.0, 0.0]
        for k, nm in enumerate(("discharge", "peak")):
            q = get_list(nm)
            try:
                vals[k] = max(0.0, float(q[0])) if q else 0.0
            except Exception:
                warn("'{}' is not a number.".format(nm))
        if vals[1] and vals[1] < vals[0]:
            warn("'peak' is lower than 'discharge': the flow stays "
                 "at 'discharge'.")
            vals[1] = 0.0
        until = max(0.0, get_opt("until", 0.0, float))
        if site == 0 and until <= 0:
            until = 3.0 * fl
        head.update(
            base=vals[0], peak=vals[1], duration=fl * 3600.0,
            interval=3.0 * fl * 3600.0, until=until,
            volume=max(0.0, get_opt("volume", 0.0, float)),
            count=min(100, max(1, get_opt("count", 12, int))),
            simCell=max(0.0, get_opt("cell", 0.0, float)) * s)
        dig = hashlib.sha1(repr(sorted(head.items())).encode())
        for q in arrays:
            dig.update(np.asarray(q, "<f4").tobytes())
        dig = dig.hexdigest()
        if dig != ses.get("dig"):
            ses["dig"] = dig
            ses["rev"] += 1
            ses["asked"] = None
            ses["job_now"] = 0
        if bool(get_opt("run", False, bool)) and \
                ses.get("asked") != dig:
            ses["asked"] = dig
            ses["job"] += 1
            ses["job_now"] = ses["job"]
        ses["scene"] = {"head": head, "arrays": arrays,
                        "rev": ses["rev"], "job": ses["job_now"]}
    else:
        ses["scene"] = None
    # ---- window
    if ses.get("srv") is None:
        start_link(ses, comp, site)
    if want and time.time() - ses.get("opened", 0.0) > 2.0:
        url = ses["url"]
        if site == 3 and w is None:
            url = url.split("?")[0]         # its own maps
        open_page(ses, url, "MURMELI - " + name, mode)
    # ---- page -> states
    if ses.pop("new", False):
        h2, num = ses.pop("got")
        res = None
        if h2["kind"] == "gh" and (
                w is None or h2["rev"] != ses["rev"]):
            remark("States of an earlier terrain arrived and were "
                   "left out.")
        elif h2["kind"] == "table":
            res = dict.fromkeys(OUTPUT_NAMES)
            res["info"] = "\n".join(
                ["{}: {:,} days".format(h2.get("name", ""),
                                        len(h2["table"]) - 1)]
                + list(h2.get("info") or []))
        else:
            org, w2 = np.zeros(3), w
            if h2["kind"] != "gh":
                p = load_points("origin")
                if p and h2["kind"] == "lv95":
                    org = np.array([p[0].X, p[0].Y, p[0].Z], float)
                w2 = ground_of(h2, num, s, org)
            res = outputs_of(w2, h2, num, s, org)
            if h2["kind"] == "lv95":
                res["shift"] = rg.Point3d(
                    *[float(v) for v in get_origin(h2["o"])])
        if res is not None:
            if h2.get("table"):
                res["table"] = [str(q) for q in h2["table"]]
                res["csv"] = save_table(res["table"], name)
            ses["out"], ses["kind"] = res, h2["kind"]
            if ses.get("job_now") == h2["job"]:
                ses["job_now"] = 0
                if ses["scene"]:
                    ses["scene"]["job"] = 0
    res = ses.get("out")
    if res:
        out.update(res)
    live = window_open(ses)
    if ses.get("error"):
        warn("Web page: " + ses.pop("error"))
    if ses.get("job_now") and not live:
        remark("'run' is on, but the window is closed: press "
               "'browse'.")
    elif ses.get("job_now"):
        if res:
            remark("The simulation runs again; the outputs still "
                   "show the run before.")
        show_progress(0.0, name, keep=True)
    if ses.get("kind") == "local" and res:
        remark("Invented terrain from the window: local coordinates "
               "from 0, 0.")
    if not res:
        out["info"] = ("Window is open: press a button there or set "
                       "'run' to True." if live else "Set 'browse' "
                       "to True to open {}.".format(name))
    return out


safe_run(main, "Web Simulation", DESCRIPTIONS)
