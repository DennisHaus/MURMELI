
# ================================================= component

DESCRIPTIONS = {
    "terrain": (
        "Terrain to model: point cloud, mesh, Brep or surface.\n"
        "Clouds are shaped by their ground points; what trees\n"
        "and houses do is set with 'objects'.\n"
        "When the terrain changes, the strokes are drawn again\n"
        "on the new one.\n"
        "Settings: List Access, Type Hint GeometryBase."),
    "start": (
        "True (a Button) begins in the Rhino viewport\n"
        "and opens the window with the tools. Drag over the\n"
        "terrain, Shift smooths, Enter or Done ends. Default\n"
        "False."),
    "tool": (
        "Tool at the start, changed in the window later:\n"
        "0 raise (default): adds ground\n"
        "1 dig: takes ground away\n"
        "2 level: brings the ground to one height\n"
        "3 smooth: evens out bumps"),
    "radius": (
        "Radius of the tool at the start, in model units.\n"
        "Larger = wider forms. 0 = 1/20 of the terrain\n"
        "(default). It also sets how fine a coarse mesh is\n"
        "divided, see 'refine'."),
    "height": (
        "What one pass of raise or dig adds or takes in the\n"
        "middle of the tool, in model units (default 1 m).\n"
        "A second pass adds it again."),
    "soft": (
        "Edge of the tool, 0 to 1 (default 0.7).\n"
        "Near 0 = flat top with steep sides, for terraces;\n"
        "1 = round, for hills and hollows."),
    "target": (
        "Height for the tool level, in model units, for\n"
        "example a water level or a square. Empty (default) =\n"
        "the height where the stroke starts."),
    "contours": (
        "Distance of the contour lines drawn while you work, in\n"
        "model units. 0 = none (default)."),
    "strokes": (
        "Strokes of another Earthworks ('strokes_out'), drawn\n"
        "before the ones made here. Cull the list to leave some\n"
        "out.\n"
        "Empty = none (default). List Access, Type Hint str."),
    "refine": (
        "Longest mesh edge under the tool, in model units.\n"
        "Coarse meshes are divided there so the form shows.\n"
        "0 = a quarter of the radius (default), -1 = the mesh\n"
        "stays as it is. Point cloud: cell of the surface that\n"
        "is worked, 0 = 1.5 x the point spacing."),
    "objects": (
        "Point clouds only: what trees and houses do.\n"
        "0 there are none, every point is ground: for scans of\n"
        "  models\n"
        "1 they move with the ground under them (default)\n"
        "2 they stay where they are, only the ground moves\n"
        "3 they are removed where you dig or fill"),
    "reset": (
        "True (a Button) removes all strokes made in this\n"
        "component. The ones from 'strokes' stay. Default\n"
        "False."),
    "result": (
        "The modelled terrain, a cloud or a mesh like the input."),
    "strokes_out": (
        "All strokes, one text per stroke, for 'strokes' of\n"
        "another Earthworks (variants) or to save in a panel."),
}
OUTPUT_NAMES = ["result", "cut", "fill", "net", "strokes_out",
                "info"]
SESSION_LIMIT = 1500000


def sticky_state():
    import scriptcontext as sc
    key = "murmeli_earthworks_" + str(COMP.InstanceGuid)
    ses = sc.sticky.get(key)
    if ses is None:
        ses = {"own": saved_strokes(), "pressed": None,
               "opt": None, "asked": None, "live": None,
               "mark": None, "error": None}
        sc.sticky[key] = ses
    return ses


def saved_strokes():
    """Strokes saved in the component, with the .gh file."""
    import base64
    import zlib
    try:
        t = COMP.GetValue("murmeli_strokes", "")
        if not isinstance(t, str) or not t:
            return []
        t = zlib.decompress(base64.b64decode(t)).decode("utf-8")
        return [s for s in map(stroke_from, t.split("\n")) if s]
    except Exception:
        return []


def save_strokes(own):
    import base64
    import zlib
    try:
        t = "\n".join(stroke_text(s) for s in own)
        COMP.SetValue("murmeli_strokes", base64.b64encode(
            zlib.compress(t.encode("utf-8"), 9)).decode()
            if own else "")
    except Exception:
        pass                     # the panel has no file


def cloud_mark(xyz):
    return (xyz.shape[0],) + tuple(np.round(np.concatenate(
        [xyz.min(0), xyz.mean(0)]), 3))


def in_canvas():
    try:
        return COMP.OnPingDocument() is not None
    except Exception:
        return False


def given_strokes():
    out, bad = [], 0
    for t in get_list("strokes"):
        for line in str(t).split("\n"):
            if line.strip():
                st = stroke_from(line)
                out += [st] if st else []
                bad += st is None
    if bad:
        warn("{} text(s) in 'strokes' are not strokes of Earthworks "
             "and were left out.".format(bad))
    return out


def open_session(ses, V, T, before, asked, ref, cloud=None):
    """Opens the session after this solution."""
    opt = ses["opt"]
    if opt is None or ses["asked"] != asked:
        # new inputs win over the settings of the last time
        opt = dict(zip(("b", "r", "h", "s", "z", "contours"),
                       asked))
        for k in ("tint", "points"):
            opt[k] = (ses["opt"] or {}).get(k, True)
        ses["opt"], ses["asked"] = opt, asked
    own = list(ses["own"])
    ses["live"] = True

    def done(strokes, err):
        ses["live"] = None
        ses["error"] = err
        if strokes is not None:
            ses["own"] = strokes
            save_strokes(strokes)
        COMP.ExpireSolution(True)

    def go():
        try:
            V2, T2, held = V, T, True
            if ref >= 0 and cloud is None:
                V2, T2, _, held = refine_to(
                    V, T, ref or opt["r"] / 4.0, None, None,
                    SESSION_LIMIT)
            m = GroundMesh(V2, T2)
            for st in before:
                m.update(m.draw(st))
            pts = None if cloud is None else CloudParts(m, *cloud)
            EarthSession(m, own, opt, done, pts).run()
        except Exception as ex:
            done(None, "{}: {}".format(type(ex).__name__, ex))
    try:
        ui_later(go)
    except Exception as ex:
        ses["live"] = None
        ses["error"] = "{}".format(ex)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    ses = sticky_state()
    s = m_per_unit()
    press = bool(get_opt("start", False, bool))
    was, ses["pressed"] = ses["pressed"], press
    canvas = in_canvas()
    t = load_terrain()
    if t is None:
        remark("Connect a point cloud or mesh to 'terrain', then "
               "press 'start'.")
        out["info"] = "Connect a terrain, then 'start'."
        return out
    ref = get_opt("refine", 0.0, float)
    ground = None
    if t.kind == "cloud":
        if len(t.xyz) < 50:
            warn("The cloud has too few points.")
            return out
        # True and False of older files are 1 and 0
        objects = min(3, max(0, get_opt("objects", WITH, int)))
        key = cloud_mark(t.xyz) + (ref, objects)
        ground = ses.get("ground")
        if ground is None or ground[0] != key:
            ground = (key, CloudGround(t.xyz, max(ref, 0.0),
                                       objects, s))
            ses["ground"] = ground
        ground = ground[1]
        V, T = ground.V, ground.T
        if len(T) == 0:
            warn("No surface could be made from this cloud. Set "
                 "'refine' larger.")
            return out
        mark = key[:7]
    else:
        V, T = t.xyz, triangles(t.faces)
        mark = cloud_mark(V) + (T.shape[0],)
    if get_opt("reset", False, bool) and not ses["live"]:
        ses["own"] = []
        save_strokes([])
    elif not canvas and ses["mark"] not in (None, mark):
        ses["own"] = []          # panel: another terrain
    ses["mark"] = mark
    before = given_strokes()

    size = float(np.ptp(V[:, :2], axis=0).max())
    r = get_opt("radius", 0.0, float)
    if r <= 0:
        r = size / 20.0
        r = round(r, max(0, 1 - int(math.floor(
            math.log10(max(r, 1e-6))))))
    b = min(3, max(0, get_opt("tool", 0, int)))
    asked = (TOOLS[b], r, abs(get_opt("height", 1.0 / s,
                                        float)) or 1.0 / s,
             min(1.0, max(0.02, get_opt("soft", 0.7, float))),
             get_opt("target", None, float),
             max(0.0, get_opt("contours", 0.0, float)))
    if press and not was and not ses["live"]:
        if canvas and was is None:
            remark("'start' was already True when the file "
                   "opened: set it to False and True again.")
        else:
            open_session(ses, V, T, before, asked, ref,
                         None if ground is None else
                         (ground, t.xyz, t.colors))

    # ---- the strokes on this terrain
    todo = before + ses["own"]
    F, argb, note = t.faces, t.argb, ""
    if todo and ref >= 0 and ground is None:
        L = ref or min(st["r"] for st in todo) / 4.0
        n0 = T.shape[0]
        V, T, argb, held = refine_to(
            V, T, L, [stroke_rect(st) for st in todo], argb,
            MAX_TRIS)
        if T.shape[0] != n0:
            F = np.column_stack([T, T[:, 2]])
            note = ", refined from {:,}".format(n0)
        if not held:
            warn("The mesh would get more than {:,} triangles; "
                 "refining stopped. Set 'refine' larger.".format(
                     MAX_TRIS))
    new = V.copy()
    if todo:
        m = GroundMesh(V, T)
        for st in todo:
            m.draw(st)
        new[:, 2] = m.heights()
    dz = new[:, 2] - V[:, 2]
    cut, fill = mesh_volume(V, T, dz)
    if ground is None:
        out["result"] = build_mesh(new, F, argb)
        what = "mesh: {:,} triangles{}".format(T.shape[0], note)
    else:
        xyz, keep = (ground.move(t.xyz, dz) if todo
                     else (t.xyz, None))
        gone = 0 if keep is None else int((~keep).sum())
        left = np.flatnonzero(keep) if gone else None
        out["result"] = make_cloud(
            xyz if left is None else xyz[left], t.colors, left)
        what = "cloud: {:,} points, surface cell {:.3g}\n{}".format(
            len(t.xyz) - gone, ground.cell,
            OBJECT_MODES[ground.mode]) + (
                ", {:,} points removed".format(gone) if gone else "")
    s3 = s ** 3
    out["cut"] = round(abs(cut) * s3, 3)
    out["fill"] = round(abs(fill) * s3, 3)
    out["net"] = round((fill - cut) * s3, 3)
    out["strokes_out"] = [stroke_text(st) for st in todo]
    if ses["error"]:
        warn("Stopped: {}".format(ses["error"]))
        ses["error"] = None
    if todo and not np.abs(dz).max() > 1e-9:
        warn("The strokes do not touch this terrain. 'reset' "
             "removes them.")
    out["info"] = "\n".join([
        "open: drag in the Rhino viewport" if ses["live"]
        else "'start' begins",
        "{} stroke(s), {} from 'strokes'".format(
            len(todo), len(before)),
        what,
        "cut {:,.2f} m3, fill {:,.2f} m3, net {:+,.2f} m3".format(
            max(0.0, out["cut"]), max(0.0, out["fill"]),
            out["net"] + 0.0),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Earthworks", DESCRIPTIONS)
