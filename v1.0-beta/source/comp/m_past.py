

DESCRIPTIONS = {
    "area": (
        "Outline of the area in the model (List Access).\n"
        "'area_out' of swisstopo Download or Site Plan works\n"
        "on its own. Empty = the area chosen with 'browse'."),
    "browse": (
        "Connect a Button: choose the area on the swisstopo\n"
        "map in your default web browser."),
    "origin": (
        "LV95 coordinates of the model origin, e.g. 'shift'\n"
        "of an import. Not needed with 'area_out', 'browse'\n"
        "or a model in LV95 (empty = no shift)."),
    "terrain": (
        "Terrain the images are laid over: meshes, Breps or a\n"
        "cloud (List Access). Empty = a flat image."),
    "source": (
        "0 = historical national maps, from 1844 (default):\n"
        "Dufour, Siegfried and the national map\n"
        "1 = aerial photographs (SWISSIMAGE), from 1926; the\n"
        "early years do not cover every place."),
    "years": (
        "The years, e.g. 1880, 1930, 1980, 2020 (List\n"
        "Access). The nearest year that exists is taken. Empty\n"
        "= six years spread over the whole time."),
    "year": (
        "The year that 'mesh' shows, for a slider. Between two\n"
        "of the 'years' the images fade. 0 = the first."),
    "pixel": (
        "Pixel size in m. 0 = automatic: about 2000 pixels\n"
        "along the longer side, not finer than 1 m for maps and\n"
        "0.5 m for photographs. The steps are 0.1, 0.25, 0.5,\n"
        "1, 2, 2.5, 5, 10, 20, 50 m."),
    "folder": (
        "Folder for the images (default: a MURMELI folder in\n"
        "the temp folder). Images already there are not\n"
        "downloaded again."),
    "run": (
        "Connect a Button: downloads the missing images in the\n"
        "background; 'info' shows the progress."),
    "bake": (
        "Connect a Button: adds every year as a picture frame\n"
        "on its own layer below 'Time Travel'."),
    "images": (
        "Paths of the images, one per year (JPG with world\n"
        "file .jgw)."),
    "years_out": "The years of 'images', after snapping.",
    "mesh": "The terrain with the image of 'year'.",
    "states": (
        "One coloured terrain per year, coarser than 'mesh',\n"
        "e.g. for 'map_states' of Painted Film."),
    "frame": "Outline of the images in the model.",
    "film": (
        "The years fading into each other, for Export Video."),
    "area_out": "The area as a rectangle in the model.",
    "shift": (
        "Suggested model origin in LV95: the lower left\n"
        "kilometre corner of the area (or 'origin', when it\n"
        "is given). Nothing is moved by default. Connect it to\n"
        "'origin' here and of the imports to work near 0/0:\n"
        "steadier display and more reliable Rhino commands\n"
        "than at 2'600'000 / 1'200'000."),
}
import re

OUTPUT_NAMES = ["images", "years_out", "mesh", "states", "frame",
                "film", "area_out", "shift", "info"]
WMTS = "https://wmts.geo.admin.ch/"
CAPS = WMTS + "EPSG/2056/1.0.0/WMTSCapabilities.xml"
AGENT = {"User-Agent": "MURMELI Grasshopper plug-in"}
# (layer, end of the time stamp, format, first year, finest zoom)
SOURCES = [("ch.swisstopo.zeitreihen", "1231", "png", 1844, 27),
           ("ch.swisstopo.swissimage-product", "", "jpeg", 1926,
            28)]
E00, N00 = 2420000.0, 1350000.0         # corner of the LV95 grid
ZOOM = {15: 500.0, 16: 250.0, 17: 100.0, 18: 50.0, 19: 20.0,
        20: 10.0, 21: 5.0, 22: 2.5, 23: 2.0, 25: 1.0, 26: 0.5,
        27: 0.25, 28: 0.1}
MAX_PX = 12000                          # pixels along one side


def ask(url, timeout=60, tries=3):
    """Bytes of a page; None when the server says that there is
    nothing. Other troubles are tried again, then raised."""
    import urllib.error
    import urllib.request
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=AGENT)
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return f.read() or None
        except urllib.error.HTTPError as e:
            if e.code in (400, 404, 410):
                return None
            if k == tries - 1:
                raise
        except Exception:
            if k == tries - 1:
                raise
        time.sleep(0.6 * (k + 1))


def years_there(kind):
    """The years the service offers (kept for a month)."""
    import json
    layer = SOURCES[kind][0]
    path = os.path.join(cache_dir(), "years_" + layer + ".json")
    if os.path.exists(path) and \
            time.time() - os.path.getmtime(path) < 30 * 86400:
        try:
            with open(path) as fh:
                got = json.load(fh)
            if got:
                return got
        except Exception:
            pass
    text = (ask(CAPS, 60, 2) or b"").decode("utf-8", "replace")
    at = text.find("<ows:Identifier>" + layer + "</ows:Identifier>")
    if at < 0:
        return []
    part = text[at:text.find("</Layer>", at)]
    got = sorted(set(int(v) for v in re.findall(
        r"<Value>\s*(\d{4})\d*\s*</Value>", part)))
    got = [v for v in got if 1800 < v < 2200]
    if got:
        with open(path, "w") as fh:
            json.dump(got, fh)
    return got


def choose_years(want, there, first):
    now = time.localtime().tm_year
    if not there:
        there = list(range(first, now + 1))
    if not want:
        want = np.linspace(there[0], there[-1], 6)
    got = []
    for y in want:
        got.append(min(there, key=lambda v: (abs(v - y), v)))
    return sorted(set(got))


def zoom_for(px, last):
    """The coarsest zoom that is at least as fine as px."""
    ok = [z for z in ZOOM if z <= last and ZOOM[z] <= px * 1.01]
    return min(ok) if ok else last


def tile_picture(kind, year, z, col, row, keep):
    """One tile of 256 x 256 pixels. Where the fine zoom does not
    exist, a piece of a coarser one. None = nothing there"""
    import io
    from PIL import Image
    layer, tail, ext, _, _ = SOURCES[kind]
    zs = sorted(ZOOM)
    k0 = zs.index(z)
    size = 256 * ZOOM[z]
    e0, n1 = E00 + col * size, N00 - row * size
    for k in range(k0, max(-1, k0 - 6), -1):
        zz, res = zs[k], ZOOM[zs[k]]
        big = 256 * res
        # the middle decides: the grids do not always nest
        c = int((e0 + size / 2 - E00) // big)
        r = int((N00 - n1 + size / 2) // big)
        key = (zz, c, r)
        if key not in keep:
            keep[key] = ask("{}1.0.0/{}/default/{}{}/2056/{}/{}/{}"
                            ".{}".format(WMTS, layer, year, tail,
                                         zz, c, r, ext))
        data = keep[key]
        if data is None:
            continue
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        if im.getextrema()[3][1] == 0:
            continue
        flat = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(flat, im).convert("RGB")
        if k == k0:
            return im, 0
        x = (e0 - (E00 + c * big)) / res
        y = ((N00 - r * big) - n1) / res
        w = size / res
        return im.transform((256, 256), Image.EXTENT,
                            (x, y, x + w, y + w),
                            Image.BILINEAR), k0 - k
    return None, 9


def fetch_year(kind, year, box, z, path, prog=None):
    """The image of one year -> share of it that is empty"""
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    c0, r0, w, h = box
    img = Image.new("RGB", (w, h), (255, 255, 255))
    keep = {}
    jobs = [(c, r) for r in range(r0 // 256, (r0 + h - 1) // 256 + 1)
            for c in range(c0 // 256, (c0 + w - 1) // 256 + 1)]
    gaps = coarse = 0
    with ThreadPoolExecutor(6) as ex:
        res = ex.map(lambda j: tile_picture(kind, year, z, j[0],
                                            j[1], keep), jobs)
        for k, ((c, r), (im, up)) in enumerate(zip(jobs, res)):
            if im is None:
                gaps += 1
            else:
                img.paste(im, (c * 256 - c0, r * 256 - r0))
                coarse += up > 0
            if prog is not None:
                prog((k + 1.0) / len(jobs))
    n = float(len(jobs))
    if gaps == len(jobs):
        return 1.0, 0.0
    px = ZOOM[z]
    img.save(path + ".part", "JPEG", quality=92)
    with open(path[:-4] + ".jgw", "w") as fh:
        fh.write("{0:.6f}\n0\n0\n{1:.6f}\n{2:.4f}\n{3:.4f}\n".format(
            px, -px, E00 + (c0 + 0.5) * px, N00 - (r0 + 0.5) * px))
    os.replace(path + ".part", path)
    return gaps / n, coarse / n


def start_job(key, todo, kind, box, z):
    import threading
    import scriptcontext as sc
    comp = ghenv.Component
    old = sc.sticky.get(key)
    if old is not None and old["state"] == "running":
        return
    job = {"state": "running", "done": 0, "total": len(todo),
           "errors": [], "notes": [], "frac": 0.0}
    sc.sticky[key] = job

    def poke():
        def rerun():
            try:
                comp.ExpireSolution(True)
            except Exception:
                pass
        Rhino.RhinoApp.InvokeOnUiThread(System.Action(rerun))

    def ticker():
        while job["state"] == "running":
            time.sleep(1.5)
            poke()

    def work():
        for k, (year, path) in enumerate(todo):
            job["done"] = k
            job["frac"] = 0.0

            def prog(f):
                job["frac"] = f
            try:
                gap, coarse = fetch_year(kind, year, box, z, path,
                                         prog)
                if gap >= 1:
                    job["errors"].append(
                        "{}: nothing for this place.".format(year))
                elif gap > 0:
                    job["notes"].append("{}: {:.0f} % of the area "
                                        "is empty".format(
                                            year, 100 * gap))
                if coarse > 0.5 and gap < 1:
                    job["notes"].append("{}: only coarser images "
                                        "exist".format(year))
            except Exception as e:
                job["errors"].append("{} failed: {}".format(year, e))
        job["done"] = len(todo)
        job["state"] = "done"
        poke()
    threading.Thread(target=work, daemon=True).start()
    threading.Thread(target=ticker, daemon=True).start()


def small(path, n):
    """The image, reduced to at most n pixels in all -> array
    with the first row in the south, factor"""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(path).convert("RGB")
    f = max(1.0, math.sqrt(im.size[0] * im.size[1] / float(n)))
    if f > 1:
        im = im.resize((max(1, int(round(im.size[0] / f))),
                        max(1, int(round(im.size[1] / f)))),
                       Image.LANCZOS)
    return np.asarray(im)[::-1]


def bake_years(done, years, lo, hi):
    doc_ = Rhino.RhinoDoc.ActiveDoc
    if doc_ is None:
        raise ValueError("no Rhino document")

    def layer(name, parent=None):
        full = name if parent is None else "Time Travel::" + name
        i = doc_.Layers.FindByFullPath(full, -1)
        if i < 0:
            L = Rhino.DocObjects.Layer()
            L.Name = name
            if parent is not None:
                L.ParentLayerId = doc_.Layers[parent].Id
            i = doc_.Layers.Add(L)
        return i
    top = layer("Time Travel")
    n = 0
    for path, year in zip(done, years):
        idx = layer(str(year), top)
        pln = rg.Plane(rg.Point3d(lo[0], lo[1], 0.0),
                       rg.Vector3d.XAxis, rg.Vector3d.YAxis)
        gid = doc_.Objects.AddPictureFrame(
            pln, path, False, hi[0] - lo[0], hi[1] - lo[1], True,
            False)
        if gid != System.Guid.Empty:
            o = doc_.Objects.FindId(gid)
            if o is not None:
                o.Attributes.LayerIndex = idx
                o.CommitChanges()
            n += 1
    doc_.Views.Redraw()
    return n


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    import scriptcontext as sc
    s = m_per_unit()
    crvs = load_curves("area")
    org = load_points("origin")
    ext = sc.sticky.get(map_key())
    if not isinstance(ext, tuple):
        ext = None
    if get_opt("browse", False, bool):
        try:
            open_map(ext, map_key())
            remark("The map opened in your web browser. Choose the "
                   "area and press 'Use this area'.")
        except Exception as e:
            error("The map could not be opened: {}".format(e))
    if crvs:
        bbs = [c.GetBoundingBox(True) for c in crvs]
        lo = (min(b.Min.X for b in bbs), min(b.Min.Y for b in bbs))
        hi = (max(b.Max.X for b in bbs), max(b.Max.Y for b in bbs))
        tag = lv95_tag(crvs)
        if org:
            ox, oy = org[0].X, org[0].Y
        elif tag:
            ox, oy = tag
        else:
            ox = oy = 0.0
        e0, n0 = ox + lo[0] * s, oy + lo[1] * s
        e1, n1 = ox + hi[0] * s, oy + hi[1] * s
    elif ext:
        e0, n0, e1, n1 = ext
        ox, oy = (org[0].X, org[0].Y) if org else (0.0, 0.0)
    else:
        remark("Draw an area, connect 'area_out', or press 'browse'.")
        out["info"] = "Choose an area."
        return out
    if not (2.4e6 < e0 < 2.9e6 and 1.0e6 < n0 < 1.4e6):
        error("The area is not in Switzerland in LV95. Connect "
              "'origin' (e.g. 'shift' of an import).")
        return out
    out["shift"] = suggested_shift(org, ox, oy, e0, n0)
    out["area_out"] = tag_lv95(rg.PolylineCurve([
        rg.Point3d((e - ox) / s, (n - oy) / s, 0.0) for e, n in
        ((e0, n0), (e1, n0), (e1, n1), (e0, n1), (e0, n0))]), ox, oy)
    kind = 1 if get_opt("source", 0, int) == 1 else 0
    layer, _, _, first, last = SOURCES[kind]
    span = max(e1 - e0, n1 - n0)
    px = get_opt("pixel", 0.0, float)
    if px <= 0:
        px = max(span / 2000.0, 0.5 if kind else 1.0)
        # one step coarser when it is close
        near = [v for v in ZOOM.values() if px <= v <= 1.3 * px]
        px = min(near) if near else px
    if span / px > MAX_PX:
        px = span / MAX_PX
        warn("Pixel raised for this large area: at most {:,} along "
             "one side.".format(MAX_PX))
        up = [v for v in ZOOM.values() if v >= px]
        px = min(up) if up else px
    z = zoom_for(px, last)
    px = ZOOM[z]
    c0 = int(math.floor((e0 - E00) / px + 1e-6))
    r0 = int(math.floor((N00 - n1) / px + 1e-6))
    w = max(1, int(math.ceil((e1 - E00) / px - 1e-6)) - c0)
    h = max(1, int(math.ceil((N00 - n0) / px - 1e-6)) - r0)
    if c0 < 0 or r0 < 0:
        error("The area reaches beyond the national maps.")
        return out
    # the images in the model
    lo = ((E00 + c0 * px - ox) / s, (N00 - (r0 + h) * px - oy) / s)
    hi = ((E00 + (c0 + w) * px - ox) / s, (N00 - r0 * px - oy) / s)
    out["frame"] = rg.PolylineCurve([rg.Point3d(x, y, 0.0) for x, y
                                     in ((lo[0], lo[1]),
                                         (hi[0], lo[1]),
                                         (hi[0], hi[1]),
                                         (lo[0], hi[1]),
                                         (lo[0], lo[1]))])
    want = []
    for v in get_list("years"):
        try:
            v = float(v)
        except (TypeError, ValueError):
            warn("'years' takes numbers such as 1930.")
            continue
        if not 1500 < v < 2200:
            warn("'{:g}' is no year.".format(v))
            continue
        want.append(v)
    there = []
    try:
        there = years_there(kind)
    except Exception as e:
        remark("The list of years could not be read ({}): the years "
               "are asked for as they are.".format(e))
    ys = choose_years(want, there, first)
    if len(ys) > 40:
        warn("At most 40 years at once.")
        ys = ys[:40]
    folder = str(globals().get("folder") or "").strip()
    if not folder:
        folder = os.path.join(cache_dir(), "past")
    if not os.path.isdir(folder):
        os.makedirs(folder)
    name = "{}_{{}}_{:g}m_{}_{}_{}x{}.jpg".format(
        "photo" if kind else "map", px, c0, r0, w, h)
    paths = [os.path.join(folder, name.format(y)) for y in ys]
    key = map_key() + "_past"
    job = sc.sticky.get(key)
    lines = ["{}: {}".format("aerial photographs" if kind else
                             "historical maps", ", ".join(
                                 str(y) for y in ys)),
             "{:,} x {:,} pixels of {:g} m each".format(w, h, px)]
    if there:
        lines.append("the service has {} years, {} to {}".format(
            len(there), there[0], there[-1]))
    if job is not None and job["state"] == "running":
        k = min(job["done"] + 1, job["total"])
        show_progress((job["done"] + job["frac"])
                      / max(job["total"], 1), "year {}/{}".format(
                          k, job["total"]), keep=True)
        lines.append("downloading year {} of {} ...".format(
            k, job["total"]))
        remark("Downloading in the background ...")
        out["info"] = "\n".join(lines)
        return out
    if job is not None:
        if job["state"] == "done":
            for m_ in job["errors"]:
                warn(m_)
            job["state"] = "shown"
        lines += job["notes"]
    todo = [(y, p) for y, p in zip(ys, paths)
            if not os.path.exists(p)]
    if todo and get_opt("run", False, bool):
        start_job(key, todo, kind, (c0, r0, w, h), z)
        lines.append("download started: {} image(s)".format(
            len(todo)))
        out["info"] = "\n".join(lines)
        return out
    done = [(y, p) for y, p in zip(ys, paths) if os.path.exists(p)]
    if todo:
        lines.append("{} of {} images there; press 'run' to download "
                     "the rest".format(len(done), len(ys)))
    if not done:
        out["info"] = "\n".join(lines)
        return out
    ys = [y for y, _ in done]
    paths = [p for _, p in done]
    out["images"], out["years_out"] = paths, ys
    summary("{} - {}".format(ys[0], ys[-1]) if len(ys) > 1
            else str(ys[0]))
    show_progress(0.4, "images")
    # the pictures for the film and the meshes
    pics = [small(p, 1.2e6) for p in paths]
    H, W = pics[0].shape[:2]
    cell = (hi[0] - lo[0]) / float(W)
    same = [str(b) for a, b, p, q in zip(ys, ys[1:], pics, pics[1:])
            if np.abs(p.astype(float) - q).mean() < 0.4]
    if same:
        lines.append("no newer image than the year before: "
                     + ", ".join(same))
    mesh = load_surface("terrain")
    if mesh is not None:
        show_progress(0.6, "terrain")
        bb = mesh.GetBoundingBox(True)
        if bb.Min.X > hi[0] or bb.Max.X < lo[0] or \
                bb.Min.Y > hi[1] or bb.Max.Y < lo[1]:
            warn("The terrain does not lie in the area: check "
                 "'origin'.")
            mesh = None

    def coloured(rgb, n):
        """The images on the terrain, about n points."""
        if mesh is None:
            b = rg.BoundingBox(rg.Point3d(lo[0], lo[1], 0.0),
                               rg.Point3d(hi[0], hi[1], 0.0))
        else:
            b = rg.BoundingBox(
                rg.Point3d(max(bb.Min.X, lo[0]),
                           max(bb.Min.Y, lo[1]), 0.0),
                rg.Point3d(min(bb.Max.X, hi[0]),
                           min(bb.Max.Y, hi[1]), 0.0))
        a = (b.Max.X - b.Min.X) * (b.Max.Y - b.Min.Y)
        g = Grid(b, max(math.sqrt(a / float(n)), cell), int(n * 1.2))
        zz = g.sample(mesh) if mesh is not None else \
            np.zeros((len(g.ys), len(g.xs)))
        X, Y = np.meshgrid((g.xs - lo[0]) / cell - 0.5,
                           (g.ys - lo[1]) / ((hi[1] - lo[1]) / H)
                           - 0.5)
        return g, zz, [np.stack([ndimage.map_coordinates(
            c[..., k].astype(float), [Y, X], order=1,
            mode="nearest") for k in range(3)], -1) for c in rgb]
    at = get_opt("year", 0.0, float)
    at = min(max(at, ys[0]), ys[-1])
    k = int(np.clip(np.searchsorted(ys, at, "right") - 1, 0,
                    max(len(ys) - 2, 0)))
    if len(ys) > 1:
        f = (at - ys[k]) / float(ys[k + 1] - ys[k])
        pic = pics[k] * (1 - f) + pics[k + 1] * f
    else:
        pic = pics[0].astype(float)
    g, zz, (c,) = coloured([pic], 9e5)
    out["mesh"] = grid_mesh(g, zz, np.rint(c).astype(np.uint8))
    lines.append("'mesh' shows {:.0f}".format(at))
    show_progress(0.8, "states")
    g2, z2, cs = coloured(pics, min(3e5, 2.4e6 / len(ys)))
    out["states"] = [grid_mesh(g2, z2, np.rint(c).astype(np.uint8))
                     for c in cs]
    if len(ys) > 1:
        fl = {"name": "Time Travel", "unit": "year",
              "t0": float(ys[0]), "t1": float(ys[-1]),
              "legend": None, "layers": [{
                  "type": "images", "x0": lo[0], "y0": lo[1],
                  "x1": hi[0], "y1": hi[1], "times": ys,
                  "rgb": pics}]}
        if mesh is not None:
            fl["ground"] = {"x0": float(g2.xs[0]),
                            "y0": float(g2.ys[0]),
                            "cell": float(g2.cell),
                            "z": z2.astype(np.float32)}
        out["film"] = film_publish(fl)
    if get_opt("bake", False, bool):
        try:
            lines.append("baked {} image(s) on 'Time Travel'".format(
                bake_years(paths, ys, lo, hi)))
        except Exception as e:
            error("Bake failed: {}".format(e))
    lines.append("images in {}".format(folder))
    lines.append("source: Federal Office of Topography swisstopo")
    lines.append("time: {:.1f} s".format(time.time() - T0))
    out["info"] = "\n".join(lines)
    return out


safe_run(main, "Time Travel", DESCRIPTIONS)
