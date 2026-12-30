# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""What the manuals share: the page, the invented console and its controller, and printing through headless Chrome."""
import json, os, pathlib, re, shutil, subprocess, tempfile
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame
from letters import block, gradient
HERE = pathlib.Path(__file__).resolve().parent
F = HERE.parents[1] / "emanual" / "fonts"
WORK = pathlib.Path(tempfile.gettempdir()) / "emanual-manuals"      # pictures on their way into a page
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CSS = f"""@font-face{{font-family:B;src:url('file://{F}/DejaVuSans.ttf')}}@font-face{{font-family:B;font-weight:700;src:url('file://{F}/DejaVuSans-Bold.ttf')}}
@page{{size:120mm 120mm;margin:0}}*{{box-sizing:border-box;margin:0;padding:0}}html{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}body{{zoom:.75591;font:12.5px/1.42 B;color:#111}}
.page{{width:600px;height:600px;position:relative;overflow:hidden;break-after:page;background:#fff}}.page:last-child{{break-after:auto}}
.at{{position:absolute}}.fill{{position:absolute;inset:0;width:100%;height:100%}}svg{{display:block}}img{{display:block}}b{{font-weight:700}}
.n{{transform:scaleX(.86);transform-origin:0 0;width:116.28%}}.n.r{{transform-origin:100% 0;margin-left:-16.28%}}p{{margin-bottom:7px}}
.num{{position:absolute;bottom:0;width:46px;height:30px;font:700 14px/30px B;text-align:center;color:#fff}}.odd .num{{right:0}}.even .num{{left:0}}
table{{border-collapse:collapse}}td,th{{text-align:left;vertical-align:top}}.dots{{display:flex}}.dots i{{flex:1;border-bottom:2px dotted currentColor;margin:0 6px 5px;opacity:.6}}
.key{{display:inline-block;min-width:17px;height:17px;border-radius:9px;font:700 11px/17px B;text-align:center;color:#fff;padding:0 3px;vertical-align:1px}}"""
KEYS = {"A": "#d5342b", "B": "#e3a008", "C": "#2a8f4a", "D": "#2f63c0"}
def key(c): return f'<span class="key" style="background:{KEYS.get(c, "#444")}">{c}</span>'
def pic(name): return f"file://{WORK}/{name}"
def at(x, y, inner, w=None, extra=""): return f'<div class="at" style="left:{x}px;top:{y}px;{f"width:{w}px;" if w else ""}{extra}">{inner}</div>'
def lines(*ends, colour="#111", width=1.4, dot=3):
    return '<svg class="fill" viewBox="0 0 600 600">' + "".join(f'<polyline points="{" ".join(f"{x},{y}" for x, y in e)}" fill="none" stroke="{colour}" stroke-width="{width}"/><circle cx="{e[-1][0]}" cy="{e[-1][1]}" r="{dot}" fill="{colour}"/>' for e in ends) + "</svg>"
def disc(size, light="#ff8a1e", dark="#fff"):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 40 40"><circle cx="20" cy="20" r="18.5" fill="{light}"/><path d="M20 1.5A18.5 18.5 0 0 1 38.5 20H27A7 7 0 0 0 20 13ZM20 38.5A18.5 18.5 0 0 1 1.5 20H13A7 7 0 0 0 20 27Z" fill="{dark}"/><circle cx="20" cy="20" r="6.5" fill="#16181d"/><circle cx="20" cy="20" r="2.6" fill="{dark}"/></svg>'
def strip(ages, code):
    """The console's own band down the left of every cover."""
    return (f'<div class="at" style="left:0;top:0;width:58px;height:600px;background:linear-gradient(90deg,#0b0c10,#2b2f38 55%,#14161b)">'
            f'<div class="at" style="left:10px;top:12px">{disc(38)}</div>'
            f'<div class="at" style="left:14px;bottom:122px;transform-origin:0 100%;transform:translateY(0) rotate(-90deg) translateY(100%);white-space:nowrap">{block("NOVADISC", 25, 1.0, .75, 0, "miter", "butt", "#f4f5f7")}</div>'
            f'<div class="at" style="left:11px;top:66px;width:36px;text-align:center;font:700 21px/24px B;color:#ff8a1e">32</div>'
            f'<div class="at" style="left:8px;bottom:12px;width:42px;height:62px;background:#fff;color:#111;text-align:center;border-radius:3px"><div style="font:700 7px/11px B">AGES</div><div style="font:700 25px/27px B;letter-spacing:-1px">{ages}</div><div style="background:#111;color:#fff;font:700 6.4px/14px B;margin:3px 3px 0">AND UP</div></div>'
            f'<div class="at" style="left:0;bottom:84px;width:58px;text-align:center;font:8px B;color:#aab">{code}</div></div>')
def pad(w, body="#c9ccd2", dark="#8c919c", line="#22252b"):
    """The Novadisc controller, 460 by 300."""
    b = "".join(f'<circle cx="{x}" cy="{y}" r="17" fill="{KEYS[c]}" stroke="{line}" stroke-width="2.4"/><ellipse cx="{x-4}" cy="{y-7}" rx="7" ry="3.6" fill="#fff" opacity=".45"/><text x="{x}" y="{y+6}" font-family="B" font-weight="700" font-size="16" fill="#fff" text-anchor="middle">{c}</text>' for c, x, y in (("A", 346, 148), ("B", 382, 112), ("C", 310, 112), ("D", 346, 76)))
    return (f'<svg width="{w}" viewBox="0 0 460 300"><defs><linearGradient id="pb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eceef1"/><stop offset=".55" stop-color="{body}"/><stop offset="1" stop-color="{dark}"/></linearGradient></defs>'
            f'<g stroke="{line}" stroke-width="2.6" stroke-linejoin="round"><path d="M68 44Q72 14 108 12H146Q160 13 162 34ZM392 44Q388 14 352 12H314Q300 13 298 34Z" fill="{dark}"/>'
            f'<path d="M114 28Q160 24 186 44H274Q300 24 346 28C414 30 436 74 446 142C456 212 458 282 420 288C384 292 368 226 340 196C326 184 306 184 290 192Q230 206 170 192C154 184 134 184 120 196C92 226 76 292 40 288C2 282 4 212 14 142C24 74 46 30 114 28Z" fill="url(#pb)"/>'
            f'<circle cx="114" cy="112" r="50" fill="{dark}" opacity=".55" stroke="none"/><circle cx="346" cy="112" r="62" fill="{dark}" opacity=".45" stroke="none"/>'
            f'<path d="M101 76H127V99H150V125H127V148H101V125H78V99H101Z" fill="#33373f"/><g fill="#8d939f" stroke="none"><path d="M114 82L121 92H107ZM114 142L121 132H107ZM84 112L94 105V119ZM144 112L134 105V119Z"/></g>'
            f'<rect x="194" y="126" width="30" height="13" rx="6.5" fill="#33373f"/><rect x="238" y="126" width="30" height="13" rx="6.5" fill="#33373f"/><circle cx="230" cy="78" r="13" fill="#ff8a1e"/><path d="M224 28C224 10 236 12 236 0" fill="none" stroke-width="7"/></g>'
            f'<circle cx="230" cy="78" r="4.5" fill="#16181d"/><g font-family="B" font-weight="700" fill="{line}" text-anchor="middle"><text x="209" y="154" font-size="8.5">SELECT</text><text x="253" y="154" font-size="8.5">START</text><text x="114" y="24" font-size="11" fill="#fff">L</text><text x="346" y="24" font-size="11" fill="#fff">R</text></g>{b}</svg>')
def console(w, line="#22252b"):
    """The Novadisc 32 from above and in front, 460 by 270."""
    return (f'<svg width="{w}" viewBox="0 0 460 270"><defs><linearGradient id="ct" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f1f2f4"/><stop offset="1" stop-color="#a9aeb8"/></linearGradient><linearGradient id="cf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8f95a1"/><stop offset="1" stop-color="#5d626d"/></linearGradient></defs>'
            f'<g stroke="{line}" stroke-width="2.4" stroke-linejoin="round"><path d="M66 24H394L440 168H20Z" fill="url(#ct)"/><path d="M20 168H440V234Q440 242 432 242H28Q20 242 20 234Z" fill="url(#cf)"/>'
            f'<ellipse cx="230" cy="96" rx="118" ry="60" fill="#d5d8dd"/><ellipse cx="230" cy="93" rx="104" ry="51" fill="#eceef1"/><ellipse cx="230" cy="93" rx="30" ry="15" fill="#ff8a1e"/><ellipse cx="230" cy="93" rx="9" ry="4.5" fill="#16181d"/>'
            f'<ellipse cx="66" cy="138" rx="19" ry="11" fill="#3f8f4d"/><ellipse cx="394" cy="138" rx="19" ry="11" fill="#d5d8dd"/><ellipse cx="106" cy="50" rx="11" ry="6" fill="#d5d8dd"/>'
            + "".join(f'<rect x="{x}" y="180" width="118" height="14" rx="3" fill="#262931"/><rect x="{x+6}" y="204" width="106" height="28" rx="12" fill="#262931"/><g fill="#c7a24a" stroke="none">{"".join(f"<rect x={x+22+i*10} y=212 width=5 height=11 />" for i in range(8))}</g>' for x in (78, 264))
            + f'</g><g font-family="B" font-weight="700" fill="#fff" text-anchor="middle" font-size="10"><text x="230" y="192">1&#160;&#160;&#160;2</text></g><circle cx="36" cy="184" r="3" fill="#ff4030"/></svg>')
def shotframe(name, x, y, w, turn=0, edge="#fff", grow=3, shade=True):
    return f'<div class="at" style="left:{x}px;top:{y}px;width:{w}px;transform:rotate({turn}deg);{"background:#0005;" if shade else ""}"><div style="border:{grow}px solid {edge};{"transform:translate(-3px,-3px);" if shade else ""}"><img src="{pic(name)}" style="width:100%"></div></div>'
def grey(inner):
    """The same page printed without colour. Its words are still words, which they would not be after a CSS filter."""
    def tone(match):
        digits = match[1]; short = len(digits) < 6
        r, g, b = (int(digits[i] * 2 if short else digits[i * 2:i * 2 + 2], 16) for i in range(3)); v = round(.3 * r + .59 * g + .11 * b)
        return f"#{v:02x}{v:02x}{v:02x}" + (digits[3:] * 2 if short else digits[6:])
    def copy(match):
        name = match[1]; picture = pygame.image.load(WORK / name); pygame.image.save(pygame.transform.grayscale(picture), WORK / f"grey-{pathlib.Path(name).stem}.png")
        if name.endswith(".jpg"): jpeg(f"grey-{pathlib.Path(name).stem}", 82); return pic(f"grey-{name}")
        return pic(f"grey-{pathlib.Path(name).stem}.png")
    inner = re.sub(re.escape(pic("")) + r"([\w.-]+)", copy, inner)
    inner = re.sub(r"#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b", tone, inner)
    return re.sub(r'(id="|url\(#)(\w+)', r"\1grey-\2", inner)            # gradients are shared between pages, so these need names of their own
def chrome(*args, src) -> str:
    """Shows a page to a Chrome with a profile of its own, which is thrown away afterwards. Now and then one never starts."""
    for wait in (15, 40):
        t = pathlib.Path(tempfile.mkdtemp(dir=WORK))
        try:
            (t / "p.html").write_text(src)
            return subprocess.run([CHROME, "--headless=new", f"--user-data-dir={t}/u", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-background-networking", "--disable-sync", "--allow-file-access-from-files", *args, f"file://{t}/p.html"], capture_output=True, text=True, timeout=wait).stdout
        except subprocess.TimeoutExpired:
            if wait == 40: raise
        finally: shutil.rmtree(t, ignore_errors=True)
def flat(name, size, inner, quality=84):
    """Puts layers of pictures together into one JPEG."""
    png = WORK / f"{name}.png"
    chrome("--hide-scrollbars", "--force-device-scale-factor=1", f"--window-size={size},{size}", f"--screenshot={png}", src=f"<!doctype html><style>*{{margin:0}}body{{width:{size}px;height:{size}px;position:relative;overflow:hidden;background:#000}}</style>{inner}")
    jpeg(name, quality)
def jpeg(name, quality=84):
    """A Mac's own converter makes smaller files than Pygame, which cannot be told how good to make them."""
    png, jpg = WORK / f"{name}.png", WORK / f"{name}.jpg"
    if shutil.which("sips"):
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", str(quality), png, "--out", jpg], capture_output=True, check=True)
    else:
        picture = pygame.image.load(png)
        plain = pygame.Surface(picture.get_size(), depth=24)
        plain.blit(picture, (0, 0))
        pygame.image.save(plain, jpg)
def manual(path, title, pages, css=""):
    html = f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{title}</title><style>{CSS}{css}</style><body>' + "".join(f'<div class="page {"odd" if n % 2 == 0 else "even"} {c}">{b}</div>' for n, (c, b) in enumerate(pages)) + "</body></html>"
    chrome("--no-pdf-header-footer", "--virtual-time-budget=4000", f"--print-to-pdf={path}", src=html)
def warning(dark="#111"):
    return f"""<div style="border:2px solid {dark};padding:9px 11px"><div style="font:700 13.5px/17px B;margin-bottom:5px">PLEASE READ THIS BEFORE YOU PLAY</div><div class="n" style="font-size:12px;line-height:1.4">
<p>A very small number of people may have a seizure when they see certain flashing lights or patterns, including those in video games. If you or anyone in your family has ever had one, talk to a doctor before you play. <b>Stop at once</b> if you feel dizzy, your vision changes, or you lose track of where you are.</p>
<p>Sit well back from the screen. Play in a bright room. Rest for fifteen minutes in every hour, even if you are winning.</p>
<p style="margin:0"><b>Projection televisions:</b> still pictures can leave a permanent mark on the tube. Do not leave the game paused overnight.</p></div></div>"""
def handling():
    return """<b>LOOKING AFTER YOUR DISC</b><ul style="margin:3px 0 0 14px"><li>This disc only works in a NOVADISC 32 console.</li><li>Hold it by the edges. Keep it clean and out of the sun.</li><li>Wipe it from the middle outwards with a soft cloth.</li><li>It is not a drinks mat.</li></ul>"""
def render(scene, wide, tall, name, *settings):
    """Runs a scene on the graphics card and keeps the picture. A setting is NAME=VALUE."""
    head,rest=(HERE / "art/common.glsl").read_text().split("\n",1)
    src=head+"\n"+"".join("#define %s\n"%d.replace("="," ",1) for d in settings)+rest+scene.read_text()+(HERE / "art/main.glsl").read_text()
    page=f"""<!doctype html><style>*{{margin:0}}body{{background:transparent}}canvas{{display:block}}</style><canvas id=c width={wide} height={tall}></canvas><pre id=e style="color:red;position:fixed;top:0;font-size:14px"></pre><script>
const c=document.getElementById('c'),g=c.getContext('webgl2',{{preserveDrawingBuffer:true,premultipliedAlpha:true,alpha:true}});
function S(t,s){{const o=g.createShader(t);g.shaderSource(o,s);g.compileShader(o);if(!g.getShaderParameter(o,g.COMPILE_STATUS)){{document.title='ERR';document.getElementById('e').textContent=g.getShaderInfoLog(o);console.error(g.getShaderInfoLog(o))}}return o}}
const p=g.createProgram();g.attachShader(p,S(g.VERTEX_SHADER,`#version 300 es
in vec2 a;void main(){{gl_Position=vec4(a,0,1);}}`));g.attachShader(p,S(g.FRAGMENT_SHADER,{json.dumps(src)}));g.linkProgram(p);g.useProgram(p);
g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);g.enableVertexAttribArray(0);g.vertexAttribPointer(0,2,g.FLOAT,false,0,0);
g.uniform2f(g.getUniformLocation(p,'res'),{wide},{tall});g.enable(g.SCISSOR_TEST);for(let y=0;y<{tall};y+=50)for(let x=0;x<{wide};x+=200){{g.scissor(x,y,200,50);g.drawArrays(g.TRIANGLES,0,3);g.finish()}}</script>"""
    chrome("--hide-scrollbars", "--force-device-scale-factor=1", "--default-background-color=00000000", f"--window-size={wide},{tall}", "--virtual-time-budget=2000", f"--screenshot={WORK / name}.png", src=page)
    if not (WORK / f"{name}.png").exists():
        raise SystemExit(f"Chrome could not draw {name}")
