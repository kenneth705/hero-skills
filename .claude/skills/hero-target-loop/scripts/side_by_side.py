"""Target | ours composites, the picture every reviewer, builder and the user looks at.

  python side_by_side.py out.jpg "label A" a.png "label B" b.png [--crop-a x0,y0,x1,y1] [--crop-b x0,y0,x1,y1] [--height 1000]

Crops are fractions of the image (0..1), so the same numbers survive a re-render at another size.
Use it for: whole target hero vs our render from the fitted camera; each crop the user sent vs the
same region of our render; previous round vs this round. Needs Pillow.
"""
import sys
from PIL import Image, ImageDraw, ImageFont

a = sys.argv[1:]
opts = {"--crop-a": None, "--crop-b": None, "--height": "1000"}
for k in list(opts):
    if k in a:
        i = a.index(k); opts[k] = a[i + 1]; del a[i:i + 2]
out, la, pa, lb, pb = a
h = int(opts["--height"])


def load(path, crop):
    im = Image.open(path).convert("RGB")
    if crop:
        x0, y0, x1, y1 = map(float, crop.split(","))
        im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)


A, B = load(pa, opts["--crop-a"]), load(pb, opts["--crop-b"])
bar, gap = 64, 16
sheet = Image.new("RGB", (A.width + B.width + gap, h + bar), (18, 18, 18))
sheet.paste(A, (0, bar)); sheet.paste(B, (A.width + gap, bar))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 38)
except Exception:
    f = ImageFont.load_default()
d.text((16, 12), la, fill=(240, 240, 240), font=f); d.text((A.width + gap + 16, 12), lb, fill=(240, 240, 240), font=f)
sheet.save(out, quality=90)
print(out, sheet.size)
