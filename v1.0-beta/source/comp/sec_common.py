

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
    """Function xy (n,2) -> z (n,) with NaN where no terrain."""
    bb = mesh.GetBoundingBox(True)
    top = bb.Max.Z + 1.0
    ray = rg.Intersect.Intersection.MeshRay
    down = -rg.Vector3d.ZAxis

    def f(xy):
        z = np.full(xy.shape[0], np.nan)
        for k, (x, y) in enumerate(xy.tolist()):
            t = ray(mesh, rg.Ray3d(rg.Point3d(x, y, top), down))
            if t >= 0:
                z[k] = top - t
        return z
    return f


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
