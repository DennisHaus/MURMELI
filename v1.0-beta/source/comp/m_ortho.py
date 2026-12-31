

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
    "pixel": (
        "Pixel size in metres. Empty = 0.5 for today; for other\n"
        "years fitted to the area. SWISSIMAGE is sharp down to\n"
        "0.1. Half the pixel = four times the data: 10 x 10 km\n"
        "at 0.5 m are 400 million pixels (about 150 MB)."),
    "layer": (
        "0 = SWISSIMAGE aerial photo (default)\n"
        "1 = swisstopo map in colour\n"
        "2 = swisstopo map in grey\n"
        "With 'years': 0 = aerial photos from 1926, 1 or 2 =\n"
        "historical maps from 1844 (Dufour, Siegfried,\n"
        "national map)."),
    "years": (
        "Empty = today (default). Years such as 1880, 1930,\n"
        "1980, 2020 = the images of these years; the nearest\n"
        "year that exists is taken. 0 = six years over the\n"
        "whole time. List Access."),
    "year": (
        "The year that 'mesh' shows, for a slider. Between two\n"
        "of the 'years' the images fade. 0 = the first."),
    "terrain": (
        "Terrain the image is laid over in 'mesh': meshes, Breps\n"
        "or a cloud (List Access). Empty = a flat image."),
    "folder": (
        "Folder for the images (default: a MURMELI folder in\n"
        "the temp folder). Sheets already there are not\n"
        "downloaded again."),
    "run": (
        "Connect a Button: downloads the missing sheets in the\n"
        "background; 'info' shows the progress."),
    "preview": (
        "True = 'mesh' shows the orthophoto as a coloured mesh\n"
        "(about 1 million points, for the Rhino viewport).\n"
        "Default True."),
    "bake": (
        "Connect a Button: adds every sheet as a picture frame\n"
        "on the layer 'Orthophoto', or every year on its own\n"
        "layer below 'Time Travel'."),
    "images": (
        "Paths of the images (JPG with world file .jgw), one per\n"
        "sheet or one per year."),
    "frames": "Rectangle of every image in the model.",
    "years_out": "The years of 'images', after snapping.",
    "states": (
        "One coloured terrain per year, coarser than 'mesh',\n"
        "e.g. for 'map_states' of Painted Film."),
    "film": (
        "The years fading into each other, for Export Video."),
    "mesh": (
        "Coloured mesh of the whole area, on 'terrain' if there\n"
        "is one; with 'years' the image of 'year'."),
    "area_out": "The area as a rectangle in the model.",
    "shift": (
        "Suggested model origin in LV95: the lower left\n"
        "kilometre corner of the area (or 'origin', when it\n"
        "is given). Nothing is moved by default. Connect it to\n"
        "'origin' here and of the imports to work near 0/0:\n"
        "steadier display and more reliable Rhino commands\n"
        "than at 2'600'000 / 1'200'000."),
}
OUTPUT_NAMES = ["images", "years_out", "frames", "mesh", "states",
                "film", "area_out", "shift", "info"]
SHEET = 8000          # pixels per sheet side
REQ = 2000            # pixels per WMS request side


def sheets(e0, n0, e1, n1, px):
    """Sheets of the area: (row, col, e0, n0, e1, n1, w, h)."""
    W = max(1, int(math.ceil((e1 - e0) / px)))
    H = max(1, int(math.ceil((n1 - n0) / px)))
    out = []
    for r0 in range(0, H, SHEET):
        for c0 in range(0, W, SHEET):
            w, h = min(SHEET, W - c0), min(SHEET, H - r0)
            se0 = e0 + c0 * px
            sn1 = n1 - r0 * px
            out.append((r0 // SHEET, c0 // SHEET, se0, sn1 - h * px,
                        se0 + w * px, sn1, w, h))
    return out


def sheet_path(folder, layer, px, e0, n0, sh):
    r, c = sh[0], sh[1]
    return os.path.join(folder, "ortho_{}_{:g}m_{:.0f}_{:.0f}_{}_{}"
                        ".jpg".format(layer, px, e0, n0, r, c))


def fetch_sheet(sh, layer, px, path, prog=None):
    """One sheet from WMS pieces, stitched with Pillow."""
    import io
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    _, _, se0, sn0, se1, sn1, w, h = sh
    img = Image.new("RGB", (w, h))
    jobs = []
    for r0 in range(0, h, REQ):
        for c0 in range(0, w, REQ):
            ww, hh = min(REQ, w - c0), min(REQ, h - r0)
            url = WMS.format(
                layer=ORTHO_LAYERS[layer], w=ww, h=hh,
                fmt="image/jpeg", e0=se0 + c0 * px,
                e1=se0 + (c0 + ww) * px, n1=sn1 - r0 * px,
                n0=sn1 - (r0 + hh) * px)
            jobs.append((r0, c0, url))

    def get(job):
        req = urllib.request.Request(job[2], headers={
            "User-Agent": "MURMELI Grasshopper plug-in"})
        with urllib.request.urlopen(req, timeout=120) as f:
            return job, f.read()
    with ThreadPoolExecutor(6) as ex:
        for k, ((r0, c0, _), data) in enumerate(ex.map(get, jobs)):
            img.paste(Image.open(io.BytesIO(data)).convert("RGB"),
                      (c0, r0))
            if prog is not None:
                prog((k + 1) / float(len(jobs)))
    img.save(path + ".part", "JPEG", quality=90)
    os.replace(path + ".part", path)
    with open(path[:-4] + ".jgw", "w") as fh:
        fh.write("{0:.6f}\n0\n0\n{1:.6f}\n{2:.4f}\n{3:.4f}\n".format(
            px, -px, se0 + 0.5 * px, sn1 - 0.5 * px))


def start_job(key, todo, layer, px):
    import threading
    import scriptcontext as sc
    comp = ghenv.Component
    old = sc.sticky.get(key)
    if old is not None and old["state"] == "running":
        return
    job = {"state": "running", "done": 0, "total": len(todo),
           "errors": [], "frac": 0.0}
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
        for k, (sh, path) in enumerate(todo):
            job["done"] = k
            job["frac"] = 0.0

            def prog(f):
                job["frac"] = f
            try:
                fetch_sheet(sh, layer, px, path, prog)
            except Exception as e:
                job["errors"].append("Sheet {}-{} failed: {}".format(
                    sh[0], sh[1], e))
            poke()
        job["done"] = len(todo)
        job["state"] = "done"
        poke()
    threading.Thread(target=work, daemon=True).start()
    threading.Thread(target=ticker, daemon=True).start()


def preview_mesh(done, e0, n0, e1, n1, px, ox, oy, s, ground=None):
    """Downsampled mosaic of the sheets as a coloured mesh."""
    from PIL import Image
    W = int(math.ceil((e1 - e0) / px))
    H = int(math.ceil((n1 - n0) / px))
    f = max(1, int(math.ceil(math.sqrt(W * H / 1.0e6))))
    mw = int(math.ceil(W / float(f)))
    mh = int(math.ceil(H / float(f)))
    mos = np.zeros((mh, mw, 3), dtype=np.uint8)
    for sh, path in done:
        im = Image.open(path).convert("RGB")
        sw = max(1, int(math.ceil(sh[6] / float(f))))
        shh = max(1, int(math.ceil(sh[7] / float(f))))
        a = np.asarray(im.resize((sw, shh), Image.BILINEAR))
        r0 = int(round((n1 - sh[5]) / px / f))
        c0 = int(round((sh[2] - e0) / px / f))
        hh = min(shh, mh - r0)
        ww = min(sw, mw - c0)
        mos[r0:r0 + hh, c0:c0 + ww] = a[:hh, :ww]
    cell = px * f
    xs = (e0 + (np.arange(mw) + 0.5) * cell - ox) / s
    ys = (n1 - (np.arange(mh) + 0.5) * cell - oy) / s
    X, Y = np.meshgrid(xs, ys)
    V = np.column_stack([X.ravel(), Y.ravel(), np.zeros(X.size)])
    idx = np.arange(mh * mw).reshape(mh, mw)
    F = np.column_stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(),
                         idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()])
    if ground is not None:
        # laid over the terrain; outside of it no mesh
        P, T = mesh_tris(ground)
        z = raster_heights(P, T, xs[0], ys[-1], cell / s, mw, mh)
        z = z[::-1].ravel()
        ok = ~np.isnan(z)
        if ok.any():
            V[:, 2] = np.where(ok, z, 0.0)
            F = F[ok[F].all(1)]
            used = np.zeros(len(V), bool)
            used[F] = True
            new = np.cumsum(used) - 1
            V, F = V[used], new[F]
            mos = mos.reshape(-1, 3)[used]
        else:
            warn("The terrain does not lie in the area: check "
                 "'origin'.")
    c = mos.reshape(-1, 3).astype(np.int64)
    argb = 0xFF000000 | (c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2]
    return build_mesh(V, F, argb)


def bake_frames(done, ox, oy, s):
    doc_ = Rhino.RhinoDoc.ActiveDoc
    if doc_ is None:
        raise ValueError("no Rhino document")
    idx = doc_.Layers.FindByFullPath("Orthophoto", -1)
    if idx < 0:
        L = Rhino.DocObjects.Layer()
        L.Name = "Orthophoto"
        idx = doc_.Layers.Add(L)
    at = Rhino.DocObjects.ObjectAttributes()
    at.LayerIndex = idx
    n = 0
    for sh, path in done:
        pln = rg.Plane(rg.Point3d((sh[2] - ox) / s, (sh[3] - oy) / s,
                                  0.0), rg.Vector3d.XAxis,
                       rg.Vector3d.YAxis)
        gid = doc_.Objects.AddPictureFrame(
            pln, path, False, (sh[4] - sh[2]) / s,
            (sh[5] - sh[3]) / s, True, False)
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
    if get_list("years"):
        lay = min(max(get_opt("layer", 0, int), 0), 2)
        return past_main(out, (e0, n0, e1, n1), crvs, ox, oy, s,
                         lay)
    px = get_opt("pixel", 0.5, float)
    px = max(0.1, px) if px > 0 else 0.5
    npx = (e1 - e0) / px * (n1 - n0) / px
    if npx > 2.0e9:
        px = math.sqrt((e1 - e0) * (n1 - n0) / 2.0e9)
        warn("Pixel raised to {:.2f} m (at most 2 billion pixels)."
             .format(px))
    layer = min(max(get_opt("layer", 0, int), 0), 2)
    folder = str(globals().get("folder") or "").strip()
    if not folder:
        folder = os.path.join(cache_dir(), "ortho")
    if not os.path.isdir(folder):
        os.makedirs(folder)
    shs = sheets(e0, n0, e1, n1, px)
    paths = [sheet_path(folder, layer, px, e0, n0, sh) for sh in shs]
    done = [(sh, p) for sh, p in zip(shs, paths) if os.path.exists(p)]
    todo = [(sh, p) for sh, p in zip(shs, paths)
            if not os.path.exists(p)]
    out["frames"] = [rg.PolylineCurve([
        rg.Point3d((e - ox) / s, (n - oy) / s, 0.0) for e, n in
        ((sh[2], sh[3]), (sh[4], sh[3]), (sh[4], sh[5]),
         (sh[2], sh[5]), (sh[2], sh[3]))]) for sh in shs]
    W = int(math.ceil((e1 - e0) / px))
    H = int(math.ceil((n1 - n0) / px))
    lines = ["{:.0f} x {:.0f} m at {:g} m: {:,} x {:,} pixels in {} "
             "sheet(s)".format(e1 - e0, n1 - n0, px, W, H, len(shs))]
    key = map_key() + "_ortho"
    job = sc.sticky.get(key)
    if job is not None and job["state"] == "running":
        show_progress((job["done"] + job.get("frac", 0.0))
                      / max(job["total"], 1), "sheet {}/{}".format(
                          min(job["done"] + 1, job["total"]),
                          job["total"]), keep=True)
        lines.append("downloading sheet {} of {} ...".format(
            min(job["done"] + 1, job["total"]), job["total"]))
        remark("Downloading in the background ...")
        out["info"] = "\n".join(lines)
        return out
    if job is not None and job["state"] == "done":
        for m_ in job["errors"]:
            warn(m_)
        job["state"] = "shown"
    if todo and get_opt("run", False, bool):
        start_job(key, todo, layer, px)
        lines.append("download started: {} sheet(s)".format(
            len(todo)))
        out["info"] = "\n".join(lines)
        return out
    if todo:
        lines.append("{} of {} sheet(s) there; press 'run' to "
                     "download the rest".format(len(done), len(shs)))
        out["info"] = "\n".join(lines)
        return out
    out["images"] = [p for _, p in done]
    summary("{} sheet(s), {:g} m".format(len(done), px))
    show_progress(0.5, "preview")
    if get_opt("preview", True, bool):
        try:
            out["mesh"] = preview_mesh(done, e0, n0, e1, n1, px, ox,
                                       oy, s, load_surface("terrain")
                                       if raw_items("terrain")
                                       else None)
        except Exception as e:
            warn("No preview: {}".format(e))
    if get_opt("bake", False, bool):
        try:
            nb = bake_frames(done, ox, oy, s)
            lines.append("baked {} picture frame(s) on 'Orthophoto'"
                         .format(nb))
        except Exception as e:
            error("Bake failed: {}".format(e))
    lines.append("images in {}".format(folder))
    out["info"] = "\n".join(lines)
    return out


safe_run(main, "Orthophoto", DESCRIPTIONS)
