import re
import zlib
import datetime

DESCRIPTIONS = {
    "geo": (
        "What goes on the plan: meshes, point clouds,\n"
        "curves, Breps, points (List Access, GeometryBase)."),
    "name": (
        "Content of the plan, e.g. 'terrain' or 'flood';\n"
        "used for the title and the file name."),
    "area": (
        "Area of the plan as a closed curve in the model\n"
        "(optional; default: everything in 'geo'). The plan\n"
        "is clipped to it."),
    "scale": (
        "Scale denominator: 500 means 1:500. 0 = the largest\n"
        "standard scale at which the area fits the paper."),
    "paper": (
        "A4, A3 (default), A2, A1, A0, or 'auto': the\n"
        "smallest sheet that holds the area at 'scale'.\n"
        "Landscape or portrait follows the area."),
    "render": (
        "True (default): meshes and clouds rendered from\n"
        "the top with colours and hillshade, curves on top.\n"
        "False: lines only, meshes as contour lines."),
    "step": (
        "Contour interval in model units. 0 = automatic\n"
        "for lines, no contours on the render."),
    "dpi": "Resolution of the rendered view (default 300).",
    "folder": "Target folder (default: Desktop).",
    "export": "Connect a Button. Pressing it writes the PDF.",
    "file": "Path of the written PDF.",
    "frame": (
        "The sheet's drawing area in the model, to check\n"
        "the cut before exporting."),
}
OUTPUT_NAMES = ["file", "frame", "info"]
SHEETS = {"A4": (210.0, 297.0), "A3": (297.0, 420.0),
          "A2": (420.0, 594.0), "A1": (594.0, 841.0),
          "A0": (841.0, 1189.0)}
NICE = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000,
        2500, 5000, 10000, 20000, 25000, 50000, 100000, 200000]
MARGIN = 10.0          # mm around the drawing
BAND = 14.0            # mm title band below the drawing
MAX_PX = 30e6          # pixels of the rendered view
PT = 25.4 / 72.0       # mm per point


def is_curve(x):
    try:
        if isinstance(x, rg.Curve):
            return True
    except TypeError:
        pass
    return hasattr(x, "poly")


def kind_of(x, name):
    try:
        return isinstance(x, getattr(rg, name))
    except TypeError:
        return False


def dot(pdf, x, y, r):
    k = r * 0.5523
    pdf.op("0 g {:.3f} {:.3f} m".format(x + r, y))
    for (ax, ay), (bx, by), (cx, cy) in (
            ((r, k), (k, r), (0, r)), ((-k, r), (-r, k), (-r, 0)),
            ((-r, -k), (-k, -r), (0, -r)),
            ((k, -r), (r, -k), (r, 0))):
        pdf.op("{:.3f} {:.3f} {:.3f} {:.3f} {:.3f} {:.3f} c".format(
            x + ax, y + ay, x + bx, y + by, x + cx, y + cy))
    pdf.op("f")


def gather():
    """Sort the 'geo' items into meshes, clouds, curves, points."""
    meshes, clouds, curves, pts = [], [], [], []
    for g in resolve(raw_items("geo")):
        if isinstance(g, rg.PointCloud):
            clouds.append(g)
        elif isinstance(g, rg.Mesh):
            meshes.append(g)
        elif is_curve(g):
            curves.append(g)
        elif kind_of(g, "Polyline"):
            curves.append(rg.PolylineCurve(g))
        elif kind_of(g, "Line"):
            curves.append(rg.LineCurve(g))
        else:
            p = to_point(g)
            if p is not None:
                pts.append(p)
            else:
                meshes += [m for m in to_meshes(g, True)
                           if m is not None]
    return meshes, clouds, curves, pts


def bounds(meshes, clouds, curves, pts):
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for g in meshes + clouds + curves:
        bb = g.GetBoundingBox(True)
        lo = np.minimum(lo, [bb.Min.X, bb.Min.Y, bb.Min.Z])
        hi = np.maximum(hi, [bb.Max.X, bb.Max.Y, bb.Max.Z])
    for p in pts:
        lo = np.minimum(lo, [p.X, p.Y, p.Z])
        hi = np.maximum(hi, [p.X, p.Y, p.Z])
    return lo, hi


def layout(lo, hi, poly, s):
    """Sheet, orientation, scale and model window."""
    if poly is not None:
        lo, hi = poly[:, :2].min(0), poly[:, :2].max(0)
    w = max(hi[0] - lo[0], 1e-9) * s * 1000.0     # mm at 1:1
    d = max(hi[1] - lo[1], 1e-9) * s * 1000.0
    land = w >= d
    want = str(globals().get("paper") or "A3").strip().upper()
    sc = get_opt("scale", 0.0, float)

    def room(key):
        a, b = SHEETS[key]
        W, H = (b, a) if land else (a, b)
        return W, H, W - 2 * MARGIN, H - 2 * MARGIN - BAND
    if want not in SHEETS:
        if sc <= 0:
            want = "A3"
        else:
            want = "A0"
            for key in ("A4", "A3", "A2", "A1", "A0"):
                _, _, dw, dh = room(key)
                if w / sc <= dw and d / sc <= dh:
                    want = key
                    break
    W, H, dw, dh = room(want)
    if sc <= 0:
        need = max(w / dw, d / dh)
        sc = next((n for n in NICE if n >= need), NICE[-1])
        if need > NICE[-1]:
            sc = math.ceil(need)
    elif w / sc > dw + 1e-6 or d / sc > dh + 1e-6:
        warn("At 1:{:g} the area needs {:.0f} x {:.0f} mm; the "
             "{} sheet shows {:.0f} x {:.0f} mm. The plan is "
             "cut.".format(sc, w / sc, d / sc, want, dw, dh))
    k = s * 1000.0 / sc                         # mm per unit
    cx, cy = (lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0
    win = (cx - dw / k / 2, cy - dh / k / 2,
           cx + dw / k / 2, cy + dh / k / 2)
    return dict(sheet=want, W=W, H=H, dw=dw, dh=dh, scale=sc,
                k=k, win=win, land=land)


# ------------------------------------------------------- raster

def hillshade(z, pix):
    gy, gx = np.gradient(np.nan_to_num(z, nan=np.nanmean(z)), pix)
    az, alt = math.radians(315.0), math.radians(45.0)
    nrm = np.sqrt(1 + gx * gx + gy * gy)
    lx, ly = math.cos(alt) * math.sin(az), math.cos(alt) * \
        math.cos(az)
    sh = (-gx * lx - gy * ly + math.sin(alt)) / nrm
    return np.clip(sh / math.sin(alt), 0, 1.6)


def argb_rgb(argb):
    a = np.asarray(argb, np.int64) & 0xFFFFFFFF
    return np.column_stack([(a >> 16) & 255, (a >> 8) & 255,
                            a & 255]).astype(float)


def render_view(L, meshes, clouds, dpi):
    """Top view RGB image (ny, nx, 3) uint8 and z (top first)."""
    x0, y0, x1, y1 = L["win"]
    px = dpi / 25.4                              # pixels per mm
    nx, ny = int(L["dw"] * px), int(L["dh"] * px)
    if nx * ny > MAX_PX:
        f = math.sqrt(MAX_PX / (nx * ny))
        nx, ny = int(nx * f), int(ny * f)
        remark("Rendered at {:.0f} dpi to keep the file light."
               .format(dpi * f))
    pix = (x1 - x0) / nx
    zb = np.full((ny, nx), -np.inf)
    col = np.full((ny, nx, 3), 255.0)
    base = np.array([236.0, 234.0, 228.0])
    for m in meshes:
        V, F, argb = mesh_arrays(m)
        T = triangles(F)
        if argb is not None and len(argb) == V.shape[0]:
            z, c = raster_heights(V, T, x0 + pix / 2, y0 + pix / 2,
                                  pix, nx, ny, attr=argb_rgb(argb))
        else:
            z = raster_heights(V, T, x0 + pix / 2, y0 + pix / 2,
                               pix, nx, ny)
            c = np.broadcast_to(base, (ny, nx, 3))
        top = ~np.isnan(z) & (z > zb)
        zb[top] = z[top]
        col[top] = c[top]
    for cl in clouds:
        P = pts_to_np(cl.GetPoints())
        i = np.floor((P[:, 0] - x0) / pix).astype(np.int64)
        j = np.floor((P[:, 1] - y0) / pix).astype(np.int64)
        ok = (i >= 0) & (j >= 0) & (i < nx) & (j < ny)
        idx = np.flatnonzero(ok)
        if idx.size == 0:
            continue
        if cl.ContainsColors:
            c = argb_rgb([x.ToArgb() for x in
                          subset_colors(cl.GetColors(), idx)])
        else:
            c = np.tile([70.0, 70.0, 70.0], (idx.size, 1))
        o = np.argsort(P[idx, 2], kind="stable")
        jj, ii = j[idx][o], i[idx][o]
        hit = P[idx, 2][o] > zb[jj, ii]
        zb[jj[hit], ii[hit]] = P[idx, 2][o][hit]
        col[jj[hit], ii[hit]] = c[o][hit]
    have = np.isfinite(zb)
    if not have.any():
        return None, None
    # close the small gaps between points
    gap = ~have
    if gap.any():
        dist, near = ndimage.distance_transform_edt(
            gap, return_indices=True)
        fill = gap & (dist <= 2.5)
        zb[fill] = zb[near[0][fill], near[1][fill]]
        col[fill] = col[near[0][fill], near[1][fill]]
        have = np.isfinite(zb)
    z = np.where(have, zb, np.nan)
    sh = hillshade(z, pix)
    lit = col * (0.52 + 0.48 * sh[..., None])
    img = np.where(have[..., None], lit, 255.0)
    img = np.clip(np.rint(img), 0, 255).astype(np.uint8)
    return img[::-1], z


def contour_set(L, meshes, step, nmax=4000000):
    """Contour lines (model xy) of all meshes on one raster."""
    x0, y0, x1, y1 = L["win"]
    pix = max((x1 - x0) / (L["dw"] * 2), math.sqrt(
        (x1 - x0) * (y1 - y0) / nmax))
    nx = int((x1 - x0) / pix) + 1
    ny = int((y1 - y0) / pix) + 1
    zb = np.full((ny, nx), np.nan)
    for m in meshes:
        V, F, _ = mesh_arrays(m)
        z = raster_heights(V, triangles(F), x0, y0, pix, nx, ny)
        zb = np.fmax(zb, z)
    if np.isnan(zb).all():
        return [], step
    zmin, zmax = np.nanmin(zb), np.nanmax(zb)
    if step <= 0:
        raw = (zmax - zmin) / 30.0
        e = 10 ** math.floor(math.log10(max(raw, 1e-9)))
        step = next(n * e for n in (1, 2, 2.5, 5, 10)
                    if n * e >= raw)
    zs = ndimage.gaussian_filter(np.nan_to_num(zb, nan=zmin), 0.7)
    zs[np.isnan(zb)] = np.nan
    lines = []
    lv = math.ceil(zmin / step) * step
    while lv <= zmax:
        idx = int(round(lv / step))
        for P in iso_lines(zs, lv):
            closed = P.shape[0] > 3 and np.allclose(P[0], P[-1])
            P = chaikin_xy(P, 2, closed)
            xy = np.column_stack([x0 + P[:, 1] * pix,
                                  y0 + P[:, 0] * pix])
            lines.append((xy, idx % 5 == 0))
        lv += step
    return lines, step


# ---------------------------------------------------------- PDF

def esc(t):
    t = str(t).replace("\\", "\\\\").replace("(", "\\(")
    return t.replace(")", "\\)").encode("latin-1", "replace")


class Pdf(object):
    """Minimal PDF: one page, mm units, Helvetica, RGB images."""

    def __init__(self, W, H):
        self.W, self.H = W, H
        self.ops = [b"%.5f 0 0 %.5f 0 0 cm" % (1 / PT, 1 / PT)]
        self.images = []

    def op(self, s):
        self.ops.append(s.encode("latin-1") if isinstance(s, str)
                        else s)

    def path(self, xy, closed=False):
        pts = ["{:.3f} {:.3f} {}".format(x, y, "m" if k == 0
                                         else "l")
               for k, (x, y) in enumerate(xy)]
        self.op(" ".join(pts) + (" h" if closed else ""))

    def stroke(self, xy, width, gray=0.0, closed=False):
        self.op("{:.3f} w {:.3f} G".format(width, gray))
        self.path(xy, closed)
        self.op("S")

    def text(self, x, y, size, t, bold=False, gray=0.0,
             right=False):
        if right:
            x -= self.width(t, size, bold)
        self.op(b"BT /" + (b"F2" if bold else b"F1") +
                b" %.3f Tf %.3f g %.3f %.3f Td (" % (
                    size * PT, gray, x, y) + esc(t) + b") Tj ET")

    @staticmethod
    def width(t, size, bold=False):
        # Helvetica: average glyph width ~0.55 em, digits 0.556
        return len(str(t)) * size * PT * (0.58 if bold else 0.54)

    def image(self, img, x, y, w, h):
        self.images.append(img)
        self.op("q {:.4f} 0 0 {:.4f} {:.4f} {:.4f} cm /Im{} Do Q"
                .format(w, h, x, y, len(self.images)))

    def save(self, path):
        objs = []

        def add(b):
            objs.append(b)
            return len(objs)
        cat = add(None)
        pages = add(None)
        f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont "
                 b"/Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont "
                 b"/Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        ims = []
        for img in self.images:
            data = zlib.compress(np.ascontiguousarray(img).tobytes(),
                                 6)
            ims.append(add(b"<< /Type /XObject /Subtype /Image "
                           b"/Width %d /Height %d /ColorSpace "
                           b"/DeviceRGB /BitsPerComponent 8 /Filter "
                           b"/FlateDecode /Length %d >>\n"
                           b"stream\n" % (
                               img.shape[1], img.shape[0], len(data))
                           + data + b"\nendstream"))
        body = zlib.compress(b"\n".join(self.ops), 6)
        cont = add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n"
                   % len(body) + body + b"\nendstream")
        xo = b" ".join(b"/Im%d %d 0 R" % (k + 1, o)
                       for k, o in enumerate(ims))
        page = add(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 "
                   b"%.2f %.2f] /Resources << /Font << /F1 %d 0 R "
                   b"/F2 %d 0 R >> /XObject << %s >> >> /Contents "
                   b"%d 0 R >>" % (pages, self.W / PT, self.H / PT,
                                   f1, f2, xo, cont))
        objs[cat - 1] = b"<< /Type /Catalog /Pages %d 0 R >>" % pages
        objs[pages - 1] = (b"<< /Type /Pages /Kids [%d 0 R] /Count 1"
                           b" >>" % page)
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offs = []
        for k, o in enumerate(objs):
            offs.append(len(out))
            out += b"%d 0 obj\n" % (k + 1) + o + b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
        for o in offs:
            out += b"%010d 00000 n \n" % o
        out += (b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n"
                b"%d\n%%%%EOF\n" % (len(objs) + 1, cat, xref))
        with open(path, "wb") as fh:
            fh.write(bytes(out))


def nice_bar(width_m):
    """Scale bar length in m, about a fifth of the drawing."""
    raw = width_m / 5.0
    e = 10 ** math.floor(math.log10(max(raw, 1e-9)))
    return max(n * e for n in (1, 2, 5) if n * e <= raw) \
        if raw >= e else e


def title_band(pdf, L, title, sub):
    x0, y0 = MARGIN, MARGIN
    dw = L["dw"]
    pdf.stroke([(x0, y0 + BAND - 3), (x0 + dw, y0 + BAND - 3)],
               0.1, 0.0)
    pdf.text(x0, y0 + 4.2, 9, title, bold=True)
    pdf.text(x0, y0 + 0.4, 6.5, sub, gray=0.35)
    # scale bar, right
    s = m_per_unit()
    bar = nice_bar(dw / L["k"] * s)
    blen = bar / s * L["k"]
    bx = x0 + dw - blen - 14
    by = y0 + 4.5
    for q in range(4):
        a = bx + blen * q / 4.0
        pdf.op("{:.3f} g {:.3f} {:.3f} {:.3f} {:.3f} re f".format(
            0.0 if q % 2 == 0 else 1.0, a, by, blen / 4.0, 1.0))
    pdf.op("0.1 w 0 G {:.3f} {:.3f} {:.3f} 1 re S".format(
        bx, by, blen))
    pdf.text(bx, by - 3.2, 6, "0", gray=0.2)
    lab = "{:g} m".format(bar)
    pdf.text(bx + blen, by - 3.2, 6, lab, gray=0.2, right=True)
    # north arrow
    nx = x0 + dw - 4
    pdf.op("0 g {:.3f} {:.3f} m {:.3f} {:.3f} l {:.3f} {:.3f} l "
           "h f".format(nx, by + 5.5, nx - 1.4, by + 0.5, nx + 1.4,
                        by + 0.5))
    pdf.text(nx - 1.1, by - 3.2, 6, "N", gray=0.2)


def model_to_sheet(L):
    x0, y0, _, _ = L["win"]
    k = L["k"]
    return lambda xy: np.column_stack([
        MARGIN + (xy[:, 0] - x0) * k,
        MARGIN + BAND + (xy[:, 1] - y0) * k])


def safe_name(t):
    t = re.sub(r"[^\w\- ]+", "", str(t), flags=re.U).strip()
    return re.sub(r"\s+", "-", t) or "plan"


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    meshes, clouds, curves, pts = gather()
    if not (meshes or clouds or curves or pts):
        remark("Connect geometry to 'geo'.")
        out["info"] = "Connect geometry."
        return out
    s = m_per_unit()
    lo, hi = bounds(meshes, clouds, curves, pts)
    poly = None
    ar = load_curves("area")
    if ar:
        size = float(max(hi[:2] - lo[:2]))
        poly = curve_polyline(ar[0], size / 2000.0)[:, :2]
        if not ar[0].IsClosed:
            poly = None
            warn("'area' is not closed; its bounding box is used.")
            bb = ar[0].GetBoundingBox(True)
            lo = np.array([bb.Min.X, bb.Min.Y, lo[2]])
            hi = np.array([bb.Max.X, bb.Max.Y, hi[2]])
    L = layout(lo, hi, poly, s)
    x0, y0, x1, y1 = L["win"]
    z = float(lo[2]) if np.isfinite(lo[2]) else 0.0
    out["frame"] = rg.PolylineCurve([
        rg.Point3d(x0, y0, z), rg.Point3d(x1, y0, z),
        rg.Point3d(x1, y1, z), rg.Point3d(x0, y1, z),
        rg.Point3d(x0, y0, z)])
    rend = get_opt("render", True, bool)
    title = str(globals().get("name") or "").strip()
    if not title:
        kinds = (["terrain"] if meshes else []) + \
            (["cloud"] if clouds else []) + \
            (["lines"] if curves and not (meshes or clouds) else [])
        title = "-".join(kinds) or "plan"
    mode = "render" if rend else "lines"
    fname = "{}_{}_1-{:g}_{}.pdf".format(
        safe_name(title), mode, L["scale"], L["sheet"])
    head = "1:{:g} on {} {}, {:.0f} x {:.0f} m shown".format(
        L["scale"], L["sheet"], "landscape" if L["land"]
        else "portrait", (x1 - x0) * s, (y1 - y0) * s)
    if not get_opt("export", False, bool):
        out["info"] = head + "\npress 'export' to write " + fname
        return out
    folder = str(globals().get("folder") or "").strip()
    if not folder:
        folder = os.path.join(os.path.expanduser("~"), "Desktop")
    if not os.path.isdir(folder):
        error("Set 'folder' to an existing folder.")
        return out
    pdf = Pdf(L["W"], L["H"])
    to_s = model_to_sheet(L)
    dw, dh = L["dw"], L["dh"]
    # clip to the drawing area (and to 'area')
    pdf.op("q {:.3f} {:.3f} {:.3f} {:.3f} re W n".format(
        MARGIN, MARGIN + BAND, dw, dh))
    if poly is not None:
        pdf.path(to_s(poly), closed=True)
        pdf.op("W n")
    step = get_opt("step", 0.0, float)
    dpi = min(600, max(72, get_opt("dpi", 300, int)))
    if rend and (meshes or clouds):
        img, _ = render_view(L, meshes, clouds, dpi)
        if img is not None:
            pdf.image(img, MARGIN, MARGIN + BAND, dw, dh)
    elif clouds:
        img, _ = render_view(L, [], clouds, min(dpi, 200))
        if img is not None:
            pdf.image(img, MARGIN, MARGIN + BAND, dw, dh)
    used = None
    if meshes and (not rend or step > 0):
        lines, used = contour_set(L, meshes, step)
        g_main, g_fine = (0.15, 0.45) if not rend else (0.2, 0.35)
        for xy, main_ in lines:
            pdf.stroke(to_s(xy), 0.18 if main_ else 0.07,
                       g_main if main_ else g_fine)
        if not rend:
            for m in meshes:
                for pl in m.GetNakedEdges() or []:
                    P = np.array([[p.X, p.Y] for p in pl])
                    pdf.stroke(to_s(P), 0.25, 0.0)
    span = max(x1 - x0, y1 - y0)
    for c in curves:
        P = curve_polyline(c, span / 4000.0)[:, :2]
        pdf.stroke(to_s(P), 0.18, 0.0, closed=False)
    for p in pts:
        q = to_s(np.array([[p.X, p.Y]]))[0]
        dot(pdf, q[0], q[1], 0.45)
    pdf.op("Q")
    if poly is not None:
        pdf.stroke(to_s(poly), 0.1, 0.5, closed=True)
    sub = "1:{:g}   {}   {}{}".format(
        L["scale"], L["sheet"], datetime.date.today().isoformat(),
        "   contours {:g} m".format(used * s) if used else "")
    title_band(pdf, L, title, sub)
    path = free_path(os.path.join(folder, fname))
    if os.path.basename(path) != fname:
        remark("{} is open elsewhere; written as {}.".format(
            fname, os.path.basename(path)))
    pdf.save(path)
    out["file"] = path
    out["info"] = head + "\nwritten: " + path + \
        "\ntime: {:.1f} s".format(time.time() - T0)
    return out


safe_run(main, "Export PDF", DESCRIPTIONS)
