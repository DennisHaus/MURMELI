from numpy.lib.stride_tricks import sliding_window_view

DESCRIPTIONS = {
    "before": "First scan: point cloud or mesh (List Access).",
    "after": "Second scan of the same site (List Access).",
    "spacing": (
        "Distance between the vectors in model units\n"
        "(0 = automatic, about 25 across)."),
    "window": (
        "Size of the terrain patch that is searched, in model\n"
        "units (0 = twice the spacing). Larger = steadier,\n"
        "smaller = finer."),
    "search": (
        "Largest movement looked for, in model units\n"
        "(0 = half the window)."),
    "scale": (
        "Arrow length factor (default 1 = true length; 5\n"
        "draws small movements five times longer)."),
    "quality": (
        "Minimum match 0-1 (default 0.6). Places where the\n"
        "relief has no shape to follow are left out."),
    "cell": "Raster size in model units (0 = auto, ~400 across).",
    "vectors": "Arrows from the ground before to where it went.",
    "points": "Start of every arrow (on the first scan).",
    "moves": "Movement of every point as a vector (model units).",
    "lengths": "Length of every movement in m (3D).",
    "mesh": (
        "The second scan coloured by the movement, from paper\n"
        "(still) to vermilion and indigo (moved most)."),
    "legend": "Legend of the colours.",
}
OUTPUT_NAMES = ["vectors", "points", "moves", "lengths", "mesh",
                "legend", "info"]
PAL_MOVE = [(0.0, (236, 230, 212)), (0.3, (214, 176, 108)),
            (0.6, (176, 70, 42)), (1.0, (31, 45, 82))]


def to_raster(t, lo, cell, nx, ny):
    if t.kind == "mesh":
        return raster_heights(t.xyz, triangles(t.faces), lo[0],
                              lo[1], cell, nx, ny)
    ras = Raster((lo[0] - cell / 2, lo[1] - cell / 2),
                 (lo[0] + (nx - 0.5) * cell,
                  lo[1] + (ny - 0.5) * cell), cell,
                 max_cells=10 ** 9)
    ras.from_points(t.xyz)
    z = ras.z[:ny, :nx]
    have = ~np.isnan(z)
    near = ndimage.binary_closing(have, iterations=2) | have
    if (~have).any() and have.any():
        idx = ndimage.distance_transform_edt(
            ~have, return_distances=False, return_indices=True)
        z = np.where(near & ~have, z[idx[0], idx[1]], z)
    return z


def ncc_shift(A, B):
    """Best shift of patch A inside B -> (di, dj, score) with
    sub-pixel refinement; di, dj relative to the centre."""
    h, w = A.shape
    a = A - A.mean()
    na = np.sqrt((a * a).sum())
    if na < 1e-9:
        return None
    W = sliding_window_view(B, (h, w))          # (sy, sx, h, w)
    m = W.mean(axis=(2, 3), keepdims=True)
    Wc = W - m
    num = np.einsum("ijkl,kl->ij", Wc, a)
    den = np.sqrt((Wc * Wc).sum(axis=(2, 3))) * na
    with np.errstate(invalid="ignore", divide="ignore"):
        S = num / den
    S = np.nan_to_num(S, nan=-1.0)
    j, i = np.unravel_index(int(np.argmax(S)), S.shape)
    best = float(S[j, i])

    def sub(sm, s0, sp):
        d = sm - 2 * s0 + sp
        return 0.0 if abs(d) < 1e-12 else 0.5 * (sm - sp) / d
    dj = sub(S[j - 1, i], S[j, i], S[j + 1, i]) \
        if 0 < j < S.shape[0] - 1 else 0.0
    di = sub(S[j, i - 1], S[j, i], S[j, i + 1]) \
        if 0 < i < S.shape[1] - 1 else 0.0
    cy, cx = (S.shape[0] - 1) / 2.0, (S.shape[1] - 1) / 2.0
    return (i + di - cx, j + dj - cy, best)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t0 = load_terrain("before")
    t1 = load_terrain("after")
    if t0 is None or t1 is None:
        remark("Connect the first scan to 'before' and the second "
               "to 'after'.")
        out["info"] = "Connect two scans."
        return out
    s = m_per_unit()
    lo = np.maximum(t0.xyz[:, :2].min(0), t1.xyz[:, :2].min(0))
    hi = np.minimum(t0.xyz[:, :2].max(0), t1.xyz[:, :2].max(0))
    if (hi <= lo).any():
        error("The two scans do not overlap in plan.")
        return out
    size = float(max(hi - lo))
    cell = get_opt("cell", 0.0, float)
    if cell <= 0:
        cell = size / 400.0
        if t0.kind == "cloud":
            cell = max(cell, auto_res(t0.xyz))
    nx = int((hi[0] - lo[0]) / cell) + 1
    ny = int((hi[1] - lo[1]) / cell) + 1
    Z0 = to_raster(t0, lo, cell, nx, ny)
    Z1 = to_raster(t1, lo, cell, nx, ny)
    sp = get_opt("spacing", 0.0, float) or size / 25.0
    win = get_opt("window", 0.0, float) or 2.0 * sp
    sr = get_opt("search", 0.0, float) or win / 2.0
    wpx = max(5, int(round(win / cell)) | 1)
    rpx = max(2, int(math.ceil(sr / cell)))
    qmin = min(0.99, max(0.0, get_opt("quality", 0.6, float)))
    scale = get_opt("scale", 1.0, float) or 1.0
    # relief texture: heights minus their smooth trend
    sig = max(1.0, wpx / 3.0)
    F0 = np.nan_to_num(Z0 - ndimage.gaussian_filter(
        np.nan_to_num(Z0, nan=np.nanmean(Z0)), sig))
    F1 = np.nan_to_num(Z1 - ndimage.gaussian_filter(
        np.nan_to_num(Z1, nan=np.nanmean(Z1)), sig))
    hw = wpx // 2
    pts, mv, ln, ok_q = [], [], [], 0
    lift = size * 0.002
    arrows = []
    step = max(1, int(round(sp / cell)))
    for j in range(hw + rpx, ny - hw - rpx, step):
        for i in range(hw + rpx, nx - hw - rpx, step):
            if np.isnan(Z0[j, i]):
                continue
            A = F0[j - hw:j + hw + 1, i - hw:i + hw + 1]
            if np.isnan(Z0[j - hw:j + hw + 1,
                           i - hw:i + hw + 1]).any():
                continue
            B = F1[j - hw - rpx:j + hw + rpx + 1,
                   i - hw - rpx:i + hw + rpx + 1]
            r = ncc_shift(A, B)
            if r is None or r[2] < qmin:
                continue
            ok_q += 1
            dx, dy = r[0] * cell, r[1] * cell
            x0 = lo[0] + i * cell
            y0 = lo[1] + j * cell
            z0 = float(Z0[j, i])
            z1 = ndimage.map_coordinates(
                np.nan_to_num(Z1, nan=z0),
                [[j + r[1]], [i + r[0]]], order=1)[0]
            dz = float(z1) - z0
            pts.append((x0, y0, z0))
            mv.append((dx, dy, dz))
            ln.append(math.sqrt(dx * dx + dy * dy + dz * dz) * s)
    if not pts:
        warn("No place matched; lower 'quality' or raise "
             "'window'.")
        out["info"] = "No matches."
        return out
    P = np.array(pts)
    M = np.array(mv)
    L = np.array(ln)
    top = max(float(np.percentile(L, 98)), 1e-9)
    for (x, y, z), (dx, dy, dz), l in zip(P, M, L):
        if l < 1e-6:
            continue
        a = np.array([x, y, z + lift])
        b = a + scale * np.array([dx, dy, dz])
        d = b - a
        n = np.linalg.norm(d)
        u = d / n
        side = np.cross(u, [0, 0, 1.0])
        if np.linalg.norm(side) < 1e-9:
            side = np.array([1.0, 0, 0])
        side /= np.linalg.norm(side)
        hl = 0.28 * n
        h1 = b - u * hl + side * hl * 0.5
        h2 = b - u * hl - side * hl * 0.5
        arrows.append(rg.PolylineCurve([rg.Point3d(*a),
                                        rg.Point3d(*b)]))
        arrows.append(rg.PolylineCurve([rg.Point3d(*h1),
                                        rg.Point3d(*b),
                                        rg.Point3d(*h2)]))
    out["vectors"] = arrows
    out["points"] = [rg.Point3d(*p) for p in P.tolist()]
    out["moves"] = [rg.Vector3d(*m) for m in M.tolist()]
    out["lengths"] = [round(float(l), 4) for l in L]
    # colour the second scan by the interpolated movement
    from scipy.interpolate import griddata
    V1 = t1.xyz
    mag = griddata(P[:, :2], L, V1[:, :2], method="linear")
    mag = np.where(np.isnan(mag), 0.0, mag)
    rgb = ramp(np.clip(mag / top, 0, 1), PAL_MOVE)
    argb = (0xFF000000 | (rgb[:, 0].astype(np.int64) << 16) |
            (rgb[:, 1].astype(np.int64) << 8) |
            rgb[:, 2].astype(np.int64))
    if t1.kind == "mesh":
        out["mesh"] = build_mesh(V1, t1.faces, argb)
    else:
        a32 = argb.astype(np.uint32).view(np.int32).tolist()
        out["mesh"] = make_cloud(V1, System.Array[sd.Color](
            [sd.Color.FromArgb(v) for v in a32]))
    out["legend"] = legend_ramp("movement", 0.0, top, "m",
                                PAL_MOVE)
    hz = np.hypot(M[:, 0], M[:, 1]) * s
    out["info"] = "\n".join([
        "{} vectors ({} places matched of the grid)".format(
            len(pts), ok_q),
        "movement: median {:.3f} m, largest {:.3f} m".format(
            float(np.median(L)), float(L.max())),
        "sideways up to {:.3f} m, up/down {:.3f} to {:.3f} m"
        .format(float(hz.max()), float(M[:, 2].min() * s),
                float(M[:, 2].max() * s)),
        "window {:.3g}, search {:.3g}, raster cell {:.3g}".format(
            wpx * cell, rpx * cell, cell),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Displacement", DESCRIPTIONS)
