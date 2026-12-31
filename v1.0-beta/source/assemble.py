import os, re, shutil
M = os.path.dirname(os.path.abspath(__file__)) + "/"
C, L = M + "comp/", M + "lib/"
R = lambda f: open(f).read()
lib = {k: R(L + k + ".py") for k in
       ("base", "edit", "tri", "ana", "hydro", "solid", "stl", "reg",
        "slicer", "hydro2", "film")}
part = {k: R(C + k + ".py") for k in
        ("imp_common", "cont_common", "sec_common", "water_helpers",
         "zcommon", "gen_common", "tile_common", "ortho_common",
         "map_pick", "td_common", "vt_common", "web_link",
         "earth_core", "earth_cloud", "earth_ui", "paint",
         "paint_ana", "paint_view", "sun_common")}
part["web_link"] = part["web_link"].replace("@@JS@@", ",\n".join(
    '    "%s": r"""\n%s"""' % (k, R(C + "web/" + k + ".js"))
    for k in ("link", "pulse", "ground", "debris", "rivers_first",
              "rivers", "lidar", "climate", "retention")))
# No '# r:' lines: MURMELI installs its packages itself (lib/boot.py,
# once, into ~/.rhinocode/murmeli-site). The boot code goes right
# after the docstring, before the first import of numpy.
BOOT = R(L + "boot.py")


def finish(src):
    """Drop '# r:' lines, put the package boot after the
    docstring."""
    body = "".join(l for l in src.splitlines(True)
                   if not l.startswith("# r:"))
    a = body.index('"""')
    b = body.index('"""', a + 3) + 3
    return body[:b] + "\n" + BOOT + body[b:]


REQ = ""
W = ["ana", "tri", "hydro", "hydro2", "water_helpers", "film"]
D = ["tri", "edit"]
comps = [
 ("03_import_las", "# r: laspy\n# r: lazrs\n", "h01", "m01",
  ["imp_common", "ortho_common"]),
 ("04_import_xyz", "", "h03", "m03", ["imp_common", "ortho_common"]),
 ("05_import_dxf", "", "h05", "m05", ["imp_common"]),
 ("01_swisstopo_download", "", "h_download", "m_download",
  ["ortho_common", "map_pick"]),
 ("02_swissimage_colour", "", "h_colorize", "m_colorize",
  ["imp_common", "ortho_common"]),
 ("07_scan_alignment", "", "h_align", "m_align", ["tri", "reg"]),
 ("08_point_combiner", "", "h08", "m08", []),
 ("09_point_thinner", "", "h09", "m09", []),
 ("10_ground_filter", "", "h_ground", "m_ground", []),
 ("11_point_clipper", "", "h_point_clipper", "m_point_clipper",
  ["tri"]),
 ("12_point_zmax", "", "h10", "m10", ["zcommon"]),
 ("13_point_zmin", "", "h11", "m11", ["zcommon"]),
 ("14_cloud_to_mesh", "", "h_cloudmesh", "m_cloudmesh",
  ["tri", "edit"]),
 ("15_mesh_to_cloud", "", "h_meshcloud", "m_meshcloud",
  ["tri", "edit"]),
 ("16_mesh_clipper", "", "h_mesh_clipper", "m_mesh_clipper", []),
 ("17_mesh_flipper", "", "h07", "m07", []),
 ("18_mesh_to_brep", "", "h15", "m15", []),
 ("19_mesh_to_df", "", "h14", "m14", ["tri", "edit"]),
 ("20_shift_to_zero", "", "h12", "m12", []),
 ("21_shift_z_to_zero", "", "h13", "m13", []),
 ("22_print_tiles", "", "h27", "m27",
  ["tri", "edit", "solid", "stl"]),
 ("23_print_check", "", "h_check", "m_check", []),
 ("24_contours", "", "h17", "m17", ["tri", "cont_common"]),
 ("25_hachures", "", "h_hach", "m_hach", W),
 ("26_section", "", "h18", "m18",
  ["ana", "tri", "edit", "film", "sec_common"]),
 ("27_section_series", "", "h19", "m19",
  ["ana", "tri", "edit", "film", "sec_common"]),
 ("28_slope_analysis", "", "h20", "m20", ["ana", "tri"]),
 ("29_terrain_classes", "", "h_classes", "m_classes", ["ana", "tri"]),
 ("30_viewshed", "", "h_view", "m_view", ["ana", "tri"]),
 ("31_cut_fill", "", "h24", "m24", ["ana", "tri"]),
 ("32_deviation", "", "h_dev", "m_dev", ["tri", "ana"]),
 ("33_flow_lines", "", "h21", "m21", W),
 ("34_water_accumulation", "", "h22", "m22", W),
 ("35_watershed", "", "h23", "m23", W),
 ("40_legend", "", "h_legend", "m_legend", ["ana"]),
 ("36_wetness_index", "", "h_wet", "m_wet", W),
 ("37_erosion_risk", "", "h_rusle", "m_rusle",
  W + ["map_pick", "vt_common"]),
 ("38_wetness_event", "", "h_soil", "m_soil", W),
 ("39_flood", "", "h_flood", "m_flood", W),
 ("60_wetness_over_time", "", "h_wetp", "m_wetp", W),
 ("80_web_simulation", "", "h_websim", "m_websim",
  W + ["td_common", "imp_common", "map_pick", "vt_common",
       "web_link"]),
 ("73_currents", "", "h_currents", "m_currents", W),
 ("74_phases", "", "h_phases", "m_phases", W + ["td_common"]),
 ("75_space_to_be_filled", "", "h_spacefill", "m_spacefill",
  D + W + ["td_common"]),
 ("76_flood_levels", "", "h_floodlevels", "m_floodlevels",
  D + W + ["td_common"]),
 ("77_growth", "", "h_growth", "m_growth", W + ["td_common"]),
 ("78_adjust", "", "h_adjust", "m_adjust", D + W + ["td_common"]),
 ("59_site_plan", "", "h_site", "m_site",
  ["ana", "tri", "map_pick", "vt_common", "cont_common"]),
 ("55_traces", "", "h_traces", "m_traces", W),
 ("56_bands", "", "h_bands", "m_bands", W),
 ("57_space_time_stack", "", "h_stack", "m_stack",
  ["tri", "edit"]),
 ("58_displacement", "", "h_disp", "m_disp",
  ["ana", "tri", "edit"]),
 ("66_chart", "", "h_chart", "m_chart", []),
 ("41_relative_point", "", "c41", "c41_main", D),
 ("42_relative_path", "", "c42", "c42_main", D),
 ("43_relative_area", "", "c43", "c43_main", D),
 ("44_absolute_point", "", "c44", "c44_main", D),
 ("45_absolute_path", "", "c45", "c45_main", D),
 ("46_absolute_surface", "", "c46", "c46_main", D),
 ("47_smooth", "", "c49", "c49_main", D),
 ("48_noise", "", "c47", "c47_main", D + ["gen_common"]),
 ("49_wave", "", "c48", "c48_main", D + ["gen_common"]),
 ("50_pattern", "", "c51", "c51_main", D + ["tile_common"]),
 ("51_stamp", "", "c52", "c52_main", D + ["tile_common"]),
 ("52_drape", "", "h_drape", "m_drape", D),
 ("53_route", "", "c50", "c50_main", D),
 ("81_earthworks", "", "h_earth", "m_earth",
  D + ["earth_core", "earth_cloud", "earth_ui"]),
 ("54_erosion", "", "h_erosion", "m_erosion",
  D + ["ana", "hydro", "hydro2", "imp_common", "film"]),
 ("61_export_stl", "", "h26", "m26", ["stl"]),
 ("62_export_cloud", "", "h_expcloud", "m_expcloud", []),
 ("63_export_gcode", "", "h_gcode", "m_gcode",
  ["tri", "hydro", "slicer"]),
 ("64_export_pdf", "", "h_pdf", "m_pdf", ["tri", "edit", "hydro"]),
 ("68_gradient", "", "h_gradient", "m_gradient", ["ana"]),
 ("69_pattern_fill", "", "h_pattern", "m_pattern", ["tri", "edit"]),
 ("70_symbols", "", "h_symbols", "m_symbols", []),
 ("71_orthophoto", "", "h_ortho", "m_ortho",
  ["ortho_common", "map_pick"]),
 ("72_overlay", "", "h_overlay", "m_overlay",
  ["tri", "edit", "map_pick"]),
 ("79_river_network", "", "h_rivers", "m_rivers",
  ["ana", "tri", "edit", "map_pick", "vt_common"]),
 ("83_painted_view", "# r: pillow\n", "h_paint", "m_paint",
  ["tri", "edit", "earth_cloud", "paint", "paint_ana",
   "paint_view"]),
 ("84_sun_and_shade", "", "h_sun", "m_sun",
  ["ana", "tri", "film", "sun_common"]),
 ("85_tree_finder", "", "h_trees", "m_trees",
  ["ana", "tri"]),
 ("86_run_out", "", "h_runout", "m_runout",
  ["ana", "tri", "film", "sun_common"]),
 ("87_time_travel", "", "h_past", "m_past",
  ["ana", "tri", "film", "ortho_common", "map_pick"]),
 ("88_painted_film", "# r: imageio-ffmpeg\n# r: pillow\n",
  "h_pfilm", "m_pfilm",
  ["ana", "tri", "edit", "earth_cloud", "paint", "paint_ana",
   "paint_view", "sun_common"]),
 ("65_export_video", "# r: imageio-ffmpeg\n# r: pillow\n", "h_video",
  "m_video", ["ana", "tri", "edit", "film"]),
]
out = M + "../scripts/"
os.makedirs(out, exist_ok=True)
for name, req, h, m, deps in comps:
    src = REQ + req + R(C + h + ".py") + lib["base"]
    for d in [d for i, d in enumerate(deps) if d not in deps[:i]]:
        src += lib[d] if d in lib else part[d]
    src += R(C + m + ".py")
    if not src.endswith("\n"):
        src += "\n"
    src = finish(src)
    open(out + "MURMELI_%s.py" % name, "w").write(src)
open(out + "MURMELI_06_astra2_scan.py", "w").write(
    finish(R(C + "astra2_standalone.py")))
# 67 Astra 2 Rig: the rig file with the camera core of 06
_a = R(C + "astra2_standalone.py")


def _core(tag, src=None):
    s = src or _a
    i = re.search(r"^# >>> " + tag + r"[ \n]", s, re.M).start()
    j = re.search(r"^# <<< " + tag + r"\n", s, re.M).start()
    return s[i:j]


_rig = R(C + "astra2_rig.py").replace(
    "# @@CORE@@\n", _core("core") + "\n" + _core("core2"))
open(out + "MURMELI_67_astra2_rig.py", "w").write(finish(_rig))
# 82 Handheld Scan: camera core of 06, fits of 67, scan engine
_hand = R(C + "astra2_hand.py").replace(
    "# @@CORE@@\n", _core("core") + "\n" + _core("core2")
    + "\n" + _core("core3", R(C + "astra2_rig.py"))).replace(
    "# @@ENGINE@@\n", R(C + "scan_engine.py"))
open(out + "MURMELI_82_handheld_scan.py", "w").write(
    finish(_hand))
print(len(comps) + 3, "scripts built")
