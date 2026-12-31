
# ================================================= component

DESCRIPTIONS = {
    "terrain": (
        "Terrain: mesh, Brep or point cloud. In a cloud, what\n"
        "stands above the ground is painted as trees.\n"
        "Colours (SWISSIMAGE, analyses) come in with 'own'.\n"
        "Settings: List Access, Type Hint GeometryBase."),
    "trees": (
        "Trees, optional: point clouds, meshes, or points, one\n"
        "tree for each (Growth, Site Plan). List Access."),
    "houses": (
        "Houses, walls, bridges, optional: meshes, Breps or\n"
        "clouds. Meshes have sharp edges and look better near\n"
        "the camera. List Access."),
    "water": (
        "Water, optional: meshes (Flood, Flood Levels) or\n"
        "closed curves of lakes and rivers. List Access."),
    "around": (
        "Terrain of the surroundings, optional and coarse, for\n"
        "example swissALTI3D of a large area thinned to 20 or\n"
        "30 m: the mountains behind and their shadows. It may\n"
        "lie under 'terrain'. Without it the edge of the\n"
        "terrain fades into mist. List Access."),
    "view": (
        "0 = what the Rhino viewport shows, in perspective\n"
        "    (default)\n"
        "1 = bird's-eye view, from the south-west if 'eye' and\n"
        "    'look' are empty\n"
        "2 = first person, 1.7 m above the ground at 'eye'"),
    "camera": (
        "View 0: name of a Named View in Rhino. Empty (default)\n"
        "= the active viewport, else the Perspective one."),
    "eye": (
        "View 1: where the camera is. View 2: where you stand,\n"
        "the height is taken from the terrain. Empty = chosen\n"
        "for you."),
    "look": (
        "Where the camera looks. Empty = the middle of the\n"
        "terrain (view 1) or its highest point (view 2)."),
    "lens": (
        "Focal length in mm, as in the Rhino camera. Smaller =\n"
        "wider. 0 = the viewport's own, 35 for bird's-eye, 24\n"
        "for first person (default)."),
    "manner": (
        "0 light: soft, unpainted\n"
        "1 Segantini: threads of pure colour (default)\n"
        "2 Kirchner: angular planes, dark contours\n"
        "3 Turner: watercolour, blue morning\n"
        "4 Hodler: calm planes, blue contour, long clouds\n"
        "5 woodblock: flat colours, thin lines\n"
        "6 Turner: watercolour, red evening\n"
        "7 pencil: hatching and contours on paper\n"
        "8 points: a point cloud on black\n"
        "9 points, white: a point cloud on white paper"),
    "manner2": (
        "Other manners to mix with the first, 0 to 9 as above:\n"
        "one, or a list of up to four. Empty = none (default)."),
    "blend": (
        "Share of the other manners, 0 to 1. One number = all\n"
        "of them together, a list = one for each. The first\n"
        "manner gets the rest. Empty = equal shares (default)."),
    "blend_by": (
        "How the two are mixed:\n"
        "0 = overlay (default): all on top of each other over\n"
        "    the whole picture, colours, strokes and contours\n"
        "1 = distance: the first in front, the last far away\n"
        "2 = parts: land in the first, sky in the last, trees\n"
        "    and houses in the one between\n"
        "3 = colours only: painted like the first, with the\n"
        "    colours of all\n"
        "4 = patches: they change from place to place"),
    "paint_map": (
        "Map of an analysis, painted into the ground: the\n"
        "'mesh' of Wetness Index, Wetness Event, Flood,\n"
        "Erosion Risk ... It becomes pigment of the manner, a\n"
        "blue wash in Turner, blue planes in Kirchner, the blue\n"
        "pencil in the sketch. Dark colours count as much,\n"
        "light ones as little. List Access."),
    "map_share": (
        "Strength of the map, 0 to 1 (default 0.75)."),
    "map_flip": (
        "True = light colours of the map count as much. Default\n"
        "False."),
    "map_colours": (
        "True = the map keeps its own colours, for maps with\n"
        "several classes. Default False."),
    "lines": (
        "Lines on the ground, painted with the brush: 'lines'\n"
        "and 'streams' of Flow Lines, rivers, contours, paths.\n"
        "They get wider along their way. List Access."),
    "line_share": (
        "Strength of the lines: 0 = none, 0.4 = pale, 0.75 =\n"
        "default, 1 = full, above 1 also wider, up to 3."),
    "line_density": (
        "Share of the lines that are drawn, 0 to 1 (default 1 =\n"
        "all). The long ones stay, spread over the site, so 0.1\n"
        "leaves the main ways of the water. For more lines\n"
        "lower 'spacing' in Flow Lines."),
    "draw": (
        "Analyses MURMELI works out itself and draws into the\n"
        "picture. 1 hachures, 2 contours, 3 slope angle, 4\n"
        "aspect, 5 hollows and ridges, 6 heights. Several are\n"
        "possible. Empty or 0 = none (default). List Access."),
    "draw_share": (
        "Strength of each analysis in 'draw', in the same\n"
        "order: 0 to 1, for hachures and contours up to 2\n"
        "(bolder). Empty = 0.75. The last one counts for the\n"
        "rest. List Access."),
    "draw_step": (
        "Height between two contours, or two rows of hachures,\n"
        "in model units. 0 = fitted to the view (default)."),
    "slope_from": (
        "Limits of the slope classes in degrees. Empty = 30,\n"
        "35, 40, 45 (yellow, orange, red, violet). For gentle\n"
        "ground e.g. 5, 10, 20. List Access."),
    "line_width": (
        "Width of the lines at their end in model units. 0 =\n"
        "fitted to the terrain (default)."),
    "sun_dir": (
        "Direction of the sun in degrees from north, 90 = east,\n"
        "180 = south. Look towards it for glow, away from it\n"
        "for clear colours. Empty = as the manner; Kirchner and\n"
        "Hodler take it from the side."),
    "sun_alt": (
        "Height of the sun in degrees. 5 to 15 = long shadows,\n"
        "60 = noon in summer. Empty = as the manner."),
    "haze": (
        "Air between you and the far things. 0 = clear, 1 = as\n"
        "the manner (default), 3 = thick mist."),
    "relief": (
        "How much light and shade model the hills and hollows of\n"
        "the ground. 1 = default, 0 = only as steep as they are,\n"
        "2 = strong; helps on flat meadows. Kirchner also draws\n"
        "dark sweeps along the slopes."),
    "clouds": (
        "Share of the sky with clouds, 0 to 1. Empty = as the\n"
        "manner."),
    "snow": (
        "Snow on the ground above this height, in model units,\n"
        "not on steep rock. Empty = no snow (default)."),
    "own": (
        "How much of the colours of terrain, trees and houses\n"
        "stays: 0 = only the palette of the manner, 1 = only\n"
        "their own (default 0.4). Without colours no effect."),
    "brush": (
        "Size of the strokes. 0.5 = fine, 2 = broad and more\n"
        "abstract (default 1)."),
    "palette": (
        "Path of an image (JPG or PNG) whose colours the\n"
        "picture takes on: a painting, a photograph, a postcard\n"
        "of the place. Strokes and light stay those of the\n"
        "manner. Empty = none (default)."),
    "palette_share": (
        "How far the colours go over, 0 to 1 (default 0.75)."),
    "seed": "Another number = other strokes and clouds (default 1).",
    "width": (
        "Width of the picture in pixels, 400 to 6000 (default\n"
        "2400 = 20 cm at 300 dpi). The strokes keep their size\n"
        "in the picture. Try with 1000 first, it is quicker."),
    "ratio": (
        "Width divided by height (default 1.6). 1 = square,\n"
        "3 = panorama, 0.7 = upright."),
    "folder": "Target folder (default: Desktop).",
    "name": "File name without extension (default: the manner).",
    "show": (
        "True (default) = the picture opens in the picture\n"
        "viewer of the computer when it is done."),
    "render": (
        "Connect a Button. Pressing it paints the picture, in\n"
        "about 5 to 30 seconds."),
    "picture": "Path of the picture (PNG).",
    "setup": (
        "The whole setting as a short text, for 'setup' of\n"
        "Painted Film. It is there without 'render'."),
}
OUTPUT_NAMES = ["picture", "setup", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    if not resolve(raw_items("terrain")):
        remark("Connect a terrain and a Button to 'render'.")
        out["info"] = "Connect a terrain, then press 'render'."
        return out
    import scriptcontext as sc
    key = "murmeli_painted_" + str(COMP.InstanceGuid)
    # the whole setting, for Painted Film
    i = min(len(NAMES) - 1, max(0, get_opt("manner", 1, int)))
    sc.sticky[key + "_setup"] = {
        "items": dict((n, raw_items(n)) for n in SCENE_ITEMS),
        "opts": dict((n, globals().get(n)) for n in SCENE_OPTS)}
    out["setup"] = "{} | {} | {}".format(SETUP_PREFIX, NAMES[i],
                                         key + "_setup")
    if not get_opt("render", False, bool):
        last = sc.sticky.get(key)
        if last:
            out["picture"], out["info"] = last
        else:
            out["info"] = "Press 'render' to paint the picture."
        return out
    folder = str(globals().get("folder") or "").strip() or \
        os.path.join(os.path.expanduser("~"), "Desktop")
    if not os.path.isdir(folder):
        error("Set 'folder' to an existing folder.")
        return out
    unit = m_per_unit()
    rng = np.random.default_rng(abs(get_opt("seed", 1, int)))
    r = scene(unit, rng)
    if r is None:
        return out
    g, things = r
    a, title, said = compose(g, things, unit, rng, {}, {})
    show_progress(0.95, "saving")
    from PIL import Image
    name = str(globals().get("name") or "").strip() or \
        "MURMELI " + title
    path = os.path.join(folder, name + ".png")
    n = 2
    while os.path.exists(path):
        path = os.path.join(folder, "{} {}.png".format(name, n))
        n += 1
    Image.fromarray(np.rint(a).astype(np.uint8)).save(
        path, dpi=(300, 300))
    out["picture"] = path
    out["info"] = "\n".join(said + [
        "time: {:.1f} s".format(time.time() - T0), path])
    sc.sticky[key] = (path, out["info"])
    if get_opt("show", True, bool):
        open_picture(path)
    return out


safe_run(main, "Painted View", DESCRIPTIONS)
