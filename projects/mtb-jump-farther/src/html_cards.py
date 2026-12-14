"""Animated graphics coded in HTML/CSS/SVG, rendered frame by frame with Playwright (transparent).
Each card's internal beats (a tick, an arc, a second row) are tied to WORDS too: broll.py passes
MARKS = {name: seconds after the card starts} resolved from words.json.
Only the animated part is rendered; broll.py holds the last frame and animates the exit."""
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'fonts', 'Montserrat-wght.ttf')

CSS = """
@font-face{font-family:M;src:url('file://%s');font-weight:100 900}
html,body{margin:0;width:1920px;height:1080px;background:transparent;overflow:hidden}
body{font-family:M;color:#fff;-webkit-font-smoothing:antialiased}
#card{position:absolute}
.L{left:110px}.R{right:110px}.C{left:50%%;transform:translateX(-50%%)}
.panel{background:rgba(14,14,14,.80);border-radius:22px;padding:30px 38px;box-shadow:0 16px 44px rgba(0,0,0,.45)}
.k{font-weight:800;letter-spacing:.04em;text-transform:uppercase}
.am{color:#F2C14E}.gr{color:#7CD992}.rd{color:#FF6B5E}
.sm{font-size:26px;font-weight:700;letter-spacing:.18em;opacity:.85}
.at{animation-delay:var(--d,0s)!important}
@keyframes pop{0%%{transform:scale(.6);opacity:0}60%%{transform:scale(1.05);opacity:1}100%%{transform:scale(1);opacity:1}}
@keyframes up{0%%{transform:translateY(24px);opacity:0}100%%{transform:none;opacity:1}}
@keyframes inl{0%%{transform:translateX(-60px);opacity:0}100%%{transform:none;opacity:1}}
@keyframes wipe{0%%{clip-path:inset(0 100%% 0 0)}100%%{clip-path:inset(0 0 0 0)}}
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes dim{to{opacity:.35}}
.pop{animation:pop .2s cubic-bezier(.2,.8,.3,1.2) both}
.up{animation:up .3s ease-out both}
.inl{animation:inl .3s ease-out both}
.wipe{animation:wipe .45s ease-out both}
.fade{animation:fade .25s ease-out both}
.drawp{stroke-dasharray:2000;stroke-dashoffset:2000;animation:draw .7s ease-out both}
""" % FONT

BIKE = ('<g fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="-34" cy="12" r="22"/><circle cx="34" cy="12" r="22"/>'
        '<path d="M-34 12 L-8 -14 L24 -14 L34 12 M-8 -14 L4 12 L-34 12 M24 -14 L18 -30 M10 -30 L28 -30 M-8 -14 L-12 -24"/></g>')


def chapter(num, title):
    return f"""<div id="card" class="L" style="top:430px">
  <div class="inl" style="display:flex;align-items:center;gap:22px">
    <span class="am" style="font-size:44px;font-weight:500;letter-spacing:.3em">{num}</span>
    <span class="wipe" style="display:block;width:120px;height:4px;background:#fff;animation-delay:.12s"></span></div>
  <div class="k wipe" style="font-size:118px;line-height:1.05;text-shadow:0 6px 30px rgba(0,0,0,.6);animation-delay:.1s;animation-duration:.5s">{title}</div>
</div>"""


def profile_svg(w=820, h=300, arcs='', extra='', deck=False):
    """side profile of a tabletop: run-in, lip, deck, landing, flat"""
    g = f'<path d="M0 260 L150 260 Q250 260 300 175 L300 175 L470 175 L620 260 L{w} 260" fill="rgba(255,255,255,.10)" stroke="#fff" stroke-width="5"/>'
    if deck:
        g += '<path class="fade at" style="--d:var(--deck)" d="M300 175 L470 175" stroke="#F2C14E" stroke-width="12"/>'
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">{g}{arcs}{extra}</svg>'


def arc(d, color, mark, dash=True):
    return (f'<path class="drawp at" style="--d:var(--{mark})" d="{d}" fill="none" stroke="{color}" stroke-width="6" '
            f'stroke-linecap="round"{" stroke-dasharray=\'2000\'" if dash else ""}/>')


GFX = {
 'h_farther': lambda: """<div id="card" class="R panel pop" style="top:170px;width:600px">
   <div class="sm am">HOW TO JUMP</div><div class="k" style="font-size:104px;line-height:1">FARTHER</div>
   <svg width="600" height="70" style="margin-top:10px"><path class="drawp" style="animation-delay:.2s" d="M4 35 L560 35" stroke="#F2C14E" stroke-width="7"/>
   <path class="fade" style="animation-delay:.8s" d="M540 12 L590 35 L540 58" fill="none" stroke="#F2C14E" stroke-width="7"/>
   """ + ''.join(f'<path class="fade" style="animation-delay:{.25+i*.06:.2f}s" d="M{10+i*60} 35 L{10+i*60} {18 if i%2 else 10}" stroke="#fff" stroke-width="4"/>' for i in range(10)) + "</svg></div>",
 'h_twocurves': lambda: f"""<div id="card" class="R panel pop" style="top:120px">
   <div class="sm">A JUMP IS TWO CURVES</div>
   {profile_svg(arcs=arc('M300 175 Q385 40 520 205', '#F2C14E', 'takeoff'),
     extra='<g class="fade at" style="--d:var(--takeoff)"><text x="170" y="120" fill="#7CD992" font-family="M" font-weight="800" font-size="30">TAKEOFF ↗</text></g>'
           '<g class="fade at" style="--d:var(--landing)"><text x="560" y="150" fill="#7CD992" font-family="M" font-weight="800" font-size="30">↘ LANDING</text></g>')}
   </div>""",
 'h_check2': lambda: """<div id="card" class="L panel pop" style="top:200px">
   <div class="k up" style="font-size:54px"><span class="gr">✓</span> RIGHT SPEED</div>
   <div class="k up at" style="font-size:54px;margin-top:10px;--d:var(--body)"><span class="gr">✓</span> CENTERED BODY</div></div>""",
 'h_tabletop': lambda: f"""<div id="card" class="R panel pop" style="top:120px">
   <div class="sm">START ON SMALL TABLETOPS</div>
   {profile_svg(deck=True, arcs=arc('M300 175 Q350 110 420 172', '#7CD992', 'short'),
     extra='<g class="fade at" style="--d:var(--deck)"><text x="330" y="225" fill="#F2C14E" font-family="M" font-weight="800" font-size="30">DECK</text></g>'
           '<g class="fade at" style="--d:var(--short)"><text x="330" y="70" fill="#fff" font-family="M" font-weight="700" font-size="26">SHORT? YOU JUST ROLL OUT</text></g>')}
   </div>""",
 'h_speedarcs': lambda: f"""<div id="card" class="R panel pop" style="top:110px">
   <div class="sm">SPEED SETS DISTANCE</div>
   {profile_svg(arcs=arc('M300 175 Q350 95 410 172', '#FF6B5E', 'slow') + arc('M300 175 Q470 -20 690 258', '#FF6B5E', 'fast') + arc('M300 175 Q400 40 535 198', '#7CD992', 'sweet', ),
     extra='<g class="fade at" style="--d:var(--slow)"><text x="40" y="70" fill="#FF6B5E" font-family="M" font-weight="800" font-size="28">TOO SLOW: CASE</text></g>'
           '<g class="fade at" style="--d:var(--fast)"><text x="520" y="60" fill="#FF6B5E" font-family="M" font-weight="800" font-size="28">TOO FAST: FLAT</text></g>'
           '<g class="fade at" style="--d:var(--sweet)"><text x="560" y="200" fill="#7CD992" font-family="M" font-weight="800" font-size="28">SWEET SPOT</text></g>')}
   </div>""",
 'h_weight': lambda: f"""<div id="card" class="L panel pop" style="top:150px;width:640px">
   <div style="display:flex;align-items:center;gap:30px"><svg width="140" height="110" viewBox="-70 -55 140 110"><g style="transform-origin:0 0;animation:rotb .6s ease-in-out .3s both">{BIKE}</g></svg>
     <div class="k" style="font-size:40px;line-height:1.15">WEIGHT BACK<br><span class="rd">→ LOOP OUT</span></div></div>
   <div class="up at" style="display:flex;align-items:center;gap:30px;margin-top:16px;--d:var(--fwd)"><svg width="140" height="110" viewBox="-70 -55 140 110"><g class="at" style="transform-origin:0 0;animation:rotf .6s ease-in-out both;--d:calc(var(--fwd) + .3s)">{BIKE}</g></svg>
     <div class="k" style="font-size:40px;line-height:1.15">WEIGHT FORWARD<br><span class="rd">→ NOSE-DIVE</span></div></div>
   <style>@keyframes rotb{{to{{transform:rotate(-28deg)}}}}@keyframes rotf{{to{{transform:rotate(28deg)}}}}</style></div>""",
 'h_steps': lambda: """<div id="card" class="R panel pop" style="top:200px">
   <div style="display:flex;gap:18px;align-items:center;font-size:46px" class="k">
   <span class="fade">CROUCH</span><span class="am">→</span><span class="fade at" style="--d:var(--extend)">EXTEND</span><span class="am fade at" style="--d:var(--extend)">→</span>
   <span class="fade at gr" style="--d:var(--lip)">LIP</span></div>
   <div class="sm fade at" style="margin-top:12px;--d:var(--lip)">PUSH FINISHES AS THE WHEELS REACH THE LIP</div></div>""",
 'h_lift': lambda: f"""<div id="card" class="L panel pop" style="top:150px">
   <div class="sm">THE RAMP TURNS PUSH INTO LIFT</div>
   <svg width="560" height="300" viewBox="0 -50 560 300"><path d="M20 230 L200 230 Q330 230 390 90" fill="rgba(255,255,255,.1)" stroke="#fff" stroke-width="5"/>
   <path class="drawp" style="animation-delay:.2s" d="M250 60 L250 200" stroke="#FF6B5E" stroke-width="8"/><path class="fade" style="animation-delay:.6s" d="M232 180 L250 210 L268 180" fill="none" stroke="#FF6B5E" stroke-width="8"/>
   <text class="fade" style="animation-delay:.4s" x="150" y="60" fill="#FF6B5E" font-family="M" font-weight="800" font-size="30">PUSH</text>
   <path class="drawp at" style="--d:var(--lift)" d="M390 90 L470 -20" stroke="#7CD992" stroke-width="8"/>
   <path class="fade at" style="--d:var(--lift)" d="M445 0 L478 -28 L482 18" fill="none" stroke="#7CD992" stroke-width="8"/>
   <text class="fade at" style="--d:var(--lift)" x="420" y="140" fill="#7CD992" font-family="M" font-weight="800" font-size="30">LIFT</text></svg></div>""",
 'h_timing': lambda: """<div id="card" class="R panel pop" style="top:200px;width:660px">
   <div class="sm">PRELOAD TIMING</div>
   <div style="display:flex;margin-top:16px;height:90px;border-radius:12px;overflow:hidden;font-size:30px" class="k">
     <div class="fade at" style="flex:1;display:flex;align-items:center;justify-content:center;background:#c9473d;--d:var(--early)">TOO EARLY</div>
     <div style="flex:.8;display:flex;align-items:center;justify-content:center;background:#2e8a4a">LIP ✓</div>
     <div class="fade at" style="flex:1;display:flex;align-items:center;justify-content:center;background:#c9473d;--d:var(--late)">TOO LATE</div></div>
   <div style="display:flex;justify-content:space-between;margin-top:10px" class="sm"><span class="fade at" style="--d:var(--early)">ENERGY GONE</span><span class="fade at" style="--d:var(--late)">IT KICKS YOU</span></div></div>""",
 'h_yank': lambda: f"""<div id="card" class="L panel pop" style="top:170px;width:560px">
   <div class="sm rd">YANKING THE BARS</div>
   <div style="display:flex;align-items:center;gap:30px;margin-top:10px"><svg width="170" height="130" viewBox="-85 -65 170 130"><g style="transform-origin:34px 34px;animation:rotb2 .7s ease-in-out .25s both">{BIKE}</g>
     <path class="drawp" style="animation-delay:.3s" d="M-40 -50 Q-75 -15 -55 25" fill="none" stroke="#FF6B5E" stroke-width="6"/></svg>
     <div class="k" style="font-size:38px;line-height:1.2">WEIGHT BACK<br><span class="fade at" style="--d:var(--front)">FRONT LIFTS</span><br><span class="rd fade at" style="--d:var(--front)">→ LOOP OUT</span></div></div>
   <style>@keyframes rotb2{{to{{transform:rotate(-24deg)}}}}</style></div>""",
 'h_legsarms': lambda: """<div id="card" class="R panel pop" style="top:220px">
   <div class="k" style="font-size:76px;line-height:1.1"><span class="gr">✓</span> LEGS</div>
   <div class="k pop at" style="font-size:76px;line-height:1.1;--d:var(--arms)"><span class="rd">✗</span> ARMS</div></div>""",
 'h_downslope': lambda: """<div id="card" class="L panel pop" style="top:150px">
   <div style="display:flex;align-items:center;gap:26px"><svg width="220" height="110"><path d="M10 20 L140 95 L215 95" fill="none" stroke="#fff" stroke-width="5"/>
     <path class="drawp" style="animation-delay:.2s" d="M30 10 L120 62 L200 80" fill="none" stroke="#7CD992" stroke-width="7"/></svg>
     <div class="k" style="font-size:40px;line-height:1.15">DOWNSLOPE<br><span class="gr">SPEED KEPT</span></div></div>
   <div class="up at" style="display:flex;align-items:center;gap:26px;margin-top:14px;--d:var(--flat)"><svg width="220" height="110"><path d="M10 95 L215 95" fill="none" stroke="#fff" stroke-width="5"/>
     <path class="drawp at" style="--d:var(--flat)" d="M20 10 L110 92" fill="none" stroke="#FF6B5E" stroke-width="7"/><text class="fade at" style="--d:calc(var(--flat) + .4s)" x="125" y="80" fill="#FF6B5E" font-family="M" font-weight="800" font-size="34">STOP</text></svg>
     <div class="k" style="font-size:40px;line-height:1.15">FLAT<br><span class="rd">MOMENTUM GONE</span></div></div></div>""",
 'h_recap': lambda: """<div id="card" class="R panel pop" style="top:110px;width:600px">
   <div class="sm am">RECAP</div>""" + ''.join(
     f'<div class="k up at" style="font-size:40px;margin-top:12px;--d:var(--{m})"><span class="gr">✓</span> {t}</div>'
     for m, t in [('r1', 'Speed sets distance'), ('r2', 'Centered body'), ('r3', 'Preload + pop'), ('r4', 'Loose in the air'), ('r5', 'Match the landing')]) + '</div>',
 'h_fiveruns': lambda: """<div id="card" class="L panel pop" style="top:180px">
   <div style="display:flex;gap:16px">""" + ''.join(
     f'<div class="pop" style="animation-delay:{.15+i*.18:.2f}s;width:76px;height:76px;border-radius:50%;background:#2e8a4a;display:flex;align-items:center;justify-content:center;font-size:44px;font-weight:800">✓</div>' for i in range(5)) +
   """</div><div class="k up" style="font-size:44px;margin-top:18px;animation-delay:1.0s">5 CLEAN RUNS IN A ROW</div>
   <div class="k up at am" style="font-size:44px;--d:var(--add)">THEN ADD SPEED</div></div>""",
 'h_comment': lambda: """<div id="card" class="R pop" style="top:220px;width:640px;background:#fff;color:#0f0f0f;border-radius:18px;padding:26px 30px;box-shadow:0 16px 44px rgba(0,0,0,.45)">
   <div style="display:flex;gap:18px;align-items:center"><div style="width:62px;height:62px;border-radius:50%;background:#111;color:#F2C14E;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:22px">404</div>
   <div><div style="font-weight:700;font-size:24px">@404.carvon</div><div style="font-size:20px;color:#606060">Pinned</div></div></div>
   <div class="wipe" style="font-weight:600;font-size:34px;margin-top:16px;animation-duration:1.2s;animation-timing-function:steps(34);animation-delay:.3s;white-space:nowrap">What jump are you working on?</div>
   <div style="display:flex;gap:28px;margin-top:16px;font-weight:700;font-size:22px;color:#606060"><span>REPLY</span><span class="fade" style="animation-delay:1.5s;color:#065fd4">COMMENT BELOW</span></div></div>""",
}
for k, n, t in [('h_ch1', '01', 'Approach speed'), ('h_ch2', '02', 'Body position'), ('h_ch3', '03', 'Preload'), ('h_ch4', '04', 'Takeoff'),
                ('h_ch5', '05', 'Air control'), ('h_ch6', '06', 'Landing'), ('h_ch7', 'FIX IT', '4 common mistakes')]:
    GFX[k] = (lambda n=n, t=t: chapter(n, t))


def page(name, marks, side=None):
    body = GFX[name]()
    if side:
        body = body.replace('id="card" class="L', f'id="card" class="{side}').replace('id="card" class="R', f'id="card" class="{side}')
    mk = ';'.join(f'--{k}:{v:.3f}s' for k, v in marks.items())
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body style="{mk}">{body}</body></html>'


def render(jobs, outdir, fps=30):
    """jobs: [(id, gfx_name, marks, side)] -> outdir/<id>/f%04d.png (+ box.json); returns {id: box}"""
    from playwright.sync_api import sync_playwright
    boxes = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/opt/pw-browsers/chromium', args=['--no-sandbox']); pg = b.new_page(viewport={'width': 1920, 'height': 1080})
        for cid, name, marks, side in jobs:
            d = os.path.join(outdir, cid); os.makedirs(d, exist_ok=True)
            for f in os.listdir(d): os.remove(os.path.join(d, f))
            html = os.path.join(d, 'page.html'); open(html, 'w').write(page(name, marks, side))
            pg.goto('file://' + html); pg.evaluate('document.fonts.ready')
            pg.evaluate('document.getAnimations().forEach(a=>a.pause())')
            end = pg.evaluate("Math.max(0.5,...document.getAnimations().map(a=>a.effect.getComputedTiming().endTime/1000))")
            pg.evaluate("document.getAnimations().forEach(a=>{a.currentTime=1e7})")
            r = pg.evaluate("(()=>{const e=document.getElementById('card').getBoundingClientRect();return [e.left,e.top,e.width,e.height]})()")
            pad = 50
            x0, y0 = max(0, int(r[0]) - pad), max(0, int(r[1]) - pad)
            x1, y1 = min(1920, int(r[0] + r[2]) + pad), min(1080, int(r[1] + r[3]) + pad)
            clip = dict(x=x0, y=y0, width=x1 - x0, height=y1 - y0)
            n = int(end * fps) + 2
            for i in range(n):
                pg.evaluate(f"document.getAnimations().forEach(a=>{{a.currentTime={i * 1000 / fps}}})")
                pg.screenshot(path=os.path.join(d, f'f{i:04d}.png'), clip=clip, omit_background=True)
            boxes[cid] = dict(x=x0, y=y0, w=x1 - x0, h=y1 - y0, frames=n, card=[r[0], r[1], r[2], r[3]])
            json.dump(boxes[cid], open(os.path.join(d, 'box.json'), 'w'))
        b.close()
    return boxes
