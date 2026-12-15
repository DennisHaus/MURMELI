"""Picture of the MURMELI toolbar in Grasshopper, drawn from the
icons and the ribbon groups of build_uo.py (one row, and wrapped
into two rows for narrow pages).

python3 gen_toolbar.py <PKG> <out.png> <out_2rows.png>
"""
import os, re, sys, glob
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
F = "/usr/share/fonts/truetype/liberation/LiberationSans-"
FONT = ImageFont.truetype(F + "Regular.ttf", 22)
S = 46                  # icon cell
ROWS = 3
PAD = 10
BAR = 32
GAP = 12                # between panels
SEP = 14                # between exposure groups
BG = (233, 233, 233)
PANEL = (224, 224, 224)
EDGE = (150, 150, 150)
DARK = (62, 62, 62)


def groups():
    src = open(os.path.join(HERE, "build_uo.py")).read()
    names = dict(re.findall(r'"(\d\d)": \("([^"]+)"', src))
    rows = re.findall(r'\((\d+), (\d+), "([^"]+)", (\d+)\)', src)
    tabs = {}
    for a, b, tab, ex in rows:
        for n in range(int(a), int(b) + 1):
            tabs.setdefault(tab, {}).setdefault(int(ex), []).append(
                "%02d" % n)
    out = []
    for tab in sorted(tabs):
        gs = []
        for ex in sorted(tabs[tab]):
            nums = sorted(tabs[tab][ex],
                          key=lambda k: names.get(k, k).lower())
            gs.append(nums)
        out.append((tab, gs))
    return out


def icon_for(pkg, num):
    c = sorted(glob.glob(os.path.join(pkg, "icons", "png_48",
                                      num + "_*.png")))
    return Image.open(c[0]).convert("RGBA") if c else None


def panel(pkg, tab, gs):
    cols = []
    for nums in gs:
        g = [nums[i:i + ROWS] for i in range(0, len(nums), ROWS)]
        cols.append(g)
    ncol = sum(len(g) for g in cols)
    w = PAD * 2 + ncol * S + SEP * (len(cols) - 1)
    w = max(w, 64)
    h = PAD + ROWS * S + 6 + BAR
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 9, fill=PANEL,
                        outline=EDGE, width=1)
    d.rounded_rectangle([0, h - BAR, w - 1, h - 1], 9, fill=DARK)
    d.rectangle([0, h - BAR, w - 1, h - BAR + 10], fill=DARK)
    x = PAD
    for k, g in enumerate(cols):
        if k:
            d.line([x - SEP / 2, PAD, x - SEP / 2, PAD + ROWS * S],
                   fill=(180, 180, 180), width=1)
        for col in g:
            for r, num in enumerate(col):
                ic = icon_for(pkg, num)
                if ic is not None:
                    ic = ic.resize((S - 8, S - 8), Image.LANCZOS)
                    im.alpha_composite(ic, (int(x + 4),
                                            int(PAD + r * S + 4)))
            x += S
        x += SEP
    label = tab
    tw = d.textlength(label, font=FONT)
    while tw > w - 40 and len(label) > 2:
        label = label[:-2] + "…"
        tw = d.textlength(label, font=FONT)
    if len(label) <= 3 and label.endswith("…"):
        label = tab.split()[0]
        tw = d.textlength(label, font=FONT)
    d.text(((w - 18 - tw) / 2, h - BAR + 4), label, font=FONT,
           fill=(255, 255, 255))
    d.text((w - 22, h - BAR + 3), "+", font=FONT,
           fill=(230, 230, 230))
    return im


def strip(ims):
    w = sum(i.width for i in ims) + GAP * (len(ims) + 1)
    h = max(i.height for i in ims) + GAP * 2
    out = Image.new("RGB", (w, h), BG)
    x = GAP
    for i in ims:
        out.paste(i, (x, GAP), i)
        x += i.width + GAP
    return out


def main(pkg, out1, out2):
    ims = [panel(pkg, t, gs) for t, gs in groups()]
    one = strip(ims)
    one.save(out1)
    # two rows: break where the widths are most even
    tot = sum(i.width for i in ims)
    acc, cut = 0, 1
    for k, i in enumerate(ims):
        acc += i.width
        if acc >= tot / 2:
            cut = k + 1 if acc - tot / 2 < i.width / 2 else k
            break
    a, b = strip(ims[:cut]), strip(ims[cut:])
    two = Image.new("RGB", (max(a.width, b.width),
                            a.height + b.height - GAP), BG)
    two.paste(a, (0, 0))
    two.paste(b, (0, a.height - GAP))
    two.save(out2)
    print(one.size, two.size)


if __name__ == "__main__":
    main(*sys.argv[1:4])
