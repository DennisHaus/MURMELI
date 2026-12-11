

DESCRIPTIONS = {
    "geometry": (
        "Point clouds and meshes (List Access). Clouds stay one\n"
        "object each; meshes get vertex colours."),
    "values": (
        "One number per point or mesh vertex, all objects in\n"
        "the order of 'geometry' (e.g. 'values' of Deviation\n"
        "or Slope Analysis). Optional."),
    "legend": (
        "The 'legend' of a MURMELI analysis (optional): its\n"
        "colours are read back into numbers, so the analysis\n"
        "gets the new gradient with the same range."),
    "axis": (
        "Without values or legend:\n"
        "0 = height (default), 1 = x, 2 = y,\n"
        "3 = brightness of the present colours."),
    "colors": (
        "Two or more colours, from minimum to maximum (List\n"
        "Access): colour swatches, '#rrggbb' or 'R,G,B'.\n"
        "Default: Prussian blue, sage, paper, vermilion."),
    "minimum": (
        "Value of the first colour; smaller values get it too.\n"
        "Default: the smallest value."),
    "maximum": (
        "Value of the last colour; larger values get it too.\n"
        "Default: the largest value."),
    "bands": "0 = smooth (default), n = n steps of equal width.",
    "title": "Title of the new legend (optional).",
    "result": (
        "The coloured clouds and meshes, in the order of\n"
        "'geometry'."),
    "new_legend": (
        "Legend of the gradient, for the Legend component."),
}
OUTPUT_NAMES = ["result", "new_legend", "info"]
DEFAULT_COLORS = [(31, 45, 82), (120, 146, 116), (238, 229, 205),
                  (196, 78, 54)]
LUT_N = 256


def parse_color(c):
    """GH colour, '#rrggbb' or 'R,G,B' -> (r, g, b) or None."""
    if c is None:
        return None
    if hasattr(c, "R") and hasattr(c, "G") and hasattr(c, "B"):
        return (int(c.R), int(c.G), int(c.B))
    s = str(c).strip()
    if s.startswith("#") and len(s) >= 7:
        return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))
    parts = [p for p in s.replace(";", ",").split(",") if p.strip()]
    if len(parts) >= 3:
        try:
            v = [int(float(p)) for p in parts[-3:]]
            return tuple(max(0, min(255, x)) for x in v)
        except ValueError:
            return None
    try:
        col = sd.Color.FromName(s)
        if col.A > 0 and (col.R or col.G or col.B or
                          s.lower() == "black"):
            return (int(col.R), int(col.G), int(col.B))
    except Exception:
        pass
    return None


def parse_legend(text):
    """MURMELI legend -> (title, stops [(t, rgb)], lo, hi)."""
    lines = [l.strip() for l in str(text).splitlines() if l.strip()]
    title, stops, lo, hi = (lines[0] if lines else ""), None, None, \
        None
    for l in lines:
        if l.startswith("ramp:"):
            stops = []
            for part in l[5:].split(","):
                t, h = part.split()
                stops.append((float(t), parse_color(h)))
        elif l.startswith("range:"):
            lo, hi = [float(x) for x in l[6:].split()[:2]]
    return title, stops, lo, hi


def colors_to_t(rgb, stops):
    """Colours along a ramp -> position 0..1 (nearest of 1024
    samples of the ramp)."""
    from scipy.spatial import cKDTree
    ts = np.linspace(0, 1, 1024)
    samp = ramp(ts, stops).astype(np.float64)
    tree = cKDTree(samp)
    d, j = tree.query(rgb.astype(np.float64))
    return ts[j], d


def gradient_lut(cols, bands):
    """LUT_N colours along 'cols'; 'bands' > 0 = steps."""
    stops = [(i / float(len(cols) - 1), c) for i, c in
             enumerate(cols)]
    t = (np.arange(LUT_N) + 0.5) / LUT_N
    if bands > 0:
        t = (np.floor(t * bands) + 0.5) / bands
    return ramp(t, stops), stops


def net_colors(idx, lut):
    """Colour index per point -> .NET colour array: the colour
    objects are made once per LUT entry, not once per point."""
    pal = [sd.Color.FromArgb(255, int(r), int(g), int(b))
           for r, g, b in lut.tolist()]
    return System.Array[sd.Color]([pal[i] for i in idx.tolist()])


def argb_to_rgb(cols):
    a = np.array([c.ToArgb() for c in cols], dtype=np.int64)
    return np.column_stack([(a >> 16) & 255, (a >> 8) & 255,
                            a & 255])


def items_of(geo, need_rgb):
    """-> list of (kind, object, xyz, colours rgb or None).
    Present colours are read only when needed (slow for millions
    of points)."""
    out = []
    for g in geo:
        if isinstance(g, (rg.Brep, rg.Extrusion)):
            ms = to_meshes(g)
        else:
            ms = [g]
        for g in ms:
            if isinstance(g, rg.PointCloud):
                xyz = pts_to_np(g.GetPoints())
                rgb = argb_to_rgb(g.GetColors()) if (
                    need_rgb and g.ContainsColors) else None
                out.append(("cloud", g, xyz, rgb))
            elif isinstance(g, rg.Mesh):
                xyz = pts_to_np(g.Vertices.ToPoint3dArray())
                rgb = None
                if need_rgb and g.Vertices.Count and \
                        g.VertexColors.Count == g.Vertices.Count:
                    rgb = argb_to_rgb(g.VertexColors)
                out.append(("mesh", g, xyz, rgb))
    return out


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    leg = globals().get("legend")
    leg = "\n".join(str(x) for x in leg) if isinstance(
        leg, (list, tuple)) else (str(leg) if leg else "")
    vals = [v for v in get_list("values") if v is not None]
    axis = get_opt("axis", 0, int)
    need_rgb = not vals and (bool(leg.strip()) or axis == 3)
    items = items_of(resolve(raw_items("geometry")), need_rgb)
    if not items:
        remark("Connect point clouds or meshes.")
        out["info"] = "No geometry."
        return out
    n_all = sum(x[2].shape[0] for x in items)
    cols = [c for c in (parse_color(x) for x in get_list("colors"))
            if c is not None]
    if len(get_list("colors")) and len(cols) < 2:
        warn("'colors' needs two or more readable colours; "
             "using the default gradient.")
    if len(cols) < 2:
        cols = DEFAULT_COLORS
    bands = max(0, get_opt("bands", 0, int))
    title, unit_lo, unit_hi = "", None, None
    lines = []
    if vals:
        v = np.array([float(x) for x in vals])
        if v.size != n_all:
            error("'values' has {} numbers, the geometry {} points "
                  "and vertices.".format(v.size, n_all))
            return out
        src = "values"
    elif leg.strip():
        title, stops, lo_l, hi_l = parse_legend(leg)
        if not stops or lo_l is None:
            error("This legend has no colour ramp (a legend of "
                  "classes cannot be read back).")
            return out
        parts, dev = [], []
        for kind, g, xyz, rgb in items:
            if rgb is None:
                error("A {} has no colours to read.".format(kind))
                return out
            t, d = colors_to_t(rgb, stops)
            parts.append(lo_l + t * (hi_l - lo_l))
            dev.append(d)
        v = np.concatenate(parts)
        d = np.concatenate(dev)
        far = float(np.mean(d > 12.0))
        if far > 0.05:
            warn("{:.0%} of the colours are not on the legend's "
                 "ramp: is it the legend of this analysis?".format(
                     far))
        unit_lo, unit_hi = lo_l, hi_l
        src = "colours read with the legend"
    else:
        parts = []
        for kind, g, xyz, rgb in items:
            if axis == 3:
                if rgb is None:
                    parts.append(np.zeros(xyz.shape[0]))
                else:
                    parts.append((0.299 * rgb[:, 0]
                                  + 0.587 * rgb[:, 1]
                                  + 0.114 * rgb[:, 2]) / 255.0)
            else:
                parts.append(xyz[:, {0: 2, 1: 0, 2: 1}.get(axis, 2)])
        v = np.concatenate(parts)
        src = {0: "height", 1: "x", 2: "y", 3: "brightness"}.get(
            axis, "height")
        if not title:
            title = src.capitalize()
    lo = get_opt("minimum", None, float)
    hi = get_opt("maximum", None, float)
    fin = v[np.isfinite(v)]
    if lo is None:
        lo = unit_lo if unit_lo is not None else (
            float(fin.min()) if fin.size else 0.0)
    if hi is None:
        hi = unit_hi if unit_hi is not None else (
            float(fin.max()) if fin.size else 1.0)
    if hi == lo:
        hi = lo + 1.0
    lut, stops = gradient_lut(cols, bands)
    t = np.clip((np.nan_to_num(v, nan=lo) - lo) / (hi - lo), 0, 1)
    idx = np.minimum((t * LUT_N).astype(np.int64), LUT_N - 1)
    res, k = [], 0
    for kind, g, xyz, rgb in items:
        n = xyz.shape[0]
        ci = idx[k:k + n]
        k += n
        if kind == "cloud":
            res.append(make_cloud(xyz, net_colors(ci, lut)))
        else:
            m = g.DuplicateMesh()
            m.VertexColors.Clear()
            m.VertexColors.SetColors(net_colors(ci, lut))
            res.append(m)
    out["result"] = res
    name = str(globals().get("title") or "").strip() or title or \
        "Gradient"
    if bands > 0:
        edges = np.linspace(lo, hi, bands + 1)
        mids = ramp((np.arange(bands) + 0.5) / bands, stops)
        items_l = []
        for i in range(bands):
            items_l.append((tuple(int(x) for x in mids[i]),
                            "{:.4g} - {:.4g}".format(edges[i],
                                                     edges[i + 1])))
        out["new_legend"] = legend_classes(name, items_l)
    else:
        out["new_legend"] = legend_ramp(name, lo, hi, "", stops)
    lines.append("{} object(s), {:,} points and vertices".format(
        len(items), n_all))
    lines.append("value: {}; {:.4g} to {:.4g}{}".format(
        src, lo, hi, ", {} bands".format(bands) if bands else ""))
    lines.append("{} colours; time {:.1f} s".format(
        len(cols), time.time() - T0))
    out["info"] = "\n".join(lines)
    return out


safe_run(main, "Gradient", DESCRIPTIONS)
