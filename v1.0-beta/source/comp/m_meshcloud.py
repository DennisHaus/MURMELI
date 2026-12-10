

DESCRIPTIONS = {
    "mesh": "Meshes or Breps (List Access, GeometryBase).",
    "mode": (
        "0 = grid (default): one point per cell, seen from\n"
        "    above, like an airborne scan\n"
        "1 = surface: points evenly over all faces, walls\n"
        "    included"),
    "spacing": (
        "Point spacing in model units (0 = automatic, from\n"
        "the mesh edges, at most about 4 million points)."),
    "colors": "True = vertex colours onto the points (default).",
    "cloud": "Point cloud.",
    "count": "Number of points.",
}
OUTPUT_NAMES = ["cloud", "count", "info"]
MAX_PTS = 4000000


def argb_to_rgb(argb):
    a = np.asarray(argb, np.int64) & 0xFFFFFFFF
    return np.column_stack([(a >> 16) & 255, (a >> 8) & 255,
                            a & 255]).astype(float)


def rgb_colors(rgb):
    c = np.clip(np.rint(rgb), 0, 255).astype(np.uint32)
    argb = np.uint32(0xFF000000) | (c[:, 0] << 16)
    argb = argb | (c[:, 1] << 8) | c[:, 2]
    vals = argb.view(np.int32).tolist()
    return System.Array[sd.Color]([sd.Color.FromArgb(v)
                                   for v in vals])


def surface_points(V, T, sp, rgb, rng):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    want = area / (sp * sp)
    n = np.floor(want).astype(np.int64)
    n += rng.random(n.size) < (want - n)
    t = np.repeat(np.arange(T.shape[0]), n)
    r1 = np.sqrt(rng.random(t.size))
    r2 = rng.random(t.size)
    w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
    P = (w0[:, None] * a[t] + w1[:, None] * b[t]
         + w2[:, None] * c[t])
    col = None
    if rgb is not None:
        tt = T[t]
        col = (w0[:, None] * rgb[tt[:, 0]] + w1[:, None] *
               rgb[tt[:, 1]] + w2[:, None] * rgb[tt[:, 2]])
    return P, col, float(area.sum())


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t = load_terrain("mesh")
    if t is None or t.kind != "mesh":
        remark("Connect a mesh or Brep to 'mesh'.")
        out["info"] = "Connect a mesh."
        return out
    V = t.xyz
    T = triangles(t.faces)
    mode = 1 if get_opt("mode", 0, int) == 1 else 0
    use_col = get_opt("colors", True, bool) and t.argb is not None
    rgb = argb_to_rgb(t.argb) if use_col else None
    e = np.linalg.norm(V[T[:, 0]] - V[T[:, 1]], axis=1)
    lo, hi = V[:, :2].min(0), V[:, :2].max(0)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    if mode == 0:
        size = float(np.prod(np.maximum(hi - lo, 1e-9)))
    else:
        size = float(0.5 * np.linalg.norm(
            np.cross(b - a, c - a), axis=1).sum())
    sp = get_opt("spacing", 0.0, float)
    if sp <= 0:
        sp = max(float(np.median(e[e > 0])) / 2.0
                 if (e > 0).any() else 1.0,
                 math.sqrt(size / MAX_PTS))
    elif size / (sp * sp) > MAX_PTS * 2.5:
        sp2 = math.sqrt(size / (MAX_PTS * 2.5))
        warn("Spacing {:.3g} gives too many points; using {:.3g}."
             .format(sp, sp2))
        sp = sp2
    if mode == 0:
        x0 = lo[0] + sp / 2
        y0 = lo[1] + sp / 2
        nx = max(1, int((hi[0] - x0) / sp) + 1)
        ny = max(1, int((hi[1] - y0) / sp) + 1)
        if rgb is not None:
            z, col = raster_heights(V, T, x0, y0, sp, nx, ny,
                                    attr=rgb)
            col = col.reshape(-1, 3)
        else:
            z, col = raster_heights(V, T, x0, y0, sp, nx, ny), None
        X, Y = np.meshgrid(x0 + np.arange(nx) * sp,
                           y0 + np.arange(ny) * sp)
        ok = ~np.isnan(z.ravel())
        P = np.column_stack([X.ravel(), Y.ravel(), z.ravel()])[ok]
        if col is not None:
            col = col[ok]
        kind = "grid {} x {}".format(nx, ny)
    else:
        rng = np.random.default_rng(7)
        P, col, area = surface_points(V, T, sp, rgb, rng)
        kind = "surface {:.4g} sq. units".format(area)
    if P.shape[0] == 0:
        error("No points: the spacing is larger than the mesh.")
        return out
    cols = rgb_colors(col) if col is not None else None
    out["cloud"] = make_cloud(P, cols)
    out["count"] = int(P.shape[0])
    out["info"] = "{}, spacing {:.3g}, {:,} points{}".format(
        kind, sp, P.shape[0],
        ", coloured" if cols is not None else "")
    return out


safe_run(main, "Mesh > Cloud", DESCRIPTIONS)
