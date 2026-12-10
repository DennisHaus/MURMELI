

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update({
    "rain": "Rain in mm (default 50). 1 mm = 1 litre per m2.",
    "coeff": (
        "Runoff coefficient 0-1: share of rain that runs\n"
        "off. ~0.1-0.3 meadow/forest, 0.5 compacted soil,\n"
        "0.9 paved/roofs. Default 1.0."),
    "water": (
        "Water surfaces as flat meshes at the water level\n"
        "(tree: one branch per basin, one mesh per pool)."),
    "outline": "Shoreline of every basin as smooth curves (tree).",
    "volume": "Water stored in every basin, m3.",
    "capacity": "Volume every basin can hold when full, m3.",
    "level": "Highest water level of every basin (model units).",
    "full": "True for basins that are full and overflow.",
    "total": "Total stored water in m3.",
    "leaving": "Water that leaves the site in m3.",
    "mesh": (
        "The water as closed 3D meshes, one per pool: flat\n"
        "water surface on top, the terrain below, coloured\n"
        "by depth. Their volume is the stored water."),
    "legend": "Legend of the colours.",
})
OUTPUT_NAMES = ["water", "outline", "volume", "capacity", "level",
                "full", "total", "leaving", "mesh", "legend", "info"]


def water_surface(curves):
    """Flat mesh inside closed shoreline curves (with islands)."""
    closed = [c for c in curves if c.IsClosed]
    if not closed:
        return None
    try:
        breps = rg.Brep.CreatePlanarBreps(closed, tol())
    except Exception:
        breps = None
    if not breps:
        return None
    m = rg.Mesh()
    mp = rg.MeshingParameters.Default
    for b in breps:
        for part in rg.Mesh.CreateFromBrep(b, mp) or []:
            m.Append(part)
    m.Normals.ComputeNormals()
    return m


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup()
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, zz, ok, s = w["g"], w["zz"], w["ok"], w["s"]
    rain = max(0.0, get_opt("rain", 50.0, float))
    coeff = min(1.0, max(0.0, get_opt("coeff", 1.0, float)))
    basins = w["basins"]
    nb = len(basins)
    lab = catchment_labels(w["recv"], w["order"], w["basin_lab"], nb)
    labs, counts = np.unique(lab[ok.ravel()], return_counts=True)
    area_of = dict(zip(labs.tolist(),
                       (counts * w["cell_m2"]).tolist()))
    inflow = {b["id"]: area_of.get(b["id"], 0.0) * rain / 1000.0
              * coeff for b in basins}
    leaving = sum(a for l, a in area_of.items() if l > nb) \
        * rain / 1000.0 * coeff
    flat = w["basin_lab"].ravel()
    depth_map = np.zeros(zz.shape)
    st = np.ones((3, 3), dtype=bool)
    water, outl, vols, caps, lvls, full = [], [], [], [], [], []
    pools_hn = []
    for b in basins:          # sorted high to low: cascade
        vin = inflow[b["id"]]
        stored = min(vin, b["vol"])
        over = vin - stored
        cells = np.flatnonzero(b["mask"].ravel())
        ex = basin_exit(w["recv"], flat, b["id"], cells)
        dest = int(lab[ex]) if ex >= 0 else 0
        if 0 < dest <= nb and dest != b["id"]:
            inflow[dest] += over
        else:
            leaving += over
        lev = fill_basin(zz, b["mask"], w["cell_m2"], s, stored,
                         b["level"])
        wet = ~np.isnan(lev)
        vols.append(round(stored, 3))
        caps.append(round(b["vol"], 3))
        lvls.append(round(float(np.nanmax(lev)), 4) if wet.any()
                    else round(float(zz[b["mask"]].min()), 4))
        full.append(bool(over > 1e-9))
        if not wet.any():
            water.append([])
            outl.append([])
            continue
        depth_map[wet] = lev[wet] - zz[wet]
        pools, n = ndimage.label(wet, structure=st)
        bodies, lines = [], []
        for k in range(1, n + 1):
            pm = pools == k
            h = float(np.nanmax(lev[pm]))
            # shoreline: where the terrain meets the level,
            # interpolated between raster points
            near = ndimage.binary_dilation(pm, st, iterations=2)
            F = np.where(near & ok, h - zz, np.nan)
            crvs = smooth_curves(w, F, 0.0, z=h, rounds=2)
            lines += crvs
            pools_hn.append((pm, h))
            surf = water_surface(crvs)
            if surf is not None:
                bodies.append(surf)
        water.append(bodies)
        outl.append(lines)
    order = np.argsort(vols)[::-1].tolist()
    out["water"] = tree_of([water[i] for i in order])
    out["outline"] = tree_of([outl[i] for i in order])
    out["volume"] = [vols[i] for i in order]
    out["capacity"] = [caps[i] for i in order]
    out["level"] = [lvls[i] for i in order]
    out["full"] = [full[i] for i in order]
    out["total"] = round(sum(vols), 3)
    out["leaving"] = round(leaving, 3)
    dm = depth_map * s
    top = max(1e-6, float(dm.max()))

    def col(v):
        rgb = ramp(np.clip(v / top, 0, 1), PAL_WATER)
        rgb[v <= 1e-4 * top] = GRAY
        return rgb
    bodies3d = []
    for pm, h in pools_hn:
        r = water_body(w, pm, h, lambda d: ramp(
            0.25 + 0.75 * np.clip(d * s / top, 0, 1), PAL_WATER))
        if r is not None:
            V, T, rgb = r
            bodies3d.append(build_mesh_rgb(
                V, np.column_stack([T, T[:, 2]]), rgb))
    out["mesh"] = bodies3d
    out["legend"] = legend_ramp("water depth", 0.0, top, "m",
                                sub_palette(PAL_WATER, 0.25, 1.0))
    site = ok.sum() * w["cell_m2"]
    out["info"] = "\n".join([
        "rain {:g} mm x {:.2f} on {:,.0f} m2 = {:,.2f} m3".format(
            rain, coeff, site, site * rain / 1000.0 * coeff),
        "stored in {} basin(s): {:,.2f} m3 ({} full)".format(
            nb, out["total"], sum(full)),
        "leaving the site: {:,.2f} m3".format(out["leaving"]),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
    ])
    return out


safe_run(main, "Water", DESCRIPTIONS)
