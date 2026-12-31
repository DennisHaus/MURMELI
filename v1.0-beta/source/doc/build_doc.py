"""MURMELI 1.0 beta documentation (A4 PDF), in the layout of
250818_Documentation.pdf: ribbon strips, component name, text."""
import json
import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import Color, black
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate,
                                Paragraph, Spacer, Image, PageBreak,
                                Flowable, KeepTogether, CondPageBreak)
from reportlab.lib.styles import ParagraphStyle
from PIL import Image as PImage

PKG, TMP, OUT = sys.argv[1:4]     # package, work folder, pdf
LF = "/usr/share/fonts/truetype/liberation/LiberationSans-"
pdfmetrics.registerFont(TTFont("Sans", LF + "Regular.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Bold", LF + "Bold.ttf"))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold")
GREY = Color(0.45, 0.45, 0.45)
IC = os.path.join(PKG, "icons", "png_48", "")
W, H = A4
M = 36
X_ICON = 170
X_TEXT = 200
TEXT_W = W - M - X_TEXT

st_title = ParagraphStyle("t", fontName="Sans", fontSize=20, leading=24)
st_sub = ParagraphStyle("s", fontName="Sans", fontSize=8.5, leading=11)
st_body = ParagraphStyle("b", fontName="Sans", fontSize=9, leading=12.2)
st_head = ParagraphStyle("h", fontName="Sans", fontSize=9, leading=12.2,
                         spaceBefore=4)
st_tab = ParagraphStyle("tab", fontName="Sans", fontSize=15, leading=19)
st_name = ParagraphStyle("n", fontName="Sans", fontSize=9, leading=12)
st_text = ParagraphStyle("x", fontName="Sans", fontSize=8.5, leading=11.4)
st_io = ParagraphStyle("io", fontName="Sans", fontSize=7, leading=9,
                       textColor=GREY)
st_sec = ParagraphStyle("sec", fontName="Sans", fontSize=8, leading=10,
                        textColor=GREY)

# ------------------------------------------------------------ content
comps = {c["num"]: c for c in json.load(open(os.path.join(TMP, "comps.json")))}
extra = json.load(open(os.path.join(TMP, "io_extra.json")))
comps["00"] = dict(num="00", name="MURMELI Installer", ins=extra["00"][0],
                   outs=extra["00"][1], summary=(
    "Installs all MURMELI 1.0 components in one step and puts a copy "
    "of itself into 0 Installer for later updates. Files that are up to "
    "date are left alone; with 'overwrite' set to False, files you "
    "changed yourself are kept. 'remove_old' moves the files of "
    "MURMELI 0.8 and 0.9 into the folder MURMELI_0.x_backup. 'icons' "
    "chooses the ribbon icons: 0 is black on Windows and follows the "
    "light or dark mode on macOS, "
    "1 black, 2 white."))
comps["06"] = dict(num="06", name="Astra 2 Scan", ins=extra["06"][0],
                   outs=extra["06"][1], summary=(
    "Streams a coloured point cloud from an Orbbec Astra 2 depth camera "
    "(or another camera of the Orbbec SDK v2) into Grasshopper, live or "
    "as single snapshots, e.g. to scan a sand model. 'orientation' sets "
    "where it looks: 1 straight down (default), 2 up, 3 to 6 along +X, "
    "-X, +Y, -Y. With 'quality' 1 "
    "the camera runs in its high resolution depth mode (1600 x 1200) "
    "with a depth unit of 0.1 mm; a snapshot averages 'frames' depth "
    "images, removes stray points at edges and gives one point per "
    "depth pixel, coloured from the colour image. The cloud is at real "
    "size (1:1 in model units). 'record' takes 'count' clouds, one "
    "every 'interval' seconds, for Space-Time Stack ('steps', 'times') "
    "or as a film for Export Video. The camera runs in the background, "
    "so Rhino stays responsive."))
comps["67"] = dict(num="67", name="Astra 2 Rig", ins=extra["67"][0],
                   outs=extra["67"][1], summary=(
    "Two or more Astra 2 cameras over one model, merged into one point "
    "cloud. The cameras take turns: while one scans, the lasers of the "
    "others are off, so their dot patterns do not disturb each other. "
    "'calibrate' works out where the cameras are, from three to six "
    "balls on the table ('targets', diameter in mm) or, with 'targets' "
    "0, from the model itself; the result is saved next to the "
    "Grasshopper file. Two cameras at opposite corners, 45 to 60 "
    "degrees above the table, see all four walls of a box aligned with "
    "the table."))
comps["82"] = dict(num="82", name="Handheld Scan",
                   ins=extra["82"][0], outs=extra["82"][1], summary=(
    "Walk round a model with one Astra 2 in your hand. The camera is "
    "followed by the shape of what it sees (SLAM) and every scan joins "
    "the ones before. Stops (default): hold still for a second at a new "
    "place and the scan is taken by itself, with a sound; several frames "
    "are averaged. 'continuous': scans are taken while you move slowly. "
    "With 'run' False or 'finish' all scans are fitted to each other at "
    "once and merged into one cloud at real size, with the table as the "
    "XY plane. Stay 0.6 to 1.2 m away; put a few blocks or balls round "
    "very even models. When the position is lost, go back to a place "
    "already scanned, or hold still and it is searched by shape."))
comps["68"] = dict(num="68", name="Gradient", ins=extra["68"][0],
                   outs=extra["68"][1], summary=(
    "Colours point clouds and meshes along a gradient of two or more "
    "colours between 'minimum' and 'maximum', like Grasshopper's "
    "Gradient; a point cloud stays one object. The value of a point is "
    "its height, x, y or the brightness of its colours, or a number "
    "from 'values'. Connect the mesh and the 'legend' of a MURMELI "
    "analysis to give it other colours: the colours are read back into "
    "the numbers of the legend's range. 'bands' makes steps; "
    "'new_legend' goes to Legend."))
FIX = {
    "11": ("Splits a point cloud into the points inside and outside a "
           "clipping geometry: inside or outside a closed mesh, Brep, box "
           "or SubD; inside or outside closed curves in plan; below or "
           "above an open mesh or surface. Colours are kept. Works on "
           "millions of points."),
    "14": ("Builds a terrain mesh from a point cloud. Unlike a plain "
           "Delaunay mesh of all points, it thins the points evenly, "
           "skips long triangles across gaps and keeps the mesh light. "
           "For a terrain model (DTM) import only class 2 (ground), or run "
           "the Ground Filter first. Mode 0, grid: a regular quad mesh "
           "with the mean height per cell, small holes filled; best for "
           "analysis and 3D printing. Mode 1, TIN: triangles through the "
           "lowest point per cell; keeps breaklines and detail."),
    "15": ("Turns meshes (or Breps) into a point cloud, the reverse of "
           "Cloud to Mesh. Vertex colours carry over. Use it to merge a "
           "designed terrain with scans, to send a design to Export Cloud "
           "or to feed tools that work on clouds. Mode 0, grid: one point "
           "per cell, seen from above, like an airborne scan. Mode 1, "
           "surface: points spread evenly over every face, walls and "
           "overhangs included, like a terrestrial scan."),
    "25": ("Hachures (Schraffen) after Lehmann, Imhof and the flowline "
           "method of Samsonov (2014): curved strokes that follow the "
           "steepest descent, in rows between contour levels, evenly "
           "spaced. Where strokes spread apart new ones are inserted, "
           "where they run together they stop, and hilltops get strokes "
           "traced uphill. Spacing and row height follow the map scale. "
           "Style 0: the steeper, the darker (Lehmann). Style 1: darker "
           "away from the light in the north-west. Style 2: width by "
           "slope, colour by the direction the slope faces. With the "
           "'field' of Erosion Risk the strokes get heavier where more "
           "soil is lost; with the 'field' of Erosion, strokes mark where "
           "soil is carried away and dots where it is laid down. 'heads' "
           "2 adds arrows at the foot of every stroke. Several 'states' "
           "(e.g. of Erosion) give a film."),
    "56": ("Many runs instead of one line: the rain is simulated again "
           "and again, from a light shower to a heavy storm, on dry and "
           "on wet ground. Counting how often each place is under water "
           "turns the many shorelines into a band, from 'always wet' "
           "(indigo) to 'wet only once' (pale). Its two edges are the "
           "envelope: 'ever wet' and 'always wet'. Model 0 fills the "
           "depressions with the runoff (fast, as Water Accumulation); "
           "model 1 lets shallow water flow over the terrain (as Flood, "
           "about a minute per run)."),
}
src = open(os.path.join(PKG, "source", "userobjects",
                        "overview.py")).read()
ns = {}
exec(src[src.index("T = ["):src.index("\nimport glob")], ns)
TABS = [t for t in ns["T"] if not t[0].startswith("Legacy")]


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


class Entry(Flowable):
    """Section label | icon | name, text, inputs and outputs."""

    def __init__(self, sec, c):
        Flowable.__init__(self)
        self.sec = sec
        self.c = c
        txt = FIX.get(c["num"], c["summary"])
        self.ps = [
            Paragraph("<b>%s</b>&nbsp;&nbsp;<font color='#777777'>%s</font>"
                      % (esc(c["name"]), c["num"]), st_name),
            Paragraph(esc(txt), st_text),
            Paragraph("In: %s<br/>Out: %s" % (
                esc(", ".join(c["ins"]) or "none"),
                esc(", ".join(c["outs"]))), st_io)]
        self.sp = Paragraph(esc(sec), st_sec) if sec else None

    def wrap(self, aw, ah):
        h = 0
        for i, p in enumerate(self.ps):
            h += p.wrap(TEXT_W, 1e6)[1] + (2 if i else 1)
        self.h = max(h, 26) + 11
        if self.sp:
            self.sp.wrap(X_ICON - M - 10, 1e6)
        return aw, self.h

    def draw(self):
        cv = self.canv
        y = self.h - 2
        if self.sp:
            self.sp.drawOn(cv, 0, y - self.sp.height)
        cv.drawImage(IC + icon_file(self.c["num"]), X_ICON - M,
                     y - 21, 21, 21, mask="auto")
        for i, p in enumerate(self.ps):
            y -= p.height + (2 if i else 1)
            p.drawOn(cv, X_TEXT - M, y)


def icon_file(num):
    for f in os.listdir(IC):
        if f.startswith(num + "_"):
            return f
    raise KeyError(num)


def strip(path, max_w, scale=0.5):
    im = PImage.open(path)
    w, h = im.size[0] * scale, im.size[1] * scale
    if w > max_w:
        h, w = h * max_w / w, max_w
    return Image(path, w, h, hAlign="LEFT")


def footer(cv, doc):
    cv.saveState()
    cv.setFont("Sans", 7)
    cv.setFillColor(GREY)
    cv.drawString(M, 22, "MURMELI 1.0 beta  ·  Documentation  ·  "
                  "December 2026")
    cv.drawRightString(W - M, 22, str(doc.page))
    cv.restoreState()


S = os.path.join(TMP, "")
story = []
P = lambda t, s=st_body: story.append(Paragraph(t, s))
P("Murmeli Plugin 1.0 beta", st_title)
P("(Rhino 8)", st_sub)
story.append(Spacer(1, 12))
P("Developed at ETH Zurich<br/>"
  "LVML &amp; Chair of Landscape Architecture Prof. Martina Voser<br/>"
  "Version 1.0 by Dennis Häusler<br/>"
  "Up to version 0.9 by Dennis Häusler, Matthias Vollmer, "
  "Nathan Loretan", st_sub)
story.append(Spacer(1, 8))
P("Copyright ETH Zurich, license: MIT<br/>dennishaus.github.io/MURMELI", st_sub)
story.append(Spacer(1, 10))
# ribbon in two rows
row1 = PImage.new("RGB", (1, 1))
ims = [PImage.open(S + "strip_%s.png" % t.split()[0]) for t, _ in TABS]
for k, part in enumerate((ims[:4], ims[4:])):
    wsum = sum(i.width for i in part) + 10 * (len(part) - 1)
    row = PImage.new("RGB", (wsum, part[0].height), "white")
    x = 0
    for i in part:
        row.paste(i, (x, 0))
        x += i.width + 10
    row.save(S + "row%d.png" % k)
r0 = PImage.open(S + "row0.png").width
r1 = PImage.open(S + "row1.png").width
sc = (W - 2 * M) / max(r0, r1)
for k in (0, 1):
    story.append(strip(S + "row%d.png" % k, W - 2 * M, sc))
    story.append(Spacer(1, 6))
story.append(Spacer(1, 14))
INTRO = (
    "The plug-in is structured in 0 Installer, 1 Import, 2 Tools, "
    "3a Spatial Analysis, 3b Temporal Analysis, 4a Spatial Design, "
    "4b Temporal Design and 5 Export. Version 1.0 beta has 88 "
    "components. All of them are Python 3 script components for "
    "Rhino 8; they do not run in Rhino 7 (the components of version 0.8 "
    "still do). The importers are made for swisstopo data "
    "(swissSURFACE3D, swissALTI3D, swissBUILDINGS3D, SWISSIMAGE) and can "
    "download it for an area you draw. The tools convert between point "
    "clouds, meshes and solids and prepare 3D prints. The analyses "
    "cover the terrain at one moment (3a) and how water, soil and the "
    "terrain change over time (3b). The spatial design tools edit the "
    "terrain directly as point cloud or mesh, after the logic of "
    "Docofossor (4a); the temporal design tools work with time: "
    "erosion, growth, phases, events that fill a space and feedback "
    "loops (4b). The exports write print files, point clouds, plans as "
    "PDF and videos. Nothing is moved by default: data stays in LV95; "
    "connect a 'shift' output to the 'origin' inputs to work near 0/0.")
P(INTRO)
story.append(Spacer(1, 7))
P("<b>Installation</b>", st_head)
for t in (
    "1 Drag MURMELI_1.0_beta_Installer.ghuser onto the Grasshopper "
    "canvas.",
    "2 Connect a Boolean Toggle to 'install' and set it to True. "
    "'icons' chooses the ribbon icons: 0 is black on Windows and "
    "follows the light or dark mode on macOS, 1 black, 2 white.",
    "3 Restart Rhino. The components appear in the tab MURMELI.",
):
    P(t)
story.append(Spacer(1, 6))
P("Without Grasshopper: drag MURMELI_1.0_beta_Panel.yak onto the "
  "Rhino window and restart Rhino; the command Murmeli opens the "
  "tools as a panel in the side bar (all but the installer and the "
  "Astra 2 camera). Six "
  "example files in v1.0-beta/examples show the components working "
  "together, each starting from the swisstopo map.")
story.append(Spacer(1, 6))
P("With 'remove_old' set to True, the files of MURMELI 0.8 and 0.9 "
  "(tab Murmeli) are moved into the folder MURMELI_0.x_backup next to "
  "the User Object folder. Nothing is deleted. By hand: copy the "
  ".ghuser files from UserObjects into File › Special Folders › User "
  "Object Folder and restart Rhino.")
story.append(Spacer(1, 7))
P("<b>Requirements</b>", st_head)
P("Rhino 8. MURMELI installs its Python packages itself, once, into "
  "its own folder ~/.rhinocode/murmeli-site (numpy, scipy, laspy, lazrs, "
  "pillow, imageio-ffmpeg; the camera driver for the Astra 2 when first "
  "needed). The first component takes about a minute for this. "
  "swisstopo Download, SWISSIMAGE, Site Plan and Wetness over Time need "
  "internet. If Rhino reports a corrupted Python environment, replace "
  "MURMELI components from an earlier build on the canvas and restart "
  "Rhino.")
story.append(Spacer(1, 7))
P("<b>Reading this documentation</b>", st_head)
P("Words in quotes are inputs or outputs of the component. Every "
  "input and output also has a description: hover over it in "
  "Grasshopper. This is a beta: please report problems to "
  "haeusler@arch.ethz.ch.")
story.append(Spacer(1, 7))
P("<b>Data</b>", st_head)
P("Before using open government data, check the swisstopo terms of "
  "use. Site Plan can read OpenStreetMap: © OpenStreetMap "
  "contributors, ODbL. Wetness over Time reads MeteoSwiss open data.")
story.append(Spacer(1, 7))
P("<b>Credits</b>", st_head)
P("The relative and absolute terrain operations (41 to 46) follow "
  "Docofossor by Mathias Bernhard and Ilmar Hurkxkens, ETH Zurich, "
  "MIT license (github.com/dbt-ethz/docofossor). Earthworks (81) "
  "was inspired by Landform Brush by Zihao Zhang, City College of "
  "New York (zihaozhang.cc/tools/landform-brush); its code is "
  "MURMELI's own.")
P("Claude (Anthropic) and ChatGPT (OpenAI) were used for coding.")

for ti, (tab, groups) in enumerate(TABS):
    if ti == 0:
        story.append(PageBreak())
    else:
        story.append(Spacer(1, 26))
        story.append(CondPageBreak(300))
    P(tab, st_tab)
    story.append(Spacer(1, 8))
    story.append(strip(S + "strip_%s.png" % tab.split()[0], W - 2 * M))
    story.append(Spacer(1, 16))
    for sec, names in groups:
        for i, n in enumerate(names):
            num = n.split()[0]
            story.append(Entry(sec if i == 0 else "", comps[num]))

doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=M, rightMargin=M,
                      topMargin=M, bottomMargin=42,
                      title="MURMELI 1.0 beta Documentation",
                      author="Dennis Häusler, ETH Zurich",
                      subject="Rhino 8 Grasshopper plug-in")
fr = Frame(M, 42, W - 2 * M, H - M - 42, id="f", leftPadding=0,
           rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate("p", [fr], onPage=footer)])
doc.build(story)
print("written", OUT)
