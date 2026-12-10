# r: numpy
# r: pyorbbecsdk2
"""
ORBBEC ASTRA 2 -> RGB POINT CLOUD
Rhino 8 Grasshopper Script component (Python 3)

Streams a colored point cloud from an Orbbec Astra 2 (or another
Orbbec SDK v2 camera) into Grasshopper, live or as snapshots.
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
  full_res  bool   use the highest resolution (default True)

OUTPUTS
  cloud     Rhino point cloud (with colors)
  info      status text
-----------------------------------------------------------------
"""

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
        "True = highest resolution of the camera\n"
        "(default).\n"
        "False = camera default profile\n"
        "(try this if starting fails)."
    ),
    "cloud": "Point cloud in model units, with RGB colors.",
    "info": (
        "Status: device, resolution, point count\n"
        "and timing."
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
        if not (st["live"] or st["request"]):
            continue  # keep auto-exposure warm, skip work
        try:
            t0 = time.time()
            result = frames_to_numpy(st, frames)
            if result is None:
                continue
            with st["lock"]:
                st["data"] = result
                st["frame_no"] += 1
                st["proc_ms"] = (time.time() - t0) * 1000.0
                st["request"] = False
                st["error"] = None
        except Exception as e:
            st["error"] = str(e)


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


def make_info(st, cloud, live, step):
    n = cloud.Count if cloud is not None else 0
    mode = "LIVE" if live else "snapshot (press capture)"
    timing = "camera {:.0f} ms, Rhino {:.0f} ms".format(
        st.get("proc_ms", 0.0), st.get("conv_ms", 0.0))
    return "\n".join([
        "device:  {}".format(st["device"]),
        "depth:   {}".format(st["depth_res"]),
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
pl = globals().get("plane", None)
if not isinstance(pl, rg.Plane) or not pl.IsValid:
    pl = rg.Plane.WorldXY

cloud = None
cloud_out = None
info = ""

st = sc.sticky.get(KEY)

if not run:
    if st is not None:
        stop(st)
        sc.sticky.pop(KEY, None)
    info = "Camera off. Set 'run' to True to connect."
else:
    try:
        st = open_or_reuse(st, full_res)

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

        if live:
            schedule_refresh(rate)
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

# the output "cloud" gets the wrapped cloud
cloud = cloud_out
