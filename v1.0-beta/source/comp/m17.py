

DESCRIPTIONS = dict(CONT_DESCRIPTIONS)
DESCRIPTIONS.update({
    "smooth": (
        "Smoothing passes 0-20 (default 2). Rounds off the\n"
        "small steps of the lines; the result is a smooth\n"
        "curve. 0 = raw polylines. For calmer lines on a\n"
        "larger scale use 'generalize'."),
    "simplify": (
        "Removes points that lie closer than this distance\n"
        "(model units) to the simplified line. Default 0 =\n"
        "off. Try 1/1000 to 1/200 of the model width; larger\n"
        "values give coarse, angular lines."),
    "generalize": (
        "Smooths the terrain before the lines are drawn:\n"
        "forms smaller than about this size (model units)\n"
        "disappear, the large shapes stay. Default 0 = off.\n"
        "Try 1/100 of the model width (e.g. 20 for a 2 km\n"
        "model in metres); 1/20 gives very calm lines."),
    "drop_small": (
        "True = remove lines shorter than 'min_length',\n"
        "e.g. the many small rings on flat ground.\n"
        "Default False."),
    "min_length": (
        "Shortest line kept when 'drop_small' is True, in\n"
        "model units. Default: 5 % of the model width."),
})
OUTPUT_NAMES = ["minor", "majors", "heights", "info"]


def _main():
    return contour_main(True)


safe_run(_main, "Contours", DESCRIPTIONS)
