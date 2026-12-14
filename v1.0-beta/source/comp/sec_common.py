

SEC_DESCRIPTIONS = {
    "terrain": (
        "Terrain: mesh, Brep, surface or point cloud\n"
        "(List Access, GeometryBase)."),
    "step": (
        "Sampling distance along the section in model units\n"
        "(0 = automatic, 1000 samples)."),
    "section": "Section line(s) on the terrain (3D).",
    "profile": (
        "Section drawn flat in the XZ plane: x = distance\n"
        "along the cut, z = height. Placed at 'origin'."),
    "length": "Length of the cut in plan, in m.",
    "zmin": "Lowest point of each section.",
    "zmax": "Highest point of each section.",
    "origin": (
        "Where the flat profiles are drawn (default: next to\n"
        "the terrain)."),
}


def sampler(mesh):
    """Function xy (n,2) -> z (n,) with NaN where no terrain.
    Works on the triangles in numpy: any mesh, also the
    coloured meshes of the water and erosion tools."""
    V, F, argb = mesh_arrays(mesh)
    T = triangles(F)
    idx = TriIndex(V, T)

    def f(xy):
        return idx.height_at(np.asarray(xy, float))
    f.V = V
    f.rgb = _rgb_of(argb) if argb is not None and \
        len(argb) == V.shape[0] else None
    return f


def colour_at(f, xy):
    """Terrain colour (n,3) at xy: nearest vertex."""
    if f.rgb is None:
        return None
    from scipy.spatial import cKDTree
    if not hasattr(f, "kd"):
        f.kd = cKDTree(f.V[:, :2])
    _, k = f.kd.query(np.asarray(xy, float))
    return f.rgb[k]


def cut_along(f, poly, step):
    """Sample along a plan polyline -> list of 3D point runs."""
    seg = np.diff(poly[:, :2], axis=0)
    L = np.hypot(seg[:, 0], seg[:, 1])
    total = float(L.sum())
    n = int(max(2, min(20000, total / step + 1)))
    s = np.linspace(0, total, n)
    cum = np.concatenate([[0], np.cumsum(L)])
    k = np.clip(np.searchsorted(cum, s, "right") - 1, 0, len(L) - 1)
    t = (s - cum[k]) / np.maximum(L[k], 1e-12)
    xy = poly[k, :2] + seg[k] * t[:, None]
    z = f(xy)
    runs, cur = [], []
    for i in range(n):
        if np.isnan(z[i]):
            if len(cur) > 1:
                runs.append(cur)
            cur = []
        else:
            cur.append((xy[i, 0], xy[i, 1], z[i], s[i]))
    if len(cur) > 1:
        runs.append(cur)
    return runs, total


def cut_grid(poly, step):
    """Sample positions along a plan polyline."""
    seg = np.diff(poly[:, :2], axis=0)
    L = np.hypot(seg[:, 0], seg[:, 1])
    total = float(L.sum())
    n = int(max(2, min(20000, total / step + 1)))
    s = np.linspace(0, total, n)
    cum = np.concatenate([[0], np.cumsum(L)])
    k = np.clip(np.searchsorted(cum, s, "right") - 1, 0, len(L) - 1)
    t = (s - cum[k]) / np.maximum(L[k], 1e-12)
    return poly[k, :2] + seg[k] * t[:, None], s, total


def longest_run(z):
    """Slice of the longest stretch without NaN."""
    ok = ~np.isnan(z)
    best, cur, b0, c0 = 0, 0, 0, 0
    for i, v in enumerate(ok.tolist()):
        if v:
            if cur == 0:
                c0 = i
            cur += 1
            if cur > best:
                best, b0 = cur, c0
        else:
            cur = 0
    return slice(b0, b0 + best)


def band_mesh(x, y, z, rgb, depth):
    """Coloured strip 'depth' deep under a profile in the XZ
    plane at y: the terrain colours along the cut."""
    n = x.size
    V = np.vstack([np.column_stack([x, np.full(n, y), z]),
                   np.column_stack([x, np.full(n, y), z - depth])])
    i = np.arange(n - 1)
    F = np.column_stack([i, i + 1, n + i + 1, n + i])
    return build_mesh_rgb(V, F, np.vstack([rgb, rgb]))


def section_outputs(f, polys, step, ox, oy, gap):
    sec, prof, length, zmin, zmax = [], [], [], [], []
    y = oy
    for poly in polys:
        runs, total = cut_along(f, poly, step)
        if not runs:
            sec.append([])
            prof.append([])
            length.append(round(total * m_per_unit(), 3))
            zmin.append(None)
            zmax.append(None)
            continue
        s3, p2 = [], []
        zs = []
        for r in runs:
            s3.append(rg.PolylineCurve(
                [rg.Point3d(a, b, c) for a, b, c, _ in r]))
            p2.append(rg.PolylineCurve(
                [rg.Point3d(ox + d, y, c) for a, b, c, d in r]))
            zs += [c for _, _, c, _ in r]
        sec.append(s3)
        prof.append(p2)
        length.append(round(total * m_per_unit(), 3))
        zmin.append(round(min(zs), 4))
        zmax.append(round(max(zs), 4))
        y -= gap
    return sec, prof, length, zmin, zmax


SEC_DESCRIPTIONS.update({
    "depth": (
        "Depth of the thin sectional model in model units:\n"
        "the 'cloud' output holds all terrain within half\n"
        "this distance on each side of the cut (default 1 m,\n"
        "0 = no cloud)."),
    "cloud": (
        "Thin point cloud along each cut, 'depth' deep, with\n"
        "the colours of the terrain (one branch per cut)."),
})


def _rgb_of(argb):
    a = np.asarray(argb, np.int64) & 0xFFFFFFFF
    return np.column_stack([(a >> 16) & 255, (a >> 8) & 255,
                            a & 255]).astype(float)


def _colors_of(rgb):
    c = np.clip(np.rint(rgb), 0, 255).astype(np.uint32)
    v = np.uint32(0xFF000000) | (c[:, 0] << 16) | (c[:, 1] << 8)
    v = (v | c[:, 2]).view(np.int32).tolist()
    return System.Array[sd.Color]([sd.Color.FromArgb(x)
                                   for x in v])


def slab_clouds(polys, depth, step):
    """Thin clouds 'depth' deep along plan polylines."""
    if depth <= 0:
        return None
    t = load_terrain("terrain")
    if t is None:
        return None
    half = depth / 2.0
    res = []
    if t.kind == "mesh":
        V, T = t.xyz, triangles(t.faces)
        e = np.linalg.norm(V[T[:, 0]] - V[T[:, 1]], axis=1)
        e = e[e > 0]
        sp = min(step, float(np.median(e)) / 2 if e.size else step)
        sp = max(sp, depth / 40.0)
        rgb = _rgb_of(t.argb) if t.argb is not None else None
    for poly in polys:
        lo = poly[:, :2].min(0) - half
        hi = poly[:, :2].max(0) + half
        if t.kind == "cloud":
            P = t.xyz
            idx = np.flatnonzero(
                (P[:, 0] >= lo[0]) & (P[:, 0] <= hi[0]) &
                (P[:, 1] >= lo[1]) & (P[:, 1] <= hi[1]))
            d, _ = seg_nearest(P[idx, :2], poly)
            idx = idx[d <= half]
            if idx.size == 0:
                res.append([])
                continue
            res.append([make_cloud(P[idx], t.colors, idx)
                        if t.colors is not None
                        else make_cloud(P[idx])])
            continue
        s = sp
        while ((hi - lo) / s).prod() > 4e6:
            s *= 1.5
        nx = int((hi[0] - lo[0]) / s) + 1
        ny = int((hi[1] - lo[1]) / s) + 1
        X, Y = np.meshgrid(lo[0] + np.arange(nx) * s,
                           lo[1] + np.arange(ny) * s)
        xy = np.column_stack([X.ravel(), Y.ravel()])
        d, _ = seg_nearest(xy, poly)
        near = d <= half
        if rgb is not None:
            z, col = raster_heights(V, T, lo[0], lo[1], s, nx, ny,
                                    attr=rgb)
            col = col.reshape(-1, 3)
        else:
            z, col = raster_heights(V, T, lo[0], lo[1], s, nx,
                                    ny), None
        z = z.ravel()
        ok = near & ~np.isnan(z)
        if not ok.any():
            res.append([])
            continue
        P = np.column_stack([xy[ok], z[ok]])
        res.append([make_cloud(P, _colors_of(col[ok]))
                    if col is not None else make_cloud(P)])
    return res


SEC_DESCRIPTIONS.update({
    "times": (
        "Time of every state when 'terrain' holds several\n"
        "states: numbers (years, minutes) or dates such as\n"
        "Wetness 'state_dates'. Used for the film and its\n"
        "time stamp (default 0, 1, 2 ...)."),
    "band": (
        "Strip under every profile in the colours of the\n"
        "terrain along the cut (only for coloured meshes or\n"
        "clouds, e.g. Wetness, Slope, Orthophoto)."),
    "film": (
        "With several states: the profile changing from state\n"
        "to state, for Export Video 'films'."),
})


def state_samplers(groups):
    """One sampler per state (groups from split_states)."""
    fs = []
    for k, g in enumerate(groups):
        if len(groups) > 1:
            stage(k, len(groups), "state {} of {}".format(
                k + 1, len(groups)))
        m = surface_of(g, quiet=True)
        if m is not None:
            fs.append(sampler(m))
    return fs


def state_sections(fs, polys, step, ox, oy, gap, times, date0):
    """Sections of every state along every cut.
    -> dict of outputs; trees have one branch per cut and one
    item per state."""
    zall = np.concatenate([f.V[:, 2] for f in fs])
    relief = float(zall.max() - zall.min()) or 1.0
    # the film exaggerates heights when the cut is long and flat
    lmax = max(np.hypot(*np.diff(p[:, :2], axis=0).T).sum()
               for p in polys)
    ex = 1
    for e in (1, 2, 5, 10, 20, 50, 100):
        ex = e
        if relief * 1.15 * e >= 0.2 * lmax:
            break
    res = dict(section=[], profile=[], band=[], length=[],
               zmin=[], zmax=[])
    layers = []
    y = oy
    fy = 0.0
    for poly in polys:
        xy, s, total = cut_grid(poly, step)
        Z = np.vstack([f(xy) for f in fs])
        C = [colour_at(f, xy) for f in fs]
        secs, profs, bands = [], [], []
        for k in range(len(fs)):
            r = longest_run(Z[k])
            if r.stop - r.start < 2:
                secs.append(None)
                profs.append(None)
                bands.append(None)
                continue
            zz = Z[k, r]
            secs.append(rg.PolylineCurve([
                rg.Point3d(a, b, c) for (a, b), c in
                zip(xy[r].tolist(), zz.tolist())]))
            profs.append(rg.PolylineCurve([
                rg.Point3d(ox + d, y, c) for d, c in
                zip(s[r].tolist(), zz.tolist())]))
            bands.append(band_mesh(ox + s[r], y, zz, C[k][r],
                                   relief * 0.04)
                         if C[k] is not None else None)
        res["section"].append(secs)
        res["profile"].append(profs)
        res["band"].append(bands)
        res["length"].append(round(total * m_per_unit(), 3))
        ok = ~np.isnan(Z)
        res["zmin"].append(round(float(Z[ok].min()), 4)
                           if ok.any() else None)
        res["zmax"].append(round(float(Z[ok].max()), 4)
                           if ok.any() else None)
        if ok.any():
            zb = float(Z[ok].min()) - 0.15 * relief
            layers.append({
                "type": "profiles", "s": s, "z": Z,
                "rgb": (np.stack(C).astype(np.float32)
                        if all(c is not None for c in C) else None),
                "times": list(times), "x0": 0.0, "y0": fy,
                "zb": zb, "exag": ex,
                "pts": [np.array([[0, fy, 0],
                                  [s[-1], fy + (float(
                                      Z[ok].max()) - zb) * ex,
                                   0]])]})
            fy -= (float(Z[ok].max()) - zb) * ex * 1.35
        y -= gap
    film = {"name": "section" if ex == 1 else
            "section, heights x{}".format(ex),
            "unit": "days" if date0 else
            ("" if get_list("times") else "state"), "t0": float(min(times)),
            "t1": float(max(times)), "legend": None,
            "flat": True, "layers": layers}
    if date0:
        film["date0"] = date0
    res["film"] = film_publish(film) if layers and \
        max(times) > min(times) else None
    return res
