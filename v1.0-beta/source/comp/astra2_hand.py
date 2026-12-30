# r: numpy
# r: scipy
"""
ORBBEC ASTRA 2 IN THE HAND -> ONE POINT CLOUD FROM ALL SIDES
Rhino 8 Grasshopper Script component (Python 3)

Walk round a model with the Astra 2 in your hand. The camera is
followed by the shape of what it sees (SLAM), every scan joins
the ones before, and at the end all scans are fitted to each
other at once and merged into one cleaned cloud.

TWO WAYS TO SCAN
  stops (default)  move to a place, hold still for a second: the
                   scan is taken by itself, with a sound. Several
                   frames are averaged, so this is the precise
                   way. 10 to 20 stops round a model.
  continuous       move slowly, scans are taken on the way. Quick
                   and without gaps, a little less precise.
Then set 'run' to False (or press 'finish') for the final cloud.

TIPS
  Stay 0.6 to 1.2 m away, the camera sees nothing closer.
  Keep part of the last view in sight, move slowly, no jerks.
  Very even models slide: put a few blocks or balls round them.
  Position lost (low sound): go back to a place already scanned.

INPUTS (all Item Access)
  run        bool   Toggle: True = camera on, False = camera
                    off and final cloud
  scan       bool   Toggle: False = pause (default True)
  continuous bool   False = stops (default), True = continuous
  capture    bool   Button: one scan now, by hand
  undo       bool   Button: drops the last scan
  finish     bool   Button: final cloud, scanning can go on
  reset      bool   Button: drops everything, starts again
  frames     int    frames averaged per scan (default 8)
  cell       float  point spacing of the final cloud in mm
                    (default 1)
  near       float  min. distance from the camera, model units
  far        float  max. distance from the camera, model units
                    (0 = 1.5 m, default)
  rgb        bool   colours (default True)
  table      bool   keep the table (default True)
  level      bool   table = XY plane (default True)
  plane      Plane  where the scan sits in Rhino (default
                    World XY)
  mode       str    depth work mode by name (optional)

OUTPUTS
  cloud, views, camera, count, info
"""

import clr
clr.AddReference("System.Drawing.Common")

import ctypes
import math
import threading
import time
import numpy as np
import System
import System.Drawing as sd
from System.Runtime.InteropServices import GCHandle, GCHandleType
from System.Collections.Generic import IEnumerable
import Rhino
import Rhino.Geometry as rg
import scriptcontext as sc
import Grasshopper as gh

LEVEL = gh.Kernel.GH_RuntimeMessageLevel
COMP = ghenv.Component
KEY = "orbbec_astra2_hand_" + str(COMP.InstanceGuid)
FAR_MM = 1500.0

DESCRIPTIONS = {
    "run": (
        "Boolean Toggle: True = camera on and following.\n"
        "False = camera off (default); the scans are then\n"
        "fitted and merged into the final cloud."),
    "scan": (
        "Boolean Toggle: True = scans are taken (default),\n"
        "False = pause; the camera is still followed."),
    "continuous": (
        "False = stops (default): a scan is taken when you hold\n"
        "the camera still at a new place. More precise.\n"
        "True = scans are taken while you move slowly. Quicker,\n"
        "and it leaves fewer gaps."),
    "capture": (
        "Button: takes one scan now, in both ways of scanning,\n"
        "for example of a hidden side. When the position is\n"
        "lost, it starts the search by shape."),
    "undo": "Button: drops the last scan.",
    "finish": (
        "Button: fits all scans to each other and merges them.\n"
        "Scanning can go on afterwards. It also happens when\n"
        "'run' is set to False."),
    "reset": "Button: drops all scans and starts again.",
    "frames": (
        "Frames averaged per scan (default 8). More = less\n"
        "noise, but the hand must be still for longer.\n"
        "Continuous scanning uses at most 5."),
    "cell": (
        "Point spacing of the final cloud in mm: one averaged\n"
        "point per cell (default 1). Smaller = finer and\n"
        "larger clouds; below 0.7 the camera adds no detail."),
    "near": (
        "Minimum distance from the camera, model units.\n"
        "0 = no limit (default). Cuts off your hands."),
    "far": (
        "Maximum distance from the camera, model units. Cuts\n"
        "away the room. 0 = 1.5 m (default)."),
    "rgb": "True = coloured points (default).",
    "table": (
        "True = the table stays in the cloud (default).\n"
        "False = only what stands more than 2 mm above it.\n"
        "Needs 'level'."),
    "level": (
        "True = the table becomes the XY plane, Z up (default).\n"
        "False = as the first scan saw it."),
    "plane": (
        "Where the scan sits in Rhino (default World XY):\n"
        "origin in the middle of the model on the table, Y away\n"
        "from the first position."),
    "mode": (
        "Depth work mode by name (optional). Empty = the high\n"
        "resolution mode."),
    "cloud": (
        "While scanning: a coarse cloud of the scans so far.\n"
        "At the end: the merged cloud, model units, 1:1.\n"
        "Scan Alignment brings it onto the terrain."),
    "views": (
        "Positions of the scans as planes: origin at the\n"
        "camera, Z along the view. Shows sides still missing."),
    "camera": "Where the camera is now, as a plane.",
    "count": "Number of scans.",
    "info": "What to do next, precision and timing.",
}


def set_descriptions():
    params = list(COMP.Params.Input) + list(COMP.Params.Output)
    for p in params:
        d = (DESCRIPTIONS.get(p.NickName.lower())
             or DESCRIPTIONS.get(p.Name.lower()))
        if d and p.Description != d:
            p.Description = d


def warn(msg):
    COMP.AddRuntimeMessage(LEVEL.Warning, msg)


def error(msg):
    COMP.AddRuntimeMessage(LEVEL.Error, msg)


def get_opt(name, default, cast):
    v = globals().get(name, None)
    if v is None:
        return default
    try:
        return cast(v)
    except Exception:
        return default


# @@CORE@@

# @@ENGINE@@

# ================================================ this camera

def sound(name):
    """A short sound: the screen is out of sight while you
    walk. Never stops the scan."""
    import subprocess
    import sys
    try:
        if sys.platform == "darwin":
            f = {"taken": "Tink", "lost": "Basso",
                 "found": "Pop", "done": "Glass"}[name]
            subprocess.Popen(["afplay", "/System/Library/Sounds/"
                              + f + ".aiff"])
        elif sys.platform == "win32":
            import winsound
            f = {"taken": "SystemAsterisk", "lost": "SystemHand",
                 "found": "SystemQuestion",
                 "done": "SystemExclamation"}[name]
            winsound.PlaySound(f, winsound.SND_ALIAS
                               | winsound.SND_ASYNC)
    except Exception:
        pass


def color_map(st, z, img):
    """Colour for every depth pixel (HxWx3)."""
    if img is None:
        return None
    g = st["geo"]
    P = depth_grid(st, np.nan_to_num(z)).reshape(-1, 3)
    Pc = P @ g["R"].T + g["t"]
    fx, fy, cx, cy, cw, ch = g["c"]
    hh, ww = img.shape[:2]
    if cw and cw != ww:
        k = float(ww) / cw
        fx, fy, cx, cy = fx * k, fy * k, cx * k, cy * k
    zc = np.where(Pc[:, 2] > 1e-6, Pc[:, 2], 1e-6)
    u = np.clip(np.rint(fx * Pc[:, 0] / zc + cx), 0, ww - 1)
    v = np.clip(np.rint(fy * Pc[:, 1] / zc + cy), 0, hh - 1)
    out = img[v.astype(np.int64), u.astype(np.int64)]
    return out.reshape(z.shape + (3,))


def table_level(P, T):
    """World -> table (Z up, origin under the model)."""
    M = rigid_inv(T)
    Q = P @ M[:3, :3].T + M[:3, 3]
    return level_frame(Q) @ M


def find_view(views, v):
    """A lost view by the whole shape: both levelled on the
    table, the turn searched."""
    P, N = [], []
    for o in [o for o in views if o.keep] or views[:1]:
        P.append(o.p[:4000] @ o.T[:3, :3].T + o.T[:3, 3])
        N.append(o.q[:4000] @ o.T[:3, :3].T)
    return markerless(np.vstack(P), np.vstack(N), v.p)


def depth_camera(st, w):
    """fx, fy, cx, cy for a depth image w pixels wide."""
    fx, fy, cx, cy, dw, dh = st["geo"]["d"]
    k = float(w) / dw if dw and dw != w else 1.0
    return fx * k, fy * k, cx * k, cy * k


def camera_loop(st):
    """Background thread: every depth image goes to the
    scanner."""
    while st["running"]:
        try:
            fs = st["pipeline"].wait_for_frames(1000)
        except Exception:
            continue
        s = st.get("settings")
        if fs is None or s is None:
            continue
        try:
            d = fs.get_depth_frame()
            if d is None:
                continue
            z = depth_mm(st, d)
            if z is None:
                raise ValueError("the depth image has no pixels")
            z = np.where((z > max(1.0, s["near_mm"]))
                         & (z < s["far_mm"]), z, 0.0)
            z = z.astype(np.float32)
            scr = st["scr"]
            if scr is None:
                scr = new_scanner(st, z.shape[1])
            use = s["rgb"]
            scr.feed(z, lambda: color_rgb(fs.get_color_frame())
                     if use else None, time.time())
            st["error"] = None
        except Exception as e:
            st["error"] = "{}: {}".format(type(e).__name__, e)
            time.sleep(0.05)


def new_scanner(st, w):
    scr = Scanner(
        depth_camera(st, w), table_level, find_view,
        lambda z, img: color_map(st, z, img),
        lambda z: clean_depth(z, st["settings"]), sound)
    scr.settings(*st["how"])
    scr.live = None
    scr.live_ver = scr.live_no = 0
    scr.table = None
    scr.width = w
    th = threading.Thread(target=work_loop, args=(scr,))
    th.daemon = True
    th.start()
    st["scr"] = scr
    sc.sticky[KEY + "_scan"] = scr
    return scr


def work_loop(scr):
    """Second thread: averaging, fitting, merging and the live
    cloud, so that following the camera never waits."""
    while scr.alive:
        if scr.work():
            if scr.jobs:
                continue
        if scr.live_ver == scr.version:
            time.sleep(0.05)
            continue
        try:
            ver = scr.version
            scr.live = scr.quick()
            scr.live_ver = ver
            scr.live_no += 1
        except Exception as e:
            scr.error = "{}: {}".format(type(e).__name__, e)
            scr.live_ver = scr.version


def finer_level(P):
    """The table of the final cloud, exactly at Z = 0."""
    k = np.abs(P[:, 2]) < 4.0
    if k.sum() < 3000:
        return np.eye(4)
    Q = P[k][:: max(1, int(k.sum() // 200000))]
    for _ in range(3):
        A = np.column_stack([Q[:, :2], np.ones(len(Q))])
        a, b, c = np.linalg.lstsq(A, Q[:, 2], rcond=None)[0]
        r = np.abs(Q[:, 2] - A @ (a, b, c))
        Q = Q[r < max(0.5, 2.0 * np.median(r))]
    if math.hypot(a, b) > 0.02:
        return np.eye(4)
    M = small_move(np.array([-b, a, 0.0, 0.0, 0.0, 0.0]))
    M[2, 3] = -c
    return M


def place(P, L, s, lev):
    """World points (mm) -> Rhino."""
    if lev:
        P = P @ L[:3, :3].T + L[:3, 3]
    else:
        P = np.column_stack([P[:, 0], P[:, 2], -P[:, 1]])
    m = s["matrix"]
    return np.ascontiguousarray(
        (P * s["scale"]) @ m[:3, :3].T + m[:3, 3])


def view_plane(T, L, s, lev):
    o = T[:3, 3]
    q = place(np.vstack([o, o + 100 * T[:3, 0],
                         o + 100 * T[:3, 1]]), L, s, lev)
    x, y = q[1] - q[0], q[2] - q[0]
    return rg.Plane(rg.Point3d(*[float(v) for v in q[0]]),
                    rg.Vector3d(*[float(v) for v in x]),
                    rg.Vector3d(*[float(v) for v in y]))


def camera_off(st):
    st["running"] = False
    try:
        st["thread"].join(2.0)
    except Exception:
        pass
    try:
        st["pipeline"].stop()
    except Exception:
        pass


def camera_on(want_mode, scr):
    st = dict(open_camera(True, 1, want_mode))
    st.update({"running": True, "settings": None, "error": None,
               "scr": scr, "how": (False, True, 8, 1.0),
               "mode": want_mode})
    if scr is not None:
        w = int(st["depth_res"].split("x")[0])
        if w != scr.width:
            warn("The depth resolution changed: starting again.")
            scr.alive = False
            st["scr"] = None
        else:
            # the camera moved meanwhile: find the place again
            scr.status = "lost" if scr.views else "start"
            scr.color = lambda z, img: color_map(st, z, img)
            scr.clean = lambda z: clean_depth(z, st["settings"])
    th = threading.Thread(target=camera_loop, args=(st,))
    th.daemon = True
    st["thread"] = th
    th.start()
    return st


# ========================================================= main

try:
    set_descriptions()
except Exception:
    pass

run = bool(get_opt("run", False, bool))
scan_on = bool(get_opt("scan", True, bool))
moving = bool(get_opt("continuous", False, bool))
n_frames = min(40, max(1, get_opt("frames", 8, int)))
cell_mm = get_opt("cell", 1.0, float)
cell_mm = cell_mm if cell_mm > 0 else 1.0
near = max(0.0, get_opt("near", 0.0, float))
far = max(0.0, get_opt("far", 0.0, float))
use_rgb = bool(get_opt("rgb", True, bool))
keep_table = bool(get_opt("table", True, bool))
do_level = bool(get_opt("level", True, bool))
want_mode = str(globals().get("mode") or "").strip()
pl = globals().get("plane", None)
if not isinstance(pl, rg.Plane) or not pl.IsValid:
    pl = rg.Plane.WorldXY

cloud = views = camera = None
count = 0
info = ""
st = sc.sticky.get(KEY)
scr = sc.sticky.get(KEY + "_scan")
prev = sc.sticky.get(KEY + "_prev", {})
press = {}
for name in ("capture", "undo", "finish", "reset"):
    now_ = bool(get_opt(name, False, bool))
    press[name] = now_ and not prev.get(name, False)
    prev[name] = now_
sc.sticky[KEY + "_prev"] = prev

try:
    scale = model_scale()
    how = (moving, scan_on, n_frames, cell_mm)
    s = {"step": 1, "rgb": use_rgb, "scale": scale,
         "near_mm": near / scale if near > 0 else 0.0,
         "far_mm": far / scale if far > 0 else FAR_MM,
         "matrix": plane_matrix(pl), "frames": n_frames,
         "edges": True, "smooth": 0}
    if press["reset"] and scr is not None:
        scr.alive = False
        scr = None
        sc.sticky.pop(KEY + "_scan", None)
        if st is not None:
            st["scr"] = None

    if run:
        if st is not None and st["mode"] != want_mode:
            camera_off(st)
            st = None
        if st is None:
            st = camera_on(want_mode, scr)
            sc.sticky[KEY] = st
        st["how"], st["settings"] = how, s
        scr = st["scr"]
    elif st is not None:
        camera_off(st)
        sc.sticky.pop(KEY, None)
        st = None
        if scr is not None and scr.final_version != scr.version:
            scr.finish()           # camera off: final cloud

    lines = []
    if scr is None:
        info = "Looking for the model ..." if run else \
            "Camera off. Set 'run' to True to start."
        COMP.Message = "Handheld Scan"
    else:
        scr.settings(*how)
        if press["undo"] and not scr.undo():
            warn("No scan to drop.")
        if press["capture"]:
            if run:
                scr.ask = True
            else:
                warn("'capture' needs the camera: 'run' = True.")
        if press["finish"]:
            scr.finish()
        kept = scr.kept()
        count = len(kept)
        L = scr.L
        is_final = scr.final is not None and \
            scr.final_version == scr.version
        # clouds are only made again when something changed
        tag = (("final", scr.final_version) if is_final
               else ("live", scr.live_no)) + (
                   do_level, keep_table, use_rgb, scale,
                   s["matrix"].tobytes())
        if scr.table is None or scr.table[0] != tag:
            P, C = scr.final if is_final else (
                scr.live or (np.zeros((0, 3)), None))
            if is_final and do_level and len(P):
                Q = P @ L[:3, :3].T + L[:3, 3]
                L = finer_level(Q) @ L
            if len(P) and do_level and not keep_table:
                h = P @ L[2, :3] + L[2, 3]
                k = h > 2.0
                P, C = P[k], C[k]
            if len(P):
                pc = to_cloud(place(P, L, s, do_level),
                              C if use_rgb else None)
                scr.table = (tag, gh.Kernel.Types.GH_PointCloud(
                    pc), len(P), L)
            else:
                scr.table = (tag, None, 0, L)
        _, cloud, n_pts, L = scr.table
        views = [view_plane(v.T, L, s, do_level) for v in kept]
        if run and scr.status == "ok":
            camera = view_plane(scr.T, L, s, do_level)

        busy = bool(scr.jobs)
        if scr.progress:
            head = scr.progress
        elif run:
            head = scr.message or "following"
        elif busy:
            head = "working ..."
        elif is_final:
            head = "final cloud"
        else:
            head = "no scans yet" if not kept else \
                "press 'finish' for the final cloud"
        COMP.Message = "{} scan(s)\n{}".format(count, head)
        lines.append(head)
        lines.append("scans: {}, points: {:,}{}".format(
            count, n_pts, "" if is_final else
            " (coarse, final after 'finish')"))
        if scr.all_rms is not None and count > 1:
            lines.append("the scans fit to {:.2f} mm".format(
                scr.all_rms))
        if run:
            lines.append("following: {} ({:.0f} images/s)".format(
                scr.status, scr.fps))
            lines.append("{}: depth {}, colour {}".format(
                st["device"], st["depth_res"], st["color_res"]))
            if 0 < scr.fps < 5 and scr.status == "ok":
                warn("The computer follows slowly ({:.0f} images "
                     "per second): move slowly.".format(scr.fps))
        if scr.error:
            warn("Scan: {}".format(scr.error))
            scr.error = None
        info = "\n".join(lines)
    if st is not None and st.get("error"):
        warn("Camera: {}".format(st["error"]))
    if run or (scr is not None and (
            scr.jobs or scr.live_ver != scr.version)):
        schedule_refresh(250)
except ImportError as e:
    error("Camera driver could not be loaded: {}".format(e))
    info = ("The driver installs itself on the first run into "
            "~/.rhinocode/murmeli-site. Check the internet "
            "connection and run again.")
except Exception as e:
    error("Handheld Scan: {}".format(e))
    info = ("Check the USB connection and close Orbbec Viewer or "
            "other programs that use the camera.\n{}".format(e))
