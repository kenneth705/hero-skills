"""One labelled sheet of a round's renders (never stretched: each cell keeps its aspect, letterboxed).
This sheet is also the INPUT for the photoreal target sheet step.

  python contact_sheet.py out.jpg "title line" img1.png img2.png ... [--cols 4] [--cell 900x560]
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

a = sys.argv[1:]
cols, cell = 4, (900, 560)
if "--cols" in a:
    i = a.index("--cols"); cols = int(a[i + 1]); del a[i:i + 2]
if "--cell" in a:
    i = a.index("--cell"); cell = tuple(map(int, a[i + 1].split("x"))); del a[i:i + 2]
out, title, imgs = a[0], a[1], a[2:]
rows = -(-len(imgs) // cols)
cw, ch = cell; lab, head = 40, 80
sheet = Image.new("RGB", (cols * cw, head + rows * (ch + lab)), (16, 16, 16))
d = ImageDraw.Draw(sheet)
try:
    F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 44); f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
except Exception:
    F = f = ImageFont.load_default()
d.text((20, 16), title, fill=(240, 240, 240), font=F)
for k, p in enumerate(imgs):
    im = Image.open(p).convert("RGB"); s = min(cw / im.width, ch / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    x, y = (k % cols) * cw, head + (k // cols) * (ch + lab)
    sheet.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2))
    d.text((x + 12, y + ch + 6), os.path.splitext(os.path.basename(p))[0], fill=(200, 200, 200), font=f)
sheet.save(out, quality=90)
print(out, sheet.size)
