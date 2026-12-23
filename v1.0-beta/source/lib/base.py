
import math
import time
import ctypes
import heapq
import os

import System
from System.Runtime.InteropServices import GCHandle
from System.Runtime.InteropServices import GCHandleType
from System.Collections.Generic import IEnumerable
import System.Drawing as sd
import Rhino
import Rhino.Geometry as rg
import Grasshopper as gh

import numpy as np
from scipy import ndimage

LEVEL = gh.Kernel.GH_RuntimeMessageLevel
COMP = ghenv.Component
T0 = time.time()
OUTPUT_NAMES = ["info"]
COMMON_DESCRIPTIONS = {}

# ======================================================= messages

def warn(msg):
    COMP.AddRuntimeMessage(LEVEL.Warning, msg)


def error(msg):
    COMP.AddRuntimeMessage(LEVEL.Error, msg)


def remark(msg):
    COMP.AddRuntimeMessage(LEVEL.Remark, msg)


PROG = {"used": False, "keep": False, "t": 0.0, "meter": None,
        "summary": None, "t0": time.time()}


def show_progress(frac, text="", keep=False):
    """Progress bar in the message line under the component,
    e.g. '\u25a0\u25a0\u25a0\u25a1... 30 %  routing'. Long loops may
    call it often: the canvas is redrawn at most 3 x a second.
    keep = True: the bar stays after the solution (background
    jobs); otherwise it is cleared at the end."""
    PROG["used"] = True
    PROG["keep"] = keep
    try:
        f = min(max(float(frac), 0.0), 1.0)
        k = int(round(f * 10))
        COMP.Message = (u"\u25a0" * k + u"\u25a1" * (10 - k)
                        + u" {:.0f} %".format(100 * f)
                        + (u"  " + text if text else u""))
    except Exception:
        pass
    now = time.time()
    if keep or now - PROG["t"] > 0.33:
        PROG["t"] = now
        repaint()
    if not keep:
        # Grasshopper does not redraw the canvas while it solves:
        # the meter in Rhino's status bar does
        status_meter(frac, text)


def status_meter(frac, text):
    try:
        import Rhino.UI
        lab = u"MURMELI " + (COMP.NickName or u"") + (
            u": " + text if text else u"")
        if PROG.get("meter") != lab:
            if PROG.get("meter"):
                Rhino.UI.StatusBar.HideProgressMeter()
            Rhino.UI.StatusBar.ShowProgressMeter(0, 1000, lab, True,
                                                 True)
            PROG["meter"] = lab
        Rhino.UI.StatusBar.UpdateProgressMeter(
            int(1000 * min(max(float(frac), 0.0), 1.0)), True)
    except Exception:
        pass


def status_meter_off():
    if PROG.get("meter"):
        try:
            import Rhino.UI
            Rhino.UI.StatusBar.HideProgressMeter()
        except Exception:
            pass
        PROG["meter"] = None


def stage(i, n, text="", frac=0.0):
    """Step i of n (0-based) of a long job, with the share of
    that step that is done."""
    show_progress((i + min(max(frac, 0.0), 1.0)) / float(max(n, 1)),
                  text)


def show_message(text=""):
    PROG["keep"] = True
    try:
        COMP.Message = text
    except Exception:
        pass


def summary(text):
    """Short result shown under the component when it is done,
    e.g. '1,234 lines' (after a progress bar)."""
    PROG["summary"] = text


def repaint():
    """Redraw the canvas now (also during a long solution)."""
    try:
        import Grasshopper
        cv = Grasshopper.Instances.ActiveCanvas
        if cv is not None:
            cv.Refresh()
    except Exception:
        pass


def set_descriptions(label, own):
    d_all = dict(COMMON_DESCRIPTIONS)
    d_all.update(own)
    params = list(COMP.Params.Input) + list(COMP.Params.Output)
    for p in params:
        key = p.NickName.lower()
        d = d_all.get(key) or d_all.get(p.Name.lower())
        if d and p.Description != d:
            p.Description = d
    COMP.Message = label


def get_opt(name, default, cast):
    v = globals().get(name, None)
    if isinstance(v, (list, tuple)):
        v = v[0] if v else None
    if v is None:
        return default
    if cast is bool and isinstance(v, str):
        # text from a Panel: 'False' must not count as True
        return v.strip().lower() in ("true", "1", "yes", "on")
    try:
        return cast(v)
    except Exception:
        return default


def get_list(name):
    v = globals().get(name, None)
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        return [x for x in v if x is not None]
    try:
        return [x for x in v if x is not None]
    except TypeError:
        return [v]


def doc():
    return Rhino.RhinoDoc.ActiveDoc


def m_per_unit():
    d = doc()
    if d is None:
        return 1.0
    return Rhino.RhinoMath.UnitScale(
        d.ModelUnitSystem, Rhino.UnitSystem.Meters)


def tol():
    d = doc()
    return d.ModelAbsoluteTolerance if d else 0.001


# ================================================ .NET <-> numpy

def pts_to_np(arr):
    """Point3d[] -> (n, 3) float64 in one memory copy."""
    n = len(arr)
    out = np.empty((n, 3), dtype=np.float64)
    if n == 0:
        return out
    h = GCHandle.Alloc(arr, GCHandleType.Pinned)
    try:
        src = h.AddrOfPinnedObject().ToInt64()
        ctypes.memmove(out.ctypes.data, src, out.nbytes)
    finally:
        h.Free()
    return out


def np_to_net(a, net_type):
    a = np.ascontiguousarray(a)
    n = a.shape[0]
    out = System.Array.CreateInstance(net_type, n)
    if n == 0:
        return out
    h = GCHandle.Alloc(out, GCHandleType.Pinned)
    try:
        dst = h.AddrOfPinnedObject().ToInt64()
        ctypes.memmove(dst, a.ctypes.data, a.nbytes)
    finally:
        h.Free()
    return out


def subset_colors(colors, idx):
    """Colour subset; copies contiguous runs in one go."""
    idx = np.asarray(idx, dtype=np.int64)
    out = System.Array.CreateInstance(sd.Color, int(idx.size))
    if idx.size == 0:
        return out
    cut = np.flatnonzero(np.diff(idx) != 1) + 1
    starts = np.concatenate([[0], cut])
    ends = np.concatenate([cut, [idx.size]])
    for a, b in zip(starts.tolist(), ends.tolist()):
        System.Array.Copy(colors, int(idx[a]), out, int(a),
                          int(b - a))
    return out


def make_cloud(xyz, colors=None, idx=None):
    """numpy points (+ .NET colours, optional subset) -> cloud."""
    pc = rg.PointCloud()
    pa = np_to_net(np.asarray(xyz, dtype=np.float64), rg.Point3d)
    if colors is None or len(colors) == 0:
        pc.AddRange(pa)
        return pc
    ca = colors if idx is None else subset_colors(colors, idx)
    try:
        add = pc.AddRange.Overloads[
            IEnumerable[rg.Point3d], IEnumerable[sd.Color]]
        add(pa, ca)
    except Exception:
        pc = rg.PointCloud()
        for i in range(len(pa)):
            pc.Add(pa[i], ca[i])
    return pc


def build_mesh(verts, faces, argb=None):
    """verts (n, 3), faces (k, 4) int (triangle: d = c)."""
    m = rg.Mesh()
    m.Vertices.UseDoublePrecisionVertices = True
    pa = np_to_net(np.asarray(verts, np.float64), rg.Point3d)
    fa = np_to_net(np.asarray(faces, np.int32).reshape(-1, 4),
                   rg.MeshFace)
    try:
        add = m.Vertices.AddVertices.Overloads[
            IEnumerable[rg.Point3d]]
        add(pa)
    except Exception:
        for p in pa:
            m.Vertices.Add(p)
    try:
        m.Faces.AddFaces(fa)
    except Exception:
        for f in fa:
            m.Faces.AddFace(f)
    if argb is not None and len(argb) == len(verts):
        a = np.asarray(argb).astype(np.int64) & 0xFFFFFFFF
        a = a.astype(np.uint32).view(np.int32)
        cols = [sd.Color.FromArgb(int(v)) for v in a.tolist()]
        m.VertexColors.SetColors(System.Array[sd.Color](cols))
    m.Normals.ComputeNormals()
    return m


# ============================================== reading geometry

def find_param(name):
    for p in COMP.Params.Input:
        if p.NickName.lower() == name or p.Name.lower() == name:
            return p
    return None


def raw_items(name):
    """Values on an input wire, unwrapped from Grasshopper goo."""
    p = find_param(name)
    out = []
    if p is not None:
        for goo in p.VolatileData.AllData(True):
            if goo is None:
                continue
            val = None
            for get in (lambda: goo.Value,
                        lambda: goo.ScriptVariable()):
                try:
                    val = get()
                    break
                except Exception:
                    continue
            out.append(val if val is not None else goo)
    if not out:
        out = get_list(name)
    return out


def resolve(g):
    """GUIDs, document objects and blocks -> geometry list."""
    d = doc()
    if g is None:
        return []
    if isinstance(g, (list, tuple)):
        res = []
        for x in g:
            res += resolve(x)
        return res
    if isinstance(g, Rhino.DocObjects.RhinoObject):
        return resolve(g.Geometry)
    if isinstance(g, System.Guid):
        obj = d.Objects.FindId(g) if d else None
        return resolve(obj.Geometry) if obj else []
    if isinstance(g, rg.InstanceReferenceGeometry):
        idef = d.InstanceDefinitions.FindId(g.ParentIdefId) \
            if d else None
        if idef is None:
            return []
        res = []
        for o in idef.GetObjects():
            for x in resolve(o.Geometry):
                x = x.Duplicate() if hasattr(x, "Duplicate") else x
                if hasattr(x, "Transform"):
                    x.Transform(g.Xform)
                res.append(x)
        return res
    return [g]


def to_meshes(g, fine=True):
    if isinstance(g, rg.Mesh):
        return [g.DuplicateMesh()]
    mp = rg.MeshingParameters.QualityRenderMesh if fine \
        else rg.MeshingParameters.Default
    if isinstance(g, rg.Extrusion):
        g = g.ToBrep()
    if isinstance(g, rg.Surface):
        g = rg.Brep.CreateFromSurface(g)
    if isinstance(g, rg.SubD):
        m = rg.Mesh.CreateFromSubD(g, 3)
        return [m] if m else []
    if isinstance(g, rg.Brep):
        parts = rg.Mesh.CreateFromBrep(g, mp)
        return list(parts) if parts else []
    return []


def usable(m):
    """A mesh with faces, repaired where Rhino calls it invalid
    (degenerate faces from analysis meshes are common)."""
    if m is None:
        return False
    try:
        if m.IsValid:
            return True
        m.Faces.CullDegenerateFaces()
        m.Vertices.CullUnused()
        m.Normals.ComputeNormals()
        return m.Faces.Count > 0
    except Exception:
        return False


def overlap(a, b):
    """Shared XY area of two boxes over the larger box."""
    w = min(a.Max.X, b.Max.X) - max(a.Min.X, b.Min.X)
    h = min(a.Max.Y, b.Max.Y) - max(a.Min.Y, b.Min.Y)
    if w <= 0 or h <= 0:
        return 0.0
    aa = (a.Max.X - a.Min.X) * (a.Max.Y - a.Min.Y)
    ab = (b.Max.X - b.Min.X) * (b.Max.Y - b.Min.Y)
    return w * h / max(aa, ab, 1e-12)


def split_states(items):
    """Several meshes of the same site are states (Wetness,
    Erosion or Flood 'states', design variants); tiles side by
    side, or a terrain with buildings, are one terrain.
    -> list of item lists, one per state."""
    kinds = (rg.Mesh, rg.Brep, rg.Surface, rg.Extrusion, rg.SubD)
    if len(items) < 2 or not all(isinstance(g, kinds)
                                 for g in items):
        return [items]
    bbs = [g.GetBoundingBox(True) for g in items]
    if all(overlap(bbs[0], b) > 0.8 for b in bbs[1:]):
        return [[g] for g in items]
    return [items]


def one_state(items, name="terrain"):
    """For tools that read one terrain: of several states the
    last is used (graft the wire for one result per state)."""
    groups = split_states(items)
    if len(groups) > 1:
        warn("'{}' holds {} states of the same site: the last "
             "is used. Graft the wire for one result per state."
             .format(name, len(groups)))
    return groups[-1]


def parse_times(vals, n):
    """Times of n states from numbers or dates (2026-03-01,
    2026-03, 2026). -> (times, date0 or None). Falls back to
    0, 1, 2 ... when they do not fit."""
    import datetime
    nums, days, d0 = [], [], None
    for v in vals:
        try:
            nums.append(float(v))
            continue
        except Exception:
            nums.append(None)
        s = str(v).strip()[:10]
        d = None
        for fmt in ("%Y-%m-%d", "%Y-%m", "%d.%m.%Y", "%Y"):
            try:
                d = datetime.datetime.strptime(s, fmt).date()
                break
            except Exception:
                continue
        days.append(d)
    if len(nums) == n and all(x is not None for x in nums):
        return nums, None
    if len(days) == n and all(d is not None for d in days):
        d0 = min(days)
        return [float((d - d0).days) for d in days], \
            d0.isoformat()
    if vals:
        warn("'times' does not match the states; 0, 1, 2 ... "
             "is used.")
    return [float(k) for k in range(n)], None


def join_meshes(ms):
    m = rg.Mesh()
    m.Vertices.UseDoublePrecisionVertices = True
    for x in ms:
        m.Append(x)
    return m


def load_mesh(name, fine=True):
    ms = []
    for g in resolve(raw_items(name)):
        ms += to_meshes(g, fine)
    ms = [m for m in ms if usable(m)]
    return join_meshes(ms) if ms else None


def to_point(g):
    if isinstance(g, rg.Point3d):
        return g
    if isinstance(g, rg.Point):
        return g.Location
    if isinstance(g, rg.Point3f):
        return rg.Point3d(g.X, g.Y, g.Z)
    return None


def load_points(name):
    pts = []
    for g in resolve(raw_items(name)):
        p = to_point(g)
        if p is not None:
            pts.append(p)
    return pts


def load_curves(name):
    out = []
    for g in resolve(raw_items(name)):
        if isinstance(g, rg.Curve):
            out.append(g)
        elif isinstance(g, rg.Polyline):
            out.append(rg.PolylineCurve(g))
        elif isinstance(g, rg.Line):
            out.append(rg.LineCurve(g))
    return out


def tag_lv95(crv, ox, oy):
    """Remember the LV95 origin on a curve (area_out), so other
    components can place it without an 'origin' input."""
    try:
        crv.UserDictionary.Set("murmeli_lv95_e", float(ox))
        crv.UserDictionary.Set("murmeli_lv95_n", float(oy))
    except Exception:
        pass
    return crv


def lv95_tag(crvs):
    """LV95 origin stored on one of the curves, or None."""
    for c in crvs:
        try:
            ok1, e = c.UserDictionary.TryGetDouble("murmeli_lv95_e")
            ok2, n = c.UserDictionary.TryGetDouble("murmeli_lv95_n")
            if ok1 and ok2:
                return float(e), float(n)
        except Exception:
            continue
    return None


# ================================================= mesh refining

def triangles(faces):
    q = faces[:, 2] != faces[:, 3]
    tri = faces[:, :3]
    extra = faces[q][:, [0, 2, 3]]
    return np.vstack([tri, extra])


def auto_res(xyz):
    w = np.ptp(xyz[:, 0]) or 1.0
    d = np.ptp(xyz[:, 1]) or 1.0
    spacing = math.sqrt(w * d / max(1, xyz.shape[0]))
    return max(spacing * 2.0, max(w, d) / 2000.0)


def load_cloud(name):
    """Point clouds and points from an input -> numpy + colours."""
    items = resolve(raw_items(name))
    clouds = [g for g in items if isinstance(g, rg.PointCloud)]
    pts = [p for p in (to_point(g) for g in items) if p is not None]
    if not clouds and not pts:
        return None, None
    xyzs = [pts_to_np(c.GetPoints()) for c in clouds]
    if pts:
        xyzs.append(np.array([[p.X, p.Y, p.Z] for p in pts]))
    xyz = np.vstack(xyzs)
    colors = None
    if clouds and not pts and all(c.ContainsColors for c in clouds):
        if len(clouds) == 1:
            colors = clouds[0].GetColors()
        else:
            cols = []
            for c in clouds:
                cols += list(c.GetColors())
            colors = System.Array[sd.Color](cols)
    return xyz, colors


# ================================================== ground filter

def _fill_holes(z, mask):
    """Fill cells where mask is False from the nearest kept cell,
    then relax them towards their neighbours (kept cells fixed)."""
    if mask.all():
        return z
    idx = ndimage.distance_transform_edt(
        ~mask, return_distances=False, return_indices=True)
    f = z[idx[0], idx[1]]
    hole = ~mask
    for _ in range(40):
        f = np.where(hole, ndimage.uniform_filter(f, 3), f)
    return f


def ground_filter(xyz, cell=0.0, window=40.0, slope=0.15, dh=0.3,
                  scalar=0.5, info=None):
    """Ground filter after SMRF (Pingel et al. 2013), with a slope
    threshold that follows the terrain.

    1 low outliers (points far below their neighbours) are noise
    2 the minimum surface is opened with growing windows; cells
      that rise above it more than the slope allows at that
      window size are objects
    3 a ground surface (DTM) from the other cells, holes filled
    4 a point is ground within 'dh' of the DTM, more on slopes.
    Where a coarse minimum surface is steep, steeper slopes are
    allowed, so hillsides and knolls stay ground.
    cell <= 0: 4.5 x the mean point spacing (about 20 points
    per cell; 1 m for swissSURFACE3D).
    -> boolean mask of ground points; 'info' gets cell, noise
    mask, dtm raster, x0, y0 and the height above the DTM."""
    n = xyz.shape[0]
    x0, y0 = xyz[:, 0].min(), xyz[:, 1].min()
    dx, dy = xyz[:, 0].max() - x0, xyz[:, 1].max() - y0
    ext = max(dx, dy, 1e-9)
    if cell <= 0:
        cell = np.sqrt(max(dx * dy, 1e-12) / n) * 4.5
    cell = max(cell, ext / 4000.0)
    ix = ((xyz[:, 0] - x0) / cell).astype(np.int64)
    iy = ((xyz[:, 1] - y0) / cell).astype(np.int64)
    nx, ny = int(ix.max()) + 1, int(iy.max()) + 1
    k = iy * nx + ix
    z = xyz[:, 2]

    def zmin_grid(sel):
        g = np.full(nx * ny, np.inf)
        np.minimum.at(g, k[sel], z[sel])
        g = g.reshape(ny, nx)
        ok_ = np.isfinite(g)
        return np.where(ok_, g, 0.0), ok_

    zm, ok = zmin_grid(np.ones(n, bool))
    if not ok.any():
        return np.ones(n, bool)
    # 1 low outliers
    zf = _fill_holes(zm, ok)
    med = ndimage.median_filter(zf, size=5)
    low_thr = max(4.0 * dh, 4.0 * slope * cell)
    noise = z < med.ravel()[k] - low_thr
    zm, ok = zmin_grid(~noise)
    zf = _fill_holes(zm, ok)
    # slope threshold from a coarse minimum surface
    wc = int(min(max(3, round(window / cell)), max(nx, ny)))
    coarse = ndimage.grey_opening(zf, size=(wc, wc))
    coarse = ndimage.uniform_filter(coarse, wc)
    gy, gx = np.gradient(coarse, cell)
    sl = ndimage.maximum_filter(
        np.maximum(slope, 1.1 * np.hypot(gx, gy)), wc)
    # 2 progressive opening
    obj = ~ok
    surf = zf
    rmax = int(min(max(1, np.ceil(window / cell / 2.0)),
                   max(nx, ny) // 2 + 1))
    radii = sorted(set(np.round(np.geomspace(
        1, rmax, min(rmax, 14))).astype(int).tolist()))
    for r in radii:
        op = ndimage.grey_opening(surf, size=(2 * r + 1, 2 * r + 1))
        obj |= (surf - op) > (sl * r * cell + dh)
        surf = op
    # 3 ground surface
    keep = ok & ~obj
    if not keep.any():
        keep = ok
    dtm = _fill_holes(np.where(keep, zf, 0.0), keep)
    # 4 points
    rr = (xyz[:, 1] - y0) / cell - 0.5
    cc = (xyz[:, 0] - x0) / cell - 0.5
    zg = ndimage.map_coordinates(dtm, [rr, cc], order=1,
                                 mode="nearest")
    gy, gx = np.gradient(dtm, cell)
    spt = ndimage.map_coordinates(np.hypot(gx, gy), [rr, cc],
                                  order=1, mode="nearest")
    d = z - zg
    thr = dh + scalar * spt * cell
    ground = (d <= thr) & (d >= -2.0 * thr) & ~noise
    if info is not None:
        info.update(cell=cell, noise=noise, dtm=dtm, ok=ok, x0=x0,
                    y0=y0, height=d)
    return ground


# ===================================================== geometry

def curve_polyline(crv, step):
    """Curve -> (m, 3) numpy points, roughly 'step' apart."""
    length = crv.GetLength()
    n = int(min(4000, max(16, length / max(step, 1e-9))))
    pl = None
    try:
        pc = crv.ToPolyline(tol(), 0.02, 0.0, length / n)
        if pc is not None:
            pl = pc.ToPolyline()
    except Exception:
        pl = None
    if pl is None or pl.Count < 2:
        ts = crv.DivideByCount(n, True)
        pts = [crv.PointAt(t) for t in ts]
        if crv.IsClosed:
            pts.append(pts[0])
    else:
        pts = list(pl)
    return np.array([[p.X, p.Y, p.Z] for p in pts])


def seg_nearest(xy, poly):
    """XY distance to a polyline, and the polyline z there.
    Exact: sample points on the segments (KD tree) give the
    candidates; a point is done when no other segment can be
    nearer, else more candidates are looked at."""
    a = poly[:-1]
    b = poly[1:]
    ab = b[:, :2] - a[:, :2]
    l2 = np.maximum((ab ** 2).sum(1), 1e-18)
    n, m = xy.shape[0], a.shape[0]
    dist = np.empty(n)
    zt = np.empty(n)

    def solve(p, seg):
        """Nearest of the candidate segments seg (n, k)."""
        t = np.clip((((p[:, None, :] - a[seg, :2]) * ab[seg])
                     .sum(2)) / l2[seg], 0, 1)
        q = a[seg, :2] + t[..., None] * ab[seg]
        d2 = ((p[:, None, :] - q) ** 2).sum(2)
        k = d2.argmin(1)
        r = np.arange(p.shape[0])
        g = seg[r, k]
        return np.sqrt(d2[r, k]), \
            a[g, 2] + t[r, k] * (b[g, 2] - a[g, 2])
    if n * m <= 200000 or m <= 8:
        allseg = np.arange(m)
        step = max(1, 1000000 // m)
        for s in range(0, n, step):
            p = xy[s:s + step]
            dist[s:s + step], zt[s:s + step] = solve(
                p, np.broadcast_to(allseg, (p.shape[0], m)))
        return dist, zt
    from scipy.spatial import cKDTree
    ln = np.sqrt(l2)
    h = max(float(np.median(ln)), float(ln.sum()) / (4.0 * m))
    cnt = np.maximum(1, np.ceil(ln / h)).astype(int)
    sid = np.repeat(np.arange(m), cnt)
    off = np.arange(sid.size) - np.repeat(
        np.concatenate([[0], np.cumsum(cnt)[:-1]]), cnt)
    pts = a[sid, :2] + ab[sid] * ((off + 0.5) / cnt[sid])[:, None]
    half = 0.5 * float((ln / cnt).max())
    tree = cKDTree(pts)
    todo, k = np.arange(n), 8
    while todo.size:
        k = min(k, sid.size)
        step = max(1, 1000000 // k)
        rest = []
        for s in range(0, todo.size, step):
            i = todo[s:s + step]
            dd, ii = tree.query(xy[i], k)
            if k == 1:
                dd, ii = dd[:, None], ii[:, None]
            dist[i], zt[i] = solve(xy[i], np.sort(sid[ii], 1))
            if k < sid.size:
                rest.append(i[dd[:, -1] < dist[i] + half])
        todo = np.concatenate(rest) if rest else todo[:0]
        k *= 4
    return dist, zt


def in_poly(xy, poly):
    """Even-odd point-in-polygon test (closed polyline). The
    edges are sorted into bands of y, so every point meets only
    the edges at its height."""
    a = poly[:-1, :2]
    b = poly[1:, :2]
    n, m = xy.shape[0], a.shape[0]
    res = np.zeros(n, dtype=bool)
    lo = np.minimum(a, b)
    hi = np.maximum(a, b)
    y0, y1 = float(lo[:, 1].min()), float(hi[:, 1].max())
    # outside the bounding box: never inside
    cand = np.flatnonzero((xy[:, 0] <= hi[:, 0].max()) &
                          (xy[:, 1] >= y0) & (xy[:, 1] <= y1))
    if cand.size == 0 or y1 <= y0:
        return res
    nb = int(min(1024, max(1, m // 4)))
    f = nb / (y1 - y0)

    def band_of(y):
        return np.clip(((y - y0) * f).astype(int), 0, nb - 1)
    pb = band_of(xy[cand, 1])
    order = np.argsort(pb, kind="stable")
    cand = cand[order]
    start = np.searchsorted(pb[order], np.arange(nb + 1))
    e0, e1 = band_of(lo[:, 1]), band_of(hi[:, 1])
    for j in range(nb):
        i = cand[start[j]:start[j + 1]]
        e = np.flatnonzero((e0 <= j) & (e1 >= j))
        if i.size == 0 or e.size == 0:
            continue
        ya, yb = a[None, e, 1], b[None, e, 1]
        xa, xb = a[None, e, 0], b[None, e, 0]
        step = max(1, 2000000 // e.size)
        for s in range(0, i.size, step):
            q = i[s:s + step]
            px, py = xy[q, 0][:, None], xy[q, 1][:, None]
            cond = (ya > py) != (yb > py)
            with np.errstate(divide="ignore", invalid="ignore"):
                xi = xa + (py - ya) * (xb - xa) / (yb - ya)
            res[q] = ((cond & (px < xi)).sum(1) % 2) == 1
    return res


def bbox_near(xy, poly, pad):
    lo = poly[:, :2].min(0) - pad
    hi = poly[:, :2].max(0) + pad
    return ((xy[:, 0] >= lo[0]) & (xy[:, 0] <= hi[0])
            & (xy[:, 1] >= lo[1]) & (xy[:, 1] <= hi[1]))


def cos_ramp(d, length):
    """1 at d <= 0, smooth cosine down to 0 at d >= length."""
    if length <= 0:
        return (d <= 0).astype(float)
    t = np.clip(d / length, 0.0, 1.0)
    return 0.5 * (1.0 + np.cos(np.pi * t))


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def region_weight(xy, curves, fade, step, outside=False):
    """Weight 0..1 of a region given by closed curves.

    outside = False: 1 deep inside, fading to 0 at the curve.
    outside = True: 1 inside up to the curve, fading to 0 at
    the distance 'fade' outside it."""
    if not curves:
        return np.ones(xy.shape[0])
    w = np.zeros(xy.shape[0])
    for c in curves:
        if not c.IsClosed:
            warn("A boundary curve is not closed and was skipped.")
            continue
        poly = curve_polyline(c, step)
        near = bbox_near(xy, poly, fade if outside else 0.0)
        if not near.any():
            continue
        sub = xy[near]
        ins = in_poly(sub, poly)
        if fade > 0:
            d, _ = seg_nearest(sub, poly)
            if outside:
                wi = np.where(ins, 1.0, smoothstep(1.0 - d / fade))
            else:
                wi = np.where(ins, smoothstep(d / fade), 0.0)
        else:
            wi = ins.astype(float)
        w[near] = np.maximum(w[near], wi)
    return w


def region_rects(curves, pad):
    """Bounding rectangles of closed curves (for refinement)."""
    if not curves:
        return None
    out = []
    for c in curves:
        b = c.GetBoundingBox(True)
        out.append((b.Min.X - pad, b.Min.Y - pad,
                    b.Max.X + pad, b.Max.Y + pad))
    return out


# ========================================================= raster

class Raster(object):
    """Regular grid of heights (cell centers)."""

    def __init__(self, lo, hi, cell, max_cells=1500000):
        w = max(hi[0] - lo[0], cell)
        d = max(hi[1] - lo[1], cell)
        if (w / cell) * (d / cell) > max_cells:
            cell = math.sqrt(w * d / max_cells)
        self.cell = cell
        self.nx = int(math.ceil(w / cell)) + 1
        self.ny = int(math.ceil(d / cell)) + 1
        self.x0 = lo[0]
        self.y0 = lo[1]
        self.z = np.full((self.ny, self.nx), np.nan)

    def xs(self):
        return self.x0 + np.arange(self.nx) * self.cell

    def ys(self):
        return self.y0 + np.arange(self.ny) * self.cell

    def ij(self, xy):
        """Fractional (row, col) of XY coordinates."""
        return ((xy[:, 1] - self.y0) / self.cell,
                (xy[:, 0] - self.x0) / self.cell)

    def from_points(self, xyz):
        r, c = self.ij(xyz)
        r = np.clip(np.rint(r).astype(np.int64), 0, self.ny - 1)
        c = np.clip(np.rint(c).astype(np.int64), 0, self.nx - 1)
        k = r * self.nx + c
        s = np.bincount(k, weights=xyz[:, 2],
                        minlength=self.nx * self.ny)
        n = np.bincount(k, minlength=self.nx * self.ny)
        with np.errstate(invalid="ignore", divide="ignore"):
            self.z = (s / n).reshape(self.ny, self.nx)
        return self

    def from_mesh(self, mesh):
        rh = globals().get("raster_heights")
        if rh is not None:
            V, T = mesh_tris(mesh)
            z = rh(V, T, self.x0, self.y0, self.cell, self.nx,
                   self.ny)
            self.z = np.where(np.isnan(z), self.z, z)
            return self
        top = mesh.GetBoundingBox(True).Max.Z + 10.0
        ray_fn = rg.Intersect.Intersection.MeshRay
        down = -rg.Vector3d.ZAxis
        mb = mesh.GetBoundingBox(True)
        xs = self.xs().tolist()
        for j, y in enumerate(self.ys().tolist()):
            if y < mb.Min.Y - self.cell or y > mb.Max.Y + self.cell:
                continue
            for i, x in enumerate(xs):
                if x < mb.Min.X - self.cell or \
                        x > mb.Max.X + self.cell:
                    continue
                ray = rg.Ray3d(rg.Point3d(x, y, top), down)
                t = ray_fn(mesh, ray)
                if t >= 0:
                    self.z[j, i] = top - t
        return self

    def filled(self):
        """NaN cells take the value of the nearest valid cell."""
        nan = np.isnan(self.z)
        if not nan.any() or nan.all():
            return self.z.copy()
        idx = ndimage.distance_transform_edt(
            nan, return_distances=False, return_indices=True)
        return self.z[idx[0], idx[1]]

    def sample(self, grid, xy, order=1):
        r, c = self.ij(xy)
        return ndimage.map_coordinates(grid, [r, c], order=order,
                                       mode="nearest")


# ================================================ inside tests

def mesh_tris(mesh):
    """Rhino mesh -> (V (n,3), T (k,3)) numpy, triangulated."""
    xyz = pts_to_np(mesh.Vertices.ToPoint3dArray())
    try:
        f = np.array(list(mesh.Faces.ToIntArray(False)),
                     dtype=np.int64).reshape(-1, 4)
    except Exception:
        f = np.array([[x.A, x.B, x.C, x.D] for x in mesh.Faces],
                     dtype=np.int64)
    return xyz, triangles(f)



def load_surface(name, cell=0.0):
    """Mesh from meshes/Breps, or a grid mesh from point clouds."""
    return surface_of(one_state(resolve(raw_items(name)), name),
                      cell)


def surface_of(items, cell=0.0, quiet=False):
    """Mesh from geometry items (meshes, Breps, clouds)."""
    clouds = [g for g in items if isinstance(g, rg.PointCloud)]
    pts = [p for p in (to_point(g) for g in items) if p is not None]
    ms = []
    for g in items:
        ms += to_meshes(g, True)
    ms = [m for m in ms if usable(m)]
    if ms:
        m = join_meshes(ms)
        m.Normals.ComputeNormals()
        return m
    if not clouds and not pts:
        return None
    xyzs = [pts_to_np(c.GetPoints()) for c in clouds]
    if pts:
        xyzs.append(np.array([[p.X, p.Y, p.Z] for p in pts]))
    xyz = np.vstack(xyzs)
    lo, hi = xyz[:, :2].min(0), xyz[:, :2].max(0)
    if cell <= 0:
        cell = max(auto_res(xyz), max(hi - lo) / 600.0)
    ras = Raster(lo, hi, cell, max_cells=1500000).from_points(xyz)
    z = ras.z
    ok = ~np.isnan(z)
    # close small gaps only (holes up to 2 cells)
    near = ndimage.binary_closing(ok, iterations=2)
    z = np.where(near, ras.filled(), np.nan)
    ok = ~np.isnan(z)
    X, Y = np.meshgrid(ras.xs(), ras.ys())
    v = np.column_stack([X.ravel(), Y.ravel(),
                         np.nan_to_num(z).ravel()])
    idx = np.arange(z.size).reshape(z.shape)
    q = ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]
    f = np.column_stack([idx[:-1, :-1][q], idx[:-1, 1:][q],
                         idx[1:, 1:][q], idx[1:, :-1][q]])
    m = build_mesh(v, f)
    m.Vertices.CullUnused()
    if quiet:
        return m
    remark("Point cloud converted to a {:.2f} grid mesh.".format(
        ras.cell))
    return m

def gh_safe(v):
    """Make a value safe for a Python 3 output.

    Rhino 8 unpacks everything iterable on the way out: a point
    cloud would arrive downstream as a list of its points.
    Clouds are wrapped as GH_PointCloud, polylines become curves
    and numpy values plain Python values.
    """
    if v is None:
        return None
    if isinstance(v, np.ndarray):
        return [gh_safe(x) for x in v.tolist()]
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, (list, tuple)):
        return [gh_safe(x) for x in v]
    if isinstance(v, rg.PointCloud):
        return gh.Kernel.Types.GH_PointCloud(v)
    if isinstance(v, rg.Polyline):
        return rg.PolylineCurve(v)
    return v


def publish(out):
    g = globals()
    for k in OUTPUT_NAMES:
        g[k] = gh_safe(out.get(k))


def safe_run(fn, label, own):
    try:
        set_descriptions(label, own)
    except Exception:
        pass
    try:
        publish(fn())
    except Exception as e:
        error("Unexpected error: {}".format(e))
        publish({"info": "Error: {}".format(e)})
    # a progress bar of this solution is done: show the result
    # (or the time it took) instead
    status_meter_off()
    if (PROG["used"] or PROG["summary"]) and not PROG["keep"]:
        try:
            COMP.Message = PROG["summary"] or \
                u"done, {:.1f} s".format(time.time() - PROG["t0"])
        except Exception:
            pass



def free_path(path):
    """'path' if it can be written; when the file is open in a
    viewer (locked on Windows) the next free name_2, name_3 ..."""
    def ok(p):
        if not os.path.exists(p):
            return True
        try:
            with open(p, "ab"):
                pass
            return True
        except Exception:
            return False
    if ok(path):
        return path
    stem, ext = os.path.splitext(path)
    if stem.endswith(".copc"):
        stem, ext = stem[:-5], ".copc" + ext
    for k in range(2, 1000):
        p = "{}_{}{}".format(stem, k, ext)
        if ok(p):
            return p
    return path


def hide_once(names):
    """Turn the preview of these outputs off the first time the
    component runs; afterwards the user's choice stays."""
    try:
        import scriptcontext as sc
        key = "murmeli_hidden_" + str(ghenv.Component.InstanceGuid)
        if sc.sticky.get(key):
            return
        for p in ghenv.Component.Params.Output:
            if p.Name in names:
                p.Hidden = True
        sc.sticky[key] = True
    except Exception:
        pass
