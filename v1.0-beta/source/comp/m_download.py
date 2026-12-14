import re


import json
import zipfile
import urllib.request

DESCRIPTIONS = {
    "area": (
        "Outline(s) of the area in the model (List Access).\n"
        "Every 1 km tile it touches is downloaded. Empty =\n"
        "the area chosen with 'browse'."),
    "browse": (
        "Connect a Button: opens the swisstopo map in your\n"
        "default web browser, with the 1 km tiles of the\n"
        "swisstopo data drawn on it. Click two corners of the\n"
        "area ('Snap to 1 km tiles' takes whole tiles) and\n"
        "press 'Use this area'; the tab then closes itself.\n"
        "The choice is kept until you choose again."),
    "origin": (
        "LV95 coordinates of the model origin, e.g. 'shift'.\n"
        "Empty = no shift: everything stays in LV95, like the\n"
        "files the imports read."),
    "product": (
        "0 = swissSURFACE3D (LiDAR point cloud, .laz), roughly\n"
        "    15-20 million points per km2: for small sites\n"
        "1 = swissALTI3D 0.5 m (terrain, .xyz), 4 million\n"
        "    points per km2\n"
        "2 = swissALTI3D 2 m (terrain, .xyz), 250'000 points\n"
        "    per km2: for large areas\n"
        "3 = swissBUILDINGS3D (buildings, .dxf)\n"
        "All come in the same 1 km tiles."),
    "folder": (
        "Folder for the downloaded files (default:\n"
        "Documents/MURMELI/swisstopo, made when needed)."),
    "download": (
        "Connect a Button: fetches the missing tiles in the\n"
        "background (Rhino stays usable, 'info' shows the\n"
        "progress). When all tiles of the area are in\n"
        "'folder', 'files' gives them, also later without\n"
        "pressing."),
    "collection": "Other STAC collection id (optional).",
    "ortho": (
        "True = also save the SWISSIMAGE orthophoto of every\n"
        "tile next to it (JPG with world file). The LAS and\n"
        "XYZ imports then colour the points with it, without\n"
        "internet. Default False."),
    "pixel": (
        "Pixel size of the saved orthophotos in m (default\n"
        "0.25: 4 images of 500 x 500 m per 1 km tile)."),
    "files": "Downloaded files, ready for the import components.",
    "tiles": "Tiles found for the area (id and year).",
    "area_out": (
        "The area as a rectangle in the model. It carries its\n"
        "LV95 position: Site Plan 'area' needs nothing else."),
    "shift": (
        "Suggested model origin in LV95: the lower left\n"
        "kilometre corner of the area (or 'origin', when it\n"
        "is given). Nothing is moved by default. Connect it to\n"
        "'origin' here and of the imports to work near 0/0:\n"
        "steadier display and more reliable Rhino commands\n"
        "than at 2'600'000 / 1'200'000."),
}
OUTPUT_NAMES = ["files", "tiles", "area_out", "shift", "info"]

API = "https://data.geo.admin.ch/api/stac/v1/collections/"
PRODUCTS = [
    ("ch.swisstopo.swisssurface3d", (".copc.laz", ".laz",
                                     ".las.zip", ".las")),
    ("ch.swisstopo.swissalti3d", ("_0.5_2056_5728.xyz.zip",
                                  ".xyz.zip", ".tif")),
    ("ch.swisstopo.swissalti3d", ("_2_2056_5728.xyz.zip",)),
    ("ch.swisstopo.swissbuildings3d_2", (".dxf.zip", ".dxf")),
]


INDEX = "murmeli_tiles.json"


def read_index(folder):
    try:
        with open(os.path.join(folder, INDEX)) as fh:
            return json.load(fh)
    except Exception:
        return {}


def write_index(folder, idx):
    try:
        with open(os.path.join(folder, INDEX), "w") as fh:
            json.dump(idx, fh, indent=0)
    except Exception:
        pass


def local_files(href, folder, idx):
    """Files of a tile that are already on disk, or None."""
    name = href.split("/")[-1]
    path = os.path.join(folder, name)
    if name.lower().endswith(".zip"):
        lst = idx.get(name)
        if lst and all(os.path.exists(os.path.join(folder, f))
                       for f in lst):
            return [os.path.join(folder, f) for f in lst]
        return None
    return [path] if os.path.exists(path) else None


def fetch(href, folder, idx, stop=None, prog=None):
    """Download one tile (to .part, renamed when complete, so a
    broken download is never taken for a file)."""
    got = local_files(href, folder, idx)
    if got:
        return got
    name = href.split("/")[-1]
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        part = path + ".part"
        req = urllib.request.Request(href, headers={
            "User-Agent": "MURMELI Grasshopper plug-in"})
        with urllib.request.urlopen(req, timeout=120) as r, \
                open(part, "wb") as fh:
            try:
                size = float(r.headers.get("Content-Length") or 0)
            except Exception:
                size = 0.0
            got = 0
            while True:
                if stop is not None and stop():
                    raise RuntimeError("stopped")
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
                got += len(chunk)
                if prog is not None and size > 0:
                    prog(min(got / size, 1.0))
        os.replace(part, path)
    if path.lower().endswith(".zip"):
        out = []
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.endswith("/"):
                    continue
                target = os.path.join(folder, os.path.basename(n))
                if not os.path.exists(target):
                    with z.open(n) as src, \
                            open(target + ".part", "wb") as dst:
                        dst.write(src.read())
                    os.replace(target + ".part", target)
                out.append(os.path.basename(target))
        idx[name] = out
        return [os.path.join(folder, f) for f in out]
    return [path]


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
            url = open_map(ext, map_key())
            remark("The map opened in your web browser ({}). "
                   "Choose the area there and press 'Use this "
                   "area'.".format(url))
        except Exception as e:
            error("The map could not be opened: {}".format(e))
    if crvs:
        bb = rg.BoundingBox.Empty
        for c in crvs:
            bb.Union(c.GetBoundingBox(True))
        tag = lv95_tag(crvs)
        ox, oy = (org[0].X, org[0].Y) if org else (
            tag if tag else (0.0, 0.0))
        e0, n0 = ox + bb.Min.X * s, oy + bb.Min.Y * s
        e1, n1 = ox + bb.Max.X * s, oy + bb.Max.Y * s
    elif ext:
        e0, n0, e1, n1 = ext
        ox, oy = (org[0].X, org[0].Y) if org else (0.0, 0.0)
    else:
        remark("Draw the area and connect it to 'area', or press "
               "'browse'.")
        out["info"] = "Choose an area."
        return out
    if not (2400000 < e0 < 2900000 and 1050000 < n0 < 1350000):
        error("The area is not in Switzerland in LV95. Connect the "
              "'shift' of an import to 'origin'.")
        return out
    out["shift"] = suggested_shift(org, ox, oy, e0, n0)
    corners = [rg.Point3d((e - ox) / s, (n - oy) / s, 0.0)
               for e, n in ((e0, n0), (e1, n0), (e1, n1), (e0, n1),
                            (e0, n0))]
    out["area_out"] = tag_lv95(rg.PolylineCurve(corners), ox, oy)
    lon0, lat0 = lv95_to_wgs84(e0, n0)
    lon1, lat1 = lv95_to_wgs84(e1, n1)
    prod = min(max(get_opt("product", 0, int), 0), 3)
    coll, prefs = PRODUCTS[prod]
    coll = str(globals().get("collection") or coll).strip()
    bbox = (min(lon0, lon1), min(lat0, lat1),
            max(lon0, lon1), max(lat0, lat1))
    # the tile list is kept: Grasshopper may solve the component
    # often, the swisstopo server is asked once per area
    ckey = (coll,) + tuple(round(v, 6) for v in bbox)
    cache = sc.sticky.setdefault("murmeli_stac_cache", {})
    if ckey in cache:
        items = cache[ckey]
    else:
        try:
            items = find_items(coll, bbox)
        except Exception as e:
            error("STAC request failed: {}".format(e))
            return out
        cache[ckey] = items
    newest = {}
    for it in items:
        tile, year = tile_key(it)
        if tile not in newest or year > newest[tile][0]:
            newest[tile] = (year, it)
    out["tiles"] = ["{} ({})".format(t, y) for t, (y, _) in
                    sorted(newest.items())]
    lines = ["{}: {} tile(s) for {:.0f} x {:.0f} m".format(
        coll, len(newest), e1 - e0, n1 - n0)]
    folder = str(globals().get("folder") or "").strip()
    if not folder:
        folder = os.path.join(os.path.expanduser("~"), "Documents",
                              "MURMELI", "swisstopo")
        try:
            os.makedirs(folder, exist_ok=True)
        except Exception:
            pass
    jobs = []
    for tile, (year, it) in sorted(newest.items()):
        href = pick_asset(it, prefs)
        if href is None:
            warn("No suitable file for tile {}.".format(tile))
            continue
        jobs.append((tile, href))
    jkey = map_key() + "_job"
    job = sc.sticky.get(jkey)
    if job is not None and job["state"] == "running":
        k = min(job["done"] + 1, job["total"])
        show_progress((job["done"] + job.get("frac", 0.0))
                      / max(job["total"], 1),
                      "{} {}/{}".format(
                          "ortho" if job.get("step") == "orthophoto"
                          else "tile", k, job["total"]), keep=True)
        lines.append("downloading tile {} of {} ({}) ...".format(
            k, job["total"], job["now"]))
        lines.append("Rhino stays usable; the files come out "
                     "when all tiles are there.")
        remark("Downloading in the background ...")
        out["info"] = "\n".join(lines)
        return out
    show_message("")
    if job is not None and job["state"] == "done":
        for m in job["errors"]:
            warn(m)
        job["state"] = "shown"
    if folder and os.path.isdir(folder):
        idx = read_index(folder)
        have = [local_files(h, folder, idx) for _, h in jobs]
        n_have = sum(1 for x in have if x)
    else:
        have, n_have = [], 0
    if get_opt("download", False, bool):
        if not folder or not os.path.isdir(folder):
            error("Set 'folder' to an existing folder.")
            return out
        todo = [(t, h) for (t, h), x in zip(jobs, have) if not x]
        if todo or get_opt("ortho", False, bool):
            start_download(jkey, jobs, folder, prod)
            lines.append("download started: {} tile(s) to fetch"
                         .format(len(todo)))
            out["info"] = "\n".join(lines)
            return out
    if jobs and n_have == len(jobs):
        files = [f for x in have for f in x]
        out["files"] = files
        show_message("{} files".format(len(files)))
        lines.append("{} file(s) in {}".format(len(files), folder))
    elif n_have:
        lines.append("{} of {} tile(s) already in the folder; "
                     "press 'download' for the rest".format(
                         n_have, len(jobs)))
    else:
        lines.append("press 'download' to fetch the tiles")
    out["info"] = "\n".join(lines)
    return out


def start_download(jkey, jobs, folder, prod):
    """Fetch the tiles in a background thread; the component
    shows the progress and gives the files when all are there.
    Rhino stays usable meanwhile."""
    import threading
    import scriptcontext as sc
    comp = ghenv.Component
    old = sc.sticky.get(jkey)
    if old is not None and old["state"] == "running":
        return
    px = max(0.1, get_opt("pixel", 0.25, float))
    ortho = get_opt("ortho", False, bool) and prod in (0, 1, 2)
    job = {"state": "running", "done": 0, "total": len(jobs),
           "now": "", "errors": [], "frac": 0.0, "step": ""}
    sc.sticky[jkey] = job

    def refresh():
        try:
            comp.ExpireSolution(True)
        except Exception:
            pass

    def poke():
        Rhino.RhinoApp.InvokeOnUiThread(System.Action(refresh))

    def ticker():
        # refresh the component while the job runs (progress bar)
        while job["state"] == "running":
            time.sleep(1.5)
            poke()

    def work():
        idx = read_index(folder)
        for k, (tile, href) in enumerate(jobs):
            job["now"] = tile
            job["done"] = k
            job["frac"] = 0.0
            job["step"] = "downloading"

            def prog(f):
                job["frac"] = f
            try:
                files = fetch(href, folder, idx, prog=prog)
                write_index(folder, idx)
            except Exception as e:
                job["errors"].append("Tile {} failed: {}".format(
                    tile, e))
                continue
            if not ortho:
                continue
            job["step"] = "orthophoto"
            for f in files:
                low = f.lower()
                m = re.search(r"(\d{4})-(\d{4})",
                              os.path.basename(f))
                if not m or not low.endswith((".laz", ".las",
                                              ".xyz")):
                    continue
                te = int(m.group(1)) * 1000.0
                tn = int(m.group(2)) * 1000.0
                try:
                    save_sidecars(f, te, tn, te + 1000.0,
                                  tn + 1000.0, px)
                except Exception as e:
                    job["errors"].append(
                        "Orthophoto for {} failed: {}".format(
                            os.path.basename(f), e))
        job["done"] = len(jobs)
        job["state"] = "done"
        poke()

    threading.Thread(target=work, daemon=True).start()
    threading.Thread(target=ticker, daemon=True).start()


safe_run(main, "swisstopo", DESCRIPTIONS)
