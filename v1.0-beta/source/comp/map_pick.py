

# ============================================ map picker

def lv95_to_wgs84(e, n):
    """swisstopo approximation, accurate to about 1 m."""
    y = (e - 2600000.0) / 1e6
    x = (n - 1200000.0) / 1e6
    lam = (2.6779094 + 4.728982 * y + 0.791484 * y * x
           + 0.1306 * y * x * x - 0.0436 * y ** 3)
    phi = (16.9023892 + 3.238272 * x - 0.270978 * y * y
           - 0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x ** 3)
    return lam * 100.0 / 36.0, phi * 100.0 / 36.0


def wgs84_to_lv95(lon, lat):
    p = (lat * 3600.0 - 169028.66) / 10000.0
    l = (lon * 3600.0 - 26782.5) / 10000.0
    e = (2600072.37 + 211455.93 * l - 10938.51 * l * p
         - 0.36 * l * p * p - 44.54 * l ** 3)
    n = (1200147.07 + 308807.95 * p + 3745.25 * l * l
         + 76.63 * p * p - 194.56 * l * l * p + 119.79 * p ** 3)
    return e, n


MAP_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8">
<title>MURMELI - choose an area</title>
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
.tid{font:10px Helvetica,Arial,sans-serif;color:#b00;
 white-space:nowrap;text-shadow:0 0 2px #fff,0 0 2px #fff}
</style></head><body>
<div id="map"></div>
<div id="bar"><span id="txt">Click the first corner of the
area.</span>
<label><input type="checkbox" id="snap" onchange="show()">
Snap to 1 km tiles</label>
<button onclick="clearA()">Clear</button>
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
var grid=L.layerGroup().addTo(map);
var sel=L.layerGroup().addTo(map);
L.control.layers({'Map':karte,'SWISSIMAGE':bild},
 {'1 km tiles':grid}).addTo(map);
var A=null,B=null,mk=null;
function lv(lat,lon){var p=(lat*3600-169028.66)/10000,
 l=(lon*3600-26782.5)/10000;
 return [2600072.37+211455.93*l-10938.51*l*p-0.36*l*p*p
 -44.54*l*l*l,1200147.07+308807.95*p+3745.25*l*l+76.63*p*p
 -194.56*l*l*p+119.79*p*p*p];}
function wg(e,n){var y=(e-2600000)/1e6,x=(n-1200000)/1e6;
 var la=2.6779094+4.728982*y+0.791484*y*x+0.1306*y*x*x
 -0.0436*y*y*y, ph=16.9023892+3.238272*x-0.270978*y*y
 -0.002528*x*x-0.0447*y*y*x-0.0140*x*x*x;
 return L.latLng(ph*100/36,la*100/36);}
function box(){if(!A||!B)return null;
 var e0=Math.min(A[0],B[0]),n0=Math.min(A[1],B[1]),
 e1=Math.max(A[0],B[0]),n1=Math.max(A[1],B[1]);
 if(document.getElementById('snap').checked){
 e0=Math.floor(e0/1000)*1000;n0=Math.floor(n0/1000)*1000;
 e1=Math.ceil(e1/1000)*1000;n1=Math.ceil(n1/1000)*1000;
 if(e1==e0)e1+=1000;if(n1==n0)n1+=1000;}
 return [e0,n0,e1,n1];}
function poly(e0,n0,e1,n1,o){return L.polygon([wg(e0,n0),
 wg(e1,n0),wg(e1,n1),wg(e0,n1)],o);}
function drawGrid(){grid.clearLayers();
 var b=map.getBounds(),c=[lv(b.getSouth(),b.getWest()),
 lv(b.getSouth(),b.getEast()),lv(b.getNorth(),b.getWest()),
 lv(b.getNorth(),b.getEast())];
 var e0=Math.floor(Math.min(c[0][0],c[2][0])/1000)*1000,
 e1=Math.ceil(Math.max(c[1][0],c[3][0])/1000)*1000,
 n0=Math.floor(Math.min(c[0][1],c[1][1])/1000)*1000,
 n1=Math.ceil(Math.max(c[2][1],c[3][1])/1000)*1000;
 var nl=(e1-e0)/1000+(n1-n0)/1000;
 if(nl>160){return;}
 var st={color:'#b00',weight:1,opacity:0.7,interactive:false};
 for(var e=e0;e<=e1;e+=1000){var q=[];
  for(var n=n0;n<=n1;n+=1000)q.push(wg(e,n));
  L.polyline(q,st).addTo(grid);}
 for(var n=n0;n<=n1;n+=1000){var q=[];
  for(var e=e0;e<=e1;e+=1000)q.push(wg(e,n));
  L.polyline(q,st).addTo(grid);}
 if(nl<=40){for(var e=e0;e<e1;e+=1000)
  for(var n=n0;n<n1;n+=1000){
  L.marker(wg(e+500,n+500),{interactive:false,
  icon:L.divIcon({className:'tid',html:(e/1000)+'-'+(n/1000),
  iconSize:[60,12],iconAnchor:[30,6]})}).addTo(grid);}}}
map.on('moveend',drawGrid);drawGrid();
function show(){sel.clearLayers();var q=box();if(!q)return;
 var t0e=Math.floor(q[0]/1000),t0n=Math.floor(q[1]/1000),
 t1e=Math.ceil(q[2]/1000),t1n=Math.ceil(q[3]/1000),t=0;
 for(var e=t0e;e<t1e;e++)for(var n=t0n;n<t1n;n++){t++;
  if(t<=400)poly(e*1000,n*1000,e*1000+1000,n*1000+1000,
  {color:'#b00',weight:0,fillOpacity:0.12,
  interactive:false}).addTo(sel);}
 poly(q[0],q[1],q[2],q[3],{color:'#000',weight:2,
 fill:false,interactive:false}).addTo(sel);
 document.getElementById('txt').innerHTML='LV95 '+
 q[0].toFixed(0)+' / '+q[1].toFixed(0)+' &ndash; '+
 q[2].toFixed(0)+' / '+q[3].toFixed(0)+' &middot; '+
 (q[2]-q[0]).toFixed(0)+' x '+(q[3]-q[1]).toFixed(0)+
 ' m &middot; '+t+' tile(s)'+(t>100?
 ' <b>(large download)</b>':'');}
map.on('click',function(ev){var p=lv(ev.latlng.lat,ev.latlng.lng);
 if(!A||(A&&B)){A=p;B=null;sel.clearLayers();
 if(mk)map.removeLayer(mk);
 mk=L.circleMarker(ev.latlng,{radius:4,color:'#000'}).addTo(map);
 document.getElementById('txt').innerHTML=
 'Click the opposite corner.';}
 else{B=p;if(mk){map.removeLayer(mk);mk=null;}show();}});
function clearA(){A=B=null;sel.clearLayers();
 if(mk)map.removeLayer(mk);mk=null;
 document.getElementById('txt').innerHTML=
 'Click the first corner of the area.';}
function done(s){var u=(s=='cancel')?'/cancel':'/area?v='+s;
 fetch(u).then(function(){document.getElementById('bar')
 .innerHTML='<span id="txt">'+(s=='cancel'?'Cancelled.':
 'Area sent to Grasshopper.')+' This tab closes itself; if it '
 +'stays open, close it.</span>';
 setTimeout(function(){window.close();},700);});}
function useA(){var q=box();if(!q){alert('Click two corners first.');
 return;}done(q.map(function(v){return v.toFixed(1);}).join(','));}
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
        init = ("A=[{:.1f},{:.1f}];B=[{:.1f},{:.1f}];show();"
                .format(*prev))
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
    open_in_browser(url)
    return url


def open_in_browser(url):
    """The system's default browser (Python's webbrowser module
    may pick another one inside Rhino)."""
    import sys
    try:
        if sys.platform == "darwin":
            import subprocess
            subprocess.Popen(["open", url])
            return
        import System.Diagnostics as sdg
        psi = sdg.ProcessStartInfo(url)
        psi.UseShellExecute = True
        sdg.Process.Start(psi)
        return
    except Exception:
        pass
    import webbrowser
    webbrowser.open(url)


def map_key():
    return "murmeli_map_" + str(ghenv.Component.InstanceGuid)




# ============================================== swisstopo STAC

STAC_API = "https://data.geo.admin.ch/api/stac/v1/collections/"


def get_json(url):
    import json
    import urllib.request
    req = urllib.request.Request(url, headers={
        "User-Agent": "MURMELI Grasshopper plug-in"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def find_items(coll, bbox):
    url = STAC_API + coll + "/items?limit=100&bbox={:.6f},{:.6f}," \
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



def cache_dir():
    """Folder for downloaded swisstopo tiles, kept between
    sessions (temp folder)."""
    import tempfile
    d = os.path.join(tempfile.gettempdir(), "murmeli_cache")
    if not os.path.isdir(d):
        os.makedirs(d)
    return d


def cached_tile(href):
    """Download a file once into the cache; -> local path."""
    import urllib.request
    path = os.path.join(cache_dir(), href.split("/")[-1])
    if not os.path.exists(path):
        req = urllib.request.Request(href, headers={
            "User-Agent": "MURMELI Grasshopper plug-in"})
        with urllib.request.urlopen(req, timeout=120) as r, \
                open(path + ".part", "wb") as fh:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
        os.replace(path + ".part", path)
    return path


def stac_newest(coll, e0, n0, e1, n1):
    """Newest item of every 1 km tile of an LV95 box (asked once
    per session and box)."""
    import scriptcontext as sc
    memo = sc.sticky.setdefault("murmeli_stac_newest", {})
    mk = (coll, round(e0, 1), round(n0, 1), round(e1, 1),
          round(n1, 1))
    if mk in memo:
        return memo[mk]
    memo[mk] = res = _stac_newest(coll, e0, n0, e1, n1)
    return res


def _stac_newest(coll, e0, n0, e1, n1):
    lon0, lat0 = lv95_to_wgs84(e0, n0)
    lon1, lat1 = lv95_to_wgs84(e1, n1)
    items = find_items(coll, (min(lon0, lon1), min(lat0, lat1),
                              max(lon0, lon1), max(lat0, lat1)))
    newest = {}
    for it in items:
        tile, year = tile_key(it)
        if tile not in newest or year > newest[tile][0]:
            newest[tile] = (year, it)
    return newest


def suggested_shift(org, ox, oy, e0, n0):
    """'shift' output: the origin in use when one is given or
    the area carries one, else the lower left kilometre corner
    of the area as a suggestion (nothing is moved)."""
    if org or ox or oy:
        return rg.Point3d(ox, oy, 0.0)
    return rg.Point3d(math.floor(e0 / 1000.0) * 1000.0,
                      math.floor(n0 / 1000.0) * 1000.0, 0.0)
