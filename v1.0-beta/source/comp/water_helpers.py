

# ===================================================== water

def stream_lines(g, acc, recv, thr, zsurf, smooth):
    stream = acc >= thr
    has_up = np.zeros(acc.shape, dtype=bool)
    rl = recv
    for c in np.flatnonzero(stream).tolist():
        r = rl[c]
        if r >= 0:
            has_up[r] = True
    heads = np.flatnonzero(stream & ~has_up).tolist()
    heads.sort(key=lambda c: -acc[c])
    visited = np.zeros(acc.shape, dtype=bool)
    out = []
    for h in heads:
        path = [h]
        visited[h] = True
        c = h
        while True:
            r = int(rl[c])
            if r < 0:
                break
            path.append(r)
            if visited[r]:
                break
            visited[r] = True
            c = r
        crv = path_curve(g, path, zsurf, smooth=smooth)
        if crv is not None:
            out.append(crv)
    return out


def catchment_labels(recv, order, basin_lab, nb):
    """Basin cells keep their id; others get the id of the
    basin or outlet they drain into (outlets: nb + 1 + cell)."""
    lab = basin_lab.ravel().astype(np.int64).tolist()
    rl = recv.tolist()
    for c in order:
        if lab[c]:
            continue
        r = rl[c]
        lab[c] = nb + 1 + c if r < 0 else lab[r]
    return np.array(lab)


def basin_exit(recv, lab_basin, b, cells):
    """First cell downstream of basin b."""
    rl = recv
    c = int(cells[0])
    for _ in range(len(rl)):
        r = int(rl[c])
        if r < 0:
            return -1
        if lab_basin[r] != b:
            return r
        c = r
    return -1




WATER_DESCRIPTIONS = {
    "terrain": (
        "Terrain: mesh, Brep, surface or point cloud\n"
        "(List Access, GeometryBase)."),
    "cell": (
        "Raster size for the water calculation in model\n"
        "units. Empty = automatic, about 500 cells on the\n"
        "longer side. Smaller = finer detail (narrow channels,\n"
        "small ditches) but slower; larger = only the big\n"
        "valleys. The results are drawn on your terrain, not\n"
        "on the raster."),
    "min_depth": (
        "How deep a hollow must be to hold water as a pond,\n"
        "in model units. Flow ends in such ponds; shallower\n"
        "hollows are filled and the water runs on through\n"
        "them. Empty = automatic: 4 x the roughness of the\n"
        "terrain (scan or survey noise), at least 1 cm.\n"
        "Larger = fewer ponds, longer lines and streams;\n"
        "raise it if lines stop on a flat valley floor."),
}


class WGrid(object):
    """Raster of cell centres for the water calculation."""

    def __init__(self, lo, hi, cell, max_cells=1000000):
        w = max(hi[0] - lo[0], 1e-9)
        d = max(hi[1] - lo[1], 1e-9)
        if cell <= 0:
            cell = max(w, d) / 500.0
        self.raised = False
        if (w / cell) * (d / cell) > max_cells:
            cell = math.sqrt(w * d / max_cells)
            self.raised = True
        self.cell = cell
        self.nx = max(2, int(math.ceil(w / cell)) + 1)
        self.ny = max(2, int(math.ceil(d / cell)) + 1)
        self.xs = lo[0] + np.arange(self.nx) * cell
        self.ys = lo[1] + np.arange(self.ny) * cell

    def index_of(self, x, y):
        i = int(round((x - self.xs[0]) / self.cell))
        j = int(round((y - self.ys[0]) / self.cell))
        return j, i

    def inside(self, j, i):
        return 0 <= j < self.ny and 0 <= i < self.nx

    def rc(self, xy):
        """Fractional (row, col) of world xy."""
        return ((xy[:, 1] - self.ys[0]) / self.cell,
                (xy[:, 0] - self.xs[0]) / self.cell)

    def world(self, rc):
        """(k, 2) row/col -> (k, 2) world xy."""
        return np.column_stack([self.xs[0] + rc[:, 1] * self.cell,
                                self.ys[0] + rc[:, 0] * self.cell])

    def sample(self, grid, xy, order=1):
        r, c = self.rc(xy)
        return ndimage.map_coordinates(grid, [r, c], order=order,
                                       mode="nearest")


def water_setup(route=True, max_cells=1000000, name="terrain",
                grid=None):
    """Load terrain, raster, routing. -> dict or None.
    grid: use this raster (to compare two terrains cell by
    cell)."""
    mesh = load_surface(name)
    if mesh is None:
        if name == "terrain":
            remark("Connect a terrain to 'terrain'.")
        return None
    V, T = mesh_tris(mesh)
    idx = TriIndex(V, T)
    lo, hi = V[:, :2].min(0), V[:, :2].max(0)
    g = grid or WGrid(lo, hi, get_opt("cell", 0.0, float),
                      max_cells)
    if grid is None and g.raised and get_opt("cell", 0.0, float) > 0:
        warn("'cell' raised to {:.3f} to keep the raster "
             "manageable.".format(g.cell))
    show_progress(0.05, "reading the terrain")
    zz = raster_heights(V, T, g.xs[0], g.ys[0], g.cell, g.nx,
                        g.ny)
    ok = ~np.isnan(zz)
    if ok.sum() < 9:
        error("The terrain could not be sampled from above.")
        return None
    s = m_per_unit()
    cell_m2 = (g.cell * s) ** 2
    if not route:
        return {"mesh": mesh, "V": V, "T": T, "idx": idx, "g": g,
                "zz": zz, "ok": ok, "s": s, "cell_m2": cell_m2}
    min_depth = get_opt("min_depth", 0.0, float)
    if min_depth <= 0:
        min_depth = auto_min_depth(zz, ok, s)
    noise = min_depth / 4.0
    paths = river_cells(g, zz, ok, load_curves("rivers"),
                        min_depth)
    riv = np.zeros(zz.shape, dtype=bool)
    for j, i in paths:
        riv[j, i] = True
    zr, n_flat = route_surface(zz, ok, g.cell, noise, riv)
    if paths:
        zr = carve_rivers(zr, zz, ok, paths, g.cell, noise)
    show_progress(0.15, "water routing")
    filled, recv, order = flow_routing(zr, g.cell, True)
    show_progress(0.6, "water accumulation")
    acc_d8 = accumulate(recv, order, ok * cell_m2)
    acc = mfd_accumulate(filled, recv, order, ok * cell_m2, g.cell)
    show_progress(0.8, "ponds")
    depth = np.where(ok, filled - zr, 0.0)
    w_md = min_depth
    lab_all, n_all = label_regions(depth > 1e-9)
    basins = []
    for k in range(1, n_all + 1):
        m = lab_all == k
        dmax = float(depth[m].max())
        if dmax < min_depth:
            continue
        basins.append({"mask": m, "dmax": dmax,
                       "level": float(filled[m].max())})
    basins.sort(key=lambda b: -b["level"])
    basin_lab = np.zeros(zz.shape, dtype=np.int64)
    for b_id, b in enumerate(basins, 1):
        basin_lab[b["mask"]] = b_id
        b["id"] = b_id
        b["vol"] = float(depth[b["mask"]].sum()) * cell_m2 * s
        b["area"] = float(b["mask"].sum()) * cell_m2
    return {"mesh": mesh, "V": V, "T": T, "idx": idx, "g": g,
            "zz": zz, "ok": ok, "s": s,
            "cell_m2": cell_m2, "filled": filled, "recv": recv,
            "order": order, "acc": acc, "acc_d8": acc_d8,
            "depth": depth, "basins": basins,
            "basin_lab": basin_lab, "min_depth": w_md,
            "zr": zr, "n_flat": n_flat,
            "n_rivers": len(paths)}


def river_cells(g, zz, ok, crvs, min_depth):
    """The raster cells along every river curve, in flow
    direction. -> list of (rows, columns)."""
    res = []
    for c in crvs:
        P = curve_polyline(c, g.cell)[:, :2]
        L = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        n = int(L[-1] / (0.4 * g.cell)) + 2
        t = np.linspace(0.0, L[-1], n)
        r, q = g.rc(np.column_stack([np.interp(t, L, P[:, 0]),
                                     np.interp(t, L, P[:, 1])]))
        j = np.rint(r).astype(np.int64)
        i = np.rint(q).astype(np.int64)
        ins = (j >= 0) & (j < g.ny) & (i >= 0) & (i < g.nx)
        ins[ins] = ok[j[ins], i[ins]]
        # one run per part on the terrain, every cell once
        lab, m = ndimage.label(ins)
        for k in range(1, m + 1):
            a, b = j[lab == k], i[lab == k]
            new = np.r_[True, (np.diff(a) != 0)
                        | (np.diff(b) != 0)]
            a, b = a[new], b[new]
            if a.size < 2:
                continue
            z = zz[a, b]
            x = np.arange(a.size) - (a.size - 1) / 2.0
            rise = float((x * z).sum() / (x * x).sum()) * a.size
            if rise > 4.0 * min_depth:      # drawn uphill
                a, b = a[::-1], b[::-1]
            res.append((a, b))
    return res


def carve_rivers(zr, zz, ok, paths, cell, noise):
    """Lower the routing surface along the rivers, so that each
    falls all the way: through the dam above a culvert, under a
    bridge, over a flat floor. A river goes on from the lowest
    level of the ones that reach its start."""
    low = np.where(ok, np.fmin(zr, zz), np.inf)
    low = ndimage.minimum_filter(low, 3, mode="nearest")
    n = len(paths)
    start, left = {}, [0] * n
    for k, (j, i) in enumerate(paths):
        start.setdefault((int(j[0]), int(i[0])), []).append(k)
    down = []
    for k, (j, i) in enumerate(paths):
        d = [q for q in start.get((int(j[-1]), int(i[-1])), [])
             if q != k]
        down.append(d)
        for q in d:
            left[q] += 1
    top = [np.inf] * n          # level that arrives at the start
    todo = [k for k in range(n) if left[k] == 0]
    done = [False] * n
    zr = zr.copy()
    grid = zr.shape
    fall = 1e-4 * cell          # per cell, so nothing stays flat
    rest = iter(range(n))
    while True:
        if not todo:            # a loop: go on anywhere
            k = next((q for q in rest if not done[q]), None)
            if k is None:
                break
            todo.append(k)
        k = todo.pop()
        if done[k]:
            continue
        done[k] = True
        j, i = paths[k]
        z = low[j, i] - noise
        z[0] = min(z[0], top[k])
        m = np.arange(z.size) * fall
        z = np.minimum.accumulate(z + m) - m
        zr[j, i] = np.fmin(zr[j, i], z)
        # the cells beside it too, or a dam closes over the cut
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                a = np.clip(j + dj, 0, grid[0] - 1)
                b = np.clip(i + di, 0, grid[1] - 1)
                np.fmin.at(zr, (a, b), z + 0.5 * noise)
        for q in down[k]:
            top[q] = min(top[q], float(z[-1]))
            left[q] -= 1
            if left[q] == 0:
                todo.append(q)
    zr[~ok] = np.nan
    return zr


def river_note(w):
    n = w.get("n_rivers", 0)
    return ["the water follows {} river curve(s)".format(n)] \
        if n else []


def route_surface(zz, ok, cell, noise, rivers=None):
    """Heights for routing water across flat ground.

    On flat valley floors the measured heights are mostly noise,
    and water would spread in many parallel threads. There the
    floor is smoothed (keeping its fall down the valley) and
    tilted slightly away from the higher ground on either side
    and towards lower ground (a channel), so the water gathers
    in the channel or, without one, in the middle of the floor
    and runs down it as one river (after Garbrecht & Martz
    1997).
    rivers: cells of known rivers, they count as the channel.
    -> (heights, number of flat cells)."""
    if ok.sum() < 50:
        return zz, 0
    hole = ~ok
    if hole.any():
        ii = ndimage.distance_transform_edt(
            hole, return_distances=False, return_indices=True)
        zf = zz[ii[0], ii[1]]
    else:
        zf = zz
    s2 = ndimage.gaussian_filter(zf, 2.0, mode="nearest")
    gy, gx = np.gradient(s2, cell)
    slope = np.hypot(gx, gy)
    thr = max(3.0 * noise / cell, 0.005)
    flat = ok & (slope < thr)
    flat = ndimage.binary_opening(flat, iterations=2)
    riv = np.zeros(ok.shape, dtype=bool) if rivers is None \
        else rivers & ok
    flat &= ~riv
    lab, n = ndimage.label(flat)
    if n == 0:
        return zz, 0
    size = ndimage.sum(flat, lab, np.arange(1, n + 1))
    big = np.zeros(n + 1, dtype=bool)
    big[1:] = size >= 100
    flat = big[lab]
    if not flat.any():
        return zz, 0
    # level of the nearest flat cell, seen from every cell
    jj = ndimage.distance_transform_edt(
        ~flat, return_distances=False, return_indices=True)
    lvl = s2[jj[0], jj[1]]
    high = ~flat & ok & (s2 > lvl + noise)
    low = (~flat & ok & (s2 < lvl - noise)) | riv
    d_high = ndimage.distance_transform_edt(~high) * cell \
        if high.any() else np.zeros(zz.shape)
    # towards lower ground (a channel, the valley exit)
    d_low = ndimage.distance_transform_edt(~low) * cell \
        if low.any() else np.zeros(zz.shape)
    # smooth the floor with floor cells only: the slopes
    # beside it must not lift its edges
    fw = flat.astype(float)
    s6 = ndimage.gaussian_filter(np.where(flat, zf, 0.0), 6.0,
                                 mode="nearest")
    s6 = s6 / np.maximum(ndimage.gaussian_filter(
        fw, 6.0, mode="nearest"), 1e-9)
    # tilt by at most 2 x the noise: enough to give the floor a
    # direction, too little to lift it above a real channel or
    # the foot of a slope (heights are only ever lowered)
    lab, n = ndimage.label(flat)
    idx = np.arange(1, n + 1)
    mh = np.r_[1.0, np.maximum(ndimage.maximum(d_high, lab, idx),
                               1e-9)]
    ml = np.r_[1.0, np.maximum(ndimage.maximum(d_low, lab, idx),
                               1e-9)]
    th = d_high / mh[lab]
    tl = 1.0 - d_low / ml[lab] if low.any() else 0.0 * th
    # cross tilt about as steep as the fall down the valley, so
    # water reaches the river within about one floor width
    gy6, gx6 = np.gradient(s6, cell)
    fall = np.r_[0.0, ndimage.median(np.hypot(gx6, gy6), lab, idx)]
    amp_h = np.maximum(noise, fall * mh)
    # the pull towards lower ground is the stronger one: a
    # channel off the middle of the floor still wins
    amp_l = np.maximum(noise, 2.5 * fall * ml)
    zr = zz.copy()
    zr[flat] = s6[flat] - (amp_h[lab] * th + amp_l[lab] * tl)[flat]
    # the banks of a channel next to the floor are kept below
    # the lowered floor beside them, so water can run in
    dist_f, near = ndimage.distance_transform_edt(
        ~flat, return_indices=True)
    bank = low & (dist_f <= 10)
    if bank.any():
        zn = zr[near[0], near[1]] - noise * dist_f / 10.0
        zr[bank] = np.minimum(zz[bank], zn[bank])
    return zr, int(flat.sum())


def auto_min_depth(zz, ok, s):
    """Depressions shallower than the roughness of the terrain
    are noise (scan or survey), not ponds: 4 x the typical
    height noise, at least 1 cm."""
    zf = np.where(ok, zz, np.nanmean(zz))
    r = zf - ndimage.gaussian_filter(zf, 1.5, mode="nearest")
    r = r[ok]
    if r.size == 0:
        return 0.01 / s
    noise = 1.4826 * float(np.median(np.abs(r - np.median(r))))
    return max(0.01 / s, 4.0 * noise)


def film_ground_of(w):
    """The height raster a film was made on, so Export Video
    can show it without a 'terrain'."""
    g = w["g"]
    return {"x0": float(g.xs[0]), "y0": float(g.ys[0]),
            "cell": float(g.cell),
            "z": np.where(w["ok"], w["zz"], np.nan).astype(
                np.float32)}


def display_mesh(w):
    """The input terrain as triangles, refined where it is much
    coarser than the raster, so colours show the detail."""
    V, T = w["V"], w["T"]
    cell = w["g"].cell
    for _ in range(4):
        e = np.hypot(*(V[T[:, 0], :2] - V[T[:, 1], :2]).T)
        if e.size == 0 or np.median(e) <= 2.5 * cell \
                or T.shape[0] * 4 > 2000000:
            break
        V, T, _ = split_tris(V, T, np.ones(T.shape[0], bool))
        # new vertices onto the terrain surface
        zt = w["idx"].height_at(V[:, :2])
        V[:, 2] = np.where(np.isnan(zt), V[:, 2], zt)
    return V, T


def colored_terrain(w, values, colorize):
    """Input terrain with vertex colours from a raster of
    values (sampled smoothly, no raster look)."""
    if "disp" not in w:
        w["disp"] = display_mesh(w)
    V, T = w["disp"]
    val = w["g"].sample(np.nan_to_num(values), V[:, :2])
    rgb = colorize(val)
    return build_mesh_rgb(V, np.column_stack([T, T[:, 2]]), rgb)


def on_terrain_many(w, xys):
    """on_terrain for a list of xy arrays in one pass."""
    if not xys:
        return []
    n = [x.shape[0] for x in xys]
    z = on_terrain(w, np.vstack(xys))
    return np.split(z, np.cumsum(n)[:-1])


def on_terrain(w, xy):
    """Terrain height at world xy (exact, from the mesh)."""
    z = w["idx"].height_at(xy)
    bad = np.isnan(z)
    if bad.any():
        # off the mesh: height of the nearest cell with data,
        # never 0 (that made lines drop over the edge)
        if "zz_near" not in w:
            zz = w["zz"]
            hole = ~w["ok"] | np.isnan(zz)
            if hole.all():
                w["zz_near"] = np.zeros(zz.shape)
            else:
                ii = ndimage.distance_transform_edt(
                    hole, return_distances=False,
                    return_indices=True)
                w["zz_near"] = zz[ii[0], ii[1]]
        r, c = w["g"].rc(xy[bad])
        g = w["g"]
        ri = np.clip(np.rint(r).astype(int), 0, g.ny - 1)
        ci = np.clip(np.rint(c).astype(int), 0, g.nx - 1)
        z[bad] = w["zz_near"][ri, ci]
    return z


def smooth_curves(w, F, level, z=None, rounds=2, min_len=3):
    """Organic outline curves of raster field F at 'level'.

    z: None = draped on the terrain, number = flat at z."""
    g = w["g"]
    out = []
    for L in iso_lines(F, level):
        closed = L.shape[0] > 3 and np.allclose(L[0], L[-1])
        if L.shape[0] < min_len:
            continue
        P = chaikin_xy(L, rounds, closed)
        xy = g.world(P)
        if z is None:
            zz = on_terrain(w, xy)
        else:
            zz = np.full(xy.shape[0], float(z))
        pts = [rg.Point3d(float(a), float(b), float(c))
               for (a, b), c in zip(xy.tolist(), zz.tolist())]
        if closed and len(pts) > 4:
            crv = rg.NurbsCurve.Create(True, 3, pts[:-1])
        elif len(pts) > 3:
            crv = rg.Curve.CreateInterpolatedCurve(pts, 3)
        else:
            crv = rg.PolylineCurve(pts)
        if crv is not None:
            out.append(crv)
    return out


def accumulation_values(w):
    la = np.log10(np.maximum(w["acc"], w["cell_m2"]))
    la = la.reshape(w["zz"].shape)
    # a pond collects everything: one colour, no flat stripes
    for b in w["basins"]:
        la[b["mask"]] = la[b["mask"]].max()
    return la


def accumulation_mesh(w):
    la = accumulation_values(w)
    ok = w["ok"]
    lo = float(la[ok].min())
    hi = float(la[ok].max())

    def col(v):
        t = np.clip((v - lo) / max(hi - lo, 1e-9), 0, 1)
        return ramp(t, PAL_WATER)
    return colored_terrain(w, la, col), legend_ramp(
        "upstream area", 10 ** lo, 10 ** hi, "m2", PAL_WATER,
        ["log scale"])


def flow_paths(w, seeds_xy, step=0.4, stop=None):
    """Continuous steepest-descent lines on the smoothed
    terrain, traced for all start points at once (RK2).

    -> list of (k, 2) world xy arrays."""
    g = w["g"]
    zs = np.where(w["ok"], w.get("zr", w["zz"]), np.nan)
    # fill only small pits, keep real basins
    small = (w["depth"] > 0) & (w["basin_lab"] == 0)
    zs = np.where(small, w["filled"], zs)
    zs = fill_edges(zs, 3)
    zs = np.where(np.isnan(zs), np.nanmax(zs), zs)
    zs = ndimage.gaussian_filter(zs, 1.2, mode="nearest")
    gr, gc = np.gradient(zs)
    r, c = g.rc(seeds_xy)
    P = np.column_stack([r, c]).astype(float)
    m = P.shape[0]
    act = np.ones(m, dtype=bool)
    rec_i = [np.arange(m)]
    rec_p = [P.copy()]
    ny, nx = zs.shape
    max_steps = int(4 * (nx + ny) / step)
    zprev = ndimage.map_coordinates(zs, P.T, order=1)
    stopm = None if stop is None else stop.astype(float)
    okf = w["ok"].astype(float)
    soft = np.zeros(m, dtype=bool)

    def grad(Q):
        a = ndimage.map_coordinates(gr, Q.T, order=1,
                                    mode="nearest")
        b = ndimage.map_coordinates(gc, Q.T, order=1,
                                    mode="nearest")
        return a, b
    for it_ in range(max_steps):
        if it_ % 20 == 0:
            show_progress(0.8 + 0.2 * it_ / float(max_steps),
                          "flow lines")
        if not act.any():
            break
        ia = np.flatnonzero(act)
        Q = P[ia]
        a, b = grad(Q)
        n1 = np.hypot(a, b)
        flat = n1 < 1e-7
        n1 = np.maximum(n1, 1e-12)
        mid = Q - np.column_stack([a, b]) / n1[:, None] * step / 2
        a2, b2 = grad(mid)
        n2 = np.maximum(np.hypot(a2, b2), 1e-12)
        Qn = Q - np.column_stack([a2, b2]) / n2[:, None] * step
        zn = ndimage.map_coordinates(zs, Qn.T, order=1,
                                     mode="nearest")
        out_ = ((Qn[:, 0] < 0) | (Qn[:, 0] > ny - 1)
                | (Qn[:, 1] < 0) | (Qn[:, 1] > nx - 1))
        up = zn >= zprev[ia] - 1e-12
        # stop at the edge of the data: the padded border has
        # no real terrain under it
        off = ndimage.map_coordinates(
            okf, Qn.T, order=0, mode="constant", cval=0) < 0.5
        move = ~(flat | out_ | up | off)
        end = ~move
        # stuck on flat ground (not at the edge): continue
        # along the routing below
        soft[ia[(flat | up) & ~(out_ | off)]] = True
        if stopm is not None:
            hit = ndimage.map_coordinates(stopm, Qn.T, order=0,
                                          mode="nearest") > 0.5
            end |= hit & move
        P[ia[move]] = Qn[move]
        zprev[ia[move]] = zn[move]
        rec_i.append(ia[move])
        rec_p.append(Qn[move])
        act[ia[end]] = False
    I = np.concatenate(rec_i)
    Pp = np.vstack(rec_p)
    o = np.argsort(I, kind="stable")
    I, Pp = I[o], Pp[o]
    cut = np.flatnonzero(np.diff(I)) + 1
    lines = []
    ids = I[np.r_[0, cut]] if I.size else I
    for k, L in zip(ids.tolist(), np.split(Pp, cut)):
        if soft[k]:
            L = continue_on_flats(w, L, stop)
        if L.shape[0] < 4:
            continue
        lines.append(g.world(L))
    return lines


def continue_on_flats(w, L, stop):
    """Where the terrain gets too flat for the steepest-descent
    line, follow the flow routing (which also crosses flat
    valley floors and filled pits) to the edge or a basin."""
    g = w["g"]
    recv = w["recv"]
    ok = w["ok"].ravel()
    st = None if stop is None else stop.ravel()
    j = int(np.clip(round(L[-1, 0]), 0, g.ny - 1))
    i = int(np.clip(round(L[-1, 1]), 0, g.nx - 1))
    c = j * g.nx + i
    tail = []
    seen = set()
    for _ in range(g.nx * g.ny):
        if c in seen or not ok[c]:
            break
        seen.add(c)
        if st is not None and st[c]:
            break
        r = int(recv[c])
        if r < 0:
            break
        tail.append(divmod(r, g.nx))
        c = r
    if not tail:
        return L
    T = np.array(tail, dtype=float)
    # smooth the 8-direction steps of the routing a little
    if T.shape[0] > 4:
        T = chaikin_xy(T, 2, False)
    return np.vstack([L, T])


def _fill(z, vol, hi, k, st, depth=0):
    """Fill region z (inf = outside) with vol. -> water level
    per cell (NaN = dry); every pool keeps its own level."""
    lev = np.full(z.shape, np.nan)
    lab, n = ndimage.label(z < hi, structure=st)
    if n == 0 or vol <= 0:
        return lev
    comps = []
    for c in range(1, n + 1):
        m = lab == c
        comps.append((float(z[m].min()), m))
    comps.sort(key=lambda t: t[0])
    rest = vol
    for zmin, m in comps:
        if rest <= 0:
            break
        cap = float((hi - z[m]).sum()) * k
        if rest >= cap:
            lev[m] = hi
            rest -= cap
            continue
        a, b = zmin, hi
        zc = np.where(m, z, np.inf)
        for _ in range(45):
            mid = (a + b) / 2.0
            r = zc < mid
            if float((mid - zc[r]).sum()) * k < rest:
                a = mid
            else:
                b = mid
        level = (a + b) / 2.0
        wet = zc < level
        _, n2 = ndimage.label(wet, structure=st)
        if n2 <= 1 or depth >= 20:
            # one pool: it simply fills to this level
            lev[wet] = level
        else:
            sub = _fill(zc, rest, level, k, st, depth + 1)
            lev = np.where(np.isnan(sub), lev, sub)
        rest = 0.0
    return lev


def fill_basin(zz, mask, cell_m2, s, vol, hi):
    """Fill a depression with 'vol' m3. Water collects in the
    lowest pit first; when it is full up to the spill level of
    the depression, the next pit fills.
    -> water level per cell over the whole grid (NaN = dry)."""
    rows = np.flatnonzero(mask.any(1))
    cols = np.flatnonzero(mask.any(0))
    r0, r1 = rows[0], rows[-1] + 1
    c0, c1 = cols[0], cols[-1] + 1
    z = np.where(mask[r0:r1, c0:c1], zz[r0:r1, c0:c1], np.inf)
    st = np.ones((3, 3), dtype=bool)
    lev = np.full(zz.shape, np.nan)
    lev[r0:r1, c0:c1] = _fill(z, vol, hi, cell_m2 * s, st)
    return lev


# ================================================ zones, colours

def zone_raster(w, name_crv, name_val, default, table=None):
    """Parameter raster from closed curves and one value per
    curve. table: optional list mapping an index to a value."""
    crvs = [c for c in load_curves(name_crv) if c.IsClosed]
    vals = []
    for v in get_list(name_val):
        try:
            vals.append(float(v))
        except Exception:
            pass
    if crvs and not vals:
        warn("'{}' has curves but no values in '{}'; the default "
             "is used.".format(name_crv, name_val))
        crvs = []
    if crvs and len(vals) < len(crvs):
        vals += [vals[-1]] * (len(crvs) - len(vals))
    if table is not None:
        vals = [table[int(min(max(v, 0), len(table) - 1))]
                for v in vals]
        default = table[int(min(max(default, 0), len(table) - 1))]
    g = w["g"]
    polys = [curve_polyline(c, g.cell) for c in crvs]
    return zone_grid(g.xs, g.ys, polys, vals, default), len(polys)


def ramp_cols(v, lo, hi, pal):
    t = np.clip((v - lo) / max(hi - lo, 1e-12), 0, 1)
    return ramp(t, pal)


def class_cols(v, breaks, colors):
    idx = np.searchsorted(np.asarray(breaks), v, side="right")
    return np.asarray(colors, dtype=np.uint8)[idx]


def water_body(w, pm, h, colorize, f=2):
    """Closed mesh of the water in pool mask 'pm' at level h:
    flat top, terrain bottom, both meeting at the shoreline.
    -> (V, T, rgb) or None."""
    g = w["g"]
    jj, ii = np.nonzero(pm)
    if jj.size > 60000:
        f = 1
    j0, i0 = max(jj.min() - 2, 0), max(ii.min() - 2, 0)
    j1 = min(jj.max() + 3, g.ny)
    i1 = min(ii.max() + 3, g.nx)
    cs = g.cell / f
    ny, nx = (j1 - j0 - 1) * f + 1, (i1 - i0 - 1) * f + 1
    X, Y = np.meshgrid(g.xs[i0] + np.arange(nx) * cs,
                       g.ys[j0] + np.arange(ny) * cs)
    zf = on_terrain(w, np.column_stack([X.ravel(), Y.ravel()]))
    zf = zf.reshape(ny, nx)
    sub = pm[j0:j1, i0:i1]
    near = ndimage.binary_dilation(sub, iterations=1)
    nf = near[np.minimum(np.rint(np.arange(ny) / f).astype(int),
                         sub.shape[0] - 1)][
        :, np.minimum(np.rint(np.arange(nx) / f).astype(int),
                      sub.shape[1] - 1)]
    D = h - zf
    wet = (D > 0) & nf
    lab, n = ndimage.label(wet)
    if n == 0:
        return None
    core = sub[np.minimum(np.arange(ny) // f, sub.shape[0] - 1)][
        :, np.minimum(np.arange(nx) // f, sub.shape[1] - 1)]
    keep = np.unique(lab[core & wet])
    wet = np.isin(lab, keep[keep > 0])
    wet[0, :] = wet[-1, :] = wet[:, 0] = wet[:, -1] = False
    D = np.where(wet, np.maximum(D, 1e-9), np.minimum(D, -1e-9))
    D = np.where(wet, D, -np.maximum(np.abs(D), 1e-9))
    nn = ny * nx
    node = np.arange(nn).reshape(ny, nx)
    # vertices: top nodes, bottom nodes, edge points (lazy)
    V = [np.column_stack([X.ravel(), Y.ravel(), np.full(nn, h)]),
         np.column_stack([X.ravel(), Y.ravel(), zf.ravel()])]
    dep = [np.maximum(D.ravel(), 0), np.maximum(D.ravel(), 0)]
    edge = {}
    extra = []

    def ept(key, p, q):
        if key not in edge:
            dp, dq = D.flat[p], D.flat[q]
            t = dp / (dp - dq)
            x = X.flat[p] + (X.flat[q] - X.flat[p]) * t
            y = Y.flat[p] + (Y.flat[q] - Y.flat[p]) * t
            edge[key] = 2 * nn + len(extra)
            extra.append((x, y, h))
        return edge[key]
    inn = wet
    a = inn[:-1, :-1]
    b = inn[:-1, 1:]
    c = inn[1:, 1:]
    d = inn[1:, :-1]
    full = a & b & c & d
    some = (a | b | c | d) & ~full
    A, B = node[:-1, :-1][full], node[:-1, 1:][full]
    C, Dn = node[1:, 1:][full], node[1:, :-1][full]
    tris = [np.column_stack([A, B, C]), np.column_stack([A, C, Dn]),
            np.column_stack([A, C, B]) + nn,
            np.column_stack([A, Dn, C]) + nn]
    extra_t = []
    for j, i in zip(*np.nonzero(some)):
        cr = [(node[j, i], ("h", j, i)),
              (node[j, i + 1], ("v", j, i + 1)),
              (node[j + 1, i + 1], ("h", j + 1, i)),
              (node[j + 1, i], ("v", j, i))]
        top, bot = [], []
        for k in range(4):
            p, key = cr[k]
            q = cr[(k + 1) % 4][0]
            pin, qin = D.flat[p] > 0, D.flat[q] > 0
            if pin:
                top.append(p)
                bot.append(p + nn)
            if pin != qin:
                e = ept(key, p, q)
                top.append(e)
                bot.append(e)
        for k in range(1, len(top) - 1):
            extra_t.append((top[0], top[k], top[k + 1]))
            extra_t.append((bot[0], bot[k + 1], bot[k]))
    if extra_t:
        tris.append(np.array(extra_t, dtype=np.int64))
    T = np.vstack(tris)
    Va = np.vstack(V + ([np.array(extra)] if extra else []))
    da = np.concatenate(dep + [np.zeros(len(extra))])
    used = np.unique(T)
    remap = np.full(Va.shape[0], -1, dtype=np.int64)
    remap[used] = np.arange(used.size)
    return Va[used], remap[T], colorize(da[used])


# ===================================== land cover from the scan
SURF = [
    # name, colour, RUSLE C (None = 'c' input), cover for water
    ("forest", (52, 92, 62), 0.003, 1),
    ("shrubs", (110, 150, 92), 0.02, 1),
    ("meadow", (176, 204, 128), 0.02, 0),
    ("field / bare soil", (205, 172, 120), None, 2),
    ("road / paved", (160, 160, 158), 0.0, 5),
    ("building", (96, 96, 98), 0.0, 5),
    ("water", (110, 160, 210), 0.0, 5),
]
SURF_DESCRIPTIONS = {
    "surface": (
        "Classified scan of the site (swissSURFACE3D import\n"
        "with all classes, ideally coloured with SWISSIMAGE),\n"
        "List Access, GeometryBase. Gives the land cover:\n"
        "trees and shrubs from the vegetation height,\n"
        "buildings and water from the classes, meadow, field\n"
        "and roads from the colours. Zones still override."),
    "classes": (
        "LAS class of every 'surface' point: the 'classes'\n"
        "output of the import (List Access)."),
}


def _argb_np(colors, idx):
    sub = subset_colors(colors, idx)
    return np.array([c.ToArgb() for c in sub], dtype=np.int64)


def surface_cover(w, name="surface", cname="classes", res=1.0):
    """Land cover classes (index into SURF) on the water raster
    from a classified, coloured scan. -> (ny, nx) int or None."""
    xyz, colors = load_cloud(name)
    if xyz is None:
        return None
    raw = get_list(cname)
    cls = None
    if raw and len(raw) == xyz.shape[0]:
        cls = np.array([int(v) for v in raw], dtype=np.int64)
    elif raw:
        warn("'{}' has {} values for {} points; classes ignored."
             .format(cname, len(raw), xyz.shape[0]))
    g, zz, s = w["g"], w["zz"], w["s"]
    # statistics on cells of about 1 m
    k = max(1, int(math.ceil(res / s / g.cell)))
    cny, cnx = -(-g.ny // k), -(-g.nx // k)
    r, c = g.rc(xyz[:, :2])
    ri = np.rint(r).astype(np.int64)
    ci = np.rint(c).astype(np.int64)
    inn = (ri >= 0) & (ci >= 0) & (ri < g.ny) & (ci < g.nx)
    if not inn.any():
        warn("'surface' does not overlap the terrain.")
        return None
    sel = np.flatnonzero(inn)
    ri, ci = ri[sel], ci[sel]
    zg = np.nan_to_num(zz, nan=np.nanmin(zz))
    hgt = (xyz[sel, 2] - zg[ri, ci]) * s
    key = (ri // k) * cnx + ci // k
    n = cny * cnx
    cs = cls[sel] if cls is not None else np.where(
        hgt > 0.5, 3, 2)
    tot = np.bincount(key, minlength=n).astype(float)
    veg = np.isin(cs, (3, 4, 5))
    nveg = np.bincount(key[veg], minlength=n)
    nbld = np.bincount(key[cs == 6], minlength=n)
    nwat = np.bincount(key[cs == 9], minlength=n)
    vh = np.full(n, -np.inf)
    np.maximum.at(vh, key[veg], hgt[veg])
    out = np.full(n, -1, dtype=np.int64)
    ground = np.isin(cs, (2, 8, 11))
    # colours of the ground: meadow, field or road
    gsel = np.flatnonzero(ground)
    have_col = colors is not None and gsel.size > 0
    if have_col:
        if gsel.size > 400000:
            gsel = np.sort(np.random.default_rng(3).choice(
                gsel, 400000, replace=False))
        a = _argb_np(colors, sel[gsel])
        rgb = np.column_stack([(a >> 16) & 255, (a >> 8) & 255,
                               a & 255]).astype(float)
        gk = key[gsel]
        cnt = np.bincount(gk, minlength=n)
        m = [np.bincount(gk, weights=rgb[:, j], minlength=n)
             for j in range(3)]
        with np.errstate(invalid="ignore", divide="ignore"):
            R, G, B = (m[j] / cnt for j in range(3))
        mx = np.maximum(np.maximum(R, G), B)
        mn = np.minimum(np.minimum(R, G), B)
        sat = (mx - mn) / np.maximum(mx, 1)
        val = mx / 255.0
        exg = (2 * G - R - B) / np.maximum(R + G + B, 1)
        gc = np.where((exg > 0.03) & (G > 1.02 * R), 2, 3)
        gc = np.where((sat < 0.14) & (val > 0.3), 4, gc)
        gc = np.where(val < 0.16, 2, gc)
        gc[cnt == 0] = -1
    share = lambda x: x / np.maximum(tot, 1)
    has = tot > 0
    if have_col:
        out[has] = gc[has]
    out[has & (out < 0)] = 3 if not have_col else 2
    out[has & (share(nveg) > 0.25) & (vh > 0.5)] = 1
    out[has & (share(nveg) > 0.25) & (vh > 3.0)] = 0
    out[has & (share(nwat) > 0.4)] = 6
    out[has & (share(nbld) > 0.3)] = 5
    lab = out.reshape(cny, cnx)
    if (lab < 0).all():
        return None
    if (lab < 0).any():
        idx = ndimage.distance_transform_edt(
            lab < 0, return_distances=False, return_indices=True)
        lab = lab[idx[0], idx[1]]
    # majority filter: no single-cell speckles
    one = np.stack([ndimage.uniform_filter(
        (lab == j).astype(float), 3) for j in range(len(SURF))])
    lab = one.argmax(0)
    full = np.repeat(np.repeat(lab, k, 0), k, 1)[:g.ny, :g.nx]
    return full


def cover_rgb(cover):
    cols = np.array([c for _, c, _, _ in SURF], dtype=float)
    return cols[cover]


def colored_terrain_rgb(w, rgb):
    """Input terrain coloured from an RGB raster (ny, nx, 3),
    blended smoothly between cells."""
    if "disp" not in w:
        w["disp"] = display_mesh(w)
    V, T = w["disp"]
    g = w["g"]
    out = np.column_stack([g.sample(rgb[..., j], V[:, :2])
                           for j in range(3)])
    out = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    return build_mesh_rgb(V, np.column_stack([T, T[:, 2]]), out)


def cover_param(w, table, default):
    """Parameter raster per water cover: from the scan
    ('surface') where connected, zones on top. -> (grid, zones)"""
    if "cover" not in w:
        w["cover"] = surface_cover(w)
    zv, nz = zone_raster(w, "zones", "zone_cover", default, table)
    cov = w["cover"]
    if cov is None:
        return zv, nz
    idx = np.array([m for _, _, _, m in SURF])[cov]
    base = np.asarray(table, dtype=float)[idx]
    zm, _ = zone_raster(w, "zones", "zone_cover", -1.0)
    return np.where(zm >= 0, zv, base), nz


def net_colors(rgb):
    """(n, 3) RGB 0-255 -> .NET Color[] for clouds."""
    c = np.clip(np.rint(np.asarray(rgb, float)), 0,
                255).astype(np.uint32)
    v = np.uint32(0xFF000000) | (c[:, 0] << 16) | (c[:, 1] << 8)
    v = (v | c[:, 2]).view(np.int32).tolist()
    return System.Array[sd.Color]([sd.Color.FromArgb(x)
                                   for x in v])


PAL_TIME = [(0.0, (228, 168, 76)), (0.3, (206, 146, 70)),
            (0.55, (140, 160, 160)), (0.8, (44, 80, 126)),
            (1.0, (24, 32, 66))]
