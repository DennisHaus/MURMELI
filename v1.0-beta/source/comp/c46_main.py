

DESCRIPTIONS = dict(ABS_DESCRIPTIONS)
DESCRIPTIONS.update({
    "srf": (
        "Design surface(s): surfaces, Breps, meshes or\n"
        "SubDs. Seen from above (List Access)."),
})


def main():
    sa, slope, reach, mode = abs_params()
    ins = get_inside()
    srf = load_mesh("srf")
    if srf is None:
        remark("Connect a design surface to 'srf'.")

        def op0(xyz):
            return xyz[:, 2]
        return run_operation(op0, "Absolute Surface: no surface")

    bb = srf.GetBoundingBox(True)
    ext = max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y)
    cell = ext / 600.0
    cache = {}

    def pad_of(base):
        if ins:
            return cell
        zr = float(np.ptp(base[:, 2])) + (bb.Max.Z - bb.Min.Z)
        pad = reach if reach > 0 else (zr + 1.0) / slope
        return min(pad, 3.0 * ext)

    def regions(t):
        # refine around the surface; the embankments are planes
        p = min(pad_of(t.xyz), 0.25 * ext)
        return [(bb.Min.X - p, bb.Min.Y - p, bb.Max.X + p,
                 bb.Max.Y + p)]

    def target(xyz):
        if "grid" not in cache:
            base = globals().get("BASE_XYZ", xyz)
            pad = pad_of(base)
            lo = (bb.Min.X - pad, bb.Min.Y - pad)
            hi = (bb.Max.X + pad, bb.Max.Y + pad)
            ras = Raster(lo, hi, cell).from_mesh(srf)
            foot = ~np.isnan(ras.z)
            if not foot.any():
                cache["grid"] = None
                return None
            if ins:
                dist = ndimage.distance_transform_edt(foot) \
                    * ras.cell
            else:
                dist = ndimage.distance_transform_edt(~foot) \
                    * ras.cell
            cache["grid"] = (ras, ras.filled(), dist, lo, hi)
        g = cache["grid"]
        if g is None:
            return None
        ras, tz, dist, lo, hi = g
        xy = xyz[:, :2]
        inb = ((xy[:, 0] >= lo[0]) & (xy[:, 0] <= hi[0])
               & (xy[:, 1] >= lo[1]) & (xy[:, 1] <= hi[1]))
        t = np.full(xyz.shape[0], np.nan)
        e = np.full(xyz.shape[0], np.inf if not ins else -1.0)
        if inb.any():
            t[inb] = ras.sample(tz, xy[inb])
            dd = ras.sample(dist, xy[inb])
            if ins:
                e[inb] = dd - ras.cell * 0.5
            else:
                e[inb] = np.maximum(0.0, dd - ras.cell * 0.5)
        return t, e

    def op(xyz):
        te = target(xyz)
        if te is None:
            return xyz[:, 2]
        t, e = te
        if ins:
            return absolute_inside(xyz[:, 2], t, e, slope, mode)
        return absolute(xyz[:, 2], t, e, slope, reach, mode,
                        np.isfinite(e))
    out = run_operation(
        op, "Absolute Surface: {:g} deg, {}{}".format(
            sa, MODE_NAMES[mode],
            ", embankment inside" if ins else ""),
        ext / 80.0, regions)
    if cache.get("grid") is None:
        warn("The design surface could not be seen from above.")
    return out


safe_run(main, "Absolute Surface", DESCRIPTIONS)
