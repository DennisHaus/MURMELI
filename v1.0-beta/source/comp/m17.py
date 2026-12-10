

DESCRIPTIONS = dict(CONT_DESCRIPTIONS)
DESCRIPTIONS.update({
    "smooth": (
        "Smoothing passes 0-20 (default 3). The result is a\n"
        "smooth curve through the smoothed points."),
    "simplify": (
        "Maximum deviation in model units when removing\n"
        "points (0 = off)."),
})
OUTPUT_NAMES = ["minor", "majors", "heights", "info"]


def _main():
    if globals().get("smooth") is None:
        globals()["smooth"] = 3.0
    return contour_main(True)


safe_run(_main, "Contours", DESCRIPTIONS)
