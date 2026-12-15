
# ============================================ temporal design


PAL_CF = [(0.0, (178, 58, 46)), (0.5, (240, 238, 230)),
          (1.0, (40, 80, 170))]
PAL_SED = [(0.0, (238, 228, 204)), (0.5, (198, 162, 112)),
           (1.0, (112, 78, 46))]
PAL_GREEN = [(0.0, (236, 236, 220)), (0.4, (168, 196, 140)),
             (1.0, (46, 92, 60))]


def cf_rgb(dz, top):
    """Cut red, fill blue, unchanged pale."""
    return ramp(np.clip(0.5 + 0.5 * np.nan_to_num(dz) /
                        max(top, 1e-9), 0, 1), PAL_CF).astype(float)


def terrain_with(w, dz, values=None, pal=None, lo=0.0, hi=1.0,
                 grey_below=None):
    """The input terrain moved by a raster dz (model units),
    coloured by a raster of values (optional)."""
    if "disp" not in w:
        w["disp"] = display_mesh(w)
    V, T = w["disp"]
    V = V.copy()
    g = w["g"]
    V[:, 2] += g.sample(np.nan_to_num(dz), V[:, :2])
    rgb = None
    if values is not None:
        v = g.sample(np.nan_to_num(values), V[:, :2])
        rgb = ramp(np.clip((v - lo) / max(hi - lo, 1e-12), 0, 1),
                   pal).astype(float)
        if grey_below is not None:
            rgb[v < grey_below] = GRAY
    return build_mesh_rgb(V, np.column_stack([T, T[:, 2]]), rgb)


def dz_op(g, dz):
    """op(xyz) for run_operation: z + dz sampled at xy."""
    d = np.nan_to_num(dz)

    def op(xyz):
        return xyz[:, 2] + g.sample(d, xyz[:, :2])
    return op


def grid_film(w, name, unit, times, values, pal, lo, hi, cut,
              alpha=0.85, date0=None, gamma=None):
    g, ok = w["g"], w["ok"]
    L = {"type": "grid", "x0": float(g.xs[0]), "y0": float(g.ys[0]),
         "cell": float(g.cell), "times": [float(t) for t in times],
         "z": np.where(ok, w["zz"], np.nan).astype(np.float32),
         "values": [np.where(ok, np.nan_to_num(v), 0).astype(
             np.float32) for v in values],
         "pal": pal, "lo": float(lo), "hi": float(hi),
         "cut": float(cut), "alpha": alpha}
    if gamma:
        L["gamma"] = gamma
    f = {"name": name, "unit": unit, "t0": float(min(times)),
         "t1": float(max(times)), "legend": None, "layers": [L]}
    if date0:
        f["date0"] = date0
    return film_publish(f)


def area_mask(w, name="area"):
    """Cells inside the closed curves of 'name' (all cells when
    none is connected). -> (mask, polys)"""
    g, ok = w["g"], w["ok"]
    crvs = [c for c in load_curves(name) if c.IsClosed]
    if not crvs:
        return ok.copy(), []
    X, Y = np.meshgrid(g.xs, g.ys)
    xy = np.column_stack([X.ravel(), Y.ravel()])
    m = np.zeros(xy.shape[0], bool)
    polys = []
    for c in crvs:
        P = curve_polyline(c, g.cell / 2.0)
        polys.append(P)
        m |= in_poly(xy, P)
    return m.reshape(ok.shape) & ok, polys


def flat_curves(w, F, level, z):
    """Outline curves of raster F at 'level', flat at height z."""
    return smooth_curves(w, F, level, z=z, rounds=2, min_len=4)
