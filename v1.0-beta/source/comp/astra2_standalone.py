# r: numpy
# r: pyorbbecsdk2
"""
ORBBEC ASTRA 2 -> RGB POINT CLOUD
Rhino 8 Grasshopper Script component (Python 3)

Streams a colored point cloud from an Orbbec Astra 2 (or another
Orbbec SDK v2 camera) into Grasshopper, live or as snapshots, at
real size (1:1 in model units), by default at the highest
resolution and the finest depth step of the camera. 'record'
takes a series of clouds at a set interval, for Space-Time Stack
('steps', 'times') or Export Video ('film').
The camera runs in a background thread, so Rhino stays responsive.

Rhino installs numpy and pyorbbecsdk2 automatically on first run
(see the '# r:' lines at the top).

-----------------------------------------------------------------
SETUP (zoom in on the component to add/rename inputs/outputs)

INPUTS (all Item Access)
  run       bool   Boolean Toggle: True = open camera,
                   False = release it
  live      bool   Boolean Toggle: True = continuous stream
  capture   bool   Button: one snapshot (when live is False)
  step      int    1 = full resolution, 2 = every 2nd pixel
  near      float  min. distance in model units (0 = off)
  far       float  max. distance in model units (0 = off)
  rgb       bool   include colors (default True)
  plane     Plane  camera position in Rhino (default World XY,
                   camera looking along +Y)
  rate      int    live refresh interval in ms (default 200)
  full_res  bool   highest resolution and finest depth step
                   (default True)
  record    bool   Button: record 'count' clouds, one every
                   'interval' seconds
  interval  float  seconds between recorded clouds (default 1)
  count     int    number of clouds to record (default 10)

OUTPUTS
  cloud     Rhino point cloud (with colors)
  steps     recorded clouds, in order
  times     time of every recorded cloud in seconds
  film      the recording for Export Video
  info      status text
-----------------------------------------------------------------
"""

import math
import time
import ctypes
import threading

import System
from System.Runtime.InteropServices import GCHandle
from System.Runtime.InteropServices import GCHandleType
from System.Collections.Generic import IEnumerable
import System.Drawing as sd
import Rhino
import Rhino.Geometry as rg
import scriptcontext as sc
import Grasshopper as gh

import numpy as np

LEVEL = gh.Kernel.GH_RuntimeMessageLevel
COMP = ghenv.Component
KEY = "orbbec_astra2_" + str(COMP.InstanceGuid)


# ======================================================= tooltips

DESCRIPTIONS = {
    "run": (
        "True = open the camera and keep it running.\n"
        "False = stop and release the camera\n"
        "(e.g. to use Orbbec Viewer)."
    ),
    "live": (
        "True = continuous live point cloud.\n"
        "False = snapshot mode (use the 'capture' button)."
    ),
    "capture": (
        "Connect a Button.\n"
        "Takes one snapshot when 'live' is False."
    ),
    "step": (
        "Resolution:\n"
        "1 = full resolution (every pixel)\n"
        "2 = every 2nd pixel, 3 = every 3rd ...\n"
        "Use 2-4 for smooth live streaming."
    ),
    "near": (
        "Minimum distance from the camera\n"
        "in model units (0 = off)."
    ),
    "far": (
        "Maximum distance from the camera\n"
        "in model units (0 = off).\n"
        "Great for cutting away the background."
    ),
    "rgb": (
        "True = colored points (default).\n"
        "False = plain points, faster."
    ),
    "plane": (
        "Where the camera sits in Rhino.\n"
        "Default World XY: camera at the origin,\n"
        "looking along +Y, Z up."
    ),
    "rate": (
        "Live refresh interval in milliseconds\n"
        "(default 200)."
    ),
    "full_res": (
        "True = highest resolution of the camera, its high\n"
        "resolution depth mode and finest depth step\n"
        "(default).\n"
        "False = camera default profile\n"
        "(try this if starting fails)."
    ),
    "record": (
        "Connect a Button. Records 'count' clouds, one\n"
        "every 'interval' seconds, while the camera runs.\n"
        "Pressing again starts a new recording."
    ),
    "interval": (
        "Seconds between two recorded clouds (default 1).\n"
        "0 = every frame the camera delivers."
    ),
    "count": "Number of clouds to record (default 10).",
    "cloud": (
        "Point cloud at real size (1:1) in model units,\n"
        "with RGB colors."
    ),
    "steps": (
        "The recorded clouds, in order. For Space-Time Stack\n"
        "'states' (with 'times')."
    ),
    "times": "Time of every recorded cloud in seconds.",
    "film": (
        "The recording as a film for Export Video\n"
        "'films': every cloud in its colours, one after\n"
        "the other."
    ),
    "info": (
        "Status: device, resolution, depth step, scale\n"
        "check, point count, recording and timing."
    ),
}


def set_descriptions():
    params = list(COMP.Params.Input) + list(COMP.Params.Output)
    for p in params:
        d = (DESCRIPTIONS.get(p.NickName.lower())
             or DESCRIPTIONS.get(p.Name.lower()))
        if d and p.Description != d:
            p.Description = d
    COMP.Message = "Astra 2"


def warn(msg):
    COMP.AddRuntimeMessage(LEVEL.Warning, msg)


def error(msg):
    COMP.AddRuntimeMessage(LEVEL.Error, msg)


def get_opt(name, default, cast):
    """Read an optional input; works if the input is missing."""
    v = globals().get(name, None)
    if v is None:
        return default
    try:
        return cast(v)
    except Exception:
        return default


# ========================================================= camera

def best_profile(pipeline, sensor, prefer_fmt):
    """Highest resolution; then preferred format; then fps."""
    plist = pipeline.get_stream_profile_list(sensor)
    best, best_key = None, None
    for i in range(plist.get_count()):
        try:
            p = plist.get_stream_profile_by_index(i)
            p = p.as_video_stream_profile()
            fmt_ok = 0
            if prefer_fmt is not None:
                fmt_ok = 1 if p.get_format() == prefer_fmt else 0
            area = p.get_width() * p.get_height()
            k = (area, fmt_ok, p.get_fps())
        except Exception:
            continue
        if best_key is None or k > best_key:
            best, best_key = p, k
    if best is None:
        best = plist.get_default_video_stream_profile()
    return best


def set_work_mode(dev):
    """High resolution depth work mode, if the camera has one.
    -> name of the current mode."""
    try:
        ml = dev.get_depth_work_mode_list()
        names = [ml.get_depth_work_mode_by_index(i).name
                 for i in range(ml.get_count())]
        cur = dev.get_depth_work_mode().name
    except Exception:
        return ""
    pick = None
    for n in names:
        low = n.lower().replace(" ", "")
        if "high" in low and ("res" in low or "detail" in low
                              or "quality" in low):
            pick = n
    if pick and pick != cur:
        try:
            dev.set_depth_work_mode(pick)
            time.sleep(0.5)
            cur = dev.get_depth_work_mode().name
        except Exception as e:
            warn("Could not switch to '{}': {}".format(pick, e))
    return cur


def finest_depth_unit(dev):
    """Smallest depth step the camera offers (the default, often
    1 mm, shows as terraces on a model). -> step in mm or None."""
    try:
        from pyorbbecsdk import OBPropertyID, OBPermissionType
        pid = OBPropertyID.OB_PROP_DEPTH_PRECISION_LEVEL_INT
        if not dev.is_property_supported(
                pid, OBPermissionType.PERMISSION_READ_WRITE):
            return None
        rng = dev.get_int_property_range(pid)
        lo, hi = int(rng.min), int(rng.max)
    except Exception:
        return None
    # OBDepthPrecisionLevel: 6 = 0.05, 3 = 0.1, 4 = 0.2,
    # 2 = 0.4, 5 = 0.5, 1 = 0.8, 0 = 1 mm
    for lvl, mm in ((3, 0.1), (4, 0.2), (2, 0.4), (5, 0.5),
                    (1, 0.8), (6, 0.05)):
        if lo <= lvl <= hi:
            try:
                dev.set_int_property(pid, lvl)
                return mm
            except Exception:
                continue
    return None


def default_profile(pipeline, sensor):
    plist = pipeline.get_stream_profile_list(sensor)
    return plist.get_default_video_stream_profile()


def res_text(p):
    return "{}x{} @{}fps".format(
        p.get_width(), p.get_height(), p.get_fps())


def open_camera(full_res):
    from pyorbbecsdk import Pipeline, Config
    from pyorbbecsdk import OBSensorType, OBFormat
    from pyorbbecsdk import OBStreamType
    from pyorbbecsdk import AlignFilter, PointCloudFilter

    pipeline = Pipeline()
    config = Config()
    dsens = OBSensorType.DEPTH_SENSOR
    csens = OBSensorType.COLOR_SENSOR
    mode = ""
    if full_res:
        try:
            dev = pipeline.get_device()
            before = dev.get_depth_work_mode().name
        except Exception:
            dev, before = None, ""
        if dev is not None:
            mode = set_work_mode(dev)
            finest_depth_unit(dev)
            if mode and mode != before:
                try:
                    pipeline = Pipeline(dev)  # new mode's profiles
                except Exception:
                    pass

    if full_res:
        dprof = best_profile(pipeline, dsens, None)
        cprof = best_profile(pipeline, csens, OBFormat.RGB)
    else:
        dprof = default_profile(pipeline, dsens)
        cprof = default_profile(pipeline, csens)

    config.enable_stream(dprof)
    config.enable_stream(cprof)
    try:
        from pyorbbecsdk import OBFrameAggregateOutputMode as AM
        config.set_frame_aggregate_output_mode(
            AM.FULL_FRAME_REQUIRE)
    except Exception:
        pass
    try:
        pipeline.enable_frame_sync()
    except Exception:
        pass

    pipeline.start(config)

    try:
        dev = pipeline.get_device()
        name = dev.get_device_info().get_name()
    except Exception:
        name = "Orbbec camera"

    align = AlignFilter(align_to_stream=OBStreamType.COLOR_STREAM)
    return {
        "pipeline": pipeline,
        "align": align,
        "pcf": PointCloudFilter(),
        "fmt_rgb": OBFormat.RGB_POINT,
        "fmt_xyz": OBFormat.POINT,
        "device": name,
        "depth_res": res_text(dprof),
        "depth_mode": mode,
        "color_res": res_text(cprof),
    }


def read_points(pcf, pc_frame):
    """Point cloud frame -> float32 numpy array."""
    try:
        return np.asarray(pcf.calculate(pc_frame),
                          dtype=np.float32)
    except Exception:
        raw = np.asarray(pc_frame.get_data())
        if raw.dtype == np.uint8:
            return raw.view(np.float32)
        return raw.astype(np.float32)


def depth_unit_fix(st, depth_frame, z):
    """Factor that brings the SDK's point coordinates to mm.
    The raw depth image is exact (value x depth scale = mm); the
    points the SDK computes from it are compared with it, so a
    camera set to 0.1 mm steps cannot give a 10x cloud."""
    keep = st.get("unit_fix", 1.0)
    try:
        w, h = depth_frame.get_width(), depth_frame.get_height()
        raw = np.frombuffer(depth_frame.get_data(), dtype=np.uint16)
        if raw.size != w * h:
            return keep
        unit = float(depth_frame.get_depth_scale())
        st["depth_unit"] = unit
        dmm = raw[::7].astype(np.float64) * unit
        dmm = dmm[dmm > 0]
        zz = np.asarray(z[::7], np.float64)
        zz = zz[zz > 0]
        if dmm.size < 200 or zz.size < 200:
            return keep
        r = float(np.median(dmm) / np.median(zz))
    except Exception:
        return keep
    # known depth steps give known factors: snap to the nearest
    cands = [1.0, 10.0, 0.1, 20.0, 0.05, 5.0, 0.2, 2.5, 0.4,
             2.0, 0.5, 1.25, 0.8]
    best = min(cands, key=lambda c: abs(math.log(r / c)))
    f = best if abs(math.log(r / best)) < 0.1 else r
    st["unit_fix"] = f
    return f


def frames_to_numpy(st, frames):
    """Frameset -> (Nx3 float64 points, Nx3 uint8 colors/None)."""
    s = st["settings"]
    color_frame = frames.get_color_frame()
    depth_frame = frames.get_depth_frame()
    if depth_frame is None:
        return None
    if s["rgb"] and color_frame is None:
        return None

    aligned = st["align"].process(frames)
    if aligned is None:
        return None
    pcf = st["pcf"]
    fmt = st["fmt_rgb"] if s["rgb"] else st["fmt_xyz"]
    pcf.set_create_point_format(fmt)
    pc_frame = pcf.process(aligned)
    if pc_frame is None:
        return None

    cols = 6 if s["rgb"] else 3
    data = read_points(pcf, pc_frame).reshape(-1, cols)
    fix = depth_unit_fix(st, depth_frame, data[:, 2])
    if fix != 1.0:
        data = data.copy()
        data[:, :3] *= fix

    # decimation: use the image grid if the cloud is organized
    step = s["step"]
    if step > 1:
        w, h = 0, 0
        if color_frame is not None:
            w = color_frame.get_width()
            h = color_frame.get_height()
        if w * h == data.shape[0]:
            grid = data.reshape(h, w, cols)
            data = grid[::step, ::step].reshape(-1, cols)
        else:
            data = data[::step * step]

    # remove invalid points, apply distance range (camera: mm)
    z = data[:, 2]
    keep = z > 0
    if s["near_mm"] > 0:
        keep &= z >= s["near_mm"]
    if s["far_mm"] > 0:
        keep &= z <= s["far_mm"]
    data = data[keep]
    if data.shape[0] == 0:
        return np.zeros((0, 3)), None

    # camera (x right, y down, z fwd, mm)
    # -> Rhino (x right, y forward, z up, model units)
    pts = np.empty((data.shape[0], 3), dtype=np.float64)
    pts[:, 0] = data[:, 0]
    pts[:, 1] = data[:, 2]
    pts[:, 2] = -data[:, 1]
    pts *= s["scale"]
    m = s["matrix"]
    pts = pts @ m[:3, :3].T + m[:3, 3]

    colors = None
    if s["rgb"]:
        c = data[:, 3:6]
        if c.size and c.max() <= 1.0:
            c = c * 255.0
        colors = np.clip(c, 0, 255).astype(np.uint8)
    return np.ascontiguousarray(pts), colors


def grab_loop(st):
    """Background thread: keeps the camera running."""
    while st["running"]:
        try:
            frames = st["pipeline"].wait_for_frames(1000)
        except Exception:
            continue
        if frames is None:
            continue
        rec = st.get("rec")
        recording = rec is not None and rec["on"]
        if not (st["live"] or st["request"] or recording):
            continue  # keep auto-exposure warm, skip work
        try:
            t0 = time.time()
            result = frames_to_numpy(st, frames)
            if result is None:
                continue
            if recording:
                record_step(rec, result)
            with st["lock"]:
                st["data"] = result
                st["frame_no"] += 1
                st["proc_ms"] = (time.time() - t0) * 1000.0
                st["request"] = False
                st["error"] = None
        except Exception as e:
            st["error"] = str(e)


def record_step(rec, result):
    """Keep one cloud of a recording (background thread)."""
    now = time.time()
    if now < rec["next"]:
        return
    pts, cols = result
    rec["steps"].append((now - rec["t0"], pts.astype(np.float32),
                         None if cols is None else cols.copy()))
    rec["next"] = max(rec["next"] + rec["interval"], now) \
        if rec["interval"] > 0 else now
    if len(rec["steps"]) >= rec["count"]:
        rec["on"] = False


FILM_PREFIX = "MURMELI film"
FILM_MAX = 400000      # points per cloud in the film


def publish_film(rec):
    """The recording as a film for Export Video -> token."""
    xyz, rgb, times = [], [], []
    for t, p, c in rec["steps"]:
        k = max(1, int(math.ceil(p.shape[0] / float(FILM_MAX))))
        xyz.append(p[::k])
        rgb.append(None if c is None else c[::k])
        times.append(t)
    t1 = float(times[-1]) if times else 0.0
    film = {"name": "Astra 2", "unit": "s", "t0": 0.0, "t1": t1,
            "layers": [{"type": "clouds", "xyz": xyz, "rgb": rgb,
                        "times": np.array(times, float),
                        "size": 0.0}]}
    key = "murmeli_film_" + str(COMP.InstanceGuid) + "_Astra_2"
    sc.sticky[key] = film
    return "{} | {} | {:g}-{:g} {} | {} layer(s) | {}".format(
        FILM_PREFIX, "Astra 2", 0.0, t1, "s", 1, key)


def start(full_res):
    st = dict(open_camera(full_res))
    st.update({
        "running": True,
        "live": False,
        "request": False,
        "lock": threading.Lock(),
        "data": None,
        "frame_no": 0,
        "shown_no": -1,
        "cloud": None,
        "proc_ms": 0.0,
        "conv_ms": 0.0,
        "error": None,
        "prev_capture": False,
        "settings": None,
        "full_res": full_res,
    })
    th = threading.Thread(target=grab_loop, args=(st,))
    th.daemon = True
    st["thread"] = th
    return st


def stop(st):
    st["running"] = False
    try:
        st["thread"].join(2.0)
    except Exception:
        pass
    try:
        st["pipeline"].stop()
    except Exception:
        pass


# ============================================== Rhino conversion

def to_cloud(pts, colors):
    """numpy -> Rhino PointCloud (points copied as one block)."""
    n = pts.shape[0]
    pc = rg.PointCloud()
    if n == 0:
        return pc
    arr = System.Array.CreateInstance(rg.Point3d, n)
    handle = GCHandle.Alloc(arr, GCHandleType.Pinned)
    try:
        addr = handle.AddrOfPinnedObject().ToInt64()
        ctypes.memmove(addr, pts.ctypes.data, pts.nbytes)
    finally:
        handle.Free()

    if colors is None:
        pc.AddRange(arr)
        return pc

    c = colors.astype(np.uint32)
    argb = np.uint32(0xFF000000) | (c[:, 0] << 16)
    argb = argb | (c[:, 1] << 8) | c[:, 2]
    argb = argb.view(np.int32).tolist()
    col = [sd.Color.FromArgb(v) for v in argb]
    col_arr = System.Array[sd.Color](col)
    try:
        # pick the (points, colors) overload explicitly;
        # otherwise Python.NET may choose (points, normals)
        add = pc.AddRange.Overloads[
            IEnumerable[rg.Point3d], IEnumerable[sd.Color]]
        add(arr, col_arr)
    except Exception:
        pc = rg.PointCloud()  # slower fallback, point by point
        for i in range(n):
            pc.Add(arr[i], col_arr[i])
    return pc


def plane_matrix(pl):
    x = rg.Transform.PlaneToPlane(rg.Plane.WorldXY, pl)
    return np.array([
        [x.M00, x.M01, x.M02, x.M03],
        [x.M10, x.M11, x.M12, x.M13],
        [x.M20, x.M21, x.M22, x.M23],
        [x.M30, x.M31, x.M32, x.M33],
    ], dtype=np.float64)


def schedule_refresh(ms):
    doc = COMP.OnPingDocument()
    if doc is None:
        return

    def _cb(d):
        COMP.ExpireSolution(False)

    delegate = gh.Kernel.GH_Document.GH_ScheduleDelegate(_cb)
    doc.ScheduleSolution(max(30, ms), delegate)


def model_scale():
    """Factor from millimeters to the document's model units."""
    doc = Rhino.RhinoDoc.ActiveDoc
    return Rhino.RhinoMath.UnitScale(
        Rhino.UnitSystem.Millimeters, doc.ModelUnitSystem)


def open_or_reuse(st, full_res):
    """(Re)open the camera if needed, with fallback."""
    if st is not None:
        if not st["running"] or st["full_res"] != full_res:
            stop(st)
            st = None
    if st is None:
        try:
            st = start(full_res)
        except Exception as e:
            if not full_res:
                raise
            warn("Full resolution failed ({}). "
                 "Using default profiles.".format(e))
            st = start(False)
        st["thread"].start()
        sc.sticky[KEY] = st
    return st


def take_snapshot(st):
    start_no = st["frame_no"]
    st["request"] = True
    t_end = time.time() + 5.0
    while st["frame_no"] == start_no and time.time() < t_end:
        time.sleep(0.02)
    if st["frame_no"] == start_no:
        warn("No frame received within 5 s. Is the camera "
             "used by another program?")


def scale_text(st):
    unit = st.get("depth_unit")
    fix = st.get("unit_fix", 1.0)
    t = "1:1 ({})".format(unit_name())
    if unit:
        t += ", depth step {:g} mm".format(unit)
    if fix != 1.0:
        t += ", SDK points x{:g} corrected".format(fix)
    return t


def unit_name():
    try:
        return str(Rhino.RhinoDoc.ActiveDoc.ModelUnitSystem)
    except Exception:
        return "model units"


def make_info(st, cloud, live, step):
    n = cloud.Count if cloud is not None else 0
    mode = "LIVE" if live else "snapshot (press capture)"
    timing = "camera {:.0f} ms, Rhino {:.0f} ms".format(
        st.get("proc_ms", 0.0), st.get("conv_ms", 0.0))
    return "\n".join([
        "device:  {}".format(st["device"]),
        "depth:   {}{}".format(st["depth_res"], (
            ", " + st["depth_mode"]) if st.get("depth_mode")
            else ""),
        "scale:   {}".format(scale_text(st)),
        "color:   {}".format(st["color_res"]),
        "mode:    {}".format(mode),
        "points:  {:,}  (step {})".format(n, step),
        "timing:  {}".format(timing),
    ])


# =========================================================== main

try:
    set_descriptions()
except Exception:
    pass  # tooltips are cosmetic; never block the camera

run = bool(get_opt("run", False, bool))
live = bool(get_opt("live", False, bool))
capture = bool(get_opt("capture", False, bool))
step = max(1, get_opt("step", 1, int))
near = max(0.0, get_opt("near", 0.0, float))
far = max(0.0, get_opt("far", 0.0, float))
use_rgb = bool(get_opt("rgb", True, bool))
rate = max(30, get_opt("rate", 200, int))
full_res = bool(get_opt("full_res", True, bool))
record = bool(get_opt("record", False, bool))
interval = max(0.0, get_opt("interval", 1.0, float))
count = max(1, get_opt("count", 10, int))
REC_KEY = KEY + "_rec"
rec = sc.sticky.get(REC_KEY)
pl = globals().get("plane", None)
if not isinstance(pl, rg.Plane) or not pl.IsValid:
    pl = rg.Plane.WorldXY

cloud = None
cloud_out = None
info = ""
steps = None
times = None
film = None

st = sc.sticky.get(KEY)

if not run:
    if st is not None:
        stop(st)
        sc.sticky.pop(KEY, None)
    if rec is not None and rec["on"]:
        rec["on"] = False      # keep what was recorded so far
    info = "Camera off. Set 'run' to True to connect."
else:
    try:
        st = open_or_reuse(st, full_res)
        if rec is not None:
            st["rec"] = rec

        # settings for the background thread
        scale = model_scale()
        st["settings"] = {
            "step": step,
            "rgb": use_rgb,
            "scale": scale,
            "near_mm": near / scale if near > 0 else 0.0,
            "far_mm": far / scale if far > 0 else 0.0,
            "matrix": plane_matrix(pl),
        }
        st["live"] = live

        if record and not st.get("prev_record"):
            rec = {"on": True, "t0": time.time(),
                   "next": time.time(), "interval": interval,
                   "count": count, "steps": [], "out": None}
            sc.sticky[REC_KEY] = rec
            st["rec"] = rec
        st["prev_record"] = record

        if live:
            schedule_refresh(rate)
        elif rec is not None and rec["on"]:
            schedule_refresh(max(rate, 250))
        elif capture and not st["prev_capture"]:
            take_snapshot(st)
        st["prev_capture"] = capture

        # convert the newest frame (only if it is new)
        is_new = st["frame_no"] != st["shown_no"]
        if is_new and st["data"] is not None:
            with st["lock"]:
                pts, cols = st["data"]
                st["shown_no"] = st["frame_no"]
            t0 = time.time()
            st["cloud"] = to_cloud(pts, cols)
            st["conv_ms"] = (time.time() - t0) * 1000.0

        cloud = st["cloud"]
        if cloud is not None:
            # keep the cloud in one piece: Rhino 8 would
            # otherwise unpack it into single points
            cloud_out = gh.Kernel.Types.GH_PointCloud(cloud)
        if st.get("error"):
            warn("Camera: {}".format(st["error"]))

        info = make_info(st, cloud, live, step)
        if rec is not None and rec["on"]:
            info += "\nrecording: {} / {}, every {:g} s".format(
                len(rec["steps"]), rec["count"], rec["interval"])
        if live and st.get("conv_ms", 0) > rate:
            warn("Conversion is slower than the refresh rate. "
                 "Increase 'step', turn off 'rgb' or "
                 "raise 'rate'.")

    except ImportError as e:
        error("pyorbbecsdk2 could not be loaded: {}".format(e))
        info = ("Package missing. Check the '# r:' lines "
                "and your internet connection.")
    except Exception as e:
        error("Camera error: {}".format(e))
        info = ("Could not open the camera. Check the USB "
                "connection and close Orbbec Viewer or other "
                "apps using it.\n{}".format(e))
        if st is not None:
            stop(st)
        sc.sticky.pop(KEY, None)

# recording: outputs once it is complete (kept after 'run' off)
if rec is not None and not rec["on"] and rec["steps"]:
    if rec["out"] is None:
        cl = [gh.Kernel.Types.GH_PointCloud(to_cloud(
            p.astype(np.float64), c)) for _, p, c in rec["steps"]]
        rec["out"] = (cl, [round(t, 3) for t, _, _ in
                           rec["steps"]], publish_film(rec))
    steps, times, film = rec["out"]
    info += "\nrecorded: {} clouds over {:.1f} s".format(
        len(steps), times[-1] if times else 0.0)

# the output "cloud" gets the wrapped cloud
cloud = cloud_out
