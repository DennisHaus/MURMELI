

DESCRIPTIONS = dict(TILE_DESCRIPTIONS)
DESCRIPTIONS.update({
    "wrap": (
        "How the tiles meet:\n"
        "0 = repeat (default)\n"
        "1 = mirror repeat, every second tile mirrored,\n"
        "    no seams even if the sample edges differ\n"
        "2 = brick, every second row shifted by half\n"
        "3 = once, a single tile at the origin"),
    "origin": (
        "Where the first tile starts. Default: lower left\n"
        "corner of the outline (or of the terrain)."),
})


def wrap_coord(t, mode):
    """Tile coordinate -> position inside the tile (0..1)."""
    if mode == 1:
        f = np.mod(t, 2.0)
        return np.where(f > 1.0, 2.0 - f, f)
    return t - np.floor(t)


def main():
    sx, sy, sz, ang, mirror, base = tile_params()
    wrap = get_opt("wrap", 0, int)
    fade = max(0.0, get_opt("s", 0.0, float))
    follow = get_opt("slope", False, bool)
    outside = not get_inside()
    tile = load_tile(mirror, base)
    if tile is None:
        return no_change("Pattern: no sample")
    crvs = [c for c in load_curves("crv") if c.IsClosed]
    org = load_points("origin")
    tw, td = tile.w * abs(sx), tile.d * abs(sy)
    if sx < 0:
        tile.h = tile.h[:, ::-1]
    if sy < 0:
        tile.h = tile.h[::-1, :]
    ca, sa_ = math.cos(ang), math.sin(ang)
    step = max(min(tw, td) / 8.0, 1e-3)

    def op(xyz):
        xy = xyz[:, :2]
        if org:
            ox, oy = org[0].X, org[0].Y
        elif crvs:
            b = crvs[0].GetBoundingBox(True)
            for c in crvs[1:]:
                b.Union(c.GetBoundingBox(True))
            ox, oy = b.Min.X, b.Min.Y
        else:
            base_xy = globals().get("BASE_XYZ", xyz)[:, :2]
            ox, oy = base_xy.min(0)
        if follow:
            fr = slope_frame(max(tw, td))
            org_xy = np.array([[ox, oy]])
            du = fr.u(xy) - fr.u(org_xy)[0]
            dv = fr.v(xy) - fr.v(org_xy)[0]
            lx = (du * ca - dv * sa_) / tw
            ly = (du * sa_ + dv * ca) / td
        else:
            dx, dy = xy[:, 0] - ox, xy[:, 1] - oy
            lx = (dx * ca + dy * sa_) / tw
            ly = (-dx * sa_ + dy * ca) / td
        w = region_weight(xy, crvs, fade, step, outside)
        if wrap == 2:
            row = np.floor(ly)
            lx = lx + 0.5 * (np.mod(row, 2) == 1)
        if wrap == 3:
            w = w * ((lx >= 0) & (lx <= 1) & (ly >= 0)
                     & (ly <= 1))
            u, v = np.clip(lx, 0, 1), np.clip(ly, 0, 1)
        else:
            m = 1 if wrap == 1 else 0
            u, v = wrap_coord(lx, m), wrap_coord(ly, m)
        dz = np.zeros(xyz.shape[0])
        act = w > 0
        if act.any():
            dz[act] = sz * tile.at(u[act], v[act]) * w[act]
        return xyz[:, 2] + dz
    names = ["repeat", "mirror repeat", "brick", "once"]
    return run_operation(op, "Pattern: tile {:.2f} x {:.2f}, "
                         "sz {:g}, {}{}".format(
                             tw, td, sz,
                             names[wrap if wrap in (0, 1, 2, 3)
                                   else 0],
                             ", following the slope" if follow
                             else ""),
                         min(tw, td) / 20.0,
                         region_rects(crvs, fade if outside
                                      else 0.0))


safe_run(main, "Pattern", DESCRIPTIONS)
