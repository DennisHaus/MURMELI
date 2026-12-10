

DESCRIPTIONS = dict(CONT_DESCRIPTIONS)
OUTPUT_NAMES = ["minor", "majors", "heights", "info"]

safe_run(lambda: contour_main(False), "Contours", DESCRIPTIONS)
