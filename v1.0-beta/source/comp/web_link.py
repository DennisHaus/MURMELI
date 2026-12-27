# ================================ link to a web page (127.0.0.1)
# A small server on this computer shows the web tool and passes
# data on. Page and data share one address, so no browser rule is
# in the way, and nothing leaves the computer. The page itself is
# not changed: the lines in PULSE_JS are added on the way.

WEB = "https://dennishaus.github.io/"
# name, folder, address, unit of 'until', file that gets the link
SITES = [
    ("River Pulse", "riverpulse", "", "hours", "src/app.js"),
    ("Groundwater", "groundwater", "?place=hill", "years",
     "src/app.js"),
    ("Debris Flow Simulator", "debris-flow-simulator", "",
     "seconds", "app.js"),
    ("Released Rivers", "river-meander", "?place=own", "years",
     "app.js"),
    ("Swiss LiDAR Viewer", "swiss-copc-potree", "?home=0", "",
     "hydro.js"),
    ("Climate Data", "climate-data", "", "years", "js/app.js"),
    ("Water Retention", "water_retention", "", "mm of rain",
     "app.js")]
MIME = {"html": "text/html; charset=utf-8",
        "js": "text/javascript; charset=utf-8",
        "mjs": "text/javascript; charset=utf-8",
        "css": "text/css; charset=utf-8",
        "json": "application/json", "svg": "image/svg+xml",
        "png": "image/png", "jpg": "image/jpeg",
        "wasm": "application/wasm"}

JS = {
@@JS@@
}


def linked(site, text):
    """The main file of a site with the link added."""
    def swap(a, b):
        if a not in text:
            raise ValueError(
                "this version of the web page is newer than "
                "MURMELI: please update MURMELI")
        return text.replace(a, b)
    link = "\n" + JS["link"]
    if site == 3:
        text = swap("(await import('./own.js')).askForModel()",
                    "globalThis.murmeliModel("
                    "await import('./own.js'))")
        return JS["rivers_first"] + text + link + JS["rivers"]
    if site == 5:
        text = swap("gr.ann=k===", "gr.ext=ext;gr.ann=k===")
        text = swap("window.CDAPP={", "window.CDAPP={setLocation,"
                    "cache,SEL,ST:()=>ST,LOC:()=>LOC,")
        return text + link + JS["climate"]
    return text + link + JS[{0: "pulse", 1: "ground", 2: "debris",
                             4: "lidar", 6: "retention"}[site]]


def pack_scene(head, arrays):
    """uint32 length, JSON, then float32 numbers."""
    import json
    b = json.dumps(head).encode("utf-8")
    b += b" " * (-len(b) % 4)
    return (np.array([len(b)], "<u4").tobytes() + b + b"".join(
        np.asarray(a, "<f4").tobytes() for a in arrays))


def unpack_states(b):
    import json
    n = int(np.frombuffer(b[:4], "<u4")[0])
    head = json.loads(b[4:4 + n].decode("utf-8"))
    if head["kind"] == "table":
        return head, None
    num = np.frombuffer(b[4 + n:], "<f4")
    ny, nx = int(head["ny"]), int(head["nx"])
    k = 2 + 3 * len(head["times"])
    if num.size != k * nx * ny or k < 5:
        raise ValueError("incomplete data")
    return head, num.reshape(k, ny, nx)


def fetch_page(base, path):
    """A file of the web tool: from the web, kept on disk so the
    tool also opens without internet."""
    import os
    import re
    import tempfile
    import urllib.request
    path = path or "index.html"
    if not re.match(r"^[\w\-./]+$", path) or ".." in path:
        return None
    disk = os.path.join(tempfile.gettempdir(), "murmeli_web",
                        base.rstrip("/").split("/")[-1],
                        *path.split("/"))
    try:
        rq = urllib.request.Request(base + path, headers={
            "User-Agent": "MURMELI Grasshopper plug-in"})
        with urllib.request.urlopen(rq, timeout=20) as r:
            b = r.read()
        try:
            os.makedirs(os.path.dirname(disk), exist_ok=True)
            with open(disk, "wb") as f:
                f.write(b)
        except Exception:
            pass
        return b
    except Exception:
        if os.path.exists(disk):
            with open(disk, "rb") as f:
                return f.read()
        raise


def on_ui(fn):
    Rhino.RhinoApp.InvokeOnUiThread(System.Action(fn))


def start_link(ses, comp, site):
    """Server for one component. ses is shared with it."""
    import json
    import secrets
    import threading
    from http.server import (BaseHTTPRequestHandler,
                             ThreadingHTTPServer)
    from urllib.parse import parse_qs, urlsplit
    base = WEB + SITES[site][1] + "/"
    token = secrets.token_urlsafe(12)
    root = "/" + token + "/"

    def rerun():
        try:
            comp.ExpireSolution(True)
        except Exception:
            pass

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def reply(self, code, body=b"", ctype="text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if body:
                self.wfile.write(body)

        def inner(self):
            """Path behind the secret word; None = refused."""
            u = urlsplit(self.path)
            if self.headers.get("Host") != ses["host"] or \
                    not u.path.startswith(root):
                return None, {}
            return u.path[len(root):], parse_qs(u.query)

        def do_GET(self):
            p, q = self.inner()
            if p is None:
                return self.reply(404)
            if p == "_murmeli/scene":
                ses["seen"] = time.time()
                sc_ = ses.get("scene")
                if sc_ is None or (
                        q.get("rev") == [str(sc_["rev"])] and
                        sc_["job"] in (0, int(q.get(
                            "job", ["0"])[0]))):
                    return self.reply(204)
                head = dict(sc_["head"], rev=sc_["rev"],
                            job=sc_["job"])
                return self.reply(200, pack_scene(
                    head, sc_["arrays"]),
                    "application/octet-stream")
            try:
                b = fetch_page(base, p)
            except Exception as e:
                ses["error"] = str(e)
                return self.reply(502, b"The web page could not "
                                  b"be loaded. Check the internet "
                                  b"connection.")
            if b is None:
                return self.reply(404)
            if p == SITES[site][4]:
                try:
                    b = linked(site, b.decode("utf-8")).encode(
                        "utf-8")
                except Exception as e:
                    ses["error"] = str(e)
            ext = (p or "index.html").rsplit(".", 1)[-1].lower()
            self.reply(200, b, MIME.get(
                ext, "application/octet-stream"))

        def do_POST(self):
            p, _ = self.inner()
            n = int(self.headers.get("Content-Length") or 0)
            b = self.rfile.read(n)
            if p == "_murmeli/progress":
                d = json.loads(b.decode("utf-8"))
                ses["prog"] = (int(d["k"]), int(d["n"]))
                ses["seen"] = time.time()
                self.reply(200)

                def tell():
                    show_progress(d["k"] / float(max(1, d["n"])),
                                  SITES[site][0], keep=True)
                on_ui(tell)
            elif p == "_murmeli/error":
                d = json.loads(b.decode("utf-8"))
                ses["error"] = str(d.get("text", ""))[:300]
                ses["job_now"] = 0
                if ses.get("scene"):
                    ses["scene"]["job"] = 0
                self.reply(200)
                on_ui(rerun)
            elif p == "_murmeli/states":
                try:
                    ses["got"] = unpack_states(b)
                    ses["new"] = True
                except Exception as e:
                    ses["error"] = str(e)
                    return self.reply(400)
                self.reply(200)
                on_ui(rerun)
            else:
                self.reply(404)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    ses["srv"] = srv
    ses["host"] = "127.0.0.1:{}".format(srv.server_address[1])
    ses["url"] = "http://" + ses["host"] + root + SITES[site][2]
    threading.Thread(target=srv.serve_forever, daemon=True).start()


def stop_link(ses):
    srv = ses.pop("srv", None)
    if srv is not None:
        def end():
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass
        import threading
        threading.Thread(target=end, daemon=True).start()


def window_open(ses):
    """Is the page showing (window, or a browser that asks)?"""
    return ses.get("form") is not None or \
        time.time() - ses.get("seen", 0.0) < 8.0


def open_page(ses, url, title, mode):
    """In a window that belongs to Rhino, or in the browser. The
    window opens after the solution, never in the middle of it;
    if that fails, the browser takes over."""
    ses["opened"] = time.time()
    if mode == 0:
        open_in_browser(url)
        return

    def later():
        try:
            show_window(ses, url, title, mode == 2)
        except Exception as e:
            ses["form"] = ses["view"] = None
            ses["error"] = "no window ({}), opened in the " \
                "browser".format(e)
            open_in_browser(url)
    try:
        import clr
        clr.AddReference("Eto")
    except Exception:
        pass
    try:
        import Eto.Forms as ef
        ef.Application.Instance.AsyncInvoke(System.Action(later))
    except Exception:
        later()


def show_window(ses, url, title, top):
    import Eto.Drawing as ed
    import Eto.Forms as ef
    f = ses.get("form")
    if f is None:
        f = ef.Form()
        f.ClientSize = ed.Size(1180, 760)
        f.Resizable = True
        view = ef.WebView()
        f.Content = view
        try:
            f.Owner = Rhino.UI.RhinoEtoApp.MainWindow
        except Exception:
            pass

        def closed(s, e):
            ses["form"] = None
            ses["view"] = None
        f.Closed += closed
        ses["form"], ses["view"] = f, view
    f.Title = title
    f.Topmost = top
    ses["view"].Url = System.Uri(url)
    f.Show()
    f.BringToFront()
