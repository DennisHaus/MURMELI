# r: numpy
"""
ORBBEC ASTRA 2 -> RGB POINT CLOUD
Rhino 8 Grasshopper Script component (Python 3)

Streams a colored point cloud from an Orbbec Astra 2 (or another
Orbbec SDK v2 camera) into Grasshopper, live or as snapshots, at
real size (1:1 in model units). 'record' takes a series of clouds
at a set interval, for Space-Time Stack ('steps', 'times') or
Export Video ('film').
The camera runs in a background thread, so Rhino stays responsive.

'quality' 1 (default) is made for scanning models: the camera's
high resolution depth mode (Astra 2: 1600 x 1200), the finest
depth unit, several frames averaged per snapshot, stray points
at edges removed, and the points built at full depth resolution
and coloured from the colour image (not squeezed into it).

Rhino installs numpy on the first run (the '# r:' lines). The
camera driver (pyorbbecsdk2) is installed by the component itself,
once, into ~/.rhinocode/murmeli-site, without the extras it would
pull in (open3d, opencv, pygame) and without touching numpy.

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
  orientation int  where the camera looks: 1 down -Z (default),
                   2 up +Z, 3 +X, 4 -X, 5 +Y, 6 -Y
  position  Point3d  camera position in Rhino (default origin)
  rate      int    live refresh interval in ms (default 200)
  full_res  bool   use the highest resolution (default True)
  quality   int    0 fast (SDK point cloud), 1 detail (default)
  frames    int    frames averaged per snapshot (default 8)
  edges     bool   remove stray points at edges (default True)
  smooth    int    0 off (default), 1 = 3x3 median of the depth
  mode      str    depth work mode by name (optional)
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
        "1 = full resolution (every pixel), for snapshots\n"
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
    "orientation": (
        "Where the camera looks:\n"
        "1 = straight down, -Z (default): a plan, top of\n"
        "    the image = +Y, right = +X\n"
        "2 = up, +Z\n"
        "3 = +X, 4 = -X, 5 = +Y, 6 = -Y: horizontal,\n"
        "    top of the image = +Z"
    ),
    "position": (
        "Where the camera sits in Rhino (default origin).\n"
        "With 1 (down) the scan lies below this point."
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
    "quality": (
        "0 = fast: the SDK point cloud, depth fitted into\n"
        "the colour image (the 1.0 behaviour).\n"
        "1 = detail (default): high resolution depth mode,\n"
        "finest depth unit, frames averaged, stray edge\n"
        "points removed, one point per depth pixel."),
    "frames": (
        "Snapshots: number of depth frames averaged per\n"
        "pixel (median). More frames = less noise, finer\n"
        "detail; 8 takes about half a second (default 8).\n"
        "Live mode uses single frames."),
    "edges": (
        "True = remove the stray points that a depth camera\n"
        "puts between a near and a far surface (default)."),
    "smooth": (
        "0 = off (default). 1 = 3x3 median of the depth:\n"
        "removes speckles, keeps edges. Useful in live\n"
        "mode; snapshots are already averaged."),
    "mode": (
        "Depth work mode of the camera by name (optional).\n"
        "Empty = the high resolution mode if the camera\n"
        "has one. 'info' lists the modes."),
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


# >>> core (shared with the Astra 2 Rig, keep the markers)
# ================================================ camera driver

ORBBEC_PKG = "pyorbbecsdk2==2.1.3"


def murmeli_site():
    import os
    import sys
    d = os.path.join(os.path.expanduser("~"), ".rhinocode",
                     "murmeli-site")
    if d not in sys.path:
        sys.path.insert(0, d)
    return d


def rhino_python():
    """Python of Rhino 8's runtime (it has pip)."""
    import os
    import glob
    base = os.path.join(os.path.expanduser("~"), ".rhinocode")
    for pat in ("py*-rh8/python.exe", "py*-rh8/python3.*",
                "py*-rh8/bin/python3*", "py*-rh8/python3"):
        for f in sorted(glob.glob(os.path.join(base, pat)),
                        reverse=True):
            if os.path.isfile(f) and not f.endswith(".py"):
                return f
    return None


def ensure_orbbec():
    """Import pyorbbecsdk; install it on the first run.

    Not through '# r: pyorbbecsdk2': that would also install
    open3d, opencv, pygame and an older numpy into Rhino's
    shared environment. Replacing numpy while Rhino has it loaded
    fails on Windows, and Rhino then reports the environment as
    corrupted for every Python 3 script."""
    import os
    import sys
    import importlib
    import subprocess
    d = murmeli_site()
    try:
        import pyorbbecsdk  # noqa: F401
        return
    except ImportError:
        pass
    os.makedirs(d, exist_ok=True)
    args = ["install", "--no-deps", "--upgrade",
            "--only-binary=:all:", "--disable-pip-version-check",
            "--target", d, ORBBEC_PKG]
    py = rhino_python()
    log = ""
    if py:
        flags = 0x08000000 if os.name == "nt" else 0  # no window
        r = subprocess.run([py, "-m", "pip"] + args,
                           capture_output=True, text=True,
                           timeout=900, creationflags=flags)
        log = (r.stdout or "") + (r.stderr or "")
    else:
        from pip._internal.cli.main import main as pip_main
        pip_main(args)
    importlib.invalidate_caches()
    try:
        import pyorbbecsdk  # noqa: F401
    except ImportError as e:
        raise ImportError("camera driver not installed: "
                          "{} {}".format(e, log[-400:]))


# ========================================================= camera

def best_profile(pipeline, sensor, prefer_fmt, fmt_first=False,
                 max_area=0):
    """Highest resolution; then preferred format; then fps.
    prefer_fmt: one format or a list (first = best).
    fmt_first: format before resolution."""
    plist = pipeline.get_stream_profile_list(sensor)
    prefs = prefer_fmt if isinstance(prefer_fmt, (list, tuple)) \
        else ([prefer_fmt] if prefer_fmt is not None else [])
    best, best_key = None, None
    for i in range(plist.get_count()):
        try:
            p = plist.get_stream_profile_by_index(i)
            p = p.as_video_stream_profile()
            f = p.get_format()
            fmt_ok = 0
            for k_, grp in enumerate(prefs):
                grp = grp if isinstance(grp, (list, tuple)) \
                    else [grp]
                if f in grp:
                    fmt_ok = len(prefs) - k_
                    break
            area = p.get_width() * p.get_height()
            if max_area and area > max_area:
                area = -area
            k = ((fmt_ok, area, p.get_fps()) if fmt_first
                 else (area, fmt_ok, p.get_fps()))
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


def set_work_mode(dev, want):
    """Depth work mode: by name, else the high resolution one.
    -> (current name, all names)."""
    names, cur = [], ""
    try:
        ml = dev.get_depth_work_mode_list()
        names = [ml.get_depth_work_mode_by_index(i).name
                 for i in range(ml.get_count())]
        cur = dev.get_depth_work_mode().name
    except Exception:
        return cur, names
    pick = None
    if want:
        for n in names:
            if n.lower() == want.lower():
                pick = n
        if pick is None:
            warn("Depth work mode '{}' not found. Modes: {}".format(
                want, ", ".join(names)))
    else:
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
    return cur, names


def finest_depth_unit(dev):
    """Smallest depth step the camera offers (default is often
    1 mm, which shows as terraces on a model)."""
    from pyorbbecsdk import OBPropertyID, OBPermissionType
    pid = OBPropertyID.OB_PROP_DEPTH_PRECISION_LEVEL_INT
    try:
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


def open_camera(full_res, quality=1, want_mode="", device=None):
    ensure_orbbec()
    from pyorbbecsdk import Pipeline, Config
    from pyorbbecsdk import OBSensorType, OBFormat
    from pyorbbecsdk import OBStreamType
    from pyorbbecsdk import AlignFilter, PointCloudFilter

    pipeline = Pipeline(device) if device is not None else Pipeline()
    config = Config()
    dsens = OBSensorType.DEPTH_SENSOR
    csens = OBSensorType.COLOR_SENSOR
    dev = pipeline.get_device()
    mode_name, modes, unit = "", [], None
    if quality >= 1:
        try:
            before = dev.get_depth_work_mode().name
        except Exception:
            before = ""
        mode_name, modes = set_work_mode(dev, want_mode)
        unit = finest_depth_unit(dev)
        try:
            from pyorbbecsdk import OBPropertyID
            dev.set_bool_property(
                OBPropertyID.OB_PROP_LASER_BOOL, True)
        except Exception:
            pass
        if mode_name and mode_name != before:
            try:
                pipeline = Pipeline(dev)   # profiles of new mode
            except Exception:
                pass

    raw_depth = [OBFormat.Y16, OBFormat.Z16]
    # formats read directly (equal rank), then MJPG
    pix = [[OBFormat.RGB, OBFormat.BGR, OBFormat.YUYV],
           OBFormat.MJPG]
    if quality >= 1:
        # uncompressed depth (the filters and our own maths need
        # pixels); colour: an easy format, up to 1920 x 1080
        dprof = best_profile(pipeline, dsens, raw_depth)
        cprof = best_profile(pipeline, csens, pix, True,
                             1920 * 1080)
    elif full_res:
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
    geo = None
    if quality >= 1:
        geo = camera_geometry(dprof, cprof)
    dfilters = []
    if quality >= 1:
        try:
            for f in dev.get_sensor(dsens).get_recommended_filters():
                name = f.get_name().lower()
                if "decimation" in name or "hole" in name:
                    # lower resolution / invent points in gaps
                    f.enable(False)
                elif "disparity" in name:
                    f.enable(True)        # decodes the raw stream
                dfilters.append(f)
        except Exception:
            dfilters = []
    return {
        "quality": quality,
        "geo": geo,
        "dfilters": dfilters,
        "mode_name": mode_name,
        "modes": modes,
        "unit": unit,
        "cformat": str(cprof.get_format()).split(".")[-1],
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


# ===================================== detail mode (own geometry)

def camera_geometry(dprof, cprof):
    """Intrinsics of both cameras and depth -> colour."""
    di = dprof.get_intrinsic()
    ci = cprof.get_intrinsic()
    g = {"d": (di.fx, di.fy, di.cx, di.cy, di.width, di.height),
         "c": (ci.fx, ci.fy, ci.cx, ci.cy, ci.width, ci.height),
         "R": np.eye(3), "t": np.zeros(3)}
    try:
        ex = dprof.get_extrinsic_to(cprof)
        g["R"] = np.asarray(ex.rot, dtype=np.float64).reshape(3, 3)
        g["t"] = np.asarray(ex.transform,
                            dtype=np.float64).reshape(3)
    except Exception:
        pass
    return g


def depth_mm(st, frame):
    """Depth frame -> HxW float32 in mm, 0 = no data."""
    for f in st["dfilters"]:
        try:
            if f.is_enabled():
                out = f.process(frame)
                if out is not None:
                    frame = out.as_depth_frame()
        except Exception:
            pass
    w, h = frame.get_width(), frame.get_height()
    raw = np.frombuffer(frame.get_data(), dtype=np.uint16)
    if raw.size != w * h:
        return None
    try:
        scale = float(frame.get_depth_scale())
    except Exception:
        scale = 1.0
    return raw.reshape(h, w).astype(np.float32) * scale


def color_rgb(frame):
    """Colour frame -> HxWx3 uint8 RGB, or None."""
    if frame is None:
        return None
    w, h = frame.get_width(), frame.get_height()
    fmt = str(frame.get_format()).split(".")[-1]
    b = np.frombuffer(frame.get_data(), dtype=np.uint8)
    try:
        if fmt in ("RGB", "BGR"):
            im = b[:w * h * 3].reshape(h, w, 3)
            return im[:, :, ::-1] if fmt == "BGR" else im
        if fmt in ("RGBA", "BGRA"):
            im = b[:w * h * 4].reshape(h, w, 4)[:, :, :3]
            return im[:, :, ::-1] if fmt == "BGRA" else im
        if fmt in ("YUYV", "YUY2", "UYVY"):
            q = b[:w * h * 2].reshape(h, w // 2, 4).astype(
                np.float32)
            if fmt == "UYVY":
                u, y0, v, y1 = q[..., 0], q[..., 1], q[..., 2], \
                    q[..., 3]
            else:
                y0, u, y1, v = q[..., 0], q[..., 1], q[..., 2], \
                    q[..., 3]
            y = np.empty((h, w), np.float32)
            y[:, 0::2], y[:, 1::2] = y0, y1
            u = np.repeat(u, 2, axis=1) - 128.0
            v = np.repeat(v, 2, axis=1) - 128.0
            rgb = np.stack([y + 1.402 * v,
                            y - 0.344 * u - 0.714 * v,
                            y + 1.772 * u], axis=2)
            return np.clip(rgb, 0, 255).astype(np.uint8)
        if fmt == "MJPG":
            return decode_jpeg(bytes(b), w, h)
    except Exception:
        return None
    return None


def decode_jpeg(data, w, h):
    """MJPG colour via .NET (Windows); None where unavailable."""
    try:
        import System.IO
        ms = System.IO.MemoryStream(System.Array[System.Byte](data))
        bmp = sd.Bitmap(ms)
        rect = sd.Rectangle(0, 0, bmp.Width, bmp.Height)
        bd = bmp.LockBits(rect, sd.Imaging.ImageLockMode.ReadOnly,
                          sd.Imaging.PixelFormat.Format24bppRgb)
        try:
            n = bd.Stride * bmp.Height
            buf = ctypes.string_at(bd.Scan0.ToInt64(), n)
        finally:
            bmp.UnlockBits(bd)
        a = np.frombuffer(buf, np.uint8).reshape(
            bmp.Height, bd.Stride)[:, :bmp.Width * 3]
        return a.reshape(bmp.Height, bmp.Width, 3)[:, :, ::-1]
    except Exception:
        return None


def nan_median3(z):
    """3x3 median that ignores missing pixels."""
    p = np.pad(z, 1, mode="constant", constant_values=np.nan)
    h, w = z.shape
    stack = np.stack([p[i:i + h, j:j + w] for i in range(3)
                      for j in range(3)])
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = np.nanmedian(stack, axis=0)
    return np.where(np.isnan(z), np.nan, m)


def edge_mask(z, rel=0.02, abs_mm=3.0):
    """Pixels next to a jump in depth: the 'flying' points a
    depth camera puts between a near and a far surface."""
    lim = np.maximum(abs_mm, rel * np.nan_to_num(z))
    bad = np.zeros(z.shape, bool)
    for dz in (z[1:, :] - z[:-1, :], z[:, 1:] - z[:, :-1]):
        j = np.abs(np.nan_to_num(dz, nan=0.0))
        if dz.shape[0] < z.shape[0]:
            bad[1:, :] |= j > lim[1:, :]
            bad[:-1, :] |= j > lim[:-1, :]
        else:
            bad[:, 1:] |= j > lim[:, 1:]
            bad[:, :-1] |= j > lim[:, :-1]
    return bad


def combine_depth(stack):
    """Median per pixel over the frames that saw it; pixels seen
    in fewer than half the frames are dropped."""
    a = np.stack(stack).astype(np.float32)
    a[a <= 0] = np.nan
    if a.shape[0] == 1:
        return a[0]
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        z = np.nanmedian(a, axis=0)
    seen = np.sum(~np.isnan(a), axis=0)
    z[seen < (a.shape[0] + 1) // 2] = np.nan
    return z


def detail_cloud(st, z, rgb):
    """Depth (mm, HxW) -> points in Rhino, colours from rgb."""
    s = st["settings"]
    P, colors = detail_points(st, z, rgb)
    if P.shape[0] == 0:
        return np.zeros((0, 3)), None
    return cam_to_rhino(P, s), colors


def cam_to_rhino(P, s):
    """camera (x right, y down, z fwd, mm) -> Rhino."""
    pts = np.empty_like(P)
    pts[:, 0] = P[:, 0]
    pts[:, 1] = P[:, 2]
    pts[:, 2] = -P[:, 1]
    pts *= s["scale"]
    m = s["matrix"]
    pts = pts @ m[:3, :3].T + m[:3, 3]
    return np.ascontiguousarray(pts)


def clean_depth(z, s):
    """Smoothing, edge cleanup and range on a depth image."""
    if s["smooth"]:
        z = nan_median3(z)
    if s["edges"]:
        z = np.where(edge_mask(z), np.nan, z)
    if s["near_mm"] > 0:
        z = np.where(z < s["near_mm"], np.nan, z)
    if s["far_mm"] > 0:
        z = np.where(z > s["far_mm"], np.nan, z)
    return z


def depth_grid(st, z, step=1):
    """Depth image -> HxWx3 camera points (mm), NaN = none."""
    g = st["geo"]
    h, w = z.shape
    fx, fy, cx, cy, dw, dh = g["d"]
    if dw and dw != w:            # intrinsics for another size
        k = float(w) / dw
        fx, fy, cx, cy = fx * k, fy * k, cx * k, cy * k
    vv, uu = np.mgrid[0:h:step, 0:w:step]
    zz = z[::step, ::step]
    return np.dstack([(uu - cx) / fx * zz, (vv - cy) / fy * zz, zz])


def detail_points(st, z, rgb):
    """Depth (mm, HxW) -> Nx3 camera points (mm) and colours."""
    s = st["settings"]
    g = st["geo"]
    z = clean_depth(z, s)
    h, w = z.shape
    fx, fy, cx, cy, dw, dh = g["d"]
    if dw and dw != w:            # intrinsics for another size
        k = float(w) / dw
        fx, fy, cx, cy = fx * k, fy * k, cx * k, cy * k
    step = s["step"]
    vv, uu = np.mgrid[0:h:step, 0:w:step]
    zz = z[::step, ::step]
    ok = np.isfinite(zz) & (zz > 0)
    zz, uu, vv = zz[ok], uu[ok], vv[ok]
    if zz.size == 0:
        return np.zeros((0, 3)), None
    X = (uu - cx) / fx * zz
    Y = (vv - cy) / fy * zz
    P = np.column_stack([X, Y, zz]).astype(np.float64)
    colors = None
    if s["rgb"] and rgb is not None:
        Pc = P @ g["R"].T + g["t"]
        fxc, fyc, cxc, cyc, cw, ch = g["c"]
        hh, ww = rgb.shape[:2]
        if cw and cw != ww:
            k = float(ww) / cw
            fxc, fyc, cxc, cyc = fxc * k, fyc * k, cxc * k, cyc * k
        zc = np.where(Pc[:, 2] > 1e-6, Pc[:, 2], 1e-6)
        u = np.clip(np.rint(fxc * Pc[:, 0] / zc + cxc), 0, ww - 1)
        v = np.clip(np.rint(fyc * Pc[:, 1] / zc + cyc), 0, hh - 1)
        colors = rgb[v.astype(np.int64), u.astype(np.int64)]
    return P, colors


def detail_step(st, frames):
    """One frame in detail mode. Live: a cloud per frame.
    Snapshot: collect 'frames' depth images, then one cloud."""
    s = st["settings"]
    d = frames.get_depth_frame()
    if d is None:
        return None
    z = depth_mm(st, d)
    if z is None:
        raise ValueError("depth frame has no raw pixels "
                         "(format {}); try quality 0".format(
                             d.get_format()))
    if s["rgb"]:
        st["last_rgb"] = color_rgb(frames.get_color_frame())
    if st["live"]:
        st["acc"] = []
        return detail_cloud(st, combine_depth([z]),
                            st.get("last_rgb"))
    st["acc"].append(z)
    if len(st["acc"]) < max(1, s["frames"]):
        return "more"
    acc, st["acc"] = st["acc"], []
    return detail_cloud(st, combine_depth(acc), st.get("last_rgb"))


# <<< core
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
        if st.get("settings") is None:
            continue
        try:
            t0 = st.get("t_start") or time.time()
            if st["quality"] >= 1:
                result = detail_step(st, frames)
                if isinstance(result, str):       # collecting
                    st["t_start"] = t0
                    continue
                st["t_start"] = None
            else:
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


def scale_text(st):
    unit = st.get("depth_unit") or st.get("unit")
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


def start(full_res, quality=1, want_mode=""):
    st = dict(open_camera(full_res, quality, want_mode))
    st.update({
        "acc": [],
        "last_rgb": None,
        "t_start": None,
        "want_mode": want_mode,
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


# >>> core2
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


# camera views: forward, up (top of the image); right = fwd x up
VIEWS = {1: ((0, 0, -1), (0, 1, 0)), 2: ((0, 0, 1), (0, 1, 0)),
         3: ((1, 0, 0), (0, 0, 1)), 4: ((-1, 0, 0), (0, 0, 1)),
         5: ((0, 1, 0), (0, 0, 1)), 6: ((0, -1, 0), (0, 0, 1))}


def orient_matrix(k, pos):
    """4x4 from the base frame (camera looking along +Y, Z up,
    see cam_to_rhino) to the chosen view at 'pos'."""
    f, u = VIEWS.get(k, VIEWS[1])
    f, u = np.array(f, float), np.array(u, float)
    r = np.cross(f, u)
    m = np.eye(4)
    m[:3, :3] = np.column_stack([r, f, u])
    m[:3, 3] = pos
    return m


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


# <<< core2
def open_or_reuse(st, full_res, quality, want_mode):
    """(Re)open the camera if needed, with fallback."""
    if st is not None:
        if (not st["running"] or st["full_res"] != full_res
                or st["quality"] != quality
                or st.get("want_mode", "") != want_mode):
            stop(st)
            st = None
    if st is None:
        try:
            st = start(full_res, quality, want_mode)
        except Exception as e:
            if quality >= 1:
                warn("Detail mode failed ({}). Using the fast "
                     "mode.".format(e))
                st = start(full_res, 0)
            elif not full_res:
                raise
            else:
                warn("Full resolution failed ({}). "
                     "Using default profiles.".format(e))
                st = start(False, 0)
        st["thread"].start()
        sc.sticky[KEY] = st
    return st


def take_snapshot(st):
    start_no = st["frame_no"]
    st["acc"] = []
    st["request"] = True
    n = st["settings"].get("frames", 1) if st["quality"] else 1
    t_end = time.time() + 5.0 + 0.4 * n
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
    lines = [
        "device:  {}".format(st["device"]),
        "depth:   {}".format(st["depth_res"]),
        "scale:   {}".format(scale_text(st)),
        "color:   {} {}".format(st["color_res"],
                                st.get("cformat", "")),
        "mode:    {}".format(mode),
        "points:  {:,}  (step {})".format(n, step),
        "timing:  {}".format(timing),
    ]
    if st["quality"] >= 1:
        s = st["settings"]
        lines.append("quality: detail, {} frame(s), edges {}, "
                     "smooth {}".format(
                         1 if live else s["frames"],
                         "removed" if s["edges"] else "kept",
                         s["smooth"]))
        if st.get("mode_name"):
            lines.append("depth mode: {} (modes: {})".format(
                st["mode_name"], ", ".join(st["modes"])))
        if st.get("unit"):
            lines.append("depth unit: {} mm".format(st["unit"]))
        if s["rgb"] and st.get("last_rgb") is None:
            lines.append("no colours: colour format {} not "
                         "readable here".format(st["cformat"]))
    else:
        lines.append("quality: fast (SDK point cloud)")
    return "\n".join(lines)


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
quality = min(1, max(0, get_opt("quality", 1, int)))
n_frames = min(60, max(1, get_opt("frames", 8, int)))
edges = bool(get_opt("edges", True, bool))
smooth = min(1, max(0, get_opt("smooth", 0, int)))
want_mode = str(globals().get("mode") or "").strip()
orient = get_opt("orientation", 1, int)
if orient not in VIEWS:
    warn("orientation: 1 to 6. Using 1 (down).")
    orient = 1
record = bool(get_opt("record", False, bool))
interval = max(0.0, get_opt("interval", 1.0, float))
count = max(1, get_opt("count", 10, int))
REC_KEY = KEY + "_rec"
rec = sc.sticky.get(REC_KEY)
pos = globals().get("position", None)
pos = (pos.X, pos.Y, pos.Z) if isinstance(pos, rg.Point3d) else \
    (0.0, 0.0, 0.0)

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
        st = open_or_reuse(st, full_res, quality, want_mode)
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
            "matrix": orient_matrix(orient, pos),
            "frames": n_frames,
            "edges": edges,
            "smooth": smooth,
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
        error("Camera driver could not be loaded: {}".format(e))
        info = ("The driver installs itself on the first run into "
                "~/.rhinocode/murmeli-site. Check the internet "
                "connection and run again.")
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
