"""Genera los recursos gráficos del sitio a partir de la marca:
logos, piezas de la animación inicial, íconos, imagen para redes y el plano
de fondo de la portada.

Uso:  python3 sites/abogadosrematesjudiciales/tools/build_assets.py
Requiere lo mismo que brand/remates-judiciales/build.py, más Chromium vía
Playwright (node) para rasterizar los PNG.
"""
import json
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SITE))
sys.path.insert(0, os.path.join(ROOT, "brand", "remates-judiciales"))

import build as brand  # noqa: E402
from build import NAVY, d_of  # noqa: E402

PUB = os.path.join(SITE, "public")
IMG = os.path.join(PUB, "assets", "img")
ACC = brand.ACCENTS["verde"][0]
ACC_L = brand.ACCENTS["verde"][1]


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


KIND = "ligadura"   # monograma elegido por el cliente: ARJ enlazado


def build_logos():
    files = {
        "logo-horizontal.svg": brand.arj_horizontal(KIND, "color"),
        "logo-horizontal-negativo.svg": brand.arj_horizontal(KIND, "negativo"),
        "logo-vertical.svg": brand.arj_vertical(KIND, "color"),
        "logo-linea.svg": brand.arj_linea(KIND, "color"),
        "simbolo.svg": brand.arj_simbolo(KIND, "color"),
        "simbolo-negativo.svg": brand.arj_simbolo(KIND, "negativo"),
    }
    for old in ("sello.svg", "sello-negativo.svg"):
        if os.path.exists(os.path.join(IMG, old)):
            os.remove(os.path.join(IMG, old))
    for name, content in files.items():
        write(os.path.join(IMG, name), content)


def build_intro():
    """Piezas para la animación de entrada: la A y el trazo R–J por separado,
    con el mismo viewBox, y a qué altura queda la línea de base."""
    parts, w, depth = brand.arj(KIND)
    by_role = {rol: d_of(p) for p, rol in parts}
    data = {
        "viewBox": f"-2 -2 {w + 4:.2f} {100 + depth + 4:.2f}",
        "a": by_role["acc"],
        "rj": by_role["fg"],
        # porcentaje del alto del dibujo en que está la línea de base
        "base": round((100 + 2) / (100 + depth + 4) * 100, 2),
    }
    write(os.path.join(SITE, "tools", "intro-parts.json"), json.dumps(data))
    return data


def build_icons():
    fav = brand.arj_avatar(KIND)
    write(os.path.join(PUB, "favicon.svg"), fav)
    write(os.path.join(IMG, "avatar.svg"), fav)
    return fav


def build_plan():
    """Plano de manzanas y lotes para el fondo de la portada (líneas finas)."""
    rnd = random.Random(7)
    W, H = 1600, 1000
    paths, lots = [], []
    x = -40
    while x < W:
        bw = rnd.choice([180, 210, 240, 260])
        y = -30
        while y < H:
            bh = rnd.choice([150, 170, 200, 230])
            street = 22
            bx, by, bw2, bh2 = x + street / 2, y + street / 2, bw - street, bh - street
            paths.append(f"M{bx:.0f} {by:.0f}h{bw2:.0f}v{bh2:.0f}h{-bw2:.0f}Z")
            # subdivisión en lotes
            n = rnd.choice([3, 4, 5])
            if rnd.random() < 0.5:
                step = bw2 / n
                for i in range(1, n):
                    paths.append(f"M{bx + i * step:.1f} {by:.0f}v{bh2 * rnd.choice([0.5, 1]):.0f}")
                paths.append(f"M{bx:.0f} {by + bh2 / 2:.0f}h{bw2:.0f}")
                cell = (bx + step * rnd.randrange(n), by + (0 if rnd.random() < .5 else bh2 / 2), step, bh2 / 2)
            else:
                step = bh2 / n
                for i in range(1, n):
                    paths.append(f"M{bx:.0f} {by + i * step:.1f}h{bw2:.0f}")
                cell = (bx, by + step * rnd.randrange(n), bw2, step)
            if rnd.random() < 0.09:
                lots.append(cell)
            y += bh
        x += bw
    lines = "".join(f'<path d="{d}" pathLength="1"/>' for d in paths)
    hl = "".join(f'<rect x="{c[0]:.1f}" y="{c[1]:.1f}" width="{c[2]:.1f}" height="{c[3]:.1f}"/>' for c in lots)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
           f'<g class="plan-lines" fill="none" stroke="currentColor" stroke-width="1">{lines}</g>'
           f'<g class="plan-lots">{hl}</g></svg>')
    write(os.path.join(SITE, "tools", "plan.svg"), svg)
    return svg


def rasterize():
    """PNG para íconos y la imagen de redes sociales, con Chromium."""
    fav = open(os.path.join(PUB, "favicon.svg"), encoding="utf-8").read()
    logo_neg = brand.arj_horizontal(KIND, "negativo")
    og = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    @font-face{{font-family:M;src:url(file://{PUB}/assets/fonts/montserrat-500.woff2)}}
    body{{margin:0;width:1200px;height:630px;background:{NAVY};display:grid;place-items:center;font-family:M}}
    .l{{width:820px;margin-top:-30px}} .k{{position:absolute;left:0;right:0;bottom:64px;text-align:center;color:#C9CDDD;letter-spacing:.32em;font-size:17px}}
    .bar{{position:absolute;left:570px;bottom:104px;width:60px;height:3px;background:{ACC_L}}}
    </style></head><body><div class="l">{logo_neg}</div>
    <div class="bar"></div><div class="k">N.º 1 EN REMATES JUDICIALES · TODO CHILE</div></body></html>"""
    jobs = [
        ("og.png", og, 1200, 630),
        ("apple-touch-icon.png", f'<html><body style="margin:0;width:180px;height:180px">{fav}</body></html>', 180, 180),
        ("icon-512.png", f'<html><body style="margin:0;width:512px;height:512px">{fav}</body></html>', 512, 512),
        ("icon-192.png", f'<html><body style="margin:0;width:192px;height:192px">{fav}</body></html>', 192, 192),
        ("favicon-32.png", f'<html><body style="margin:0;width:32px;height:32px">{fav}</body></html>', 32, 32),
    ]
    tmp = os.path.join(SITE, "tools", ".raster")
    os.makedirs(tmp, exist_ok=True)
    specs = []
    for name, html, w, h in jobs:
        html = html.replace("<svg ", '<svg style="display:block;width:100%;height:100%" ', 1) if name != "og.png" else html
        p = os.path.join(tmp, name + ".html")
        write(p, html)
        out = os.path.join(PUB if name != "og.png" else IMG, name)
        specs.append({"src": p, "out": out, "w": w, "h": h})
    js = """
const { chromium } = require('playwright');
(async () => {
  const specs = JSON.parse(process.argv[2]);
  const b = await chromium.launch();
  for (const s of specs) {
    const p = await b.newPage({ viewport: { width: s.w, height: s.h }, deviceScaleFactor: 1 });
    await p.goto('file://' + s.src); await p.waitForTimeout(150);
    await p.screenshot({ path: s.out, omitBackground: false });
    await p.close();
  }
  await b.close();
})();
"""
    jsp = os.path.join(tmp, "r.js")
    write(jsp, js)
    subprocess.run(["node", jsp, json.dumps(specs)], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


if __name__ == "__main__":
    build_logos()
    build_icons()
    build_intro()
    build_plan()
    rasterize()
    print("recursos generados")
