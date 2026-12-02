"""Genera los logos propuestos para Abogados Remates Judiciales y la página
de propuesta. Todo el texto de los logos queda convertido a trazos.

Uso:  python3 brand/remates-judiciales/build.py
Requiere: fonttools, brotli, uharfbuzz, skia-pathops, pillow.
"""
import base64
import glob
import io
import math
import os
from functools import reduce

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from pathops import Path, PathOp, op
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BRAND = os.path.dirname(HERE)

NAVY = "#222B53"   # azul compartido por las marcas del grupo
GREY = "#6E6D6D"   # gris del texto secundario en los logos actuales

# Acentos candidatos para la marca nueva: (sobre blanco, sobre azul)
ACCENTS = {
    "verde": ("#1F7A6B", "#5CC2AE"),
    "burdeos": ("#8C2F3C", "#E08D99"),
    "acero": ("#3A6EA5", "#8DB4DC"),
}
NAME = "Abogados Remates Judiciales"


# ------------------------------------------------------------ geometría

K = 0.5522847498


def num(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def rrect(x, y, w, h, r=0.0):
    p = Path()
    if r <= 0:
        p.moveTo(x, y); p.lineTo(x + w, y); p.lineTo(x + w, y + h); p.lineTo(x, y + h); p.close()
        return p
    k = r * K
    p.moveTo(x + r, y)
    p.lineTo(x + w - r, y); p.cubicTo(x + w - r + k, y, x + w, y + r - k, x + w, y + r)
    p.lineTo(x + w, y + h - r); p.cubicTo(x + w, y + h - r + k, x + w - r + k, y + h, x + w - r, y + h)
    p.lineTo(x + r, y + h); p.cubicTo(x + r - k, y + h, x, y + h - r + k, x, y + h - r)
    p.lineTo(x, y + r); p.cubicTo(x, y + r - k, x + r - k, y, x + r, y)
    p.close()
    return p


def circle(cx, cy, r):
    k = r * K
    p = Path()
    p.moveTo(cx + r, cy)
    p.cubicTo(cx + r, cy + k, cx + k, cy + r, cx, cy + r)
    p.cubicTo(cx - k, cy + r, cx - r, cy + k, cx - r, cy)
    p.cubicTo(cx - r, cy - k, cx - k, cy - r, cx, cy - r)
    p.cubicTo(cx + k, cy - r, cx + r, cy - k, cx + r, cy)
    p.close()
    return p


def union(*paths):
    return reduce(lambda a, c: op(a, c, PathOp.UNION), paths)


def minus(a, *others):
    return reduce(lambda x, c: op(x, c, PathOp.DIFFERENCE), others, a)


def inter(a, c):
    return op(a, c, PathOp.INTERSECTION)


def affine(p, a=1.0, b=0.0, c=0.0, d=1.0, e=0.0, f=0.0):
    return p.transform(a, b, c, d, e, f)


def rotate(p, deg):
    t = math.radians(deg)
    return affine(p, math.cos(t), math.sin(t), -math.sin(t), math.cos(t))


def place(p, x, y, s=1.0):
    return affine(p, s, 0, 0, s, x, y)


def d_of(p):
    pen = SVGPathPen(None, ntos=num)
    p.draw(pen)
    return pen.getCommands()


def bbox(paths):
    bs = [p.bounds for p in paths]
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


# ------------------------------------------------------------ tipografía

class Face:
    """Fuente con kerning real (HarfBuzz) y salida como trazos."""

    def __init__(self, path):
        self.font = TTFont(path)
        self.glyphs = self.font.getGlyphSet()
        self.order = self.font.getGlyphOrder()
        self.upm = self.font["head"].unitsPerEm
        raw = TTFont(path)
        raw.flavor = None
        buf = io.BytesIO()
        raw.save(buf)
        self.hb = hb.Font(hb.Face(buf.getvalue()))

    def shape(self, text, smcp=False):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": False, "smcp": smcp})
        return [(self.order[i.codepoint], pos.x_advance) for i, pos in zip(buf.glyph_infos, buf.glyph_positions)]

    def width(self, text, size, track=0.0, smcp=False):
        s = size / self.upm
        return sum(adv for _, adv in self.shape(text, smcp)) * s + track * size * (len(text) - 1)

    def cap(self, size):
        return self.font["OS/2"].sCapHeight * size / self.upm

    def text(self, text, size, x, y, track=0.0, anchor="start", smcp=False):
        """Texto como Path. (x, y) es la línea base. Devuelve (path, ancho)."""
        w = self.width(text, size, track, smcp)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        s = size / self.upm
        out = Path()
        for name, adv in self.shape(text, smcp):
            self.glyphs[name].draw(TransformPen(out.getPen(), (s, 0, 0, -s, x, y)))
            x += adv * s + track * size
        return out, w

    def glyph(self, ch):
        """Glifo en unidades de fuente, con el eje y hacia abajo y la línea base en 0."""
        name = self.font.getBestCmap()[ord(ch)]
        out = Path()
        self.glyphs[name].draw(TransformPen(out.getPen(), (1, 0, 0, -1, 0, 0)))
        return out


SERIF = Face(os.path.join(HERE, "fonts", "texgyrepagella-regular.otf"))
SANS = Face(os.path.join(HERE, "fonts", "montserrat-latin-500-normal.woff2"))


# ------------------------------------------------------------ símbolos

def period(size, x_after):
    """Punto final en color: un círculo apoyado en la línea base, tras la última letra."""
    r = size * 0.08
    return circle(x_after + size * 0.05 + r, -r, r)


def gavel_head(cx, length, h, cap_w, cap_h, gap, base=0.0):
    """Cabeza de martillo de perfil, con la base plana en y = `base`: un cuerpo y
    dos extremos más altos, redondeados solo arriba, como un tambor."""
    x0, x1 = cx - length / 2, cx + length / 2
    rad = min(cap_w, cap_h) * 0.45

    def cap(x):  # esquinas de arriba redondeadas, base recta
        return union(rrect(x, base - cap_h, cap_w, cap_h, rad),
                     rrect(x, base - cap_h / 2, cap_w, cap_h / 2))

    body = rrect(x0 + cap_w + gap, base - h, length - 2 * (cap_w + gap), h)
    return union(body, cap(x0), cap(x1 - cap_w))


def mark_r(height=100.0, parts=False):
    """La R de martillo: el asta de la R es el mango y su pie, la cabeza de un
    martillo de remate. Un solo color. La base del martillo queda a la misma
    altura que el pie de la pata inclinada.

    Devuelve la letra con su borde superior en y = 0, lista para ubicar.
    """
    g = SERIF.glyph("R")
    base = bbox([g])[3]                      # pie de la pata, con su leve sobrepaso
    length, h, cap_w, cap_h, gap = 292.0, 52.0, 40.0, 62.0, 8.0
    stem_center = 168.5                      # centro del asta de la R de Pagella
    # La pata inclinada termina en un pie recto, sin la curva clásica, para que
    # hable el mismo idioma geométrico que el martillo. Bordes medidos en Pagella:
    # a 100 unidades de altura la pata va de x 451,1 a 572,3 y baja con
    # pendientes de 0,745 (borde izquierdo) y 0,767 (borde derecho).
    def leg_x(y_up, x100, slope):
        return x100 + (100 - y_up) * slope
    leg = Path()
    pen = leg.getPen()
    pen.moveTo((leg_x(101, 451.1, 0.745), -101))
    pen.lineTo((leg_x(101, 572.3, 0.767), -101))
    pen.lineTo((leg_x(-base, 572.3, 0.767), base))
    pen.lineTo((leg_x(-base, 451.1, 0.745), base))
    pen.closePath()
    # Pie recto bajo la pata, con las esquinas de arriba redondeadas como los
    # extremos del martillo y la base plana en la misma línea.
    foot_h = 26.0
    foot = union(rrect(515, base - foot_h, 156, foot_h, 13), rrect(515, base - foot_h / 2, 156, foot_h / 2))
    g = union(minus(g, rrect(420, -100, 400, 120)), leg, foot)
    # el asta baja hasta meterse un poco en la cabeza, para que no quede ranura
    letter = minus(g, rrect(0, base - h + 2, 330, h + 20))
    head = gavel_head(stem_center, length, h, cap_w, cap_h, gap, base)
    if parts:
        # Letra y cabeza por separado, con la misma escala (para animarlas)
        x0, y0, x1, y1 = bbox([letter, head])
        s = height / (y1 - y0)
        return {"letter": place(letter, -x0 * s, -y0 * s, s), "head": place(head, -x0 * s, -y0 * s, s),
                "w": (x1 - x0) * s, "h": height}
    letter = union(letter, head)
    x0, y0, x1, y1 = bbox([letter])
    s = height / (y1 - y0)
    letter = place(letter, -x0 * s, -y0 * s, s)
    return {"main": letter, "accent": Path(), "w": (x1 - x0) * s, "h": height}


def arc_text(face, text, size, radius, center_deg, track=0.0, bottom=False):
    """Texto sobre un círculo de centro (0, 0). center_deg: 90 arriba, 270 abajo.
    Arriba la base mira al centro; abajo el texto queda derecho."""
    shaped = face.shape(text)
    s = size / face.upm
    steps = [adv * s + track * size for _, adv in shaped]
    span = (sum(steps) - track * size) / radius
    th = math.radians(center_deg) + (-span / 2 if bottom else span / 2)
    out = Path()
    for (name, adv), step in zip(shaped, steps):
        w = adv * s
        mid = th + (w / 2) / radius if bottom else th - (w / 2) / radius
        g = Path()
        face.glyphs[name].draw(TransformPen(g.getPen(), (s, 0, 0, -s, -w / 2, 0)))
        ct, st = math.cos(mid), math.sin(mid)
        px, py = radius * ct, -radius * st
        m = (-st, -ct, ct, -st, px, py) if bottom else (st, ct, -ct, st, px, py)
        g.transform(*m).draw(out.getPen())
        th = th + step / radius if bottom else th - step / radius
    return out


def mark_punto(height=100.0):
    """R con punto final: el ícono del concepto «Punto final»."""
    size = height / 0.692
    letter, w = SERIF.text("R", size, 0, height)
    dot = place(period(size, w), 0, height)
    x0, y0, x1, y1 = bbox([letter, dot])
    letter, dot = place(letter, -x0, -y0), place(dot, -x0, -y0)
    return {"main": letter, "accent": dot, "w": x1 - x0, "h": y1 - y0}


def arj(kind="ligadura"):
    """Monograma ARJ en la serif de la familia. Devuelve (piezas, ancho, bajo):
    piezas es una lista de (path, rol) con la altura de mayúscula en 100 (de
    y = 0 a y = 100, la línea de base); `bajo` es cuánto baja la J de la base.
    Roles: "fg" (azul), "acc" (color de acento), "rule" (filete fino).

    ligadura:  la A, en color, comparte el pie con la R; la pata de la R baja y
               se convierte en el gancho de la J, de modo que R y J son un solo
               trazo continuo. Resuelto primero a una tinta.
    iniciales: A, R y J en fila, separadas por filetes finos; la A va en color
               porque es la de «Abogados».
    """
    A, R, J = SERIF.glyph("A"), SERIF.glyph("R"), SERIF.glyph("J")
    if kind == "ligadura":
        xj, xa = 730.0, -732.0   # con xa = -732 el pie de la A termina justo donde empieza el de la R
        # R sin su pata: se quita lo que queda bajo la panza, sin tocar el pie del asta
        cutter = Path()
        pen = cutter.getPen()
        pts = [(225, -352), (900, -352), (900, 60), (400, 60), (400, -45), (225, -45)]
        pen.moveTo(pts[0])
        for pt in pts[1:]:
            pen.lineTo(pt)
        pen.closePath()
        r_top = minus(R, cutter)
        # La pata nueva nace en la panza con el ancho y el ángulo de la pata
        # original (53,5 grados) y llega al gancho de la J en el punto donde este
        # toca fondo, con la misma dirección en cada borde, para que la curva
        # siga sin quiebres. Puntos y tangentes medidos sobre la J de Pagella.
        t0 = (0.595, 0.804)
        cx = xj + 25.0
        inner, t_in = (cx, 123.7), (0.944, 0.330)
        outer, t_out = (cx, 195.2), (1.0, 0.0)
        p0, q0 = (385.0, -352.0), (263.0, -352.0)
        leg = Path()
        pen = leg.getPen()
        pen.moveTo(p0)
        pen.curveTo((p0[0] + 300 * t0[0], p0[1] + 300 * t0[1]), (inner[0] - 150 * t_in[0], inner[1] - 150 * t_in[1]), inner)
        pen.lineTo((cx + 6, inner[1] + 2)); pen.lineTo((cx + 6, outer[1])); pen.lineTo(outer)
        pen.curveTo((outer[0] - 170 * t_out[0], outer[1] - 170 * t_out[1]), (q0[0] + 330 * t0[0], q0[1] + 330 * t0[1]), q0)
        pen.closePath()
        # A la J se le quita el terminal del gancho: lo reemplaza la pata de la R
        j_cut = minus(place(J, xj, 0), rrect(xj - 60, 40, 85, 300))
        parts = [(place(A, xa, 0), "acc"), (union(r_top, leg, j_cut), "fg")]
    elif kind == "iniciales":
        gap = 210.0
        parts, x = [], 0.0
        for k, (g, rol) in enumerate(((A, "acc"), (R, "fg"), (J, "fg"))):
            gx0, _, gx1, _ = bbox([g])
            parts.append((place(g, x - gx0, 0), rol))
            x += gx1 - gx0
            if k < 2:
                parts.append((rrect(x + gap / 2 - 2.5, -692, 5, 692), "rule"))
                x += gap
    else:
        raise ValueError(kind)
    x0, _, x1, y1 = bbox([p for p, _ in parts])
    s = 100.0 / 692.0
    return [(place(p, -x0 * s, 100.0, s), rol) for p, rol in parts], (x1 - x0) * s, max(0.0, y1 * s)


def _arj_add(art, c, parts, x=0.0, y=0.0, k=1.0):
    for p, rol in parts:
        art.add(place(p, x, y, k), c[rol])


def _name_color(kind, c):
    """La palabra Abogados va en el mismo color que su inicial, la A."""
    return c["acc"]


def arj_simbolo(kind, mode="color", accent="verde"):
    c = palette(mode, accent)
    parts, _, _ = arj(kind)
    art = Art()
    _arj_add(art, c, parts)
    return art.svg(pad=2, title="ARJ")


def arj_horizontal(kind, mode="color", accent="verde"):
    """Monograma, filete y el nombre completo en dos líneas del mismo tamaño."""
    c = palette(mode, accent)
    parts, w, _ = arj(kind)
    k = 1.5
    art = Art()
    _arj_add(art, c, parts, k=k)
    x_rule = w * k + 30
    art.add(rrect(x_rule, 2, 1.4, 148), c["rule"])
    x = x_rule + 30
    l1, _ = SERIF.text("Abogados", 62, x, 64, 0.05, smcp=True)
    l2, _ = SERIF.text("Remates Judiciales", 62, x, 127, 0.05, smcp=True)
    art.add(l1, _name_color(kind, c)); art.add(l2, c["fg"])
    return art.svg(pad=3)


def arj_vertical(kind, mode="color", accent="verde"):
    """Monograma arriba y el nombre en una línea espaciada."""
    c = palette(mode, accent)
    parts, w, depth = arj(kind)
    size, track, gap = 30.0, 0.2, 16.0
    w1 = SERIF.width("Abogados", size, track, smcp=True)
    w2 = SERIF.width("Remates Judiciales", size, track, smcp=True)
    total = w1 + gap + w2
    k = total * 0.52 / w            # el monograma ocupa cerca de la mitad del ancho del nombre
    cx = total / 2
    art = Art()
    _arj_add(art, c, parts, x=cx - w * k / 2, k=k)
    y = (100 + depth) * k + 62
    t1, _ = SERIF.text("Abogados", size, cx - total / 2, y, track, smcp=True)
    t2, _ = SERIF.text("Remates Judiciales", size, cx - total / 2 + w1 + gap, y, track, smcp=True)
    art.add(t1, _name_color(kind, c)); art.add(t2, c["fg"])
    return art.svg(pad=3)


def arj_linea(kind, mode="color", accent="verde"):
    """Monograma y el nombre en una línea, para encabezados angostos."""
    c = palette(mode, accent)
    parts, w, _ = arj(kind)
    art = Art()
    _arj_add(art, c, parts)
    art.add(rrect(w + 22, 4, 1.2, 96), c["rule"])
    x = w + 44
    t1, w1 = SERIF.text("Abogados", 40, x, 66, 0.05, smcp=True)
    t2, _ = SERIF.text("Remates Judiciales", 40, x + w1 + 13, 66, 0.05, smcp=True)
    art.add(t1, _name_color(kind, c)); art.add(t2, c["fg"])
    return art.svg(pad=3)


def arj_avatar(kind, accent="verde", shape="square"):
    c = palette("negativo", accent)
    side = 200.0
    parts, w, depth = arj(kind)
    k = 148.0 / w
    x = (side - w * k) / 2
    y = (side - (100 + depth) * k) / 2
    art = Art()
    art.add(circle(side / 2, side / 2, side / 2) if shape == "circle" else rrect(0, 0, side, side, 44), c["bg"])
    _arj_add(art, c, parts, x=x, y=y, k=k)
    return art.svg(box=(0, 0, side, side), title="ARJ")


MARKS = {"punto": mark_punto, "r": mark_r}


# ------------------------------------------------------------ armado

def palette(mode, accent):
    on_white, on_navy = ACCENTS[accent]
    if mode == "color":
        return dict(fg=NAVY, sub=GREY, acc=on_white, bg="#FFFFFF", rule="#B9BED0")
    if mode == "negativo":
        return dict(fg="#FFFFFF", sub="#C9CDDD", acc=on_navy, bg=NAVY, rule="#5A6290")
    if mode == "mono":
        return dict(fg="#111111", sub="#111111", acc="#111111", bg="#FFFFFF", rule="#111111")
    raise ValueError(mode)


class Art:
    """Lienzo mínimo: acumula trazos por color y entrega un SVG ajustado."""

    def __init__(self):
        self.items = []

    def add(self, path, fill, opacity=None):
        if not list(path.contours):
            return
        self.items.append((path, fill, opacity))

    def svg(self, pad=0.0, title=NAME, bg=None, radius=0.0, box=None):
        x0, y0, x1, y1 = box or bbox([p for p, _, _ in self.items])
        x0 -= pad; y0 -= pad; x1 += pad; y1 += pad
        w, h = x1 - x0, y1 - y0
        body = ""
        if bg:
            rx = f' rx="{num(radius)}"' if radius else ""
            body += f'<rect x="{num(x0)}" y="{num(y0)}" width="{num(w)}" height="{num(h)}"{rx} fill="{bg}"/>'
        for p, fill, opacity in self.items:
            o = f' opacity="{opacity}"' if opacity else ""
            body += f'<path d="{d_of(p)}" fill="{fill}"{o}/>'
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{num(x0)} {num(y0)} {num(w)} {num(h)}" '
            f'role="img" aria-label="{title}"><title>{title}</title>{body}</svg>'
        )


SUB_SIZE, SUB_TRACK = 13.0, 0.55     # «ABOGADOS»


def endorsement(art, c, x, y, right):
    art.add(rrect(x, y - 22, right - x, 0.8), c["rule"])
    e1, _ = SANS.text("CON EL RESPALDO DE", 7.6, x, y, 0.3)
    e2, _ = SERIF.text("CÁCERES & CAMIRUAGA", 11.6, x, y + 17, 0.2)
    art.add(e1, c["sub"]); art.add(e2, c["fg"])


def punto_principal(mode="color", accent="verde", endorsed=False):
    """«Remates / Judiciales.» en dos líneas, con «ABOGADOS» debajo. Versión principal."""
    c = palette(mode, accent)
    size, lead = 72.0, 78.0
    art = Art()
    l1, _ = SERIF.text("Remates", size, 0, 0, 0.02)
    l2, w2 = SERIF.text("Judiciales", size, 0, lead, 0.02)
    art.add(l1, c["fg"]); art.add(l2, c["fg"])
    art.add(place(period(size, w2), 0, lead), c["acc"])
    sub, _ = SANS.text("ABOGADOS", 15.0, 2, lead + 44, 0.5)
    art.add(sub, c["sub"])
    if endorsed:
        endorsement(art, c, 2, lead + 42 + 44, w2 + 0.3 * size)
    return art.svg(pad=3)


def punto_horizontal(mode="color", accent="verde"):
    """«Remates Judiciales.» en una línea, para encabezados angostos."""
    c = palette(mode, accent)
    size = 60.0
    art = Art()
    t, w = SERIF.text("Remates Judiciales", size, 0, 0, 0.0)
    art.add(t, c["fg"])
    art.add(period(size, w), c["acc"])
    sub, _ = SANS.text("ABOGADOS", 15.5, 2, 38, 0.5)
    art.add(sub, c["sub"])
    return art.svg(pad=3)


def r_horizontal(mode="color", accent="verde", endorsed=False):
    """R de martillo, línea divisoria, nombre en versalitas y «ABOGADOS» con una
    línea corta de acento. Versión principal del concepto."""
    c = palette(mode, accent)
    m = mark_r(150.0)
    art = Art()
    art.add(m["main"], c["fg"])
    x_rule = m["w"] + 24
    art.add(rrect(x_rule, 4, 1.4, 146), c["rule"])
    x = x_rule + 26
    size = 64.0
    l1, w1 = SERIF.text("Remates", size, x, 56, 0.04, smcp=True)
    l2, w2 = SERIF.text("Judiciales", size, x, 114, 0.04, smcp=True)
    art.add(l1, c["fg"]); art.add(l2, c["fg"])
    art.add(rrect(x + 2, 145.2, 34, 2.6), c["acc"])
    sub, _ = SANS.text("ABOGADOS", SUB_SIZE, x + 50, 151, SUB_TRACK)
    art.add(sub, c["sub"])
    if endorsed:
        endorsement(art, c, x + 2, 150 + 44, x + max(w1, w2))
    return art.svg(pad=3)


def r_insignia(accent="verde"):
    """La R blanca dentro de un cuadro azul, con el nombre al lado."""
    c = palette("color", accent)
    side = 160.0
    m = mark_r(92.0)
    art = Art()
    art.add(rrect(0, 0, side, side, 14), NAVY)
    art.add(place(m["main"], (side - m["w"]) / 2 + 2, (side - m["h"]) / 2), "#FFFFFF")
    x = side + 30
    size = 62.0
    l1, _ = SERIF.text("Remates", size, x, 60, 0.04, smcp=True)
    l2, _ = SERIF.text("Judiciales", size, x, 117, 0.04, smcp=True)
    art.add(l1, c["fg"]); art.add(l2, c["fg"])
    art.add(rrect(x + 2, 149.2, 34, 2.6), c["acc"])
    sub, _ = SANS.text("ABOGADOS", SUB_SIZE, x + 50, 155, SUB_TRACK)
    art.add(sub, c["sub"])
    return art.svg(pad=3)


def r_vertical(mode="color", accent="verde"):
    """R de martillo arriba y el nombre en versalitas centrado."""
    c = palette(mode, accent)
    m = mark_r(136.0)
    size = 52.0
    w = SERIF.width("Remates Judiciales", size, 0.06, smcp=True)
    cx = w / 2
    art = Art()
    art.add(place(m["main"], cx - m["w"] / 2 + 4, 0), c["fg"])
    y = m["h"] + 60
    t, _ = SERIF.text("Remates Judiciales", size, cx, y, 0.06, "middle", smcp=True)
    art.add(t, c["fg"])
    sub, ws = SANS.text("ABOGADOS", SUB_SIZE, cx, y + 34, SUB_TRACK, "middle")
    art.add(sub, c["sub"])
    cap = SANS.cap(SUB_SIZE)
    for bx in (cx - ws / 2 - 40, cx + ws / 2 + 14):
        art.add(rrect(bx, y + 34 - cap / 2 - 1.3, 26, 2.6), c["acc"])
    return art.svg(pad=3)


def r_sello(mode="color", accent="verde"):
    """Sello circular: para documentos, firmas de correo y presentaciones."""
    c = palette(mode, accent)
    R0 = 150.0
    art = Art()
    art.add(minus(circle(0, 0, R0), circle(0, 0, R0 - 3.2)), c["fg"])
    art.add(minus(circle(0, 0, R0 - 44), circle(0, 0, R0 - 45.6)), c["fg"])
    art.add(arc_text(SANS, "REMATES JUDICIALES", 15.5, R0 - 29, 90, 0.34), c["fg"])
    art.add(arc_text(SANS, "ABOGADOS", 15.5, R0 - 16, 270, 0.5, bottom=True), c["fg"])
    m = mark_r(124.0)
    art.add(place(m["main"], -m["w"] / 2 + 4, -m["h"] / 2 - 2), c["fg"])
    art.add(union(circle(-(R0 - 22), 6, 3.2), circle(R0 - 22, 6, 3.2)), c["acc"])
    return art.svg(pad=2, title="Remates Judiciales · Abogados")


def symbol(kind, mode="color", accent="verde"):
    c = palette(mode, accent)
    m = MARKS[kind](100.0)
    art = Art()
    art.add(m["main"], c["fg"])
    art.add(m["accent"], c["acc"])
    return art.svg(pad=2)


def avatar(kind, accent="verde", shape="square"):
    """Ícono para redes, WhatsApp y pestaña del navegador."""
    c = palette("negativo", accent)
    side = 200.0
    target = {"punto": 98.0, "r": 108.0}[kind]
    m = MARKS[kind](target)
    x = (side - m["w"]) / 2
    y = (side - m["h"]) / 2
    if kind == "punto":
        x -= 3
    art = Art()
    art.add(circle(side / 2, side / 2, side / 2) if shape == "circle" else rrect(0, 0, side, side, 44), c["bg"])
    art.add(place(m["main"], x, y), c["fg"])
    art.add(place(m["accent"], x, y), c["acc"])
    return art.svg(box=(0, 0, side, side), title="Remates Judiciales")


def data_uri(rel, max_w):
    im = Image.open(os.path.join(BRAND, rel)).convert("RGBA")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def main():
    out = os.path.join(HERE, "logos")
    os.makedirs(out, exist_ok=True)
    for old in glob.glob(os.path.join(out, "*.svg")):
        os.remove(old)

    files = {}
    for mode in ("color", "negativo", "mono"):
        files[f"punto-principal-{mode}"] = punto_principal(mode)
        files[f"punto-horizontal-{mode}"] = punto_horizontal(mode)
        files[f"r-horizontal-{mode}"] = r_horizontal(mode)
        files[f"r-vertical-{mode}"] = r_vertical(mode)
        files[f"r-sello-{mode}"] = r_sello(mode)
        for kind in MARKS:
            files[f"{kind}-simbolo-{mode}"] = symbol(kind, mode)
    for kind in MARKS:
        files[f"{kind}-avatar"] = avatar(kind)
        files[f"{kind}-avatar-circular"] = avatar(kind, shape="circle")
    for kind in ("ligadura", "iniciales"):
        for mode in ("color", "negativo", "mono"):
            files[f"arj-{kind}-simbolo-{mode}"] = arj_simbolo(kind, mode)
            files[f"arj-{kind}-horizontal-{mode}"] = arj_horizontal(kind, mode)
            files[f"arj-{kind}-vertical-{mode}"] = arj_vertical(kind, mode)
            files[f"arj-{kind}-linea-{mode}"] = arj_linea(kind, mode)
        files[f"arj-{kind}-avatar"] = arj_avatar(kind)
        files[f"arj-{kind}-avatar-circular"] = arj_avatar(kind, shape="circle")
    files["punto-principal-con-respaldo"] = punto_principal(endorsed=True)
    files["r-horizontal-con-respaldo"] = r_horizontal(endorsed=True)
    files["r-insignia"] = r_insignia()
    for name, content in files.items():
        with open(os.path.join(out, f"remates-judiciales-{name}.svg"), "w", encoding="utf-8") as fh:
            fh.write(content)

    slots = dict(files)
    for acc in ACCENTS:
        slots[f"punto-principal-color-{acc}"] = punto_principal("color", acc)
        slots[f"r-horizontal-color-{acc}"] = r_horizontal("color", acc)
    slots["img-cc"] = data_uri("caceres-camiruaga/logo-1-color.png", 900)
    slots["img-cc-mono"] = data_uri("caceres-camiruaga/logo-3-monograma-color.png", 360)
    slots["img-ic"] = data_uri("inversiones-caceres/logo-2-color.png", 900)
    slots["img-ic-mono"] = data_uri("inversiones-caceres/logo-3-monograma-color.png", 360)
    ref = os.path.join(HERE, "referencias", "estudios.png")
    if os.path.exists(ref):
        slots["img-ref-estudios"] = data_uri("remates-judiciales/referencias/estudios.png", 870)

    with open(os.path.join(HERE, "propuesta.template.html"), encoding="utf-8") as fh:
        html = fh.read()
    for key in sorted(slots, key=len, reverse=True):
        html = html.replace("{{" + key + "}}", slots[key])
    if "{{" in html:
        i = html.index("{{")
        raise SystemExit(f"Falta un valor en la plantilla: {html[i:html.index('}}', i) + 2]}")
    with open(os.path.join(HERE, "propuesta.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"{len(files)} logos y propuesta.html generados")


if __name__ == "__main__":
    main()
