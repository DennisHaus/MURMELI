"""Source code of MURMELI as one A3 PDF for the archive.

Every source file once: shared libraries (Part I), then every
component with its own header and main code (Part II), the build
tools (Appendix A) and a SHA-256 fingerprint of every built
script (Appendix B). With the source and assemble.py the scripts
can be rebuilt and checked against Appendix B.

python3 source_pdf.py <out.pdf> <version> <date> <commit>
"""
import os, re, sys, hashlib, datetime
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
PKG = os.path.dirname(SRC)
FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Mono", FONT_DIR +
                               "DejaVuSansMono.ttf"))
pdfmetrics.registerFont(TTFont("MonoB", FONT_DIR +
                               "DejaVuSansMono-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Sans", FONT_DIR + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("SansB", FONT_DIR +
                               "DejaVuSans-Bold.ttf"))

# ---------------------------------------------------- page layout
PW, PH = 297 * mm, 420 * mm          # A3 portrait
MX, MT, MB = 15 * mm, 18 * mm, 15 * mm
GUT = 8 * mm
NCOL = 2
COLW = (PW - 2 * MX - GUT * (NCOL - 1)) / NCOL
FS = 6.0                             # code size in pt
LH = FS * 1.15                       # line pitch
CW = pdfmetrics.stringWidth("M", "Mono", FS)
NUMW = CW * 5.5                      # line numbers
MAXC = int((COLW - NUMW) / CW)       # characters per line
TOP = PH - MT
BOT = MB + 6 * mm
GREY = (0.45, 0.45, 0.45)


def read(p):
    return open(p, encoding="utf-8").read()


# ------------------------------------------------ what to print
def plan():
    src = read(os.path.join(SRC, "assemble.py"))
    pre = src[:src.index('out = M + "../scripts/"')]
    ns = {"__file__": os.path.join(SRC, "assemble.py")}
    exec(pre, ns)
    names = dict(re.findall(r'"(\d\d)": \("([^"]+)"',
                            read(os.path.join(HERE, "build_uo.py"))))
    libs = ["base", "boot", "tri", "edit", "ana", "hydro",
            "hydro2", "film", "solid", "stl", "reg", "slicer"]
    parts = list(ns["part"].keys())
    comps = []
    for name, req, h, m, deps in ns["comps"]:
        num = name[:2]
        comps.append({"num": num, "key": name,
                      "name": names.get(num, name[3:]),
                      "files": ["comp/%s.py" % h, "comp/%s.py" % m],
                      "deps": ["base"] + [d for i, d in
                                          enumerate(deps)
                                          if d not in deps[:i]]})
    comps.append({"num": "00", "key": "00_installer",
                  "name": names.get("00", "Installer"),
                  "files": ["comp/installer_main.py"], "deps": []})
    comps.append({"num": "06", "key": "06_astra2_scan",
                  "name": names.get("06", "Astra 2 Scan"),
                  "files": ["comp/astra2_standalone.py"],
                  "deps": ["boot (only)"]})
    comps.append({"num": "67", "key": "67_astra2_rig",
                  "name": names.get("67", "Astra 2 Rig"),
                  "files": ["comp/astra2_rig.py"],
                  "deps": ["camera core of 06 (between '# >>> core'"
                           " and '# <<< core' marks)"]})
    comps.append({"num": "82", "key": "82_handheld_scan",
                  "name": names.get("82", "Handheld Scan"),
                  "files": ["comp/astra2_hand.py",
                            "comp/scan_engine.py"],
                  "deps": ["camera core of 06, fits of 67 "
                           "('core3' marks)"]})
    comps.sort(key=lambda c: (c["num"], c["key"]))
    tools = ["assemble.py"] + ["userobjects/%s" % f for f in (
        "build_uo.py", "build_installer.py", "smoke.py",
        "overview.py", "make_examples.py", "source_pdf.py")]
    return libs, parts, comps, tools


# ------------------------------------------------------- writer
class Doc(object):
    def __init__(self, path, title, dry):
        self.dry = dry
        self.c = None if dry else canvas.Canvas(path,
                                                pagesize=(PW, PH))
        if not dry:
            self.c.setTitle(title)
            self.c.setAuthor("Dennis Häusler, ETH Zurich")
            self.c.setSubject("MURMELI source code, archive copy")
            self.c.setCreator("MURMELI source_pdf.py")
        self.page = 0
        self.col = NCOL
        self.y = 0
        self.title = title
        self.running = ""
        self.marks = {}

    # pages and columns
    def new_page(self):
        if self.page and not self.dry:
            self.c.showPage()
        self.page += 1
        self.col = 0
        self.y = TOP
        if not self.dry:
            c = self.c
            c.setFont("Sans", 7)
            c.setFillGray(0.3)
            c.drawString(MX, PH - 10 * mm, self.title)
            c.drawRightString(PW - MX, PH - 10 * mm, self.running)
            c.drawCentredString(PW / 2, 8 * mm, str(self.page))
            c.setStrokeGray(0.6)
            c.setLineWidth(0.3)
            c.line(MX, PH - 12 * mm, PW - MX, PH - 12 * mm)
            c.setFillGray(0)

    def x0(self):
        return MX + self.col * (COLW + GUT)

    def need(self, h):
        if self.col >= NCOL or self.y - h < BOT:
            self.next_col()

    def next_col(self):
        self.col += 1
        self.y = TOP
        if self.col >= NCOL:
            self.new_page()

    def new_column(self):
        if self.y < TOP - 1:
            self.next_col()

    # text
    def text(self, s, font="Sans", size=8, gap=None, grey=False,
             x_off=0):
        gap = gap or size * 1.3
        self.need(gap)
        self.y -= gap
        if not self.dry:
            self.c.setFont(font, size)
            if grey:
                self.c.setFillColorRGB(*GREY)
            self.c.drawString(self.x0() + x_off, self.y + 1, s)
            self.c.setFillGray(0)

    def wrap(self, s, font="Sans", size=8, width=None, **kw):
        width = width or COLW
        words, line = s.split(" "), ""
        for wd in words:
            t = (line + " " + wd).strip()
            if pdfmetrics.stringWidth(t, font, size) > width and line:
                self.text(line, font, size, **kw)
                line = wd
            else:
                line = t
        if line:
            self.text(line, font, size, **kw)

    def space(self, h):
        if self.col < NCOL and self.y - h > BOT:
            self.y -= h

    def bar(self, label, sub=""):
        """Section title: a black bar across the column."""
        self.need(LH * 14)
        h = 14
        self.y -= h
        if not self.dry:
            c = self.c
            c.setFillGray(0)
            c.rect(self.x0(), self.y, COLW, h, stroke=0, fill=1)
            c.setFillGray(1)
            c.setFont("SansB", 9)
            c.drawString(self.x0() + 4, self.y + 4, label)
            if sub:
                c.setFont("Sans", 7)
                c.drawRightString(self.x0() + COLW - 4, self.y + 4.5,
                                  sub)
            c.setFillGray(0)
        self.y -= 3

    def file_title(self, path, n):
        self.need(LH * 6)
        self.y -= 10
        if not self.dry:
            c = self.c
            c.setFont("MonoB", 7)
            c.drawString(self.x0(), self.y + 1, path)
            c.setFont("Sans", 6)
            c.setFillColorRGB(*GREY)
            c.drawRightString(self.x0() + COLW, self.y + 1,
                              "{:,} lines".format(n).replace(",",
                                                             "'"))
            c.setFillGray(0)
            c.setStrokeGray(0.6)
            c.setLineWidth(0.3)
            c.line(self.x0(), self.y - 1.5, self.x0() + COLW,
                   self.y - 1.5)
        self.y -= 3

    def code(self, src):
        lines = src.expandtabs(4).split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        in_doc = False
        for i, ln in enumerate(lines, 1):
            # docstrings and comments grey
            st = ln.strip()
            q = st.count('"""') + st.count("'''")
            grey = in_doc or st.startswith("#") or q > 0
            if q % 2 == 1:
                in_doc = not in_doc
            parts = [ln[k:k + MAXC] for k in range(0, max(len(ln), 1),
                                                   MAXC)] or [""]
            for k, p in enumerate(parts):
                self.need(LH)
                self.y -= LH
                if self.dry:
                    continue
                c = self.c
                c.setFont("Mono", FS)
                c.setFillColorRGB(0.6, 0.6, 0.6)
                c.drawRightString(self.x0() + NUMW - CW * 1.2,
                                  self.y, str(i) if k == 0 else "+")
                if grey:
                    c.setFillColorRGB(*GREY)
                else:
                    c.setFillGray(0)
                c.drawString(self.x0() + NUMW, self.y, p)
            if not self.dry:
                self.c.setFillGray(0)

    def mark(self, key):
        self.marks[key] = self.page

    def save(self):
        if not self.dry:
            self.c.save()


# -------------------------------------------------------- content
def build(doc, meta, toc_pages, marks):
    libs, parts, comps, tools = plan()
    nl = lambda p: read(os.path.join(SRC, p)).count("\n")
    total = sum(nl("lib/%s.py" % k) for k in libs) + \
        sum(nl("comp/%s.py" % k) for k in parts) + \
        sum(nl(f) for c in comps for f in c["files"]) + \
        sum(nl(t) for t in tools)
    doc.running = "Contents"
    doc.new_page()
    # --- title and preface (column 1)
    doc.y -= 20
    doc.text("MURMELI", "SansB", 28, gap=34)
    doc.text("Source code", "Sans", 20, gap=26)
    doc.space(10)
    for s in ("Version {}".format(meta["version"]),
              "Date {}".format(meta["date"]),
              "Commit {} (github.com/DennisHaus/MURMELI)".format(
                  meta["commit"]),
              "Rhino 8, Grasshopper, Python 3",
              "Dennis Häusler. Copyright ETH Zurich, MIT license",
              "Claude (Anthropic) and ChatGPT (OpenAI) were used "
              "for coding"):
        doc.text(s, "Sans", 9, gap=13)
    doc.space(12)
    pre = [
        "This document keeps the source code of MURMELI {} for "
        "the archive. Every source file is printed once: {:,} "
        "lines.".format(meta["version"], total).replace(",", "'"),
        "Part I holds the shared libraries. Part II holds every "
        "component: its header (description, inputs, outputs) and "
        "its main code, with the libraries and shared parts it uses. "
        "Appendix A holds the build tools, Appendix B a SHA-256 "
        "fingerprint of every built script.",
        "How the scripts are built: assemble.py writes one script "
        "per component, in this order: header, lib/base.py, the "
        "libraries and shared parts listed under 'uses' (each once, "
        "in that order), the main code; then the package boot "
        "(lib/boot.py) is placed right after the docstring and lines "
        "starting with '# r:' are dropped. build_uo.py packs the "
        "scripts with their icons into Grasshopper user objects, "
        "build_installer.py packs all of them into the installer.",
        "To check an archived copy: rebuild with assemble.py from "
        "the printed source and compare the SHA-256 of every script "
        "with Appendix B.",
        "Grey: comments and docstrings. Line numbers count the lines "
        "of each file; '+' marks a line continued.",
    ]
    for p in pre:
        doc.wrap(p, "Sans", 8)
        doc.space(5)
    # --- contents (column 2 onwards)
    doc.new_column()
    doc.text("Contents", "SansB", 12, gap=18)

    def row(label, key, bold=False):
        pg = marks.get(key, "")
        doc.need(10)
        doc.y -= 10
        if doc.dry:
            return
        c = doc.c
        c.setFont("SansB" if bold else "Sans", 7.5)
        c.drawString(doc.x0(), doc.y, label)
        c.drawRightString(doc.x0() + COLW, doc.y, str(pg))
    row("Part I  Shared libraries", "part1", True)
    for k in libs:
        row("    lib/%s.py" % k, "lib:" + k)
    for k in parts:
        row("    comp/%s.py" % k, "part:" + k)
    row("Part II  Components", "part2", True)
    for c in comps:
        row("    %s  %s" % (c["num"], c["name"]), "comp:" + c["key"])
    row("Appendix A  Build tools", "appA", True)
    row("Appendix B  Fingerprints of the built scripts", "appB", True)
    while doc.page < toc_pages:
        doc.new_page()
    # --- Part I
    doc.running = "Part I  Shared libraries"
    doc.new_page()
    doc.mark("part1")
    doc.text("Part I  Shared libraries", "SansB", 14, gap=20)
    doc.wrap("Code used by many components. assemble.py copies the "
             "libraries a component uses into its script.", "Sans",
             8)
    doc.space(6)
    for k in libs:
        p = "lib/%s.py" % k
        users = [c["num"] for c in comps if k in c["deps"]]
        doc.running = "Part I  " + p
        doc.bar(p, "used by {} components".format(len(users))
                if users else ("in every script" if k == "boot"
                               else ""))
        doc.mark("lib:" + k)
        doc.code(read(os.path.join(SRC, p)))
        doc.space(8)
    for k in parts:
        p = "comp/%s.py" % k
        users = [c["num"] for c in comps if k in c["deps"]]
        doc.bar(p, "shared part, used by " + ", ".join(users))
        doc.mark("part:" + k)
        doc.code(read(os.path.join(SRC, p)))
        doc.space(8)
    # --- Part II
    doc.running = "Part II  Components"
    doc.new_page()
    doc.mark("part2")
    doc.text("Part II  Components", "SansB", 14, gap=20)
    doc.space(4)
    for c in comps:
        doc.running = "Part II  %s %s" % (c["num"], c["name"])
        doc.bar("%s  %s" % (c["num"], c["name"]),
                "MURMELI_%s.py" % c["key"])
        doc.mark("comp:" + c["key"])
        uses = ", ".join(c["deps"]) or "nothing else"
        doc.wrap("uses: " + uses, "Sans", 6.5, grey=True)
        for f in c["files"]:
            src = read(os.path.join(SRC, f))
            doc.file_title(f, src.count("\n"))
            doc.code(src)
        doc.space(10)
    # --- Appendix A
    doc.running = "Appendix A  Build tools"
    doc.new_page()
    doc.mark("appA")
    doc.text("Appendix A  Build tools", "SansB", 14, gap=20)
    for t in tools:
        src = read(os.path.join(SRC, t))
        doc.bar(t)
        doc.code(src)
        doc.space(8)
    # --- Appendix B
    doc.running = "Appendix B  Fingerprints"
    doc.new_page()
    doc.mark("appB")
    doc.text("Appendix B  Fingerprints of the built scripts", "SansB",
             14, gap=20)
    doc.wrap("SHA-256 of every script as built from this source by "
             "assemble.py (folder scripts), and of the installer "
             "script.", "Sans", 8)
    doc.space(6)
    files = sorted(os.listdir(os.path.join(PKG, "scripts")))
    rows = [("scripts/" + f, os.path.join(PKG, "scripts", f))
            for f in files if f.endswith(".py")]
    rows.append(("installer/MURMELI_00_installer.py",
                 os.path.join(PKG, "installer",
                              "MURMELI_00_installer.py")))
    for label, p in rows:
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        doc.text(label, "Mono", FS, gap=LH)
        doc.text("  " + h, "Mono", FS, gap=LH, grey=True)
    doc.space(8)
    doc.wrap("Made {} with userobjects/source_pdf.py.".format(
        datetime.date.today().isoformat()), "Sans", 7, grey=True)
    return total


def main():
    out, version, date, commit = sys.argv[1:5]
    meta = {"version": version, "date": date, "commit": commit}
    title = "MURMELI {}  Source code".format(version)
    # pass 1: page numbers; pass 2: the PDF
    d = Doc(None, title, True)
    build(d, meta, 1, {})
    toc = 1
    d2 = Doc(None, title, True)
    build(d2, meta, toc, d.marks)
    toc = max(1, min(d2.marks.values()) - 1)
    d3 = Doc(None, title, True)
    build(d3, meta, toc, d2.marks)
    doc = Doc(out, title, False)
    total = build(doc, meta, toc, d3.marks)
    doc.save()
    print("{} pages, {:,} lines, {} chars per line".format(
        doc.page, total, MAXC))


if __name__ == "__main__":
    main()
