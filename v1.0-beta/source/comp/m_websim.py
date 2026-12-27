
# ============================================ web simulation

DESCRIPTIONS = {
    "browse": (
        "True opens the web tool in a window beside Grasshopper\n"
        "(connect a Button). Close it like any window."),
    "terrain": (
        "Mesh, Brep or ground points, Z up, in the units of the\n"
        "model (List Access). It goes to River Pulse by itself;\n"
        "change it and the river starts again. Its place does\n"
        "not matter: LV95, shifted or local all come back as\n"
        "they went."),
    "inflow": (
        "Where the river enters (List Access): a line across\n"
        "it, e.g. 'inflow' of River Network (its length is the\n"
        "width of the inflow), or a point. The first one\n"
        "counts. Empty = lowest edge opposite the outlet."),
    "discharge": (
        "Normal flow in m3/s, e.g. 'discharge' of River\n"
        "Network (default 0 = estimated from the size). With\n"
        "'peak' empty the flow stays constant."),
    "peak": (
        "Flood peak in m3/s (default 0 = none if 'discharge'\n"
        "is set, else estimated). Floods move most gravel."),
    "flood_h": (
        "Duration of a flood in hours (default 24). The next\n"
        "one starts after 3 x this time."),
    "run": (
        "True = simulate 'hours' and bring the states back, also\n"
        "after every change of the terrain. False (default) =\n"
        "only show the terrain in the window; press a button\n"
        "there to send states."),
    "hours": (
        "River time to simulate in hours (default 0 = one flood\n"
        "and the time around it, 3 x 'flood_h')."),
    "count": (
        "Number of states, evenly spaced, plus the start\n"
        "(default 12, at most 100)."),
    "solids": (
        "Walls, groynes, blocks (List Access): meshes or Breps\n"
        "at their real height. The river cannot erode them.\n"
        "They are part of the states."),
    "protect": (
        "Lines of bank protection (List Access): the ground\n"
        "along them cannot be eroded."),
    "cell": (
        "Cell of the simulation in model units (default 0 =\n"
        "about 22,000 cells). Half the cell takes about eight\n"
        "times as long."),
    "origin": (
        "Only for a river chosen on the map in the window:\n"
        "LV95 coordinates of the model origin, e.g. 'shift' of\n"
        "an import. Empty = LV95."),
    "window": (
        "1 = window of Rhino (default), 2 = window that stays\n"
        "on top, 0 = your web browser, if the window stays\n"
        "empty."),
    "site": (
        "Which tool to open: 0 River Pulse (default, linked with\n"
        "the inputs), 1 Groundwater, 2 Debris Flow, 3 Released\n"
        "Rivers, 4 LiDAR Viewer, 5 Climate Data, 6 Water\n"
        "Retention. 1-6 are only shown for now, not linked."),
    "states": (
        "The terrain at every moment, first = start: your own\n"
        "mesh at the same place, moved where the river changed\n"
        "it, coloured by water depth. For Section, Contours,\n"
        "Hachures and Space-Time Stack."),
    "times": "River time of every state in hours.",
    "banks": (
        "Water edge of every state (tree: one branch per\n"
        "state; empty at the start, when the bed is dry)."),
    "limits": (
        "Tree of two branches: {0} edge of the ground that was\n"
        "ever wet, {1} edge of the ground that was always wet.\n"
        "Between them the river moves."),
    "wet_share": (
        "The last terrain coloured by how often it was under\n"
        "water: never, sometimes, always."),
    "change": (
        "The last terrain coloured by change: red = eroded,\n"
        "blue = deposited."),
    "eroded": "Eroded ground at every state in m3.",
    "deposited": "Deposited ground at every state in m3.",
    "film": "For Export Video: erosion and deposition over time.",
    "field": (
        "Change in height (last state) for Hachures and other\n"
        "tools that read fields."),
    "legend": "Legends of water depth and change.",
    "shift": (
        "For a river chosen on the map: suggested 'origin'.\n"
        "Nothing is moved by itself."),
}
OUTPUT_NAMES = ["states", "times", "banks", "limits", "wet_share",
                "change", "eroded", "deposited", "film", "field",
                "legend", "shift", "info"]
PAL_SHARE = [(0.0, (244, 241, 232)), (0.5, (150, 186, 206)),
             (1.0, (24, 62, 104))]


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


def scene_of(w):
    """What the page needs, in metres from the first cell."""
    g, s = w["g"], w["s"]
    x0, y0 = float(g.xs[0]), float(g.ys[0])

    def local(xy):
        return (np.asarray(xy, float)[:, :2] - (x0, y0)) * s
    head = {"nx": g.nx, "ny": g.ny, "cell": g.cell * s,
            "at": [x0, y0], "inlet": None, "width": 0.0, "ops": []}
    items = raw_items("inflow")
    if items:
        crv = load_curves("inflow")
        pts = load_points("inflow") if not crv else []
        if crv:
            P = curve_polyline(crv[0], g.cell)
            L = np.hypot(*np.diff(P[:, :2], axis=0).T)
            c = np.r_[0.0, np.cumsum(L)]
            m = c[-1] / 2.0
            head["width"] = float(c[-1] * s)
            mid = [[np.interp(m, c, P[:, 0]),
                    np.interp(m, c, P[:, 1])]]
        elif pts:
            mid = [[pts[0].X, pts[0].Y]]
        else:
            mid = None
            warn("'inflow' needs a curve or a point.")
        if mid is not None:
            j, i = g.index_of(mid[0][0], mid[0][1])
            if g.inside(j, i) and w["ok"][j, i]:
                head["inlet"] = local(mid)[0].tolist()
            else:
                near = nearest_inside(w, mid[0])
                if near is None:
                    warn("'inflow' lies outside the terrain and "
                         "is ignored.")
                else:
                    head["inlet"] = local([near])[0].tolist()
        if len(items) > 1:
            remark("Only the first of {} inflows is used.".format(
                len(items)))
    n_out = 0
    for m_ in resolve(raw_items("solids")):
        for q in to_meshes(m_):
            V, T = mesh_tris(q)
            P = np.column_stack([local(V), V[:, 2] * s])
            lo, hi = P[:, :2].min(0), P[:, :2].max(0)
            if (hi < 0).any() or lo[0] > g.nx * g.cell * s or \
                    lo[1] > g.ny * g.cell * s:
                n_out += 1
                continue
            head["ops"].append({
                "type": "mesh", "mode": "solid", "triangles":
                np.round(P[T].reshape(-1), 4).tolist()})
    if n_out:
        warn("{} of 'solids' lie beside the terrain: are they in "
             "the same coordinates?".format(n_out))
    for c in load_curves("protect"):
        P = local(curve_polyline(c, 2.0 * g.cell))
        if P.shape[0] > 400:
            P = P[np.linspace(0, P.shape[0] - 1, 400).astype(int)]
        head["ops"].append({"type": "revetment", "height": 0,
                            "width": 3.0 * g.cell * s,
                            "points": np.round(P, 3).tolist()})
    z = filled(w["zz"], w["ok"]) * s
    return head, [z, w["ok"].astype(np.float32)]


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
                       (np.arange(ny) + 0.5) * head["dx"])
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
    g = WGrid(V[:, :2].min(0), V[:, :2].max(0), head["dx"] / s)
    zz = raster_heights(V, T, g.xs[0], g.ys[0], g.cell, g.nx, g.ny)
    return {"V": V, "T": T, "g": g, "zz": zz, "ok": ~np.isnan(zz),
            "s": s, "disp": (V, T)}


def outputs_of(w, head, num, s, org):
    """All outputs from the states the page sent."""
    out = dict.fromkeys(OUTPUT_NAMES)
    g, ok = w["g"], w["ok"]
    # raster cells in the rows and columns of the simulation
    X, Y = np.meshgrid(g.xs, g.ys)
    if head["kind"] == "gh":
        U, V_ = (X - g.xs[0]) * s, (Y - g.ys[0]) * s
    else:
        o, a, b = [np.array(head[k], float)
                   for k in ("o", "ux", "uy")]
        dx_, dy_ = X * s + org[0] - o[0], Y * s + org[1] - o[1]
        U, V_ = dx_ * a[0] + dy_ * a[1], dx_ * b[0] + dy_ * b[1]
    rc = [V_ / head["dx"] - 0.5, U / head["dx"] - 0.5]

    def lift(a):
        return ndimage.map_coordinates(
            np.asarray(a, float), rc, order=1, mode="nearest")
    base, inside = num[0], num[1] > 0.5
    n = len(head["times"])
    zb = [num[2 + 3 * k] for k in range(n)]
    z0 = [num[3 + 3 * k] for k in range(n)]
    h = [np.where(inside, num[4 + 3 * k], 0.0) for k in range(n)]
    hd = max(float(head.get("hd") or 0.0), 1e-4)
    seen = 2.0 * hd
    top = max(4.0 * seen, float(np.percentile(np.concatenate(
        [q[q > hd] for q in h] or [np.zeros(1)]), 98))
        if any((q > hd).any() for q in h) else 1.0)
    times = [round(t / 3600.0, 2) for t in head["times"]]
    sts, banks, chg = [], [], []
    ground = filled(w["zz"], ok)
    dz_last = None
    for k in range(n):
        show_progress(0.1 + 0.7 * k / n, "state {}".format(k + 1))
        dz = lift(np.where(inside, zb[k] - base, 0.0)) / s
        hk = lift(h[k])
        sts.append(terrain_with(w, dz, hk, PAL_WATER, 0.0, top,
                                grey_below=seen))
        f = np.where(ok, hk, np.nan)
        ws = {"g": g, "idx": RasterZ(g, ground + dz + hk / s)}
        banks.append(smooth_curves(ws, f, seen, rounds=2,
                                   min_len=6))
        chg.append(lift(np.where(inside, zb[k] - z0[k], 0.0)))
        dz_last = dz
    out["states"], out["times"] = sts, times
    out["banks"] = tree_of(banks)
    show_progress(0.85, "limits")
    # the first state is still filling up: it does not count
    use = h[1:] if n > 2 else h
    hs = np.stack([lift(q) for q in use])
    ws = {"g": g, "idx": RasterZ(g, ground + dz_last)}
    lim = [smooth_curves(ws, np.where(ok, q, np.nan), seen,
                         rounds=2, min_len=6)
           for q in (hs.max(0), hs.min(0))]
    out["limits"] = tree_of(lim)
    share = (hs > seen).mean(0)
    out["wet_share"] = terrain_with(w, dz_last, share, PAL_SHARE,
                                    0.0, 1.0)
    lo = max(0.02, float(np.percentile(np.abs(chg[-1][ok]), 99.5)))
    signed = terrain_with(w, dz_last, chg[-1], PAL_DIV, -lo, lo)
    out["change"] = signed
    a = head["dx"] ** 2
    d = [np.where(inside, p - q, 0.0) for p, q in zip(zb, z0)]
    out["eroded"] = [round(float(np.abs(q[q < 0]).sum() * a), 2)
                     for q in d]
    out["deposited"] = [round(float(q[q > 0].sum() * a), 2)
                        for q in d]
    out["film"] = grid_film(
        w, "river", "h", times, chg,
        [(0.0, (164, 64, 40)), (0.5, (241, 236, 222)),
         (1.0, (31, 45, 82))], -lo, lo, 0.03 * lo, gamma=0.5)
    out["field"] = field_publish({
        "name": "river change", "unit": "m", "signed": True,
        "x0": float(g.xs[0]), "y0": float(g.ys[0]),
        "cell": float(g.cell), "values": np.where(
            ok, chg[-1], np.nan).astype(np.float32),
        "z": np.where(ok, w["zz"], np.nan).astype(np.float32)})
    out["legend"] = legend_ramp(
        "water depth", 0.0, top, "m", PAL_WATER) + "\n\n" + \
        legend_ramp("change", -lo, lo, "m", PAL_DIV)
    st = head.get("settings") or {}
    out["info"] = "\n".join([
        "{}: {} states, {:g}-{:g} h of river time".format(
            head.get("name", "river"), n, times[0], times[-1]),
        "eroded {:,.0f} m3, deposited {:,.0f} m3".format(
            out["eroded"][-1], out["deposited"][-1]),
        "flow {:g} m3/s{}, grain {:g} mm, simulation {} x {} "
        "cells of {:.3g} m".format(
            st.get("base", 0), " to {:g}".format(st.get("peak", 0))
            if st.get("flowMode") != "constant" else "",
            st.get("d50", 0), head["nx"], head["ny"], head["dx"]),
        "River Pulse is not calibrated: for comparing designs"])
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
    name, base = SITES[site]
    if site:
        if want:
            open_page(ses, base, name, mode)
        out["info"] = name + " is only shown, not linked: 'site' 0 " \
            "takes the terrain and gives states back."
        return out
    # ---- terrain -> page
    s = m_per_unit()
    w = None
    if raw_items("terrain"):
        w = water_setup(route=False, max_cells=250000)
    if w is not None:
        head, arrays = scene_of(w)
        fl = max(0.1, get_opt("flood_h", 24.0, float))
        hrs = get_opt("hours", 0.0, float)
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
        head.update(
            base=vals[0], peak=vals[1], duration=fl * 3600.0,
            interval=3.0 * fl * 3600.0,
            hours=hrs if hrs > 0 else 3.0 * fl,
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
        start_link(ses, comp, base)
    if want and time.time() - ses.get("opened", 0.0) > 2.0:
        open_page(ses, ses["url"], "MURMELI - " + name, mode)
    # ---- page -> states
    if ses.pop("new", False):
        h2, num = ses.pop("got")
        if h2["kind"] == "gh" and (
                w is None or h2["rev"] != ses["rev"]):
            remark("States of an earlier terrain arrived and were "
                   "left out.")
        else:
            org = np.zeros(3)
            w2 = w
            if h2["kind"] != "gh":
                p = load_points("origin")
                if p and h2["kind"] == "lv95":
                    org = np.array([p[0].X, p[0].Y, p[0].Z], float)
                w2 = ground_of(h2, num, s, org)
            res = outputs_of(w2, h2, num, s, org)
            if h2["kind"] == "lv95":
                res["shift"] = rg.Point3d(
                    *[float(v) for v in get_origin(h2["o"])])
            ses["out"] = res
            ses["kind"] = h2["kind"]
            if ses.get("job_now") == h2["job"]:
                ses["job_now"] = 0
                if ses["scene"]:
                    ses["scene"]["job"] = 0
    res = ses.get("out")
    if res:
        out.update(res)
    live = window_open(ses)
    busy = bool(ses.get("job_now"))
    if ses.get("error"):
        warn("Web page: " + ses.pop("error"))
    if busy and not live:
        remark("'run' is on, but the window is closed: press "
               "'browse'.")
    elif busy:
        if res:
            remark("The river runs again; the outputs still show "
                   "the run before.")
        show_progress(0.0, "river", keep=True)
    if ses.get("kind") == "local" and res:
        remark("Invented river from the window: local coordinates "
               "from 0, 0.")
    if not res:
        out["info"] = ("Window is open: press a button there or set "
                       "'run' to True." if live else
                       "Set 'browse' to True to open River Pulse.")
    return out


safe_run(main, "Web Simulation", DESCRIPTIONS)
