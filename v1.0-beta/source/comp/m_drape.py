

DESCRIPTIONS = {
    "geo": (
        "The form to place: mesh, Brep, surface or SubD\n"
        "(List Access, GeometryBase)."),
    "factor": (
        "Height factor of the form (default 1). Negative =\n"
        "pressed into the ground."),
    "mode": (
        "0 = lift straight up (default)\n"
        "1 = offset along the terrain normal"),
    "fit": (
        "0 = keep the position of the form (default)\n"
        "1 = move it to the centre of the terrain\n"
        "2 = stretch it to the terrain's extent"),
    "blend": (
        "Transition in model units around the form, where its\n"
        "edge height fades into the terrain (default 0)."),
    "draped": "The form lying on the terrain.",
}
OUTPUT_NAMES = ["result", "draped", "cut", "fill", "net", "info"]


def terrain_heights(t):
    """Function xy -> terrain z, from the cloud or mesh."""
    P = t.xyz[t.edit] if t.edit.any() else t.xyz
    if t.kind == "mesh":
        idx = TriIndex(t.xyz, triangles(t.faces))
        return idx.height_at, P
    lo, hi = P[:, :2].min(0), P[:, :2].max(0)
    ras = Raster(lo, hi, auto_res(P), 4000000).from_points(P)
    zf = ras.filled()

    def f(xy):
        return ras.sample(zf, xy)
    return f, P


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t = load_terrain()
    fm = load_mesh("geo", True)
    if t is None or fm is None:
        remark("Connect 'terrain' and a form to 'geo'.")
        out["info"] = "Connect terrain and form."
        return out
    hz, P = terrain_heights(t)
    V, T = mesh_tris(fm)
    factor = get_opt("factor", 1.0, float)
    fit = get_opt("fit", 0, int)
    lo, hi = V[:, :2].min(0), V[:, :2].max(0)
    tlo, thi = P[:, :2].min(0), P[:, :2].max(0)
    xy = V[:, :2].copy()
    if fit == 1:
        xy += (tlo + thi) / 2 - (lo + hi) / 2
    elif fit == 2:
        span = np.maximum(hi - lo, 1e-9)
        xy = tlo + (xy - lo) / span * (thi - tlo)
    rel = (V[:, 2] - V[:, 2].min()) * factor
    zt = hz(xy)
    miss = np.isnan(zt)
    if miss.all():
        error("The form lies outside the terrain in plan. Use "
              "'fit' 1 or 2.")
        return out
    zt = np.where(miss, np.nanmin(zt), zt)
    D = np.column_stack([xy, zt + rel])
    if get_opt("mode", 0, int) == 1:
        e = auto_res(P) * 2
        gx = (hz(xy + (e, 0)) - hz(xy - (e, 0))) / (2 * e)
        gy = (hz(xy + (0, e)) - hz(xy - (0, e))) / (2 * e)
        n = np.column_stack([-np.nan_to_num(gx), -np.nan_to_num(gy),
                             np.ones(xy.shape[0])])
        n /= np.linalg.norm(n, axis=1)[:, None]
        D = np.column_stack([xy, zt]) + n * rel[:, None]
    draped = build_mesh(D, np.column_stack([T, T[:, 2]]))
    out["draped"] = draped
    idx = TriIndex(D, T)
    blend = max(0.0, get_opt("blend", 0.0, float))
    edge = None
    if blend > 0:
        loops = draped.GetNakedEdges() or []
        edge = [np.array([[q.X, q.Y, q.Z] for q in pl])
                for pl in loops]

    ins = get_inside()

    def op(xyz):
        z = xyz[:, 2].copy()
        hf = idx.height_at(xyz[:, :2])
        on = ~np.isnan(hf)
        if edge and ins:
            # blend inside the footprint, from the terrain at
            # the edge to the full form at 'blend' inside
            w = np.ones(xyz.shape[0])
            for poly in edge:
                near = bbox_near(xyz[:, :2], poly, blend) & on
                if not near.any():
                    continue
                d, _ = seg_nearest(xyz[near, :2], poly)
                w[near] = np.minimum(w[near],
                                     smoothstep(d / blend))
            z[on] = z[on] + (hf[on] - z[on]) * w[on]
            return z
        z[on] = hf[on]
        if edge:
            for poly in edge:
                near = bbox_near(xyz[:, :2], poly, blend) & ~on
                if not near.any():
                    continue
                d, ze = seg_nearest(xyz[near, :2], poly)
                lift = ze - hz(xyz[near, :2])
                w = smoothstep(1.0 - d / blend)
                z[near] = z[near] + np.nan_to_num(lift) * w
        return z
    elen = np.hypot(*(D[T[:, 0], :2] - D[T[:, 1], :2]).T)
    detail = float(np.median(elen)) if elen.size else None
    dlo, dhi = D[:, :2].min(0), D[:, :2].max(0)
    pad = 0.0 if ins else blend
    res = run_operation(op, "Drape: factor {:g}".format(factor),
                        detail, [pad_rect(dlo, dhi, pad)])
    res["draped"] = draped
    if miss.any():
        warn("{} vertices of the form lie outside the terrain."
             .format(int(miss.sum())))
    return res


safe_run(main, "Drape", DESCRIPTIONS)
