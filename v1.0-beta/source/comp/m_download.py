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
        "LV95 coordinates of the model origin, e.g. the\n"
        "'shift' output of an import. Empty = the lower left\n"
        "kilometre corner of a map area, or LV95 coordinates\n"
        "for a drawn 'area'."),
    "product": (
        "0 = swissSURFACE3D (LiDAR point cloud, .las/.laz)\n"
        "1 = swissALTI3D (elevation model, .xyz)\n"
        "2 = swissBUILDINGS3D (buildings, .dxf)"),
    "folder": "Folder for the downloaded files.",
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
        "LV95 point at the model origin. Connect it to\n"
        "'origin' of the imports so the data lands on\n"
        "'area_out'."),
}
OUTPUT_NAMES = ["files", "tiles", "area_out", "shift", "info"]

API = "https://data.geo.admin.ch/api/stac/v1/collections/"
PRODUCTS = [
    ("ch.swisstopo.swisssurface3d", (".copc.laz", ".laz",
                                     ".las.zip", ".las")),
    ("ch.swisstopo.swissalti3d", ("_0.5_2056_5728.xyz.zip",
                                  ".xyz.zip", ".tif")),
    ("ch.swisstopo.swissbuildings3d_2", (".dxf.zip", ".dxf")),
]


def get_json(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "MURMELI Grasshopper plug-in"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def find_items(coll, bbox):
    url = API + coll + "/items?limit=100&bbox={:.6f},{:.6f}," \
        "{:.6f},{:.6f}".format(*bbox)
    items = []
    while url:
        data = get_json(url)
        items += data.get("features", [])
        url = None
        for l in data.get("links", []):
            if l.get("rel") == "next":
                url = l.get("href")
    return items


def tile_key(item):
    """'swisssurface3d_2021_2683-1247' -> ('2683-1247', 2021)."""
    parts = item.get("id", "").split("_")
    tile = parts[-1]
    year = 0
    for p in parts:
        if p.isdigit() and len(p) == 4:
            year = int(p)
    if not year:
        dt = item.get("properties", {}).get("datetime") or ""
        year = int(dt[:4]) if dt[:4].isdigit() else 0
    return tile, year


def pick_asset(item, prefs):
    assets = item.get("assets", {})
    for ext in prefs:
        for name, a in sorted(assets.items()):
            if name.lower().endswith(ext):
                return a.get("href")
    return None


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


def fetch(href, folder, idx, stop=None):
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
            while True:
                if stop is not None and stop():
                    raise RuntimeError("stopped")
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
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
        if org:
            ox, oy = org[0].X, org[0].Y
        else:
            ox = math.floor(e0 / 1000.0) * 1000.0
            oy = math.floor(n0 / 1000.0) * 1000.0
    else:
        remark("Draw the area and connect it to 'area', or press "
               "'browse'.")
        out["info"] = "Choose an area."
        return out
    if not (2400000 < e0 < 2900000 and 1050000 < n0 < 1350000):
        error("The area is not in Switzerland in LV95. Connect the "
              "'shift' of an import to 'origin'.")
        return out
    out["shift"] = rg.Point3d(ox, oy, 0.0)
    corners = [rg.Point3d((e - ox) / s, (n - oy) / s, 0.0)
               for e, n in ((e0, n0), (e1, n0), (e1, n1), (e0, n1),
                            (e0, n0))]
    out["area_out"] = tag_lv95(rg.PolylineCurve(corners), ox, oy)
    lon0, lat0 = lv95_to_wgs84(e0, n0)
    lon1, lat1 = lv95_to_wgs84(e1, n1)
    prod = min(max(get_opt("product", 0, int), 0), 2)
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
        lines.append("downloading tile {} of {} ({}) ...".format(
            min(job["done"] + 1, job["total"]), job["total"],
            job["now"]))
        lines.append("Rhino stays usable; the files come out "
                     "when all tiles are there.")
        remark("Downloading in the background ...")
        out["info"] = "\n".join(lines)
        return out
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
    ortho = get_opt("ortho", False, bool) and prod in (0, 1)
    job = {"state": "running", "done": 0, "total": len(jobs),
           "now": "", "errors": []}
    sc.sticky[jkey] = job

    def refresh():
        try:
            comp.ExpireSolution(True)
        except Exception:
            pass

    def poke():
        Rhino.RhinoApp.InvokeOnUiThread(System.Action(refresh))

    def work():
        idx = read_index(folder)
        last = time.time()
        for k, (tile, href) in enumerate(jobs):
            job["now"] = tile
            job["done"] = k
            if time.time() - last > 2.0:
                poke()
                last = time.time()
            try:
                files = fetch(href, folder, idx)
                write_index(folder, idx)
            except Exception as e:
                job["errors"].append("Tile {} failed: {}".format(
                    tile, e))
                continue
            if not ortho:
                continue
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


safe_run(main, "swisstopo", DESCRIPTIONS)
