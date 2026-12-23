"""Figura de la portada: un «1» dividido en 16 franjas que se transforma en Chile,
una franja por región, de norte a sur.

Entrada:  tools/chile-regiones.geojson (Natural Earth, dominio público, simplificado
          con mapshaper conservando los límites compartidos; Chile continental).
Salida:   tools/chile.json, que usa build_site.py.
Uso:      python3 tools/build_chile.py   (requiere shapely)
"""
import json
import os

from shapely.affinity import affine_transform
from shapely.geometry import MultiPolygon, Polygon, box, shape
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 500, 2000

ORDER = [("CL-AP", "Arica y Parinacota"), ("CL-TA", "Tarapacá"), ("CL-AN", "Antofagasta"), ("CL-AT", "Atacama"),
         ("CL-CO", "Coquimbo"), ("CL-VS", "Valparaíso"), ("CL-RM", "Metropolitana"), ("CL-LI", "O’Higgins"),
         ("CL-ML", "Maule"), ("CL-NB", "Ñuble"), ("CL-BI", "Biobío"), ("CL-AR", "La Araucanía"),
         ("CL-LR", "Los Ríos"), ("CL-LL", "Los Lagos"), ("CL-AI", "Aysén"), ("CL-MA", "Magallanes")]


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(1, n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append(tuple(a * p0[k] + b * p1[k] + c * p2[k] + d * p3[k] for k in (0, 1)))
    return out


def numeral():
    """Un «1» romano, alto y angosto, con la bandera y el remate de la Pagella del logo."""
    p = [(352, 0), (318, 0)]
    p += bez(p[-1], (262, 118), (150, 214), (14, 262))
    p += [(28, 316)]
    p += bez(p[-1], (86, 300), (140, 286), (176, 286))
    p += bez(p[-1], (190, 287), (194, 304), (194, 336))
    p += bez(p[-1], (200, 800), (200, 1300), (194, 1760))
    p += bez(p[-1], (192, 1890), (160, 1938), (44, 1954))
    p += [(44, 2000), (500, 2000), (500, 1954)]
    p += bez(p[-1], (386, 1938), (354, 1890), (352, 1760))
    p += bez(p[-1], (346, 1300), (346, 800), (352, 330))
    return Polygon(p).buffer(0)


def rings(g):
    gs = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
    gs = [x for x in gs if isinstance(x, Polygon) and x.area > 1]
    return sorted(gs, key=lambda x: -x.area)


def path(poly):
    pts = [(round(x), round(y)) for x, y in poly.exterior.coords][:-1]
    out = [pts[0]]
    for q in pts[1:]:
        if q != out[-1]:
            out.append(q)
    return "M" + "L".join(f"{x} {y}" for x, y in out) + "Z"


def main():
    src = {f["properties"]["iso_3166_2"]: shape(f["geometry"]) for f in
           json.load(open(os.path.join(HERE, "chile-regiones.geojson")))["features"]}
    x0, y0, x1, y1 = unary_union(list(src.values())).bounds
    k = H / (y1 - y0)                                       # proyección equirrectangular
    dx = (W - (x1 - x0) * k) / 2
    m = [k, 0, 0, -k, dx - x0 * k, y1 * k]
    one = numeral()
    regions = []
    for i, (iso, name) in enumerate(ORDER):
        g = affine_transform(src[iso], m)
        rs = rings(g)
        band = one.intersection(box(-50, i * H / 16, W + 50, (i + 1) * H / 16))
        c = rs[0].representative_point()
        regions.append({"n": name, "one": path(rings(band)[0]), "cl": path(rs[0]),
                        "is": "".join(path(r) for r in rs[1:]), "c": [round(c.x), round(c.y)]})
    json.dump({"w": W, "h": H, "regions": regions}, open(os.path.join(HERE, "chile.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(os.path.getsize(os.path.join(HERE, "chile.json")) // 1024, "KB")


main()
