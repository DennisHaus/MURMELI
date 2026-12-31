from PIL import Image, ImageDraw, ImageFont
P = "../../"
F = "/usr/share/fonts/truetype/liberation/LiberationSans-"
f = ImageFont.truetype(F + "Regular.ttf", 12)
fs = ImageFont.truetype(F + "Regular.ttf", 12)
fb = ImageFont.truetype(F + "Bold.ttf", 14)
T = [
 ("0 Installer", [("", ["00 MURMELI Installer"])]),
 ("1 Import", [
  ("swisstopo", ["01 swisstopo Download", "59 Site Plan",
                 "71 Orthophoto", "79 River Network",
                 "87 Time Travel"]),
  ("Files", ["03 Import LAS LAZ COPC", "04 Import XYZ",
             "05 Import DXF"]),
  ("Scan", ["06 Astra 2 Scan", "67 Astra 2 Rig",
            "82 Handheld Scan"])]),
 ("2 Tools", [
  ("Colour, points", ["02 swisstopo SWISSIMAGE", "08 Point Combiner", "09 Point Thinner",
              "10 Ground Filter", "11 Point Cloud Clipper",
              "12 Point z-Value Max", "13 Point z-Value Min",
              "85 Tree Finder"]),
  ("Meshes", ["14 Cloud to Mesh", "15 Mesh to Cloud",
              "16 Mesh Clipper", "17 Mesh Flipper",
              "18 Mesh to Brep", "19 Mesh to df"]),
  ("Position", ["07 Scan Alignment", "20 Shift to Zero",
                "21 Shift Z to Zero"]),
  ("Print", ["22 Print Tiles", "23 Print Check"]),
  ("2D drawing", ["69 Pattern Fill", "70 Symbols",
                  "72 Overlay", "40 Legend", "66 Chart",
                  "68 Gradient"])]),
 ("3a Spatial Analysis", [
  ("Lines and sections", ["24 Contours", "25 Hachures",
                          "26 Section",
                          "27 Section Series"]),
  ("Surface", ["28 Slope Analysis", "29 Terrain Classes",
               "30 Viewshed", "31 Cut and Fill", "32 Deviation"]),
  ("Water", ["33 Flow Lines", "34 Water Accumulation",
             "35 Watershed"]),
  ("Soil", ["37 Erosion Risk", "36 Wetness Index"])]),
 ("3b Temporal Analysis", [
  ("Wetness", ["38 Wetness Event", "60 Wetness over Time"]),
  ("Water", ["39 Flood", "73 Currents", "56 Bands",
             "80 Web Simulation"]),
  ("Traces", ["55 Traces"]),
  ("Change", ["57 Space-Time Stack", "58 Displacement"]),
  ("Sun", ["84 Sun and Shade"]), ("Hazard", ["86 Run-Out"])]),
 ("4a Spatial Design", [
  ("Relative", ["41 Relative Point", "42 Relative Path",
                "43 Relative Area"]),
  ("Absolute", ["44 Absolute Point", "45 Absolute Path",
                "46 Absolute Surface"]),
  ("Texture and forms", ["47 Smooth", "48 Noise", "49 Wave",
                         "50 Pattern", "51 Stamp", "52 Drape"]),
  ("Route", ["53 Route"]), ("By hand", ["81 Earthworks"])]),
 ("4b Temporal Design", [
  ("Processes", ["54 Erosion", "77 Growth"]),
  ("Sequence", ["74 Phases"]),
  ("Events", ["76 Flood Levels", "75 Space to Be Filled"]),
  ("Feedback", ["78 Adjust"])]),
 ("5 Export", [("", ["61 Export STL", "62 Export Cloud",
                     "63 Export G-code", "64 Export PDF",
                     "65 Export Video", "83 Painted View",
                     "88 Painted Film"])]),
 ("Legacy (Rhino 7, not in the plug-in)", [
  ("", ["L1 DXF R7", "L2 STL R7"])]),
]

import glob, os
keys = {os.path.basename(p)[:-4].split("_")[0]: p
        for p in glob.glob(P + "icons/png_48/*.png")}
CW, RH, W = 150, 100, 960
H = 60
for tab, groups in T:
    H += 40
    for g, items in groups:
        H += (18 if g else 0) + RH * ((len(items) + 5) // 6)
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
d.text((20, 20), "MURMELI 1.0", fill="black", font=fb)
y = 60
for tab, groups in T:
    d.text((20, y), tab, fill="black", font=fb)
    d.line((20, y + 20, W - 20, y + 20), fill="black")
    y += 32
    for g, items in groups:
        if g:
            d.text((20, y), g, fill=(120, 120, 120), font=fs)
            y += 18
        for i, it in enumerate(items):
            k, name = it.split(" ", 1)
            x = 20 + CW * (i % 6)
            yy = y + RH * (i // 6)
            p = keys[k]
            im = Image.open(p).convert("RGBA")
            sm = Image.open(p.replace("png_48", "png_24")) \
                .convert("RGBA")
            img.paste(im, (x, yy), im)
            img.paste(sm, (x + 64, yy + 12), sm)
            d.text((x, yy + 58), k + "  " + name, fill="black",
                   font=f)
        y += RH * ((len(items) + 5) // 6)
    y += 8
img.save(P + "MURMELI_1.0_overview.png")
print(img.size)
