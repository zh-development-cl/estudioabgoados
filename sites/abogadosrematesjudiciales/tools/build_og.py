"""Imagen que se ve al compartir el sitio (WhatsApp, redes): el «1» junto a Chile.

Uso:  python3 tools/build_og.py   (usa Chromium con Playwright de Node)
"""
import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(os.path.dirname(HERE), "public")
C = json.load(open(os.path.join(HERE, "chile.json"), encoding="utf-8"))
logo = open(os.path.join(PUB, "assets/img/logo-horizontal-negativo.svg"), encoding="utf-8").read()


def fig(key, fill):
    d = "".join(f'<path d="{r[key]}{r["is"] if key == "cl" else ""}"/>' for r in C["regions"])
    return f'<svg class="f" viewBox="-6 -6 512 2012" fill="{fill}" stroke="#1A2142" stroke-width="6">{d}</svg>'


page = f"""<!doctype html><meta charset="utf-8"><style>
@font-face{{font-family:P;src:url(file://{PUB}/assets/fonts/pagella-regular.woff2)}}
body{{margin:0;width:1200px;height:630px;background:#1A2142;position:relative;color:#fff;font:400 72px/1 P;letter-spacing:-.025em}}
h1{{position:absolute;left:64px;top:62px;margin:0;font:inherit}} .g{{color:#5CC2AE}}
.logo{{position:absolute;left:64px;bottom:58px;width:330px}} .logo svg{{width:100%;height:auto;display:block}}
.f{{position:absolute;top:44px;height:542px;width:138px}} .f:nth-of-type(1){{right:232px}} .f:last-of-type{{right:58px}}
</style><h1>Somos los<br><span>número uno</span><br>en remates<br>judiciales<br><span class="g">en todo Chile.</span></h1>
<div class="logo">{logo}</div>{fig("one", "#fff")}{fig("cl", "#5CC2AE")}"""
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as fh:
    fh.write(page)
js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
      "const p=await b.newPage({viewport:{width:1200,height:630}});await p.goto('file://'+process.argv[1]);"
      "await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:process.argv[2]});await b.close()})()")
subprocess.run(["node", "-e", js, fh.name, os.path.join(PUB, "assets/img/og.png")], check=True)
os.unlink(fh.name)
