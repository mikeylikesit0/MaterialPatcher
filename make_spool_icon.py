#!/usr/bin/env python3
"""Generate spool.ico -- a filament-spool icon for the exe/window.
Requires Pillow (pip install pillow). Run: python make_spool_icon.py
Only needed if you want to regenerate the icon; spool.ico is included in the repo."""
import os
from PIL import Image, ImageDraw

S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
cx = cy = S // 2

FLANGE = (221, 224, 230, 255)   # light-grey spool side
EDGE   = (64, 68, 78, 255)      # dark outline
FIL    = (255, 122, 26, 255)    # orange wound filament
HUBHOLE = (64, 68, 78, 255)

def circ(r, fill=None, outline=None, w=0):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=outline, width=w)

# wound filament band (drawn first, big orange disc)
circ(int(S * 0.44), fill=FIL)
# outer flange ring sits on top, leaving an orange band showing at the rim
circ(int(S * 0.46), outline=EDGE, w=int(S * 0.020))
circ(int(S * 0.355), fill=FLANGE, outline=EDGE, w=int(S * 0.016))
# hub + centre hole
circ(int(S * 0.165), fill=(198, 201, 208, 255), outline=EDGE, w=int(S * 0.012))
circ(int(S * 0.072), fill=HUBHOLE)

# a loose strand of filament curling off the lower-right
pts = [(cx + int(S * 0.40), cy + int(S * 0.06)),
       (cx + int(S * 0.52), cy + int(S * 0.10)),
       (cx + int(S * 0.55), cy + int(S * 0.24)),
       (cx + int(S * 0.47), cy + int(S * 0.33)),
       (cx + int(S * 0.37), cy + int(S * 0.31))]
d.line(pts, fill=FIL, width=int(S * 0.045), joint="curve")
r2 = int(S * 0.022)
ex, ey = pts[-1]
d.ellipse([ex - r2, ey - r2, ex + r2, ey + r2], fill=FIL)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spool.ico")
img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("wrote", out)
