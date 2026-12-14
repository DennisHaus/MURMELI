

DESCRIPTIONS = {
    "layer": (
        "Coloured mesh(es) that lie on top (List Access), e.g.\n"
        "'mesh' of Slope Analysis with a hillshade."),
    "base": (
        "Coloured mesh(es) underneath (optional), e.g. 'mesh' of\n"
        "Orthophoto or Pattern Fill. With a base the two are\n"
        "mixed into one flat mesh and image. Without, the\n"
        "result is a transparent layer for over anything."),
    "mode": (
        "Blend mode, as in Photoshop:\n"
        "0 = normal, 1 = multiply (default; darkens, good for\n"
        "hillshades), 2 = screen (lightens), 3 = overlay,\n"
        "4 = soft light, 5 = darken, 6 = lighten.\n"
        "Without 'base' only 0-2 are possible (the others need\n"
        "the colours below)."),
    "opacity": "Opacity of the layer, 0-1 (default 0.5).",
    "regions": (
        "Closed curves (optional): the layer only inside them,\n"
        "e.g. 'forest' of Site Plan."),
    "res": (
        "Pixel size in model units. Default: 1/1500 of the\n"
        "extent (at most about 4 million pixels)."),
    "z": (
        "Height of the flat layer in model units. Default: just\n"
        "above the highest point of the inputs."),
    "file": (
        "PNG file to write (default: in the MURMELI temp\n"
        "folder). With a world file (.pgw)."),
    "bake": (
        "Connect a Button: adds the PNG as a picture frame on\n"
        "the layer 'Overlay' (shows the transparency)."),
    "mesh": (
        "The flat layer as a coloured mesh (mixed with the base;\n"
        "without a base the colours carry the transparency,\n"
        "which some display modes do not show - see 'image')."),
    "image": "The layer as a PNG with transparency.",
    "frame": "Rectangle of the image in the model.",
}
OUTPUT_NAMES = ["mesh", "image", "frame", "info"]
MODES = ["normal", "multiply", "screen", "overlay", "soft light",
         "darken", "lighten"]


def coloured(items):
    """-> list of (V, T, rgb float 0-1)."""
    res = []
    for g in items:
        for m in to_meshes(g, False):
            V, F, argb = mesh_arrays(m)
            if argb is None:
                continue
            rgb = np.column_stack([(argb >> 16) & 255,
                                   (argb >> 8) & 255,
                                   argb & 255]) / 255.0
            res.append((V, triangles(F), rgb))
    return res


def sample(meshes, x0, y0, cell, nx, ny):
    """Colours seen from above on the raster -> (ny, nx, 3),
    mask, top z."""
    col = np.zeros((ny, nx, 3))
    zt = np.full((ny, nx), -np.inf)
    for V, T, rgb in meshes:
        z, c = raster_heights(V, T, x0, y0, cell, nx, ny,
                              attr=rgb)
        take = ~np.isnan(z) & (z > zt)
        col[take] = c[take]
        zt[take] = z[take]
    ok = np.isfinite(zt)
    return col, ok, zt


def blend(a, b, mode):
    if mode == 1:
        return a * b
    if mode == 2:
        return 1 - (1 - a) * (1 - b)
    if mode == 3:
        return np.where(a < 0.5, 2 * a * b, 1 - 2 * (1 - a) * (1 - b))
    if mode == 4:
        d = np.where(a <= 0.25, ((16 * a - 12) * a + 4) * a,
                     np.sqrt(a))
        return np.where(b <= 0.5, a - (1 - 2 * b) * a * (1 - a),
                        a + (2 * b - 1) * (d - a))
    if mode == 5:
        return np.minimum(a, b)
    if mode == 6:
        return np.maximum(a, b)
    return b


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    top = coloured(resolve(raw_items("layer")))
    if not top:
        remark("Connect a coloured mesh to 'layer', e.g. 'mesh' of "
               "Slope Analysis.")
        out["info"] = "Connect a coloured mesh."
        return out
    base = coloured(resolve(raw_items("base")))
    mode = min(max(get_opt("mode", 1, int), 0), 6)
    op = min(max(get_opt("opacity", 0.5, float), 0.0), 1.0)
    if not base and mode > 2:
        warn("'{}' needs a 'base'; 'normal' used instead.".format(
            MODES[mode]))
        mode = 0
    crvs = [c for c in load_curves("regions") if c.IsClosed]
    allV = np.vstack([V for V, _, _ in top + base])
    lo, hi = allV[:, :2].min(0), allV[:, :2].max(0)
    polys = []
    if crvs:
        polys = [curve_polyline(c, 0.0) for c in crvs]
        P = np.vstack(polys)
        lo = np.maximum(lo, P[:, :2].min(0))
        hi = np.minimum(hi, P[:, :2].max(0))
    w, d = hi - lo
    if w <= 0 or d <= 0:
        error("The layer does not lie over the regions.")
        return out
    cell = get_opt("res", 0.0, float)
    if cell <= 0:
        cell = max(w, d) / 1500.0
    cell = max(cell, math.sqrt(w * d / 4.0e6))
    nx = int(math.ceil(w / cell))
    ny = int(math.ceil(d / cell))
    x0, y0 = lo[0] + cell / 2.0, lo[1] + cell / 2.0
    show_progress(0.1, "reading the layer")
    b_col, b_ok, _ = sample(top, x0, y0, cell, nx, ny)
    if crvs:
        show_progress(0.4, "regions")
        X, Y = np.meshgrid(x0 + np.arange(nx) * cell,
                           y0 + np.arange(ny) * cell)
        xy = np.column_stack([X.ravel(), Y.ravel()])
        ins = np.zeros(xy.shape[0], dtype=bool)
        for p in polys:
            ins ^= in_poly(xy, p)
        b_ok &= ins.reshape(ny, nx)
    if base:
        show_progress(0.5, "reading the base")
        a_col, a_ok, _ = sample(base, x0, y0, cell, nx, ny)
        mix = a_col * (1 - op) + blend(a_col, b_col, mode) * op
        rgb = np.where(b_ok[:, :, None], mix, a_col)
        alpha = (a_ok | b_ok).astype(float)
    else:
        a_col = None
        lum = b_col @ np.array([0.299, 0.587, 0.114])
        if mode == 1:      # multiply: black, opaque where dark
            rgb = np.zeros_like(b_col)
            alpha = op * (1 - lum)
        elif mode == 2:    # screen: white, opaque where light
            rgb = np.ones_like(b_col)
            alpha = op * lum
        else:
            rgb = b_col
            alpha = np.full(lum.shape, op)
        alpha = np.where(b_ok, alpha, 0.0)
    show_progress(0.7, "image and mesh")
    zs = [V[:, 2].max() for V, _, _ in top + base]
    z = get_opt("z", None, float)
    if z is None:
        z = max(zs) + 0.001 * max(w, d)
    # PNG with world file (row 0 = north)
    path = str(globals().get("file") or "").strip()
    if not path:
        path = os.path.join(cache_dir(), "overlay.png")
    try:
        from PIL import Image
        img = np.dstack([rgb, alpha])[::-1]
        Image.fromarray(np.clip(img * 255, 0, 255).astype(
            np.uint8), "RGBA").save(path)
        with open(os.path.splitext(path)[0] + ".pgw", "w") as fh:
            fh.write("{0:.6f}\n0\n0\n{1:.6f}\n{2:.6f}\n{3:.6f}\n"
                     .format(cell, -cell, x0, y0 + (ny - 1) * cell))
        out["image"] = path
    except Exception as e:
        warn("PNG not written: {}".format(e))
    # flat mesh, one vertex per pixel
    X, Y = np.meshgrid(x0 + np.arange(nx) * cell,
                       y0 + np.arange(ny) * cell)
    V = np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, z)])
    idx = np.arange(nx * ny).reshape(ny, nx)
    vis = alpha > 0
    q = vis[:-1, :-1] & vis[:-1, 1:] & vis[1:, 1:] & vis[1:, :-1]
    F = np.column_stack([idx[:-1, :-1][q], idx[:-1, 1:][q],
                         idx[1:, 1:][q], idx[1:, :-1][q]])
    c8 = np.clip(rgb.reshape(-1, 3) * 255, 0, 255).astype(np.int64)
    a8 = np.clip(alpha.ravel() * 255, 0, 255).astype(np.int64)
    argb = (a8 << 24) | (c8[:, 0] << 16) | (c8[:, 1] << 8) | c8[:, 2]
    if F.shape[0]:
        m = build_mesh(V, F, argb)
        try:
            m.Vertices.CullUnused()
        except Exception:
            pass
        out["mesh"] = m
    corners = [(lo[0], lo[1]), (lo[0] + nx * cell, lo[1]),
               (lo[0] + nx * cell, lo[1] + ny * cell),
               (lo[0], lo[1] + ny * cell), (lo[0], lo[1])]
    out["frame"] = rg.PolylineCurve([rg.Point3d(x, y, z)
                                     for x, y in corners])
    if get_opt("bake", False, bool) and out["image"]:
        try:
            doc_ = Rhino.RhinoDoc.ActiveDoc
            li = doc_.Layers.FindByFullPath("Overlay", -1)
            if li < 0:
                L = Rhino.DocObjects.Layer()
                L.Name = "Overlay"
                li = doc_.Layers.Add(L)
            pln = rg.Plane(rg.Point3d(lo[0], lo[1], z),
                           rg.Vector3d.XAxis, rg.Vector3d.YAxis)
            gid = doc_.Objects.AddPictureFrame(
                pln, path, False, nx * cell, ny * cell, True, True)
            o = doc_.Objects.FindId(gid)
            if o is not None:
                o.Attributes.LayerIndex = li
                o.CommitChanges()
            doc_.Views.Redraw()
        except Exception as e:
            error("Bake failed: {}".format(e))
    summary("{}, {:.0f} %".format(MODES[mode], op * 100))
    out["info"] = "\n".join([
        "{} at {:.0f} %{}".format(MODES[mode], op * 100,
                                  " over the base" if base else
                                  " (transparent layer)"),
        "{} x {} pixels of {:.3g}".format(nx, ny, cell),
        "image: {}".format(out["image"]),
    ])
    return out


safe_run(main, "Overlay", DESCRIPTIONS)
