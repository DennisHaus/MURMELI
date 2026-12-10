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
        "web browser. Click two\n"
        "corners of the area and press 'Use this area'. The\n"
        "choice is kept until you choose again."),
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
        "Connect a Button. Without pressing it, the component\n"
        "only lists the tiles."),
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
    "area_out": "The area as a rectangle in the model.",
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


def lv95_to_wgs84(e, n):
    """swisstopo approximation, accurate to about 1 m."""
    y = (e - 2600000.0) / 1e6
    x = (n - 1200000.0) / 1e6
    lam = (2.6779094 + 4.728982 * y + 0.791484 * y * x
           + 0.1306 * y * x * x - 0.0436 * y ** 3)
    phi = (16.9023892 + 3.238272 * x - 0.270978 * y * y
           - 0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x ** 3)
    return lam * 100.0 / 36.0, phi * 100.0 / 36.0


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


def fetch(href, folder):
    name = href.split("/")[-1]
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        req = urllib.request.Request(href, headers={
            "User-Agent": "MURMELI Grasshopper plug-in"})
        with urllib.request.urlopen(req, timeout=300) as r, \
                open(path, "wb") as fh:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
    if path.lower().endswith(".zip"):
        out = []
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.endswith("/"):
                    continue
                target = os.path.join(folder, os.path.basename(n))
                if not os.path.exists(target):
                    with z.open(n) as src, open(target, "wb") as dst:
                        dst.write(src.read())
                out.append(target)
        return out
    return [path]


def wgs84_to_lv95(lon, lat):
    p = (lat * 3600.0 - 169028.66) / 10000.0
    l = (lon * 3600.0 - 26782.5) / 10000.0
    e = (2600072.37 + 211455.93 * l - 10938.51 * l * p
         - 0.36 * l * p * p - 44.54 * l ** 3)
    n = (1200147.07 + 308807.95 * p + 3745.25 * l * l
         + 76.63 * p * p - 194.56 * l * l * p + 119.79 * p ** 3)
    return e, n


MAP_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet"
 href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js">
</script>
<style>
html,body{margin:0;height:100%;font:13px Helvetica,Arial,sans-serif}
#map{position:absolute;top:0;left:0;right:0;bottom:44px}
#bar{position:absolute;left:0;right:0;bottom:0;height:44px;
 display:flex;align-items:center;gap:10px;padding:0 10px;
 border-top:1px solid #000;background:#fff}
#txt{flex:1}
button{font:13px Helvetica,Arial,sans-serif;padding:6px 12px;
 border:1px solid #000;background:#fff;cursor:pointer}
button.main{background:#000;color:#fff}
</style></head><body>
<div id="map"></div>
<div id="bar"><span id="txt">Click the first corner of the
area.</span><button onclick="clearA()">Clear</button>
<button onclick="done('cancel')">Cancel</button>
<button class="main" onclick="useA()">Use this area</button>
</div>
<script>
var W='https://wmts.geo.admin.ch/1.0.0/';
function lay(n,f){return L.tileLayer(W+n+
 '/default/current/3857/{z}/{x}/{y}.'+f,{maxZoom:19,
 attribution:'&copy; swisstopo'});}
var karte=lay('ch.swisstopo.pixelkarte-farbe','jpeg');
var bild=lay('ch.swisstopo.swissimage','jpeg');
var map=L.map('map',{layers:[karte]}).setView(
 [__LAT__,__LON__],__ZOOM__);
L.control.layers({'Map':karte,'SWISSIMAGE':bild}).addTo(map);
var a=null,b=null,rect=null,mk=null;
function lv(lat,lon){var p=(lat*3600-169028.66)/10000,
 l=(lon*3600-26782.5)/10000;
 return [2600072.37+211455.93*l-10938.51*l*p-0.36*l*p*p
 -44.54*l*l*l,1200147.07+308807.95*p+3745.25*l*l+76.63*p*p
 -194.56*l*l*p+119.79*p*p*p];}
function show(){if(!a||!b)return;
 if(rect)map.removeLayer(rect);
 rect=L.rectangle([a,b],{color:'#000',weight:2,
 fillOpacity:0.08}).addTo(map);
 var p=lv(Math.min(a.lat,b.lat),Math.min(a.lng,b.lng)),
 q=lv(Math.max(a.lat,b.lat),Math.max(a.lng,b.lng));
 var t=(Math.floor(q[0]/1000)-Math.floor(p[0]/1000)+1)*
 (Math.floor(q[1]/1000)-Math.floor(p[1]/1000)+1);
 document.getElementById('txt').innerHTML='LV95 '+
 p[0].toFixed(0)+' / '+p[1].toFixed(0)+' &ndash; '+
 q[0].toFixed(0)+' / '+q[1].toFixed(0)+' &middot; '+
 ((q[0]-p[0])).toFixed(0)+' x '+((q[1]-p[1])).toFixed(0)+
 ' m &middot; about '+t+' tile(s)';}
map.on('click',function(e){
 if(!a||(a&&b)){a=e.latlng;b=null;if(rect){map.removeLayer(rect);
 rect=null;}if(mk)map.removeLayer(mk);
 mk=L.circleMarker(a,{radius:4,color:'#000'}).addTo(map);
 document.getElementById('txt').innerHTML=
 'Click the opposite corner.';}
 else{b=e.latlng;if(mk){map.removeLayer(mk);mk=null;}show();}});
function clearA(){a=b=null;if(rect)map.removeLayer(rect);
 if(mk)map.removeLayer(mk);rect=mk=null;
 document.getElementById('txt').innerHTML=
 'Click the first corner of the area.';}
function done(s){var u=(s=='cancel')?'/cancel':'/area?v='+s;
 fetch(u).then(function(){document.getElementById('bar')
 .innerHTML='<span id="txt">'+(s=='cancel'?'Cancelled.':
 'Area sent to Grasshopper.')+' You can close this tab.</span>';
 });}
function useA(){if(!a||!b){alert('Click two corners first.');
 return;}var p=lv(Math.min(a.lat,b.lat),Math.min(a.lng,b.lng)),
 q=lv(Math.max(a.lat,b.lat),Math.max(a.lng,b.lng));
 done(p[0].toFixed(1)+','+p[1].toFixed(1)+','+q[0].toFixed(1)+
 ','+q[1].toFixed(1));}
__INIT__
</script></body></html>"""


def map_html(prev):
    lon, lat, zoom, init = 8.23, 46.8, 8, ""
    if prev:
        lon0, lat0 = lv95_to_wgs84(prev[0], prev[1])
        lon1, lat1 = lv95_to_wgs84(prev[2], prev[3])
        lon, lat = (lon0 + lon1) / 2, (lat0 + lat1) / 2
        span = max(prev[2] - prev[0], prev[3] - prev[1], 200.0)
        zoom = int(max(8, min(17, 17 - math.log2(span / 500.0))))
        init = ("a=L.latLng({:.7f},{:.7f});b=L.latLng({:.7f},"
                "{:.7f});show();".format(lat0, lon0, lat1, lon1))
    return (MAP_HTML.replace("__LAT__", "{:.6f}".format(lat))
            .replace("__LON__", "{:.6f}".format(lon))
            .replace("__ZOOM__", str(zoom))
            .replace("__INIT__", init))


def open_map(prev, key):
    """The swisstopo map in the web browser, served from this
    computer (127.0.0.1). The chosen area comes back by a small
    request; the component then runs again by itself. Nothing
    opens inside Rhino, so nothing can lock it up."""
    import threading
    import webbrowser
    import scriptcontext as sc
    from http.server import BaseHTTPRequestHandler, HTTPServer
    old = sc.sticky.get(key + "_srv")
    if old is not None:
        try:
            old.shutdown()
            old.server_close()
        except Exception:
            pass
    html = map_html(prev).encode("utf-8")
    comp = ghenv.Component

    def rerun():
        try:
            comp.ExpireSolution(True)
        except Exception:
            pass

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, body, ctype="text/html; charset=utf-8"):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path
            if path.startswith("/area?v="):
                try:
                    v = tuple(float(x) for x in
                              path.split("=", 1)[1].split(","))
                    if len(v) == 4:
                        sc.sticky[key] = v
                except Exception:
                    pass
                self.reply(b"ok", "text/plain")
                Rhino.RhinoApp.InvokeOnUiThread(System.Action(rerun))
                threading.Thread(target=srv.shutdown,
                                 daemon=True).start()
            elif path.startswith("/cancel"):
                self.reply(b"ok", "text/plain")
                threading.Thread(target=srv.shutdown,
                                 daemon=True).start()
            else:
                self.reply(html)
    srv = HTTPServer(("127.0.0.1", 0), H)
    sc.sticky[key + "_srv"] = srv
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    # stop waiting after 20 minutes
    tm = threading.Timer(1200.0, srv.shutdown)
    tm.daemon = True
    tm.start()
    url = "http://127.0.0.1:{}/".format(srv.server_address[1])
    webbrowser.open(url)
    return url


def map_key():
    return "murmeli_map_" + str(ghenv.Component.InstanceGuid)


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
        ox, oy = (org[0].X, org[0].Y) if org else (0.0, 0.0)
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
    out["area_out"] = rg.PolylineCurve(corners)
    lon0, lat0 = lv95_to_wgs84(e0, n0)
    lon1, lat1 = lv95_to_wgs84(e1, n1)
    prod = min(max(get_opt("product", 0, int), 0), 2)
    coll, prefs = PRODUCTS[prod]
    coll = str(globals().get("collection") or coll).strip()
    try:
        items = find_items(coll, (min(lon0, lon1), min(lat0, lat1),
                                  max(lon0, lon1), max(lat0, lat1)))
    except Exception as e:
        error("STAC request failed: {}".format(e))
        return out
    newest = {}
    for it in items:
        tile, year = tile_key(it)
        if tile not in newest or year > newest[tile][0]:
            newest[tile] = (year, it)
    out["tiles"] = ["{} ({})".format(t, y) for t, (y, _) in
                    sorted(newest.items())]
    lines = ["{}: {} tile(s) for {:.0f} x {:.0f} m".format(
        coll, len(newest), e1 - e0, n1 - n0)]
    if get_opt("download", False, bool):
        folder = str(globals().get("folder") or "").strip()
        if not folder or not os.path.isdir(folder):
            error("Set 'folder' to an existing folder.")
            return out
        files = []
        for tile, (year, it) in sorted(newest.items()):
            href = pick_asset(it, prefs)
            if href is None:
                warn("No suitable file for tile {}.".format(tile))
                continue
            try:
                files += fetch(href, folder)
            except Exception as e:
                warn("Tile {} failed: {}".format(tile, e))
        out["files"] = files
        lines.append("{} file(s) in {}".format(len(files), folder))
        if get_opt("ortho", False, bool) and prod in (0, 1):
            px = max(0.1, get_opt("pixel", 0.25, float))
            nimg = 0
            for f in files:
                low = f.lower()
                if not low.endswith((".laz", ".las", ".xyz")):
                    continue
                m = re.search(r"(\d{4})-(\d{4})",
                              os.path.basename(f))
                if not m:
                    continue
                te, tn = int(m.group(1)) * 1000.0, \
                    int(m.group(2)) * 1000.0
                try:
                    nimg += save_sidecars(f, te, tn, te + 1000.0,
                                          tn + 1000.0, px)
                except Exception as e:
                    warn("Orthophoto for {} failed: {}".format(
                        os.path.basename(f), e))
            lines.append("orthophotos: {} image(s), {:g} m pixel; "
                         "the imports use them".format(nimg, px))
    else:
        lines.append("press 'download' to fetch the tiles")
    out["info"] = "\n".join(lines)
    return out


safe_run(main, "swisstopo", DESCRIPTIONS)
