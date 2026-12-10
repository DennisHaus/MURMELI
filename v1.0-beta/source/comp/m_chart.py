import datetime

DESCRIPTIONS = {
    "values": "The numbers to draw (List Access).",
    "labels": (
        "Labels along x, or dates YYYY-MM-DD (e.g. 'dates' of\n"
        "Wetness over Time). Optional."),
    "values2": "A second series, drawn as a line (optional).",
    "kind": "0 = bars (default), 1 = line, 2 = area.",
    "group": (
        "With dates as labels: 0 = every value, 1 = per week,\n"
        "2 = per month, 3 = per year."),
    "how": "Grouping: 0 = sum (rain, runoff), 1 = mean.",
    "title": "Title above the chart.",
    "unit": "Unit of the values, e.g. mm or %.",
    "plane": "Position: lower left corner (default World XY).",
    "width": (
        "Width in model units (0 = 60 m, so it fits next to a\n"
        "plan of a site)."),
    "height": "Height in model units (0 = width / 2.5).",
    "color": (
        "0 indigo, 1 Prussian blue, 2 ochre, 3 vermilion,\n"
        "4 sage."),
    "fields": "Bars or areas as coloured meshes.",
    "lines": "Axes, grid, ticks and the line(s) as curves.",
    "text": "Title, values and labels as curves (Helvetica).",
    "tags": "Text positions, for a Text Tag component.",
    "labels": "Text strings, for a Text Tag component.",
}
OUTPUT_NAMES = ["fields", "lines", "text", "tags", "labels", "info"]
COLORS = [(31, 45, 82), (44, 80, 126), (198, 146, 70),
          (164, 64, 40), (120, 146, 116)]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
          "Sep", "Oct", "Nov", "Dec"]


def text_curves(txt, pl, h, bold=False):
    try:
        d = Rhino.RhinoDoc.ActiveDoc
        ds = d.DimStyles.Current.Duplicate() if d else \
            Rhino.DocObjects.DimensionStyle()
        try:
            ds.Font = Rhino.DocObjects.Font.FromQuartetProperties(
                "Helvetica", bold, False)
        except Exception:
            pass
        ds.TextHeight = h
        te = rg.TextEntity.Create(txt, pl, ds, False, 0.0, 0.0)
        crv = te.CreateCurves(ds, False, 1.0, 0.0)
        return list(crv) if crv else []
    except Exception:
        return []


def to_date(t):
    try:
        return datetime.date.fromisoformat(str(t).strip()[:10])
    except Exception:
        return None


def grouped(vals, labs, mode, how):
    dates = [to_date(l) for l in labs]
    if mode == 0 or not labs or any(d is None for d in dates):
        return vals, labs
    keys, acc = [], {}
    for v, d in zip(vals, dates):
        if mode == 1:
            k = d.isocalendar()[:2]
            name = "{}-W{:02d}".format(*k)
        elif mode == 2:
            k = (d.year, d.month)
            name = "{} {}".format(MONTHS[d.month - 1], d.year)
        else:
            k = (d.year,)
            name = str(d.year)
        if k not in acc:
            acc[k] = [name, []]
            keys.append(k)
        acc[k][1].append(v)
    out_v = [float(np.sum(acc[k][1]) if how == 0 else
                   np.mean(acc[k][1])) for k in keys]
    return out_v, [acc[k][0] for k in keys]


def nice_ticks(lo, hi, n=5):
    span = max(hi - lo, 1e-9)
    raw = span / n
    e = 10 ** math.floor(math.log10(raw))
    st = next(m * e for m in (1, 2, 2.5, 5, 10) if m * e >= raw)
    a = math.floor(lo / st) * st
    b = math.ceil(hi / st) * st
    return [a + k * st for k in range(int(round((b - a) / st)) + 1)]


def fmt(v):
    return "{:,.0f}".format(v).replace(",", "'") \
        if abs(v) >= 100 or v == int(v) else "{:g}".format(
            round(v, 2))


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    vals = [float(v) for v in get_list("values")
            if v is not None and str(v).strip() != ""]
    if not vals:
        remark("Connect numbers to 'values'.")
        out["info"] = "Connect values."
        return out
    labs = [str(l) for l in get_list("labels")]
    if labs and len(labs) != len(vals):
        warn("'labels' and 'values' differ in length; labels "
             "ignored.")
        labs = []
    v2 = [float(v) for v in get_list("values2")
          if v is not None and str(v).strip() != ""]
    mode = min(max(get_opt("group", 0, int), 0), 3)
    how = 1 if get_opt("how", 0, int) == 1 else 0
    vals0, labs0 = vals, labs
    vals, labs = grouped(vals0, labs0, mode, how)
    if v2 and len(v2) == len(vals0):
        v2, _ = grouped(v2, labs0, mode, how)
    elif v2 and len(v2) != len(vals):
        v2 = []
    pl = globals().get("plane")
    if not isinstance(pl, rg.Plane):
        pl = rg.Plane.WorldXY
    W = get_opt("width", 0.0, float) or 60.0 / m_per_unit()
    H = get_opt("height", 0.0, float) or W / 2.5
    kind = min(max(get_opt("kind", 0, int), 0), 2)
    col = COLORS[min(max(get_opt("color", 0, int), 0), 4)]
    n = len(vals)
    allv = vals + v2
    lo = min(0.0, min(allv))
    hi = max(allv) if max(allv) > lo else lo + 1.0
    ticks = nice_ticks(lo, hi)
    lo, hi = ticks[0], ticks[-1]
    th = H / 22.0
    P = lambda x, y: pl.PointAt(x, y)
    ys = lambda v: (v - lo) / (hi - lo) * H
    lines, text, tags, tlab = [], [], [], []

    def write(s, x, y, h, bold=False, right=False, center=False):
        if right:
            x -= len(s) * 0.58 * h
        elif center:
            x -= len(s) * 0.29 * h
        p = rg.Plane(P(x, y), pl.XAxis, pl.YAxis)
        text.extend(text_curves(s, p, h, bold))
        tags.append(p.Origin)
        tlab.append(s)
    # grid and y values
    for t in ticks:
        y = ys(t)
        lines.append(rg.LineCurve(P(0, y), P(W, y)))
        write(fmt(t), -th * 0.8, y - th * 0.35, th, right=True)
    lines.append(rg.LineCurve(P(0, ys(0) if lo < 0 else 0),
                              P(W, ys(0) if lo < 0 else 0)))
    bw = W / max(n, 1)
    m = rg.Mesh()
    cols = []

    def quad(x0, y0, x1, y1, c, c2=None):
        k = m.Vertices.Count
        for (x, y), cc in (((x0, y0), c), ((x1, y0), c),
                           ((x1, y1), c2 or c), ((x0, y1), c2 or c)):
            m.Vertices.Add(P(x, y))
            cols.append(sd.Color.FromArgb(*[int(v) for v in cc]))
        m.Faces.AddFace(k, k + 1, k + 2, k + 3)
    y0 = ys(max(lo, 0.0))
    if kind == 0:
        for k, v in enumerate(vals):
            quad(k * bw + bw * 0.12, min(y0, ys(v)),
                 (k + 1) * bw - bw * 0.12, max(y0, ys(v)), col)
    else:
        xs = [(k + 0.5) * bw for k in range(n)]
        if kind == 2:
            pale = tuple(int(c + (255 - c) * 0.55) for c in col)
            for k in range(n - 1):
                ka = m.Vertices.Count
                for x, y in ((xs[k], y0), (xs[k + 1], y0),
                             (xs[k + 1], ys(vals[k + 1])),
                             (xs[k], ys(vals[k]))):
                    m.Vertices.Add(P(x, y))
                    cols.append(sd.Color.FromArgb(*pale))
                m.Faces.AddFace(ka, ka + 1, ka + 2, ka + 3)
        lines.append(rg.PolylineCurve([P(x, ys(v)) for x, v in
                                       zip(xs, vals)]))
    if v2:
        xs = [(k + 0.5) * bw for k in range(len(v2))]
        lines.append(rg.PolylineCurve([P(x, ys(v)) for x, v in
                                       zip(xs, v2)]))
    if m.Vertices.Count:
        m.VertexColors.SetColors(System.Array[sd.Color](cols))
        m.Normals.ComputeNormals()
        out["fields"] = m
    # x labels: about ten
    if labs:
        step = max(1, int(math.ceil(n / 10.0)))
        for k in range(0, n, step):
            x = (k + 0.5) * bw
            lines.append(rg.LineCurve(P(x, 0), P(x, -th * 0.4)))
            write(labs[k], x, -th * 1.6, th * 0.85, center=True)
    title = str(globals().get("title") or "").strip()
    unit = str(globals().get("unit") or "").strip()
    if title or unit:
        write(title + ("  [{}]".format(unit) if unit else ""), 0,
              H + th * 1.2, th * 1.2, bold=True)
    out.update(lines=lines, text=text, tags=tags, labels=tlab)
    out["info"] = "{} values{}, {:g} to {:g}{}".format(
        n, " (grouped)" if len(vals) != len(vals0) else "",
        min(vals), max(vals), (" " + unit) if unit else "")
    return out


safe_run(main, "Chart", DESCRIPTIONS)
