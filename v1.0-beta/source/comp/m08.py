

DESCRIPTIONS = {
    "clouds": (
        "Point clouds and/or points to combine. Connect any\n"
        "number of wires (hold Shift) (List Access)."),
    "cloud": "Combined point cloud.",
    "count": "Number of points.",
}
OUTPUT_NAMES = ["cloud", "count", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    xyz, colors = load_cloud("clouds")
    if xyz is None:
        remark("Connect point clouds or points to 'clouds'.")
        out["info"] = "Connect points."
        return out
    out["cloud"] = make_cloud(xyz, colors)
    out["count"] = int(xyz.shape[0])
    out["info"] = "{:,} points, colours: {}".format(
        xyz.shape[0], "yes" if colors is not None else "no")
    return out


safe_run(main, "Combine", DESCRIPTIONS)
