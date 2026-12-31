import re
# ======================================================= tooltips

DESCRIPTIONS = {
    "terrain": (
        "Terrain to analyse: meshes, Breps, surfaces, SubDs,\n"
        "blocks or IDs. Several pieces allowed.\n"
        "Settings: List Access, Type Hint GeometryBase."),
    "cell": (
        "Raster size in model units (0 = automatic, about\n"
        "200 cells on the longer side). Smaller = finer,\n"
        "but slower."),
    "mode": (
        "Colors shown on the mesh:\n"
        "0 = elevation   1 = slope (default)   2 = aspect\n"
        "3 = hillshade\n"
        "6 = multidirectional hillshade (four lights)\n"
        "7 = Swiss relief (Imhof: light, haze, warm/cool)\n"
        "8 = sky view (soft light from the open sky)\n"
        "Hours of sun: see Sun and Shade."),
    "north": (
        "Direction of north in degrees, counterclockwise\n"
        "from +Y (default 0 = +Y is north)."),
    "contour": "Contour interval in model units (0 = off).",
    "arrows": (
        "Spacing of the downhill arrows in model units\n"
        "(0 = automatic, about 30 across; -1 = off)."),
    "arrow_crv": (
        "Downhill arrows on the terrain: shaft and head,\n"
        "longer where the slope is steeper."),
    "mesh": "Analysis mesh, colored by the selected mode.",
    "values": "Values of the displayed mode, one per point.",
    "points": "Raster points on the terrain (match the lists).",
    "slope": "Slope angle in degrees per point.",
    "slope_pct": "Slope in percent per point (45 deg = 100 %).",
    "aspect": (
        "Slope orientation in compass degrees per point\n"
        "(0 = north, 90 = east, 180 = south, 270 = west,\n"
        "-1 = flat)."),
    "contours": "Contour lines of the terrain.",
    "legend": "Legend and statistics of the displayed mode.",
    "info": "Summary of the analysis.",
}

OUTPUT_NAMES = ["mesh", "values", "points", "slope", "slope_pct",
                "aspect", "contours", "arrow_crv", "legend",
                "info"]

# =========================================================== main

def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t_mesh = load_surface("terrain")
    if t_mesh is None:
        remark("Connect your topography to 'terrain'.")
        out["info"] = "Connect a terrain."
        return out

    mode = get_opt("mode", 1, int)
    north = get_opt("north", 0.0, float)
    if mode in (4, 5):
        warn("The sun has moved to its own component: Sun and "
             "Shade. Slope is shown.")
        mode = 1
    g = Grid(t_mesh.GetBoundingBox(True),
             get_opt("cell", 0.0, float))
    if g.raised:
        warn("'cell' raised to {:.3f} to keep the raster "
             "manageable.".format(g.cell))
    zz = g.sample(t_mesh)
    ok = ~np.isnan(zz)
    if ok.sum() < 9:
        error("The terrain could not be sampled from above.")
        return out

    slope, aspect, dzdx, dzdy = slope_aspect(zz, g.cell, north)
    slope_pct = np.tan(np.radians(slope)) * 100.0

    # hillshade, light from compass NW at 45 deg
    maz = math.radians(315.0 - north)
    lx = math.sin(maz) * math.cos(math.radians(45))
    ly = math.cos(maz) * math.cos(math.radians(45))
    lz = math.sin(math.radians(45))
    nrm = np.sqrt(dzdx ** 2 + dzdy ** 2 + 1.0)
    shade = np.clip((-dzdx * lx - dzdy * ly + lz) / nrm, 0, 1)

    # display
    if mode == 1:
        vals = slope
        t, lo, hi = norm01(slope, 0.0, 45.0)
        rgb = ramp(t, PAL_SLOPE)
        leg = legend_ramp("slope", 0.0, 45.0, "deg", PAL_SLOPE, [
            "steepest {:.1f} deg, 45 deg and more in indigo".format(
                float(np.nanmax(slope)))])
    elif mode == 2:
        vals = aspect
        h = np.where(aspect >= 0, aspect / 360.0, 0.0)
        rgb = ramp(h, PAL_ASPECT)
        rgb[aspect < 0] = (226, 220, 204)
        leg = legend_classes("aspect", [
            (ramp(np.array([k / 8.0]), PAL_ASPECT)[0], n)
            for k, n in enumerate(["N", "NE", "E", "SE", "S", "SW",
                                   "W", "NW"])] +
            [((226, 220, 204), "flat")])
    elif mode == 3:
        vals = shade
        rgb = ramp(shade, PAL_SHADE)
        leg = legend_ramp("hillshade", 0.0, 1.0, "", PAL_SHADE,
                          ["light from the north-west at 45 deg"])
    elif mode == 6:
        vals = multidirectional(dzdx, dzdy, aspect, north)
        rgb = ramp(vals, PAL_SHADE)
        leg = legend_ramp("multidirectional hillshade", 0.0, 1.0,
                          "", PAL_SHADE,
                          ["light from W, NW, N and SW at 30 deg, "
                           "weighted by aspect (USGS)"])
    elif mode == 7:
        rgb, vals = swiss_relief(zz, dzdx, dzdy, aspect, g.cell,
                                 north)
        leg = legend_ramp("Swiss relief shading", 0.0, 1.0, "",
                          PAL_SWISS, ["after Imhof: north-west "
                                      "light, aerial perspective"])
    elif mode == 8:
        vals = sky_view(zz, g.cell)
        v_ = vals[~np.isnan(vals)]
        lo_, hi_ = (np.percentile(v_, 2), np.percentile(v_, 99.5)) \
            if v_.size else (0.6, 1.0)
        t = np.clip((vals - lo_) / max(hi_ - lo_, 1e-6), 0, 1)
        rgb = ramp(np.nan_to_num(t, nan=1.0), PAL_SKY)
        leg = legend_ramp("sky view factor", lo_, hi_, "",
                          PAL_SKY, ["share of the open sky seen "
                                    "from each point"])
    else:
        vals = zz
        t, lo, hi = norm01(zz)
        rgb = ramp(t, PAL_ELEV)
        leg = legend_ramp("elevation", lo, hi, "", PAL_ELEV)

    sp = get_opt("arrows", 0.0, float)
    if sp >= 0:
        with np.errstate(invalid="ignore", divide="ignore"):
            gn = np.hypot(dzdx, dzdy)
            ux, uy = -dzdx / gn, -dzdy / gn
        mag = np.where(slope >= 0.5, np.clip(slope / 35.0, 0, 1),
                       np.nan)
        size = max(g.xs[-1] - g.xs[0], g.ys[-1] - g.ys[0])
        arr, used = arrow_field(g.xs, g.ys, zz, ux, uy, mag, sp,
                                lift=size * 0.002)
        out["arrow_crv"] = arr
    out["mesh"] = grid_mesh(g, zz, rgb)
    out["values"] = values_list(vals, ok, 3)
    pts, _ = cell_points(g, zz)
    out["points"] = pts
    out["slope"] = values_list(slope, ok, 2)
    out["slope_pct"] = values_list(slope_pct, ok, 2)
    out["aspect"] = values_list(aspect, ok, 1)
    minor, major = contours(t_mesh, get_opt("contour", 0.0,
                                            float))
    out["contours"] = minor + major
    out["legend"] = leg

    s = m_per_unit()
    area = ok.sum() * (g.cell * s) ** 2
    out["info"] = "\n".join([
        "raster: {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
        "area: {:,.1f} m2".format(area),
        "elevation: {:.2f} - {:.2f}".format(
            float(np.nanmin(zz)), float(np.nanmax(zz))),
        "slope: mean {:.1f} deg, max {:.1f} deg".format(
            float(np.nanmean(slope)), float(np.nanmax(slope))),
    ])
    return out


safe_run(main, "Slope", DESCRIPTIONS)
