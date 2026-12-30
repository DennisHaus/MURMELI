# r: numpy
# r: scipy
"""
ORBBEC ASTRA 2 RIG -> ONE POINT CLOUD FROM TWO OR MORE CAMERAS
Rhino 8 Grasshopper Script component (Python 3)

Two or more Orbbec Astra 2 cameras over one model, e.g. at
opposite corners looking down at 45 to 60 degrees. The cameras
take turns: while one scans, the lasers of the others are off,
so their dot patterns do not disturb each other. Each camera
scans in detail mode (high resolution depth mode, 0.1 mm depth
unit, several frames averaged, stray edge points removed); the
clouds are merged with the stored calibration.

CALIBRATION, once per rig (press 'calibrate'):
  with 'targets' > 0: put three to six balls of that diameter
  (e.g. 40 mm table tennis balls) on the table, at different
  distances from each other, a few raised on blocks. Every camera
  finds the balls; the balls give the transform, then the whole
  surface fine-tunes it (ICP).
  with 'targets' = 0: the model itself is used. The table plane
  levels each camera; the turn between the cameras is searched
  and fine-tuned on the model. Needs a model that is not
  symmetric and that both cameras see in large parts.
The result is kept in 'path' (a .json file) and loaded again
the next time.

-----------------------------------------------------------------
INPUTS (all Item Access)
  run        bool   Toggle: True = open the cameras
  capture    bool   Button: one merged scan
  calibrate  bool   Button: calibrate the rig
  targets    float  ball diameter in mm, 0 = use the model
                    (default 40)
  frames     int    frames averaged per camera (default 8)
  step       int    1 = every depth pixel (default)
  edges      bool   remove stray points at edges (default True)
  smooth     int    0 off (default), 1 = 3x3 median
  near       float  min. distance from a camera, model units
  far        float  max. distance from a camera, model units
  rgb        bool   colours (default True)
  cell       float  thin the merged cloud to one point per cell,
                    mm (0 = keep all, default)
  level      bool   table plane = XY plane (default True)
  plane      Plane  where the rig sits in Rhino (default World XY)
  path       str    calibration file (.json)
  serials    str    camera order by serial number, comma
                    separated (optional)
  mode       str    depth work mode by name (optional)

OUTPUTS
  cloud, clouds, cameras, targets_found, info
-----------------------------------------------------------------
"""

import os
import json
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
KEY = "orbbec_astra2_rig_" + str(COMP.InstanceGuid)
SETTLE = 6          # frames dropped after switching a laser


DESCRIPTIONS = {
    "run": (
        "True = open all connected Astra cameras.\n"
        "False = release them (e.g. for Astra 2 Scan)."),
    "capture": (
        "Connect a Button: the cameras scan one after the\n"
        "other and the clouds are merged."),
    "calibrate": (
        "Connect a Button: scan the calibration balls (or the\n"
        "model, with 'targets' 0) and work out where the\n"
        "cameras are relative to each other. Once per rig,\n"
        "again after a camera moved."),
    "targets": (
        "Diameter of the calibration balls in mm (default\n"
        "40, table tennis balls). Put 3 to 6 on the table,\n"
        "at different distances, some raised.\n"
        "0 = calibrate on the model itself."),
    "frames": (
        "Depth frames averaged per camera (median, default\n"
        "8). More = less noise."),
    "step": (
        "1 = every depth pixel (default), 2 = every 2nd..."),
    "edges": (
        "True = remove the stray points a depth camera puts\n"
        "between a near and a far surface (default)."),
    "smooth": "0 = off (default), 1 = 3x3 median of the depth.",
    "near": "Minimum distance from a camera, model units.",
    "far": (
        "Maximum distance from a camera, model units. Cuts\n"
        "away the floor and the room."),
    "rgb": "True = coloured points (default).",
    "cell": (
        "Thin the merged cloud: one averaged point per cell\n"
        "of this size in mm. 0 = keep all points (default).\n"
        "0.5 removes the double points where the cameras\n"
        "overlap."),
    "level": (
        "True = the table becomes the XY plane, Z up\n"
        "(default). False = the first camera's view."),
    "plane": (
        "Where the rig sits in Rhino (default World XY):\n"
        "origin in the middle of the model on the table,\n"
        "Y away from the first camera."),
    "path": (
        "Calibration file (.json). Default: next to the\n"
        "Grasshopper file, as <name>_astra_rig.json."),
    "serials": (
        "Camera order by serial number, comma separated\n"
        "(optional). The first camera is the reference.\n"
        "'info' lists the connected cameras."),
    "mode": (
        "Depth work mode by name (optional). Empty = the\n"
        "high resolution mode."),
    "cloud": "Merged point cloud in model units.",
    "clouds": (
        "One cloud per camera, aligned, to see what each\n"
        "camera covers."),
    "cameras": (
        "Camera positions as planes: origin at the camera,\n"
        "Z along the view."),
    "targets_found": (
        "Centres of the calibration balls each camera\n"
        "found (tree: one branch per camera)."),
    "info": "Cameras, calibration and timing.",
}


def set_descriptions():
    params = list(COMP.Params.Input) + list(COMP.Params.Output)
    for p in params:
        d = (DESCRIPTIONS.get(p.NickName.lower())
             or DESCRIPTIONS.get(p.Name.lower()))
        if d and p.Description != d:
            p.Description = d
    COMP.Message = "Astra 2 Rig"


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


# ======================================================== cameras

def list_cameras():
    """-> [(serial, device)] of all connected Orbbec cameras."""
    ensure_orbbec()
    from pyorbbecsdk import Context
    ctx = Context()
    dl = ctx.query_devices()
    out = []
    for i in range(dl.get_count()):
        try:
            sn = dl.get_device_serial_number_by_index(i)
        except Exception:
            sn = str(i)
        out.append((sn, dl.get_device_by_index(i)))
    return out


def order_cameras(found, want):
    if not want:
        return sorted(found, key=lambda t: t[0])
    order = [w.strip() for w in want.split(",") if w.strip()]
    by = dict(found)
    out = [(s, by[s]) for s in order if s in by]
    rest = sorted([t for t in found if t[0] not in order],
                  key=lambda t: t[0])
    return out + rest


def open_rig(want_serials, want_mode):
    found = order_cameras(list_cameras(), want_serials)
    if not found:
        raise ValueError("no Orbbec camera found")
    cams = []
    for sn, dev in found:
        st = dict(open_camera(True, 1, want_mode, dev))
        st["serial"] = sn
        cams.append(st)
    return cams


def stop(st):
    try:
        set_laser(st, True)
    except Exception:
        pass
    try:
        st["pipeline"].stop()
    except Exception:
        pass


def set_laser(st, on):
    from pyorbbecsdk import OBPropertyID
    dev = st["pipeline"].get_device()
    for pid, val in (("OB_PROP_LASER_CONTROL_INT", 1 if on else 0),
                     ("OB_PROP_LASER_BOOL", bool(on))):
        p = getattr(OBPropertyID, pid, None)
        if p is None:
            continue
        try:
            if isinstance(val, bool):
                dev.set_bool_property(p, val)
            else:
                dev.set_int_property(p, val)
            return True
        except Exception:
            continue
    return False


def scan_camera(cams, i, n):
    """Laser of camera i on, the others off; -> depth (mm) and
    colour image of camera i."""
    for k, c in enumerate(cams):
        set_laser(c, k == i)
    st = cams[i]
    pipe = st["pipeline"]
    for _ in range(SETTLE):
        try:
            pipe.wait_for_frames(1000)
        except Exception:
            pass
    zs, rgb, tries = [], None, 0
    while len(zs) < n and tries < 4 * n + 10:
        tries += 1
        try:
            fs = pipe.wait_for_frames(1000)
        except Exception:
            fs = None
        if fs is None:
            continue
        d = fs.get_depth_frame()
        if d is None:
            continue
        z = depth_mm(st, d)
        if z is None:
            raise ValueError("camera {} gives no raw depth".format(
                st["serial"]))
        zs.append(z)
        if st["settings"]["rgb"]:
            rgb = color_rgb(fs.get_color_frame()) if rgb is None \
                else rgb
    if not zs:
        raise ValueError("camera {} sent no frames".format(
            st["serial"]))
    return combine_depth(zs), rgb


def scan_all(cams, n):
    out = []
    for i in range(len(cams)):
        out.append(scan_camera(cams, i, n))
    for c in cams:
        set_laser(c, True)
    return out


# ==================================================== geometry

def grid_normals(G, r=2):
    """Normals of an organised HxWx3 point grid, towards the
    camera; NaN where undefined."""
    a = np.full(G.shape, np.nan)
    b = np.full(G.shape, np.nan)
    a[:, r:-r] = G[:, 2 * r:] - G[:, :-2 * r]
    b[r:-r, :] = G[2 * r:, :] - G[:-2 * r, :]
    n = np.cross(a, b)
    ln = np.linalg.norm(n, axis=2)
    with np.errstate(all="ignore"):
        n = n / ln[..., None]
    flip = np.sum(n * G, axis=2) > 0          # point away from cam
    n[flip] *= -1
    return n


def fit_sphere_fixed(P, c, r, it=8):
    """Least squares centre of a sphere with known radius."""
    for _ in range(it):
        d = P - c
        L = np.linalg.norm(d, axis=1)
        L[L < 1e-9] = 1e-9
        J = -d / L[:, None]
        res = L - r
        dc, *_ = np.linalg.lstsq(J, -res, rcond=None)
        c = c + dc
        if np.linalg.norm(dc) < 1e-4:
            break
    res = np.linalg.norm(P - c, axis=1) - r
    return c, float(np.sqrt(np.mean(res ** 2)))


def find_spheres(G, r, max_n=8):
    """Ball centres (camera coordinates, mm) by voting: every
    surface point votes for the centre one radius behind it."""
    N = grid_normals(G)
    P = G.reshape(-1, 3)
    n = N.reshape(-1, 3)
    ok = np.all(np.isfinite(P), axis=1) & np.all(np.isfinite(n),
                                                  axis=1)
    P, n = P[ok], n[ok]
    if P.shape[0] < 100:
        return np.zeros((0, 3))
    C = P - r * n
    cell = r / 4.0
    key = np.floor(C / cell).astype(np.int64)
    uk, inv, cnt = np.unique(key, axis=0, return_inverse=True,
                             return_counts=True)
    inv = inv.ravel()
    base = max(20.0, 8.0 * float(np.median(cnt)))
    order = np.argsort(-cnt)
    found = []
    for k in order[:400]:
        if cnt[k] < base or len(found) >= max_n:
            break
        c0 = C[inv == k].mean(axis=0)
        if any(np.linalg.norm(c0 - f) < 1.5 * r for f, _ in found):
            continue
        c, ok_ = c0, False
        for tol_ in (0.35, 0.15, 0.08):
            near = np.abs(np.linalg.norm(P - c, axis=1) - r)
            sel = P[near < tol_ * r]
            if sel.shape[0] < 60:
                break
            c, rms = fit_sphere_fixed(sel, c, r)
            ok_ = True
        if not ok_ or sel.shape[0] < 60:
            continue
        # the cap facing the camera must be covered: points on
        # the sphere spread over at least a third of its radius
        spread = np.linalg.norm(sel - sel.mean(axis=0), axis=1)
        if rms < 0.05 * r and spread.mean() > 0.3 * r:
            found.append((c, int(sel.shape[0])))
    return np.array([c for c, _ in found]).reshape(-1, 3)


def kabsch(A, B):
    """R, t with R @ b + t ~ a for matched rows."""
    ca, cb = A.mean(axis=0), B.mean(axis=0)
    H = (B - cb).T @ (A - ca)
    U, S, Vt = np.linalg.svd(H)
    D = np.eye(3)
    D[2, 2] = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ D @ U.T
    return R, ca - R @ cb


def best_pairs(A, B):
    """Balls of two cameras paired by their distances."""
    import itertools
    m = min(len(A), len(B))
    best = None
    for ia in itertools.combinations(range(len(A)), m):
        for ib in itertools.permutations(range(len(B)), m):
            a, b = A[list(ia)], B[list(ib)]
            da = np.linalg.norm(a[:, None] - a[None], axis=2)
            db = np.linalg.norm(b[:, None] - b[None], axis=2)
            e = float(np.abs(da - db).max())
            if best is None or e < best[0]:
                best = (e, a, b)
    return best


def match_targets(A, B):
    """Pair the balls two cameras found (by their distances to
    each other) -> 4x4 B->A, rms, pairs."""
    m = min(len(A), len(B))
    if m < 3:
        return None, None, 0
    e, a, b = best_pairs(A, B)
    R, t = kabsch(a, b)
    rms = float(np.sqrt(np.mean(np.sum(
        (b @ R.T + t - a) ** 2, axis=1))))
    T = np.eye(4)
    T[:3, :3], T[:3, 3] = R, t
    return T, rms, m


# >>> core3
def apply(T, P):
    return P @ T[:3, :3].T + T[:3, 3]


def icp(A, nA, B, T, dists=(8.0, 4.0, 2.0, 1.0), it=6):
    """Point-to-plane ICP: refine T (B -> A)."""
    try:
        from scipy.spatial import cKDTree
    except Exception:
        return T, None, 0.0
    tree = cKDTree(A)
    rms, frac = None, 0.0
    for dmax in dists:
        for _ in range(it):
            Bt = apply(T, B)
            d, j = tree.query(Bt, distance_upper_bound=dmax)
            ok = np.isfinite(d)
            if ok.sum() < 50:
                break
            p, q, n = Bt[ok], A[j[ok]], nA[j[ok]]
            r_ = np.sum((p - q) * n, axis=1)
            Jm = np.hstack([np.cross(p, n), n])
            x, *_ = np.linalg.lstsq(Jm, -r_, rcond=None)
            a_, b_, c_ = x[:3]
            Rx = np.array([[1, -c_, b_], [c_, 1, -a_], [-b_, a_, 1]])
            U, _, Vt = np.linalg.svd(Rx)
            dT = np.eye(4)
            dT[:3, :3] = U @ Vt
            dT[:3, 3] = x[3:]
            T = dT @ T
            rms = float(np.sqrt(np.mean(r_ ** 2)))
            frac = float(ok.mean())
            if np.linalg.norm(x) < 1e-6:
                break
    return T, rms, frac


def icp_level(A, nA, B, T, dists=(30.0, 15.0, 8.0, 4.0, 2.0),
              it=8):
    """ICP for two levelled clouds: only the turn about Z and
    the shift are free (the tilt is fixed by the table)."""
    try:
        from scipy.spatial import cKDTree
    except Exception:
        return T, None, 0.0
    tree = cKDTree(A)
    rms, frac = None, 0.0
    for dmax in dists:
        for _ in range(it):
            Bt = apply(T, B)
            d, j = tree.query(Bt, distance_upper_bound=dmax)
            ok = np.isfinite(d)
            if ok.sum() < 50:
                break
            p, q, n = Bt[ok], A[j[ok]], nA[j[ok]]
            r_ = np.sum((p - q) * n, axis=1)
            Jm = np.column_stack([n[:, 1] * p[:, 0]
                                  - n[:, 0] * p[:, 1],
                                  n[:, 0], n[:, 1], n[:, 2]])
            x, *_ = np.linalg.lstsq(Jm, -r_, rcond=None)
            c_, s_ = np.cos(x[0]), np.sin(x[0])
            dT = np.eye(4)
            dT[:2, :2] = [[c_, -s_], [s_, c_]]
            dT[:3, 3] = x[1:]
            T = dT @ T
            rms = float(np.sqrt(np.mean(r_ ** 2)))
            frac = float(ok.mean())
            if np.linalg.norm(x) < 1e-7:
                break
    return T, rms, frac


def fit_plane(P, tol=2.0, it=300, seed=1):
    """Dominant plane (RANSAC): -> point, unit normal, inliers."""
    rng = np.random.default_rng(seed)
    S = P[rng.choice(P.shape[0], min(20000, P.shape[0]),
                     replace=False)]
    best = None
    for _ in range(it):
        a, b, c = S[rng.choice(S.shape[0], 3, replace=False)]
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            continue
        n /= ln
        k = int(np.sum(np.abs((S - a) @ n) < tol))
        if best is None or k > best[0]:
            best = (k, a, n)
    _, a, n = best
    inl = np.abs((P - a) @ n) < tol
    Q = P[inl]
    c = Q.mean(axis=0)
    _, _, Vt = np.linalg.svd(Q - c, full_matrices=False)
    n = Vt[2]
    if n @ (-c) < 0:              # towards the camera
        n = -n
    return c, n, inl


def level_frame(P0, up_hint=None):
    """Rig frame from the first camera's cloud: table = XY,
    Z up, Y away from the camera, origin under the model."""
    c, n, inl = fit_plane(P0)
    z = n
    fwd = np.array([0.0, 0.0, 1.0]) - z * z[2]   # view on table
    if np.linalg.norm(fwd) < 1e-6:
        fwd = np.array([0.0, 1.0, 0.0]) - z * z[1]
    y = fwd / np.linalg.norm(fwd)
    x = np.cross(y, z)
    above = (P0 - c) @ z > 3.0
    org = P0[above].mean(axis=0) if above.sum() > 200 else \
        P0[inl].mean(axis=0)
    org = org - ((org - c) @ z) * z
    T = np.eye(4)
    T[:3, :3] = np.vstack([x, y, z])
    T[:3, 3] = -T[:3, :3] @ org
    return T                       # camera 0 -> rig


def markerless(P0, n0, P1):
    """Camera 1 -> camera 0 without targets: both levelled on
    the table, the turn searched, then ICP on the model."""
    c0, z0, _ = fit_plane(P0)
    c1, z1, _ = fit_plane(P1)
    L0 = level_frame(P0)
    L1 = level_frame(P1)
    A = apply(L0, P0)
    NA = n0 @ L0[:3, :3].T
    B = apply(L1, P1)
    ma, mb = A[:, 2] > 3.0, B[:, 2] > 3.0
    if ma.sum() < 200 or mb.sum() < 200:
        ma[:], mb[:] = True, True
    a_, na_, b_ = A[ma], NA[ma], B[mb]
    rng = np.random.default_rng(2)
    ia = rng.choice(len(a_), min(20000, len(a_)), replace=False)
    sa, nA = a_[ia], na_[ia]
    sb = b_[rng.choice(len(b_), min(4000, len(b_)), replace=False)]
    ca, cb = sa.mean(axis=0), sb.mean(axis=0)
    best = None
    for deg in range(0, 360, 10):
        t = np.radians(deg)
        R = np.array([[np.cos(t), -np.sin(t), 0],
                      [np.sin(t), np.cos(t), 0], [0, 0, 1]])
        T = np.eye(4)
        T[:3, :3] = R
        T[:3, 3] = ca - R @ cb
        T2, rms, frac = icp_level(sa, nA, sb, T)
        if rms is None:
            continue
        score = frac / (1.0 + rms)
        if best is None or score > best[0]:
            best = (score, T2)
    if best is None:
        return None
    # rig-level B->A, back to camera frames: inv(L0) T L1
    return np.linalg.inv(L0) @ best[1] @ L1


# <<< core3
def voxel_thin(P, C, cell):
    if cell <= 0 or P.shape[0] == 0:
        return P, C
    k = np.floor(P / cell).astype(np.int64)
    _, inv, cnt = np.unique(k, axis=0, return_inverse=True,
                            return_counts=True)
    inv = inv.ravel()
    Q = np.zeros((len(cnt), 3))
    np.add.at(Q, inv, P)
    Q /= cnt[:, None]
    if C is None:
        return Q, None
    D = np.zeros((len(cnt), 3))
    np.add.at(D, inv, C.astype(np.float64))
    return Q, np.clip(D / cnt[:, None], 0, 255).astype(np.uint8)


# ================================================= calibration

def calibrate_rig(cams, scans, diameter, log):
    """-> list of 4x4 camera -> camera 0 (mm), sphere centres."""
    grids, clouds, normals, spheres = [], [], [], []
    for st, (z, rgb) in zip(cams, scans):
        zc = clean_depth(z, st["settings"])
        G = depth_grid(st, zc, 2)
        grids.append(G)
        P = G.reshape(-1, 3)
        N = grid_normals(G).reshape(-1, 3)
        ok = np.all(np.isfinite(P), axis=1) & \
            np.all(np.isfinite(N), axis=1)
        clouds.append(P[ok])
        normals.append(N[ok])
        spheres.append(
            find_spheres(depth_grid(st, zc, 1), diameter / 2.0)
            if diameter > 0 else np.zeros((0, 3)))
    # surfaces for the fine fit without the table: on a plane
    # the clouds could slide against each other
    model = []
    for P, N in zip(clouds, normals):
        try:
            _, _, inl = fit_plane(P)
            keep = ~inl
            if keep.sum() < 2000:
                keep = np.ones(len(P), bool)
        except Exception:
            keep = np.ones(len(P), bool)
        model.append((P[keep], N[keep]))
    Ts = [np.eye(4)]
    for i in range(1, len(cams)):
        T, how, ball_rms = None, "", None
        if diameter > 0:
            T, rms, m = match_targets(spheres[0], spheres[i])
            if T is not None and rms < 3.0:
                how = "{} balls, {:.2f} mm".format(m, rms)
                ball_rms = rms
            else:
                T = None
                log.append("camera {}: balls not matched ({} and "
                           "{} found)".format(i + 1, len(spheres[0]),
                                              len(spheres[i])))
        if T is None:
            T = markerless(clouds[0], normals[0], clouds[i])
            how = "model"
        if T is None:
            raise ValueError("calibration failed for camera "
                             "{}".format(i + 1))
        rng = np.random.default_rng(3)
        B = model[i][0]
        B = B[rng.choice(len(B), min(40000, len(B)), replace=False)]
        T2, rms, frac = icp(model[0][0], model[0][1], B, T,
                            dists=(4.0, 2.0, 1.0))
        if ball_rms is not None and rms is not None:
            # keep the fine fit only if the balls still agree
            _, a_, b_ = best_pairs(spheres[0], spheres[i])
            after = float(np.sqrt(np.mean(np.sum(
                (apply(T2, b_) - a_) ** 2, axis=1))))
            if after <= max(0.3, 1.5 * ball_rms):
                T = T2
            else:
                rms = None          # balls are more precise here
        elif rms is not None:
            T = T2
        log.append("camera {} -> 1: {}{}".format(
            i + 1, how,
            "; surface fit {:.2f} mm on {:.0%} of the model".format(
                rms, frac) if rms is not None else ""))
        Ts.append(T)
    return Ts, spheres, clouds[0]


def default_path():
    try:
        doc = COMP.OnPingDocument()
        fp = doc.FilePath
        if fp:
            return os.path.splitext(fp)[0] + "_astra_rig.json"
    except Exception:
        pass
    return ""


def save_calib(path, cal):
    if not path:
        return False
    data = dict(cal)
    data["T"] = [np.asarray(t).tolist() for t in cal["T"]]
    data["rig"] = np.asarray(cal["rig"]).tolist()
    with open(path, "w") as f:
        json.dump(data, f, indent=1)
    return True


def load_calib(path):
    if not path or not os.path.isfile(path):
        return None
    with open(path) as f:
        d = json.load(f)
    d["T"] = [np.array(t) for t in d["T"]]
    d["rig"] = np.array(d["rig"])
    return d


# ======================================================== merge

def merged(cams, scans, cal, s):
    """-> merged points (Rhino), colours, per-camera clouds."""
    serial_T = dict(zip(cal["serials"], cal["T"]))
    parts = []
    for st, (z, rgb) in zip(cams, scans):
        T = serial_T.get(st["serial"])
        if T is None:
            warn("camera {} is not calibrated".format(st["serial"]))
            continue
        P, C = detail_points(st, z, rgb)
        if P.shape[0] == 0:
            continue
        W = apply(cal["rig"] @ T, P)
        parts.append((W, C))
    return parts


def rig_to_rhino(W, s):
    pts = W * s["scale"]
    m = s["matrix"]
    return np.ascontiguousarray(pts @ m[:3, :3].T + m[:3, 3])


def camera_planes(cal, s):
    out = []
    for T in cal["T"]:
        M = cal["rig"] @ T
        o = rig_to_rhino(M[:3, 3][None], s)[0]
        R = s["matrix"][:3, :3] @ M[:3, :3]
        # x right, y down in the image -> plane Z = view
        out.append(rg.Plane(rg.Point3d(*o), rg.Vector3d(*R[:, 0]),
                            rg.Vector3d(*R[:, 1])))
    return out


# ========================================================= main

try:
    set_descriptions()
except Exception:
    pass

run = bool(get_opt("run", False, bool))
capture = bool(get_opt("capture", False, bool))
calibrate = bool(get_opt("calibrate", False, bool))
diameter = max(0.0, get_opt("targets", 40.0, float))
n_frames = min(60, max(1, get_opt("frames", 8, int)))
step = max(1, get_opt("step", 1, int))
edges = bool(get_opt("edges", True, bool))
smooth = min(1, max(0, get_opt("smooth", 0, int)))
near = max(0.0, get_opt("near", 0.0, float))
far = max(0.0, get_opt("far", 0.0, float))
use_rgb = bool(get_opt("rgb", True, bool))
cell = max(0.0, get_opt("cell", 0.0, float))
do_level = bool(get_opt("level", True, bool))
want_serials = str(globals().get("serials") or "").strip()
want_mode = str(globals().get("mode") or "").strip()
cal_path = str(globals().get("path") or "").strip() or \
    default_path()
pl = globals().get("plane", None)
if not isinstance(pl, rg.Plane) or not pl.IsValid:
    pl = rg.Plane.WorldXY

cloud = clouds = cameras = targets_found = None
info = ""
st = sc.sticky.get(KEY)

if not run:
    if st is not None:
        for c in st["cams"]:
            stop(c)
        sc.sticky.pop(KEY, None)
    info = "Cameras off. Set 'run' to True."
else:
    log = []
    try:
        if st is None or st.get("mode") != want_mode or \
                st.get("want") != want_serials:
            if st is not None:
                for c in st["cams"]:
                    stop(c)
            st = {"cams": open_rig(want_serials, want_mode),
                  "mode": want_mode, "want": want_serials,
                  "cal": None, "last": None, "prev": (False, False)}
            sc.sticky[KEY] = st
        cams = st["cams"]
        scale = model_scale()
        s = {"step": step, "rgb": use_rgb, "scale": scale,
             "near_mm": near / scale if near > 0 else 0.0,
             "far_mm": far / scale if far > 0 else 0.0,
             "matrix": plane_matrix(pl), "frames": n_frames,
             "edges": edges, "smooth": smooth}
        for c in cams:
            c["settings"] = s
        if st["cal"] is None:
            st["cal"] = load_calib(cal_path)
            if st["cal"] is not None:
                log.append("calibration loaded: " + cal_path)
        pc, pk = st["prev"]
        t0 = time.time()
        if calibrate and not pk:
            if len(cams) < 2:
                warn("Only one camera found: nothing to calibrate.")
            else:
                scans = scan_all(cams, n_frames)
                Ts, sph, P0 = calibrate_rig(cams, scans, diameter,
                                            log)
                rig = level_frame(P0) if do_level else np.array(
                    [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0],
                     [0, 0, 0, 1]], float)
                st["cal"] = {"serials": [c["serial"] for c in cams],
                             "T": Ts, "rig": rig,
                             "targets": diameter,
                             "date": time.strftime("%Y-%m-%d %H:%M")}
                st["spheres"] = sph
                st["last"] = scans
                try:
                    if save_calib(cal_path, st["cal"]):
                        log.append("saved: " + cal_path)
                    else:
                        warn("Calibration kept until Rhino closes. "
                             "Save the Grasshopper file or give "
                             "'path' to keep it.")
                except Exception as e:
                    warn("Calibration not saved: {}".format(e))
        elif capture and not pc:
            if st["cal"] is None and len(cams) > 1:
                warn("Not calibrated yet: press 'calibrate' first.")
            else:
                st["last"] = scan_all(cams, n_frames)
        st["prev"] = (capture, calibrate)
        st["ms"] = (time.time() - t0) * 1000.0 if \
            (capture or calibrate) else st.get("ms", 0.0)

        cal = st["cal"]
        if cal is None and len(cams) == 1:
            cal = {"serials": [cams[0]["serial"]], "T": [np.eye(4)],
                   "rig": np.array([[1, 0, 0, 0], [0, 0, 1, 0],
                                    [0, -1, 0, 0], [0, 0, 0, 1]],
                                   float)}
        if st["last"] is not None and cal is not None:
            parts = merged(cams, st["last"], cal, s)
            if parts:
                W = np.vstack([p for p, _ in parts])
                C = None
                if use_rgb and all(c is not None for _, c in parts):
                    C = np.vstack([c for _, c in parts])
                W2, C2 = voxel_thin(W, C, cell)
                cloud = gh.Kernel.Types.GH_PointCloud(
                    to_cloud(rig_to_rhino(W2, s), C2))
                clouds = [gh.Kernel.Types.GH_PointCloud(
                    to_cloud(rig_to_rhino(p, s), c))
                    for p, c in parts]
            cameras = camera_planes(cal, s)
            sph = st.get("spheres")
            if sph is not None:
                tf = []
                for T, cs in zip(cal["T"], sph):
                    if len(cs):
                        q = rig_to_rhino(
                            apply(cal["rig"] @ T, cs), s)
                        tf.append([rg.Point3d(*p) for p in q])
                    else:
                        tf.append([])
                tree = gh.DataTree[object]()
                for i, br in enumerate(tf):
                    tree.AddRange(br, gh.Kernel.Data.GH_Path(i))
                targets_found = tree
        lines = ["cameras: " + ", ".join(
            "{} ({})".format(c["serial"], c["depth_res"])
            for c in cams)]
        if cal is not None and len(cams) > 1:
            lines.append("calibrated: {} ({})".format(
                cal.get("date", "-"),
                "balls {} mm".format(cal.get("targets"))
                if cal.get("targets") else "on the model"))
        if cloud is not None:
            lines.append("points: {:,}".format(
                cloud.Value.Count))
        lines.append("last scan: {:.1f} s".format(
            st.get("ms", 0.0) / 1000.0))
        info = "\n".join(lines + log)
    except ImportError as e:
        error("pyorbbecsdk2 or scipy missing: {}".format(e))
    except Exception as e:
        error("Rig: {}".format(e))
        info = str(e)
