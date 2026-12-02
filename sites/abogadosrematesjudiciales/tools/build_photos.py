"""Convierte las fotografías originales a WebP en dos tamaños para el sitio.

Uso:  python3 tools/build_photos.py <carpeta con los JPG originales>
Los originales no se versionan (pesan mucho); el sitio usa los WebP de
public/assets/fotos/.
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "public", "assets", "fotos")
# nombre: (ancho grande, ancho chico, calidad)
SIZES = {"hero": (1800, 900, 70), "columnas": (1600, 800, 68), "llaves": (1100, 640, 70),
         "expediente": (1100, 640, 70), "sala": (1100, 640, 70), "calle": (1100, 640, 70)}

src = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
for name, (big, small, q) in SIZES.items():
    im = Image.open(os.path.join(src, name + ".jpg")).convert("RGB")
    for w in (big, small):
        r = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        p = os.path.join(OUT, f"{name}-{w}.webp")
        r.save(p, "WEBP", quality=q, method=6)
        print(f"{os.path.basename(p):24s} {r.size} {os.path.getsize(p) // 1024} KB")
