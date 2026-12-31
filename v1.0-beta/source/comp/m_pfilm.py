

DESCRIPTIONS = {
    "setup": (
        "'setup' of Painted View. Manner, things, lines, maps,\n"
        "weather and format come from there. Try the look there\n"
        "first with one picture."),
    "path": (
        "Way of the camera as a curve, from its start to its\n"
        "end, with a soft start and stop. A curve on the ground\n"
        "is fine together with 'above'."),
    "target": (
        "Where the camera looks: a point, or a curve it follows\n"
        "with its eyes during the film. Empty = ahead along the\n"
        "'path', else 'look' of Painted View. List Access."),
    "above": (
        "Height of the camera above the ground in metres: 1.7 =\n"
        "a walk, 60 = a drone. Empty = the height of the curve,\n"
        "but never below 1.7."),
    "move": (
        "Without 'path': 0 = the camera stands still (default),\n"
        "for sun and states; 1 = it turns around what it looks\n"
        "at; 2 = it moves towards it."),
    "amount": (
        "How far it moves. 'move' 1: degrees, default 60, a\n"
        "minus turns the other way. 'move' 2: share of the way,\n"
        "default 0.3."),
    "day": (
        "Date for the real course of the sun, e.g. 21.6. or\n"
        "2026-12-21. The place is read from the coordinates,\n"
        "outside LV95 it is Zurich. Empty = the sun of Painted\n"
        "View stands still (default)."),
    "hours_from": (
        "First hour with 'day', local time (default 7). Night is\n"
        "left out: the film stays between sunrise and sunset."),
    "hours_to": "Last hour with 'day' (default 19).",
    "states": (
        "The terrain over time, one mesh for each state: Erosion\n"
        "over Time, Cut and Fill, a design ... Between states\n"
        "of the same size the ground moves softly. List Access."),
    "map_states": (
        "Coloured meshes over time, one for each state, painted\n"
        "into the ground like 'paint_map': wetness, flood, or\n"
        "the years of Time Travel ('states'; then set\n"
        "'map_colours' of Painted View to True). List Access."),
    "water_states": (
        "Water over time, one mesh or closed curve for each\n"
        "state, e.g. of Flood. It replaces 'water' of Painted\n"
        "View. List Access."),
    "seconds": "Length of the film in seconds (default 8).",
    "rate": (
        "Painted pictures per second, 2 to 25 (default 8, as in\n"
        "drawn animation: the strokes seem alive). When the\n"
        "camera stands still they fade into each other. More =\n"
        "smoother and slower to paint."),
    "width": (
        "Width of the film in pixels, 400 to 3840 (default 1280;\n"
        "1920 = Full HD takes about twice as long)."),
    "folder": "Target folder (default: Desktop).",
    "name": "File name without extension (default: the manner).",
    "frame": (
        "The moment 'preview' paints: 0 = start (default), 0.5 =\n"
        "middle, 1 = end."),
    "preview": (
        "Connect a Button: paints only the moment 'frame', to\n"
        "check camera and light before the whole film."),
    "run": (
        "Connect a Boolean Toggle. True = paints picture after\n"
        "picture and writes the MP4 at the end; False = pause,\n"
        "True again goes on. Esc pauses too. Changed settings\n"
        "start anew."),
    "file": "Path of the film (MP4).",
    "picture": "Path of the picture painted last (PNG).",
    "camera": (
        "Where the camera stands, one point for each picture, to\n"
        "check the way in Rhino."),
}
OUTPUT_NAMES = ["file", "picture", "camera", "info"]
FPS = 24
SCENE = {}              # inputs taken over from Painted View
_wired = raw_items


def raw_items(name):
    """The inputs of this component, or those of Painted View."""
    return SCENE[name] if name in SCENE else _wired(name)


def read_setup():
    """Settings of Painted View -> title, or None"""
    import scriptcontext as sc
    t = str(globals().get("setup") or "")
    if not t.startswith(SETUP_PREFIX):
        return None
    s = sc.sticky.get(t.split("|")[-1].strip())
    if s is None:
        return None
    SCENE.clear()
    SCENE.update(s["items"])
    mine = globals()
    for k, v in s["opts"].items():
        mine[k] = v
    return t.split("|")[1].strip()


def ease(t):
    """Soft start and stop."""
    t = min(max(t, 0.0), 1.0)
    q = 0.12                     # share of the film
    if t < q:
        s = 0.5 * t * t / q
    elif t > 1 - q:
        s = 1 - q - 0.5 * (1 - t) ** 2 / q
    else:
        s = t - 0.5 * q
    return s / (1 - q)


class Way(object):
    """A curve by its length."""

    def __init__(self, crv, step):
        P = np.asarray(curve_polyline(crv, step), float)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(
            P, axis=0), axis=1))]
        k = np.r_[True, np.diff(d) > 1e-9]
        self.P, self.d = P[k], d[k]

    def at(self, f):
        s = f * self.d[-1]
        return np.array([np.interp(s, self.d, self.P[:, k])
                         for k in range(3)])


def cameras(n, g, unit):
    """-> list of (eye, look, lens, words) for n pictures"""
    view = min(2, max(0, get_opt("view", 0, int)))
    ratio = min(6.0, max(0.25, get_opt("ratio", 1.6, float)))
    base = choose_camera(view, g, unit, ratio)
    eye, look, lens, words = base
    path = load_curves("path")
    above = get_opt("above", None, float)
    F = [ease(k / float(max(n - 1, 1))) for k in range(n)]

    def ground(p):
        z = g.at(g.full, p[:1], p[1:2])[0]
        j, off = g.index(p[:1], p[1:2])
        return -1e30 if off[0] else float(z)
    aim, gaze = None, None
    for x in resolve(raw_items("target")):
        q = to_point(x)
        if q is not None:
            aim = np.array([q.X, q.Y, q.Z], float)
        elif isinstance(x, rg.Curve):
            gaze = Way(x, g.cell)
    if aim is not None:
        aim[2] = max(aim[2], ground(aim))
    out = []
    if path:
        w = Way(path[0], g.cell)
        if len(w.P) < 2:
            warn("'path' has no length.")
            return [base] * n
        if view == 0:
            lens = max(0.0, get_opt("lens", 0.0, float)) or 28.0
        E = np.array([w.at(f) for f in F])
        low = np.array([ground(p) for p in E])
        if above is not None:
            # over the land in a calm line, not over every bump
            fine = np.array([w.at(f) for f in np.linspace(
                0, 1, 400)])
            h = np.array([ground(p) for p in fine])
            if (h < -1e29).all():
                warn("'path' lies outside the terrain: 'above' "
                     "has no ground there.")
                h = fine[:, 2]
            h = np.where(h < -1e29, h[h > -1e29].mean(), h)
            s = max(1.0, 400 * min(0.2, 4 * abs(above) / unit
                                   / max(w.d[-1], 1e-9)))
            h = ndimage.gaussian_filter1d(h, s, mode="nearest")
            E[:, 2] = np.interp(F, np.linspace(0, 1, 400), h) \
                + above / unit
        E[:, 2] = np.maximum(E[:, 2], low + 1.7 / unit)
        for k, f in enumerate(F):
            e = E[k]
            if gaze is not None:
                to = gaze.at(f)
                to[2] = max(to[2], ground(to))
            elif aim is not None:
                to = aim
            else:
                # ahead, a part of the way; at the end straight on
                d = 0.08
                a, b = w.at(max(0.0, f - d)), w.at(min(1.0, f + d))
                v = b - a
                far = max(np.linalg.norm(v[:2]), 1e-9)
                # over the ground a little down
                h = e[2] - max(ground(e), e[2] - 1e4)
                v = v / far * max(3.0 * h, 30.0 / unit)
                to = e + [v[0], v[1], 0.0]
                to[2] = e[2] - 0.75 * min(h, 1e4) \
                    if h > 4.0 / unit else e[2]
            if np.linalg.norm(to - e) < 1e-6:
                to = e + [0.0, 1.0, 0.0]
            out.append((e, to, lens, "along the path"))
        return out
    how = get_opt("move", 0, int)
    if view == 0:
        # the target of the viewport lies one unit ahead only
        d = look - eye
        d /= np.linalg.norm(d)
        t = march_point(g, eye, d)
        if t is not None:
            look = eye + t * d
    if aim is not None:
        look = aim
    for k, f in enumerate(F):
        e, to = eye.copy(), look
        if gaze is not None:
            to = gaze.at(f)
            to[2] = max(to[2], ground(to))
        if how == 1:
            a = math.radians(get_opt("amount", 60.0, float)) * f
            d = eye - look
            e = look + [d[0] * math.cos(a) - d[1] * math.sin(a),
                        d[0] * math.sin(a) + d[1] * math.cos(a),
                        d[2]]
        elif how == 2:
            q = min(0.95, max(-3.0, get_opt("amount", 0.3,
                                            float)))
            e = eye + q * f * (look - eye)
        if how in (1, 2):
            e[2] = max(e[2], ground(e) + 1.7 / unit)
        out.append((e, to, lens, words))
    return out


def march_point(g, o, d):
    """Where a view meets the ground, as a distance or None."""
    size = max(g.z.shape) * g.cell
    far = np.linalg.norm(o - [g.x0, g.y0, o[2]]) + 2 * size
    t = np.linspace(0, far, 4000)[1:]
    P = o + t[:, None] * d
    _, off = g.index(P[:, 0], P[:, 1])
    z = g.at(g.full, P[:, 0], P[:, 1])
    hit = np.flatnonzero(~off & (P[:, 2] <= z))
    return float(t[hit[0]]) if hit.size else None


def suns(n, g, unit):
    """-> list of (direction, height, clock) or None"""
    text = str(globals().get("day") or "").strip()
    if not text:
        return None
    day = read_day(text)
    if day is None:
        warn("'day' is no date: write e.g. 21.6. or 2026-06-21.")
        return None
    ny, nx = g.z.shape
    e = (g.x0 + 0.5 * nx * g.cell) * unit
    n0 = (g.y0 + 0.5 * ny * g.cell) * unit
    lat, lon = 47.38, 8.54
    if 2.4e6 < e < 2.9e6 and 1.0e6 < n0 < 1.4e6:
        lon, lat = lv95_lonlat(e, n0)
    else:
        remark("No LV95 coordinates: the sun of Zurich.")
    z = zone_hours(day)
    a = read_hour(globals().get("hours_from")) \
        if globals().get("hours_from") is not None else 7.0
    b = read_hour(globals().get("hours_to")) \
        if globals().get("hours_to") is not None else 19.0
    if a is None or b is None:
        warn("'hours_from' and 'hours_to' are hours: 7 or 7:30.")
        a, b = 7.0, 19.0
    H = np.linspace(0, 24, 1441)
    up = np.array([sun_at(day, h - z, lat, lon)[0] > 1.5
                   for h in H])
    if up.any():
        lo, hi = H[up][0], H[up][-1]
        a, b = [min(max(q, lo), hi) for q in (a, b)]
    out = []
    for k in range(n):
        h = a + (b - a) * k / float(max(n - 1, 1))
        alt, az = sun_at(day, h - z, lat, lon)[:2]
        out.append((az, alt, h))
    return out


class Stage(object):
    """The scene, from state to state."""

    def __init__(self, unit, seed):
        self.unit, self.seed = unit, seed
        self.land = [x for x in resolve(_wired("states"))
                     if x is not None]
        self.maps = [x for x in resolve(_wired("map_states"))
                     if x is not None]
        self.water = [x for x in resolve(_wired("water_states"))
                      if x is not None]
        self.scenes = {}
        self.pics = {}
        self.first = None

    def one(self, i, w):
        """Scene of a state of the land and one of the water."""
        key = (i, w)
        if key not in self.scenes:
            while len(self.scenes) > 1:
                self.scenes.pop(next(iter(self.scenes)))
            if self.land:
                SCENE["terrain"] = [self.land[i]]
            if self.water:
                SCENE["water"] = [self.water[w]]
            if self.maps:
                SCENE["paint_map"] = []
            rng = np.random.default_rng(self.seed)
            r = scene(self.unit, rng)
            if r is None:
                return None
            self.scenes[key] = r + (list(r[0].maps),
                                    rng.bit_generator.state)
        return self.scenes[key]

    def picture(self, k, g):
        """Colours of a map state on the raster of the ground."""
        key = (k, g.z.shape, g.x0, g.y0, g.cell)
        if key not in self.pics:
            while len(self.pics) > 2:
                self.pics.pop(next(iter(self.pics)))
            keep, g.maps = g.maps, []
            SCENE["paint_map"] = [self.maps[k]]
            read_map(g)
            self.pics[key] = g.maps[0] if g.maps else None
            g.maps = keep
        return self.pics[key]

    def at(self, f):
        """-> ground, things, state of chance at f = 0 to 1"""
        def two(n):
            p = f * (n - 1)
            i = min(int(p), max(n - 2, 0))
            return i, min(i + 1, n - 1), p - i
        i, j, t = two(max(len(self.land), 1))
        w = int(round(f * max(len(self.water) - 1, 0)))
        A = self.one(i if t < 0.999 else j, w)
        if A is None:
            return None
        g, things, maps, luck = A
        if j != i and 0.001 < t < 0.999:
            B = self.one(j, w)
            b = None if B is None else B[0]
            if b is not None and b.z.shape == g.z.shape and \
                    abs(b.x0 - g.x0) + abs(b.y0 - g.y0) \
                    < 0.5 * g.cell:
                z = np.where(g.ok & b.ok, g.full * (1 - t)
                             + b.full * t, np.nan)
                c = g.rgb
                if c is not None and b.rgb is not None:
                    c = c * (1 - t) + b.rgb * t
                q = Ground(g.x0, g.y0, g.cell, z, c)
                q.around = g.around
                # trees and houses keep their shadows
                q.top = np.maximum(q.z, np.where(
                    g.top > g.z + 1e-6, g.top, -1e9))
                q.high = max(q.high, float(q.top.max()))
                g = q
            elif t > 0.5 and B is not None:
                g, things, maps, luck = B
        g.maps = list(maps)
        if self.maps:
            i, j, t = two(len(self.maps))
            a, b = self.picture(i, g), self.picture(j, g)
            if a is not None and b is not None and t > 0:
                own = a[1]
                if own is not None and b[1] is not None:
                    own = own * (1 - t) + b[1] * t
                a = (a[0] * (1 - t) + b[0] * t, own) + a[2:]
            if a is not None:
                g.maps.append(a)
        return g, things, luck


def fingerprint(n, wide, title):
    """Changes when an input does."""
    L = [title, n, wide]
    for k in SCENE_OPTS + ["above", "move", "amount", "day",
                           "hours_from", "hours_to", "rate"]:
        L.append("{}={}".format(k, globals().get(k)))
    for k in SCENE_ITEMS + ["path", "target", "states",
                            "map_states", "water_states"]:
        for x in resolve(raw_items(k)):
            try:
                b = x.GetBoundingBox(True)
                L.append("{} {:.6g} {:.6g} {:.6g} {:.6g} {:.6g}"
                         .format(k, b.Min.X, b.Min.Y, b.Min.Z,
                                 b.Max.X, b.Max.Z))
            except Exception:
                q = to_point(x)
                L.append("{} {}".format(k, x if q is None else (
                    q.X, q.Y, q.Z)))
            try:
                L.append(int(x.DataCRC(0)))
            except Exception:
                pass
    import hashlib
    return hashlib.md5("|".join(str(q) for q in L).encode(
        "utf-8")).hexdigest()


def write_film(job, path, rate, still):
    """The painted pictures -> MP4 with 24 pictures a second."""
    import imageio_ffmpeg
    from PIL import Image

    def read(k):
        with Image.open(job["file"].format(k)) as im:
            return np.asarray(im.convert("RGB")).astype(np.float32)
    n = job["n"]
    a = read(0)
    H, W = a.shape[:2]
    total = max(1, int(round(n / rate * FPS)))
    wr = imageio_ffmpeg.write_frames(
        path, (W, H), fps=FPS, codec="libx264",
        pix_fmt_out="yuv420p", macro_block_size=2,
        output_params=["-crf", "17", "-preset", "medium",
                       "-movflags", "+faststart"])
    have = {0: a}
    try:
        wr.send(None)
        for q in range(total):
            if q % 12 == 0:
                show_progress(q / float(total), "writing the film")
            t = q * rate / float(FPS)
            k = min(int(t + 1e-6), n - 1)
            for i in (k, min(k + 1, n - 1)):
                if i not in have:
                    have[i] = read(i)
            for i in [i for i in have if i < k]:
                del have[i]
            c = have[k]
            if still and k + 1 < n:
                f = t - k
                c = c * (1 - f) + have[k + 1] * f
            wr.send(np.ascontiguousarray(np.clip(np.rint(c), 0, 255)
                                         .astype(np.uint8)))
    finally:
        wr.close()


def again(ms):
    """Let Grasshopper come back for the next picture."""
    d = COMP.OnPingDocument()
    if d is None:
        return

    def back(_):
        COMP.ExpireSolution(False)
    d.ScheduleSolution(ms, gh.Kernel.GH_Document
                       .GH_ScheduleDelegate(back))


def escaped():
    try:
        return bool(gh.Kernel.GH_Document.IsEscapeKeyDown()
                    is True)
    except Exception:
        return False


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    title = read_setup()
    if title is None:
        remark("Connect 'setup' of Painted View.")
        out["info"] = "Connect 'setup' of Painted View."
        return out
    if not resolve(raw_items("terrain")) and \
            not resolve(_wired("states")):
        remark("Painted View has no terrain yet.")
        out["info"] = "Painted View has no terrain yet."
        return out
    import scriptcontext as sc
    import tempfile
    from PIL import Image
    key = "murmeli_pfilm_" + str(COMP.InstanceGuid)
    go, test = get_opt("run", False, bool), \
        get_opt("preview", False, bool)
    last = sc.sticky.get(key + "_done") or {}
    rate = min(25.0, max(2.0, get_opt("rate", 8.0, float)))
    secs = min(600.0, max(0.5, get_opt("seconds", 8.0, float)))
    n = max(2, int(round(secs * rate)))
    wide = min(3840, max(400, get_opt("width", 1280, int)))
    folder = str(globals().get("folder") or "").strip() or \
        os.path.join(os.path.expanduser("~"), "Desktop")
    if not os.path.isdir(folder):
        error("Set 'folder' to an existing folder.")
        return out
    unit = m_per_unit()
    mark = fingerprint(n, wide, title)
    job = sc.sticky.get(key)
    if job is not None and job["mark"] != mark:
        if job["k"] and go:
            remark("The settings changed: the film starts anew.")
        job = None
        sc.sticky.pop(key, None)
        last = {}
    if not (go or test):
        out["file"], out["picture"] = last.get("file"), \
            last.get("picture")
        L = ["{} pictures for {:g} s, {} px wide".format(
            n, secs, wide)]
        if job is not None:
            out["camera"] = [rg.Point3d(*c[0].tolist())
                             for c in job["cams"]]
            if 0 < job["k"] < n and not last.get("file"):
                L.append("paused at picture {} of {}".format(
                    job["k"], n))
                summary("pause {}/{}".format(job["k"], n))
        L.append("'preview' paints one moment, 'run' the film")
        if last.get("file"):
            L.append(last["file"])
        out["info"] = "\n".join(L)
        return out
    if job is None:
        seed = abs(get_opt("seed", 1, int))
        st = Stage(unit, seed)
        r = st.at(0.0)
        if r is None:
            return out
        d = os.path.join(tempfile.gettempdir(), "murmeli_film_"
                         + mark[:12])
        if not os.path.isdir(d):
            os.makedirs(d)
        job = {"mark": mark, "k": 0, "n": n, "stage": st,
               "cams": cameras(n, r[0], unit),
               "suns": suns(n, r[0], unit), "keep": {},
               "file": os.path.join(d, "{:05d}.png"), "t": []}
        sc.sticky[key] = job
    if job["stage"] is None:
        job["stage"] = Stage(unit, abs(get_opt("seed", 1, int)))
    out["camera"] = [rg.Point3d(*c[0].tolist())
                     for c in job["cams"]]

    def one(k):
        t = time.time()
        r = job["stage"].at(k / float(max(n - 1, 1)))
        if r is None:
            return None
        g, things, luck = r
        rng = np.random.default_rng(0)
        rng.bit_generator.state = luck
        over = {"width": wide, "camera": job["cams"][k],
                "front": job["cams"][0][1] - job["cams"][0][0]}
        if job["suns"]:
            over["sun"] = job["suns"][k][:2]
        keep = g.maps
        a, _, said = compose(g, things, unit, rng, over,
                             job["keep"])
        g.maps = keep
        p = job["file"].format(k)
        Image.fromarray(np.rint(a).astype(np.uint8)).save(
            p + ".part", "PNG", compress_level=2)
        os.replace(p + ".part", p)
        job["t"].append(time.time() - t)
        return p, said
    if test:
        k = int(round(min(1.0, max(0.0, get_opt(
            "frame", 0.0, float))) * (n - 1)))
        r = one(k)
        if r is None:
            return out
        last = dict(last, picture=r[0])
        sc.sticky[key + "_done"] = last
        out["file"], out["picture"] = last.get("file"), r[0]
        L = r[1] + ["moment {} of {}".format(k + 1, n)]
        if job["suns"]:
            L.append("clock: " + clock(job["suns"][k][2]))
        L.append("the film of {} pictures takes about {:.0f} min"
                 .format(n, n * job["t"][-1] / 60.0 + 0.5))
        out["info"] = "\n".join(L)
        return out
    if job["k"] >= n and last.get("file") and \
            os.path.exists(last["file"]):
        out["file"], out["picture"] = last["file"], \
            last["picture"]
        out["info"] = "done: " + last["file"] + \
            "\nset 'run' to False"
        summary("done")
        return out
    if job["k"] < n:
        k = job["k"]
        r = one(k)
        if r is None:
            return out
        job["k"] = k + 1
        out["picture"] = r[0]
        # the first one also reads the scene
        q = job["t"][1:] or job["t"]
        left = (n - k - 1) * float(np.mean(q[-8:]))
        show_progress((k + 1) / float(n), "{}/{}, {:.0f} min"
                      .format(k + 1, n, left / 60.0 + 0.5),
                      keep=True)
        out["info"] = "\n".join(r[1] + [
            "picture {} of {}, about {:.0f} min left".format(
                k + 1, n, left / 60.0 + 0.5),
            "'run' = False pauses"])
        sc.sticky[key + "_done"] = {"picture": r[0]}
        if job["k"] < n:
            if escaped():
                remark("Paused with Esc. Switch 'run' off and on "
                       "to go on.")
            else:
                # half a second for you and Rhino
                again(500)
            return out
    name = str(globals().get("name") or "").strip() or \
        "MURMELI " + title + " film"
    path = os.path.join(folder, name + ".mp4")
    q = 2
    while os.path.exists(path):
        path = os.path.join(folder, "{} {}.mp4".format(name, q))
        q += 1
    # still camera: the pictures fade into each other
    E = np.array([np.r_[c[0], c[1]] for c in job["cams"]])
    still = float(np.abs(E - E[0]).max()) < 1e-6
    write_film(job, path, rate, still)
    for k in range(n - 1):
        try:
            os.remove(job["file"].format(k))
        except Exception:
            pass
    # the scene is large: it is read again when needed
    job["stage"] = None
    last = {"file": path, "picture": job["file"].format(n - 1)}
    sc.sticky[key + "_done"] = last
    out["file"], out["picture"] = path, last["picture"]
    out["info"] = "\n".join([
        "{} pictures, {:g} s, {:.0f} min of painting".format(
            n, n / rate, sum(job["t"]) / 60.0),
        path, "set 'run' to False"])
    show_progress(1.0, "done", keep=False)
    summary("film done")
    return out


safe_run(main, "Painted Film", DESCRIPTIONS)
