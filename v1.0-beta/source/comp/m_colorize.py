

DESCRIPTIONS = dict(ORTHO_DESCRIPTIONS)
DESCRIPTIONS.update({
    "geo": (
        "Point clouds, meshes, Breps or surfaces to colour\n"
        "(List Access, GeometryBase)."),
    "origin": (
        "LV95 coordinates of the model origin, e.g. the\n"
        "'shift' output of an import. Empty = the model is\n"
        "drawn in LV95 coordinates."),
    "layer": (
        "0 = SWISSIMAGE orthophoto (default)\n"
        "1 = national map, colour\n"
        "2 = national map, grey\n"
        "3 = BLW erosion risk map of arable land, classes\n"
        "4 = BLW erosion risk map, soil loss t/ha/yr\n"
        "    (3 and 4: farmland only, elsewhere white)"),
    "result": "The geometry with colours (clouds and meshes).",
    "image": (
        "The image as a coloured mesh rectangle under the\n"
        "geometry, for checking."),
    "info": "Area, pixel size and source.",
})
OUTPUT_NAMES = ["result", "image", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    items = resolve(raw_items("geo"))
    if not items:
        remark("Connect point clouds or meshes to 'geo'.")
        out["info"] = "Connect geometry."
        return out
    s = m_per_unit()
    org = load_points("origin")
    ox, oy = (org[0].X, org[0].Y) if org else (0.0, 0.0)
    parts = []
    for g in items:
        if isinstance(g, rg.PointCloud):
            parts.append(("cloud", g, pts_to_np(g.GetPoints())))
            continue
        ms = to_meshes(g, True)
        if ms:
            m = join_meshes(ms)
            parts.append(("mesh", m, pts_to_np(
                m.Vertices.ToPoint3dArray())))
    if not parts:
        remark("No point clouds or meshes found in 'geo'.")
        out["info"] = "Nothing to colour."
        return out
    allp = np.vstack([p[2] for p in parts])
    E = allp[:, 0] * s + ox
    N = allp[:, 1] * s + oy
    if not in_switzerland(E, N):
        error("The geometry is not in Switzerland in LV95. "
              "Connect the 'shift' of an import to 'origin'.")
        out["info"] = "Not in LV95."
        return out
    layer = get_opt("layer", 0, int)
    try:
        ph = ortho_for(E, N, max(0.05, get_opt("pixel", 0.25,
                                               float)), layer)
    except Exception as e:
        error("Could not load the image: {}".format(e))
        out["info"] = "Download failed."
        return out
    res = []
    for kind, g, P in parts:
        r, gg, b = ph.colors_at(P[:, 0] * s + ox, P[:, 1] * s + oy)
        cols = rgb_colors(r, gg, b)
        if kind == "cloud":
            res.append(make_cloud(P, cols))
        else:
            m = g.DuplicateMesh()
            m.VertexColors.SetColors(cols)
            res.append(m)
    out["result"] = res
    # small preview of the image (at most 400 px)
    h, w = ph.img.shape[:2]
    k = max(1, int(math.ceil(max(h, w) / 400.0)))
    sub = ph.img[::k, ::k]
    sh, sw = sub.shape[:2]
    x0 = (ph.e0 - ox) / s
    y1 = (ph.n1 - oy) / s
    step = ph.px * k / s
    X, Y = np.meshgrid(x0 + np.arange(sw) * step,
                       y1 - np.arange(sh) * step)
    z0 = float(allp[:, 2].min())
    V = np.column_stack([X.ravel(), Y.ravel(),
                         np.full(X.size, z0)])
    idx = np.arange(sh * sw).reshape(sh, sw)
    F = np.column_stack([idx[:-1, :-1].ravel(),
                         idx[1:, :-1].ravel(),
                         idx[1:, 1:].ravel(),
                         idx[:-1, 1:].ravel()])
    out["image"] = build_mesh(V, F, None)
    try:
        out["image"].VertexColors.SetColors(rgb_colors(
            sub[:, :, 0].ravel(), sub[:, :, 1].ravel(),
            sub[:, :, 2].ravel()))
    except Exception:
        pass
    out["info"] = "\n".join([
        "{} object(s) coloured".format(len(res)),
        "{}: {:.0f} x {:.0f} m, pixel {:.2f} m".format(
            ORTHO_LAYERS[min(max(layer, 0),
                             len(ORTHO_LAYERS) - 1)],
            w * ph.px, h * ph.px, ph.px),
        "source: swisstopo, wms.geo.admin.ch",
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Colour", DESCRIPTIONS)
