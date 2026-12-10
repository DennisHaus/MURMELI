import re

DESCRIPTIONS = {
    "legend": (
        "The 'legend' output of one or more analyses\n"
        "(Slope, Water Accumulation, Erosion Risk, Flood ...),\n"
        "List Access. Each becomes one legend."),
    "plane": "Position of the legend (default World XY).",
    "size": (
        "Height of one colour field in model units\n"
        "(default: 5 m). Text and gaps follow."),
    "title": "Other title for the first legend (optional).",
    "steps": "Number of values along a colour bar (default 5).",
    "names": (
        "Other names for the classes of the first legend,\n"
        "in order (optional, List Access)."),
    "fields": "Colour fields and bars as coloured meshes.",
    "text": "Text as curves (Helvetica), ready for plans.",
    "tags": "Text positions, for a Text Tag component.",
    "labels": "Text strings, for a Text Tag component.",
}
OUTPUT_NAMES = ["fields", "text", "tags", "labels", "info"]
HEX = re.compile(r"^#([0-9a-fA-F]{6})\s+(.*)$")


def rgb_of(h):
    return tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))


def parse(txt):
    """One legend block -> dict(title, ramp, range, items, notes)."""
    lines = [l.rstrip() for l in txt.split("\n") if l.strip()]
    d = {"title": "", "ramp": None, "range": None, "items": [],
         "notes": []}
    if not lines:
        return None
    d["title"] = lines[0].strip()
    for l in lines[1:]:
        s = l.strip()
        m = HEX.match(s)
        if s.startswith("ramp:"):
            stops = []
            for part in s[5:].split(","):
                p = part.split()
                if len(p) == 2 and p[1].startswith("#"):
                    stops.append((float(p[0]), rgb_of(p[1][1:])))
            d["ramp"] = stops or None
        elif s.startswith("range:"):
            v = s[6:].split()
            if len(v) == 2:
                d["range"] = (float(v[0]), float(v[1]))
        elif m:
            d["items"].append((rgb_of(m.group(1)), m.group(2)))
        else:
            d["notes"].append(s)
    return d


def fmt(v, span):
    if span <= 0:
        return "{:g}".format(v)
    dec = max(0, min(4, 1 - int(math.floor(math.log10(span)))))
    t = "{:,.{}f}".format(v, dec).replace(",", "'")
    return "0" if t in ("-0", "-0.0", "-0.00") else t


def text_curves(txt, pl, h, bold=False):
    """Text as curves in Helvetica; [] if not possible."""
    try:
        d = Rhino.RhinoDoc.ActiveDoc
        ds = d.DimStyles.Current.Duplicate() if d else \
            Rhino.DocObjects.DimensionStyle()
        try:
            ds.Font = Rhino.DocObjects.Font.FromQuartetProperties(
                "Helvetica", bold, False)
        except Exception:
            try:
                ds.Font = Rhino.DocObjects.Font("Helvetica")
            except Exception:
                pass
        ds.TextHeight = h
        te = rg.TextEntity.Create(txt, pl, ds, False, 0.0, 0.0)
        crv = te.CreateCurves(ds, False, 1.0, 0.0)
        return list(crv) if crv else []
    except Exception:
        return []


def quad_mesh(pl, cells):
    """cells: list of (x0, y0, x1, y1, rgb_bottom, rgb_top)."""
    m = rg.Mesh()
    cols = []
    for x0, y0, x1, y1, cb, ct in cells:
        n = m.Vertices.Count
        for (x, y), c in (((x0, y0), cb), ((x1, y0), cb),
                          ((x1, y1), ct), ((x0, y1), ct)):
            m.Vertices.Add(pl.PointAt(x, y))
            cols.append(sd.Color.FromArgb(*[int(v) for v in c]))
        m.Faces.AddFace(n, n + 1, n + 2, n + 3)
    m.VertexColors.SetColors(System.Array[sd.Color](cols))
    m.Normals.ComputeNormals()
    return m


class Out(object):
    def __init__(self, pl):
        self.pl = pl
        self.fields, self.text, self.tags, self.labels = \
            [], [], [], []

    def write(self, s, x, y, h, bold=False):
        p = rg.Plane(self.pl.PointAt(x, y), self.pl.XAxis,
                     self.pl.YAxis)
        self.text += text_curves(s, p, h, bold)
        self.tags.append(p.Origin)
        self.labels.append(s)


def draw(o, d, x, size, steps, names):
    """Draw one legend with its top left at (x, 0) -> width."""
    th = 0.45 * size
    w = 1.4 * size
    y = 0.0
    widest = len(d["title"]) * 0.62 * th * 1.15
    o.write(d["title"], x, y - 0.75 * size, th * 1.15, bold=True)
    y -= 1.4 * size
    if d["ramp"]:
        lo, hi = d["range"] or (0.0, 1.0)
        n = max(2, steps)
        H = size * 1.1 * (n - 1)
        seg = 48
        cells = []
        for k in range(seg):
            t0, t1 = k / float(seg), (k + 1) / float(seg)
            c0 = ramp(np.array([t0]), d["ramp"])[0]
            c1 = ramp(np.array([t1]), d["ramp"])[0]
            cells.append((x, y - H + t0 * H, x + w, y - H + t1 * H,
                          c0, c1))
        o.fields.append(quad_mesh(o.pl, cells))
        for k in range(n):
            t = k / float(n - 1)
            v = lo + (hi - lo) * t
            lab = fmt(v, abs(hi - lo))
            yy = y - H + t * H
            o.write(lab, x + w + 0.4 * size, yy - 0.35 * th, th)
            widest = max(widest, w + 0.4 * size +
                         len(lab) * 0.6 * th)
        y -= H + 0.8 * size
    items = list(d["items"])
    if names:
        items = [(c, names[k] if k < len(names) else t)
                 for k, (c, t) in enumerate(items)]
    for c, t in items:
        o.fields.append(quad_mesh(o.pl, [(x, y - size * 0.8, x + w,
                                          y, c, c)]))
        o.write(t, x + w + 0.4 * size, y - 0.4 * size - 0.35 * th,
                th)
        widest = max(widest, w + 0.4 * size + len(t) * 0.6 * th)
        y -= size * 1.05
    for t in d["notes"]:
        y -= 0.2 * size
        o.write(t, x, y - 0.7 * th, 0.7 * th)
        widest = max(widest, len(t) * 0.6 * 0.7 * th)
        y -= 0.7 * th * 1.6
    return widest


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    raw = [str(t) for t in get_list("legend") if t is not None]
    blocks = []
    for t in raw:
        blocks += [b for b in re.split(r"\n\s*\n", t) if b.strip()]
    legs = [d for d in (parse(b) for b in blocks) if d]
    if not legs:
        remark("Connect the 'legend' output of an analysis.")
        out["info"] = "Connect a legend."
        return out
    pl = globals().get("plane")
    if not isinstance(pl, rg.Plane):
        pl = rg.Plane.WorldXY
    size = get_opt("size", 0.0, float)
    if size <= 0:
        size = 5.0 / m_per_unit()
    steps = max(2, get_opt("steps", 5, int))
    title = str(globals().get("title") or "").strip()
    if title:
        legs[0]["title"] = title
    names = [str(n) for n in get_list("names")]
    o = Out(pl)
    x = 0.0
    for k, d in enumerate(legs):
        wdt = draw(o, d, x, size, steps, names if k == 0 else [])
        x += wdt + 2.0 * size
    out.update(fields=o.fields, text=o.text, tags=o.tags,
               labels=o.labels)
    out["info"] = "{} legend(s), {} fields{}".format(
        len(legs), len(o.fields), "" if o.text else
        " (text curves not available: use 'tags' and 'labels')")
    return out


safe_run(main, "Legend", DESCRIPTIONS)
