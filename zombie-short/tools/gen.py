# Generates the 2-minute cartoon version: compositions/*.html + index.html.
# Flat 2D characters (thick ink outline, big eyes), night-city palette, VO-synced captions.
import json, os, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = json.load(open(os.path.join(ROOT, "tools", "words.json")))
COMP = os.path.join(ROOT, "compositions")

INK = "#111"
SKIN = "#f2d2b0"
GLOW = "#f2b632"

# ---------------------------------------------------------------- characters
HAIR_OLD = "M78 235 Q62 120 150 92 L168 52 L198 96 L232 48 L246 100 Q338 112 326 232 Q306 162 252 150 Q205 178 142 160 Q100 182 78 235 Z"
HAIR_KID = "M84 240 Q70 130 140 104 L130 72 L176 98 L196 58 L222 100 L262 70 L262 112 Q336 130 318 240 Q300 175 250 165 Q215 190 160 170 Q112 190 84 240 Z"


def char(cid, kind, x, y, w, mouth="n", eyes_closed=False, glow=False, flip=False, z=5):
    """Upper-body cartoon character. kind: old | kid | double | zombie."""
    h = w * 1.75
    if kind == "kid":
        top, top_dark, hair, skin = "#8d939e", "#6f7580", HAIR_KID, SKIN
    elif kind == "zombie":
        top, top_dark, hair, skin = "#6b5a44", "#54463a", HAIR_KID, "#9cc27a"
    else:
        top, top_dark, hair, skin = "#2b3f78", "#22325f", HAIR_OLD, SKIN
    pupil = "#c1121f" if kind == "double" else INK
    pr = 6 if kind == "double" else (5 if kind == "zombie" else 13)
    stripes = ""
    if kind == "kid":
        stripes = '<g clip-path="url(#%s-clip)"><rect x="40" y="500" width="320" height="26" fill="#c8322f"/><rect x="40" y="580" width="320" height="26" fill="#c8322f"/><rect x="40" y="660" width="320" height="26" fill="#c8322f"/></g>' % cid
    strings = "" if kind in ("kid", "zombie") else '<path d="M180 410 L174 505 M220 410 L226 505" stroke="#f4f4f4" stroke-width="7" stroke-linecap="round"/>'
    torn = '<path d="M95 690 L120 660 L140 695 L170 655 L200 698 L232 660 L262 696 L290 662 L310 692" fill="none" stroke="%s" stroke-width="7"/>' % INK if kind == "zombie" else ""
    zarms = kind == "zombie"
    arm_r = ('<g id="%s-arm-r"><path d="M292 440 Q350 470 352 560 L356 690 L318 692 L312 560 Q306 500 280 480 Z" fill="%s" stroke="%s" stroke-width="8" stroke-linejoin="round"/>'
             '<circle cx="337" cy="694" r="26" fill="%s" stroke="%s" stroke-width="7"/></g>') % (cid, top, INK, skin, INK)
    arm_l = ('<g id="%s-arm-l"><path d="M108 440 Q50 470 48 560 L44 690 L82 692 L88 560 Q94 500 120 480 Z" fill="%s" stroke="%s" stroke-width="8" stroke-linejoin="round"/>'
             '<circle cx="63" cy="694" r="26" fill="%s" stroke="%s" stroke-width="7"/></g>') % (cid, top, INK, skin, INK)
    if zarms:  # arms reaching forward/up
        arm_r = ('<g id="%s-arm-r"><path d="M292 440 L388 380 L400 412 L310 500 Z" fill="%s" stroke="%s" stroke-width="8" stroke-linejoin="round"/>'
                 '<circle cx="398" cy="392" r="24" fill="%s" stroke="%s" stroke-width="7"/></g>') % (cid, top, INK, skin, INK)
        arm_l = ('<g id="%s-arm-l"><path d="M108 440 L12 380 L0 412 L90 500 Z" fill="%s" stroke="%s" stroke-width="8" stroke-linejoin="round"/>'
                 '<circle cx="2" cy="392" r="24" fill="%s" stroke="%s" stroke-width="7"/></g>') % (cid, top, INK, skin, INK)
    def m(name, d, vis, fill="none", sw=8):
        return '<path id="%s-m-%s" d="%s" fill="%s" stroke="%s" stroke-width="%d" stroke-linecap="round" stroke-linejoin="round" opacity="%d"/>' % (cid, name, d, fill, INK, sw, 1 if vis == name else 0)
    mouths = "".join([
        m("n", "M178 338 L222 338", mouth),
        m("o", "M200 318 C228 318 232 362 200 364 C168 362 172 318 200 318 Z", mouth, "#5a1a1f", 7),
        m("s", "M170 328 Q200 360 230 328", mouth),
        m("f", "M172 350 Q200 324 228 350", mouth),
        m("w", "M168 344 Q184 330 200 344 Q216 330 232 344", mouth),
        '<g id="%s-m-c" opacity="%d"><path d="M140 318 Q200 392 260 318 Q200 346 140 318 Z" fill="#fff" stroke="%s" stroke-width="7" stroke-linejoin="round"/>'
        '<path d="M160 330 L164 350 M182 338 L184 360 M204 340 L204 362 M226 336 L222 358 M246 326 L240 346" stroke="%s" stroke-width="3"/></g>' % (cid, 1 if mouth == "c" else 0, INK, INK),
    ])
    eyes_sy = "0.08" if eyes_closed else "1"
    glow_css = ("filter: drop-shadow(6px 0 0 %s) drop-shadow(-6px 0 0 %s) drop-shadow(0 6px 0 %s) drop-shadow(0 -6px 0 %s);" % (GLOW, GLOW, GLOW, GLOW)) if glow else ""
    flip_attr = ' transform="translate(400,0) scale(-1,1)"' if flip else ""
    tear = ""
    if kind == "kid":
        tear = '<path id="%s-tear" d="M128 290 Q120 306 128 314 Q136 306 128 290 Z" fill="#7fc8ff" stroke="%s" stroke-width="3" opacity="0"/>' % (cid, INK)
    svg = f'''<svg viewBox="-10 0 420 720" style="width:100%;height:100%;overflow:visible;{glow_css}">
  <defs><clipPath id="{cid}-clip"><path d="M70 720 L90 470 Q110 400 200 395 Q290 400 310 470 L330 720 Z"/></clipPath></defs>
  <g{flip_attr}><g id="{cid}-body">
    {arm_l}
    <path d="M70 720 L90 470 Q110 400 200 395 Q290 400 310 470 L330 720 Z" fill="{top}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>
    {stripes}{torn}
    <path d="M128 420 Q200 470 272 420 Q240 400 200 400 Q160 400 128 420 Z" fill="{top_dark}" stroke="{INK}" stroke-width="6"/>
    {strings}
    {arm_r}
    <rect x="172" y="350" width="56" height="62" fill="{skin}" stroke="{INK}" stroke-width="7"/>
    <g id="{cid}-head">
      <ellipse cx="80" cy="262" rx="20" ry="30" fill="{skin}" stroke="{INK}" stroke-width="7"/>
      <ellipse cx="320" cy="262" rx="20" ry="30" fill="{skin}" stroke="{INK}" stroke-width="7"/>
      <ellipse cx="200" cy="250" rx="122" ry="132" fill="{skin}" stroke="{INK}" stroke-width="8"/>
      <path d="{hair}" fill="#17171c" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
      <g id="{cid}-brows"><path id="{cid}-bl" d="M122 198 L176 204" stroke="{INK}" stroke-width="9" stroke-linecap="round"/><path id="{cid}-br" d="M224 204 L278 198" stroke="{INK}" stroke-width="9" stroke-linecap="round"/></g>
      <g id="{cid}-eyes" style="transform-origin:200px 258px;transform-box:view-box">
        <circle cx="150" cy="258" r="36" fill="#fff" stroke="{INK}" stroke-width="7"/>
        <circle cx="250" cy="258" r="36" fill="#fff" stroke="{INK}" stroke-width="7"/>
        <circle id="{cid}-pl" cx="152" cy="260" r="{pr}" fill="{pupil}"/>
        <circle id="{cid}-pr" cx="252" cy="260" r="{pr}" fill="{pupil}"/>
      </g>
      {tear}
      {mouths}
    </g>
  </g></g>
</svg>'''
    return (f'<div id="{cid}" class="chr" style="left:{x}px;top:{y}px;width:{w}px;height:{h:.0f}px;z-index:{z}" data-layout-ignore>{svg}</div>', eyes_sy)


def runner(cid, x, y, w, color, zombie=False, z=3):
    """Small full-body flat figure for crowds."""
    skin = "#9cc27a" if zombie else SKIN
    arms = ('<path d="M60 70 L104 60 M60 70 L104 82" stroke="%s" stroke-width="10" stroke-linecap="round"/>' % skin) if zombie else \
           '<path d="M60 70 L96 100 M60 70 L26 96" stroke="%s" stroke-width="12" stroke-linecap="round"/>' % color
    return (f'<div id="{cid}" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{w*1.9:.0f}px;z-index:{z}" data-layout-ignore>'
            f'<svg id="{cid}-s" viewBox="0 0 120 230" style="width:100%;height:100%;overflow:visible">'
            f'<g stroke="{INK}" stroke-width="5" stroke-linejoin="round">'
            f'<path d="M60 120 L40 220 M60 120 L84 218" stroke="{INK}" stroke-width="14" stroke-linecap="round"/>'
            f'<path d="M36 52 L84 52 L80 128 L40 128 Z" fill="{color}"/>{arms}'
            f'<circle cx="60" cy="30" r="24" fill="{skin}"/><circle cx="52" cy="28" r="6" fill="#fff"/><circle cx="68" cy="28" r="6" fill="#fff"/>'
            f'</g></svg></div>')


# ---------------------------------------------------------------- backgrounds
def lcg(seed):
    s = seed
    while True:
        s = (s * 1103515245 + 12345) % 2**31
        yield s / 2**31


def city(seed, top, h, lit=0.45, base="#16244d", win="#f4cf5c", z=1, cid=""):
    r = lcg(seed); x = -40; parts = []
    while x < 1140:
        bw = int(110 + next(r) * 150); bh = int(h * (0.45 + next(r) * 0.55))
        parts.append(f'<rect x="{x}" y="{h-bh}" width="{bw}" height="{bh}" fill="{base}"/>')
        for wy in range(h - bh + 24, h - 20, 46):
            for wx in range(x + 16, x + bw - 26, 34):
                if next(r) < lit:
                    parts.append(f'<rect x="{wx}" y="{wy}" width="16" height="24" fill="{win}" opacity="{0.55+0.45*next(r):.2f}"/>')
        x += bw + int(next(r) * 14)
    return f'<svg id="{cid}" viewBox="0 0 1080 {h}" style="position:absolute;left:0;top:{top}px;width:1080px;height:{h}px;z-index:{z}" data-layout-ignore>{"".join(parts)}</svg>'


def window_frame(top=180, h=1160, left=110, w=860, z=8, cid=""):
    return (f'<div id="{cid}" style="position:absolute;left:{left}px;top:{top}px;width:{w}px;height:{h}px;z-index:{z};border:34px solid #3b2a20;'
            f'box-shadow:0 0 0 8px {INK}, inset 0 0 0 8px {INK}" data-layout-ignore>'
            f'<div style="position:absolute;left:50%;top:0;bottom:0;width:26px;margin-left:-13px;background:#3b2a20;border-left:8px solid {INK};border-right:8px solid {INK}"></div>'
            f'<div style="position:absolute;top:48%;left:0;right:0;height:26px;background:#3b2a20;border-top:8px solid {INK};border-bottom:8px solid {INK}"></div></div>')


def room(cid, wall="#28335a", floor="#1a1f36", night=True, window=True, wx=560, wy=300, ww=380, wh=520):
    sky = "linear-gradient(180deg,#0a1433,#1c2c5e)" if night else "linear-gradient(180deg,#6f86a8,#a9b9cc)"
    win = ""
    if window:
        win = (f'<div style="position:absolute;left:{wx}px;top:{wy}px;width:{ww}px;height:{wh}px;background:{sky};overflow:hidden;border:16px solid #4a3a2c;box-shadow:0 0 0 7px {INK}">'
               f'{"<div style=\"position:absolute;right:40px;top:40px;width:80px;height:80px;border-radius:50%;background:#f3eccb;box-shadow:0 0 40px #f3eccb\"></div>" if night else ""}'
               f'<div style="position:absolute;left:0;right:0;bottom:0;height:60%">{city(len(cid)*7+3, 0, int(wh*0.6), 0.4 if night else 0.08, "#121c3d" if night else "#5d6f8c")}</div>'
               f'<div style="position:absolute;left:50%;top:0;bottom:0;width:12px;margin-left:-6px;background:#4a3a2c;border-left:5px solid {INK};border-right:5px solid {INK}"></div></div>')
    return (f'<div id="{cid}" style="position:absolute;inset:0;z-index:0;background:{wall}" data-layout-ignore>'
            f'<div style="position:absolute;left:0;right:0;top:1380px;bottom:0;background:{floor};border-top:8px solid {INK}"></div>{win}</div>')


# ---------------------------------------------------------------- captions
def chunk_words(words, maxw=3):
    out, cur = [], []
    for w in words:
        if w["text"].startswith("["):
            if cur: out.append(cur); cur = []
            continue
        cur.append(w)
        if re.search(r"[.,!?:…]$", w["text"]) or len(cur) >= maxw:
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def caps_from(beat, at, colors=None, maxw=3, hold=0.6, end=None):
    """colors: list of (from_word_text_index, color) by chunk index ranges -> dict chunk_index->color"""
    ch = chunk_words(WORDS[beat], maxw)
    res = []
    for i, c in enumerate(ch):
        t0 = at + c[0]["start"]
        t1 = at + (ch[i + 1][0]["start"] if i + 1 < len(ch) else c[-1]["end"] + hold)
        if end and i + 1 == len(ch): t1 = end
        col = (colors or {}).get(i, "#fff")
        res.append((" ".join(w["text"] for w in c), t0, t1 - t0, col))
    return res


def talk_ranges(beat, at, chunk_idx, maxw=3):
    ch = chunk_words(WORDS[beat], maxw)
    sel = [ch[i] for i in chunk_idx]
    return [(at + c[0]["start"], at + c[-1]["end"]) for c in sel]


HELPERS = r"""
    const tl = gsap.timeline({ paused: true });
    const P = (s) => S + "-" + s;
    function mouth(id, shape, t) { ["n","o","s","f","w","c"].forEach((m) => tl.set("#" + id + "-m-" + m, { opacity: m === shape ? 1 : 0 }, t)); }
    function talk(id, t0, t1, end) { let k = 0; for (let t = t0; t < t1 - 0.05; t += 0.14) { mouth(id, k % 2 ? "n" : "o", t); k++; } mouth(id, end || "n", t1); }
    function blink(id, t) { tl.to("#" + id + "-eyes", { scaleY: 0.08, duration: 0.06, yoyo: true, repeat: 1, ease: "none" }, t); }
    function look(id, dx, dy, t, d) { tl.to(["#" + id + "-pl", "#" + id + "-pr"], { x: dx, y: dy, duration: d || 0.22, ease: "power2.out" }, t); }
    function brows(id, mode, t) {
      const m = { calm: [0, 0, 0, 0], fear: [-14, -18, 14, -18], angry: [16, 6, -16, 6], sad: [-16, -6, 16, -6] }[mode];
      tl.to("#" + id + "-bl", { rotation: m[0], y: m[1], svgOrigin: "149 201", duration: 0.2 }, t);
      tl.to("#" + id + "-br", { rotation: m[2], y: m[3], svgOrigin: "251 201", duration: 0.2 }, t);
    }
    function arm(id, side, rot, t, d) { tl.to("#" + id + "-arm-" + side, { rotation: rot, svgOrigin: side === "r" ? "296 450" : "104 450", duration: d || 0.3, ease: "power2.out" }, t); }
    function breathe(id, dur) { tl.fromTo("#" + id + "-body", { scaleY: 1 }, { scaleY: 1.012, svgOrigin: "200 720", duration: 1.1, ease: "sine.inOut", yoyo: true, repeat: Math.max(1, Math.floor(dur / 1.1)) }, 0); }
    function shake(sel, t, n, a) { tl.fromTo(sel, { x: -(a || 10) }, { x: a || 10, duration: 0.04, ease: "none", yoyo: true, repeat: n || 7, immediateRender: false }, t); tl.to(sel, { x: 0, duration: 0.04 }, t + 0.04 * ((n || 7) + 1)); }
    function tremble(id, t0, t1) { tl.fromTo("#" + id, { x: -3 }, { x: 3, duration: 0.05, ease: "none", yoyo: true, repeat: Math.floor((t1 - t0) / 0.05), immediateRender: false }, t0); }
    function cap(id, t0, d) {
      if (t0 <= 0.01) { tl.set("#" + id, { opacity: 1, scale: 1 }, 0); tl.to("#" + id, { opacity: 0, duration: 0.08, ease: "none" }, t0 + d - 0.08); return; }
      tl.fromTo("#" + id, { opacity: 0, scale: 0.7 }, { opacity: 1, scale: 1, duration: 0.18, ease: "back.out(2.5)" }, t0);
      tl.to("#" + id, { opacity: 0, duration: 0.08, ease: "none" }, t0 + d - 0.08);
    }
"""

SCENE_CSS = """
    #root { position: absolute; inset: 0; overflow: hidden; background: #0b1230; font-family: "MontK", sans-serif; }
    .cam { position: absolute; inset: 0; }
    .chr { position: absolute; }
    .cap { position: absolute; left: 120px; width: 768px; top: 1090px; text-align: center; font-weight: 900; font-size: 62px; line-height: 1.08; text-transform: uppercase;
      color: #fff; z-index: 40; opacity: 0;
      text-shadow: 5px 5px 0 #000, -5px 5px 0 #000, 5px -5px 0 #000, -5px -5px 0 #000, 0 6px 0 #000, 0 -6px 0 #000, 6px 0 0 #000, -6px 0 0 #000, 0 10px 24px rgba(0,0,0,0.6); }
    .tag { position: absolute; left: 120px; width: 768px; top: 300px; text-align: center; font-weight: 900; font-size: 54px; color: #fff; z-index: 40; letter-spacing: 0.04em;
      text-shadow: 4px 4px 0 #000, -4px 4px 0 #000, 4px -4px 0 #000, -4px -4px 0 #000; }
"""


def scene(sid, dur, body, js, caps, extra_css="", captop=None):
    cap_html = "\n".join(
        f'    <div id="{sid}-c{i}" class="cap" style="color:{c[3]}{";top:%dpx" % captop if captop else ""}" data-layout-allow-overlap>{c[0]}</div>' for i, c in enumerate(caps))
    cap_js = "\n".join(f'    cap("{sid}-c{i}", {c[1]:.3f}, {c[2]:.3f});' for i, c in enumerate(caps))
    html = f"""<template>
  <style>{SCENE_CSS}{extra_css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
    <div id="{sid}-cam" class="cam" data-layout-allow-overflow>
{body}
    </div>
{cap_html}
  </div>
  <script>
    const S = "{sid}";{HELPERS}
{js}
{cap_js}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""
    open(os.path.join(COMP, sid + ".html"), "w").write(html)
    return (sid, dur)


SCENES, AUDIO = [], []  # AUDIO: (scene, file, t, vol, dur)


def add(sid, dur, body, js, caps, css="", audio=(), captop=None):
    SCENES.append(scene(sid, dur, body, js, caps, css, captop))
    for a in audio: AUDIO.append((sid,) + tuple(a))


def vo(beat):
    import subprocess
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(ROOT, "assets", "vo", beat + ".mp3")]))


YEL, CYA, RED = "#ffd84a", "#8fe3ff", "#ff3b44"

# ================================================================ S00 cold open (tease)
d, _ = char("s00-dbl", "double", 90, 560, 900, mouth="c", z=5)
add("s00", 4.0,
    f'''      <div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 35%,#3a1218,#07070b 70%)" data-layout-ignore></div>
      {d}''',
    """    tl.fromTo("#s00-cam", { scale: 1.12 }, { scale: 1.0, duration: 4, ease: "power2.out" }, 0);
    brows("s00-dbl", "angry", 0);
    [0.9, 1.0, 2.6, 2.68].forEach((t, i) => tl.to("#s00-dbl", { opacity: i % 2 ? 1 : 0.15, duration: 0.03, ease: "none" }, t));
    look("s00-dbl", 6, 2, 1.6);
    tl.to("#s00-cam", { opacity: 0, duration: 0.12, ease: "steps(2)" }, 3.85);""",
    [("Ол саған ұқсайды...", 0.0, 1.9, "#fff"), ("Бірақ ол — сен емес.", 1.9, 2.0, RED)],
    audio=[("sting.wav", 0.0, 0.6, 3), ("impact.wav", 1.9, 0.8, 2.2)], captop=330)
# frame 0 must show the hook: first caption visible at t=0 (fix in post below)

# ================================================================ S01 night bedroom
D01 = 10.0
old, _ = char("s01-old", "old", 300, 930, 620, mouth="n", eyes_closed=True, glow=True, z=5)
kid, _ = char("s01-kid", "kid", -40, 1060, 470, mouth="f", z=6)
add("s01", D01,
    f'''      {room("s01-bg", night=True, wx=600, wy=300, ww=360, wh=480)}
      {old}
      {kid}
      <div style="position:absolute;left:180px;top:1500px;width:960px;height:700px;background:#3d4f86;border:8px solid #111;border-radius:60px 0 0 0;z-index:7" data-layout-ignore>
        <div style="position:absolute;left:40px;right:0;top:60px;height:12px;background:#33447a"></div></div>
      <div id="s01-dark" style="position:absolute;inset:0;background:#030616;opacity:0.35;z-index:20" data-layout-ignore></div>
      <div class="tag" style="top:300px">03:00</div>''',
    f"""    tl.set("#s01-old-eyes", {{ scaleY: 0.08 }}, 0);
    tl.fromTo("#s01-cam", {{ scale: 1.0 }}, {{ scale: 1.12, duration: {D01}, ease: "sine.inOut" }}, 0);
    breathe("s01-old", {D01});
    // kid shakes older brother
    for (let k = 0; k < 6; k++) arm("s01-kid", "r", k % 2 ? -10 : -30, 1.6 + k * 0.16, 0.14);
    tremble("s01-old", 1.6, 2.6);
    tl.to("#s01-old-eyes", {{ scaleY: 1, duration: 0.12 }}, 2.7);
    mouth("s01-old", "o", 2.7); brows("s01-old", "fear", 2.7);
    // kid points at the window and whispers
    arm("s01-kid", "r", -125, 4.0, 0.3);
    look("s01-kid", 14, -8, 4.0); look("s01-old", 18, -10, 5.6);
    brows("s01-kid", "fear", 4.0);
{chr(10).join(f'    talk("s01-kid", {a:.2f}, {b:.2f}, "f");' for a, b in talk_ranges("b02", 4.3, [0,1,2,3]))}
    blink("s01-kid", 3.2); blink("s01-kid", 8.4);
    tl.to("#s01-dark", {{ opacity: 0.15, duration: 0.6 }}, 2.7);
    tl.to("#s01-cam", {{ x: -160, duration: 1.2, ease: "power2.inOut" }}, 8.6);
    tl.to("#s01-cam", {{ opacity: 0, duration: 0.3 }}, 9.7);""",
    caps_from("b01", 0.3) + caps_from("b02", 4.3, {0: YEL, 1: YEL, 2: YEL, 3: YEL}),
    audio=[("vo/b01.mp3", 0.3, 1.0, vo("b01")), ("vo/b02.mp3", 4.3, 1.0, vo("b02")), ("heartbeat.wav", 4.4, 0.55, 4)])

# ================================================================ S02 window, empty street (no VO)
D02 = 7.0
old, _ = char("s02-old", "old", 230, 640, 620, mouth="n", glow=True, z=4)
add("s02", D02,
    f'''      <div style="position:absolute;inset:0;background:#0a1028" data-layout-ignore></div>
      <div style="position:absolute;left:110px;top:180px;width:860px;height:1160px;background:#121a3a" data-layout-ignore></div>
      {old}
      <div id="s02-glass" style="position:absolute;left:110px;top:180px;width:860px;height:1160px;z-index:6;background:linear-gradient(120deg,rgba(255,255,255,0.10),rgba(255,255,255,0) 35%,rgba(255,255,255,0.06) 60%,rgba(255,255,255,0) 75%)" data-layout-ignore></div>
      {window_frame(cid="s02-frame")}
      <div style="position:absolute;left:0;right:0;top:1340px;bottom:0;background:#3b2a20;border-top:8px solid #111;z-index:9" data-layout-ignore></div>''',
    """    tl.fromTo("#s02-cam", { x: 160, opacity: 0 }, { x: 0, opacity: 1, duration: 0.5, ease: "power3.out" }, 0);
    tl.fromTo("#s02-cam", { scale: 1.0 }, { scale: 1.08, duration: 7, ease: "sine.inOut", immediateRender: false }, 0.5);
    breathe("s02-old", 7);
    look("s02-old", -18, 4, 0.6, 0.4); look("s02-old", 18, 4, 1.6, 0.5); look("s02-old", 0, 0, 2.6, 0.3);
    brows("s02-old", "calm", 2.6); blink("s02-old", 3.0);
    mouth("s02-old", "w", 3.2);
    talk("s02-old", 4.6, 6.4, "n");
    blink("s02-old", 6.5);
    tl.to("#s02-cam", { opacity: 0, duration: 0.3 }, 6.7);""",
    [("Сен терезеге қарайсың.", 0.4, 1.9, "#fff"), ("Көше бос. Ешкім жоқ.", 2.3, 2.1, "#fff"), ("— Ұйықта, түс көрдің ғой.", 4.5, 2.3, CYA)],
    audio=[("whoosh.wav", 0.0, 0.5, 1)], captop=330)

# ================================================================ S03 morning, phone (no VO)
D03 = 6.0
old, _ = char("s03-old", "old", 200, 700, 660, mouth="n", eyes_closed=True, glow=True, z=5)
add("s03", D03,
    f'''      {room("s03-bg", wall="#4d5f86", floor="#2d3656", night=False, wx=580, wy=280, ww=380, wh=500)}
      {old}
      <div id="s03-phone" style="position:absolute;left:560px;top:1000px;width:190px;height:330px;border-radius:28px;background:#15171c;border:8px solid #111;z-index:7;box-shadow:0 0 40px rgba(143,227,255,0.5)" data-layout-ignore>
        <div style="position:absolute;inset:12px;border-radius:18px;background:#22314f;display:flex;align-items:center;justify-content:center;flex-direction:column">
          <div style="font-weight:900;font-size:46px;color:#ff4b53">✕</div><div style="font-weight:900;font-size:22px;color:#fff;text-align:center;line-height:1.1">ИНТЕРНЕТ<br>ЖОҚ</div></div></div>
      <div style="position:absolute;left:0;top:1340px;width:1080px;height:700px;background:#6a7fb4;border-top:8px solid #111;z-index:8" data-layout-ignore></div>''',
    """    tl.set("#s03-old-eyes", { scaleY: 0.08 }, 0);
    tl.fromTo("#s03-cam", { scale: 1.1, opacity: 0 }, { scale: 1.0, opacity: 1, duration: 0.8, ease: "power2.out" }, 0);
    breathe("s03-old", 6);
    tl.to("#s03-old-eyes", { scaleY: 1, duration: 0.25 }, 0.6); blink("s03-old", 1.2);
    arm("s03-old", "r", -38, 1.4, 0.4);
    tl.fromTo("#s03-phone", { y: 300, rotation: 10 }, { y: 0, rotation: -6, duration: 0.45, ease: "back.out(1.5)" }, 1.4);
    look("s03-old", 20, 14, 1.8);
    mouth("s03-old", "o", 2.6); brows("s03-old", "fear", 2.6);
    tl.fromTo("#s03-phone", { scale: 1 }, { scale: 1.25, duration: 0.2, ease: "back.out(3)", immediateRender: false }, 2.6);
    shake("#s03-phone", 2.6, 5, 6);
    tl.to("#s03-cam", { x: 300, opacity: 0, duration: 0.35, ease: "power3.in" }, 5.65);""",
    [("Таңертең ояндың.", 0.5, 2.0, "#fff"), ("Телефонда интернет жоқ!", 2.6, 2.9, "#fff")],
    audio=[("ping.wav", 2.6, 0.7, 0.9), ("whoosh.wav", 5.4, 0.6, 1)])

# ================================================================ S04 street panic (no VO)
D04 = 6.5
crowd = []
cols = ["#d24c3c", "#3c8ed2", "#e3b33a", "#6fbf5b", "#a05ad1", "#e07ab0"]
for i in range(7):
    crowd.append(runner(f"s04-r{i}", 0, 820 + (i % 3) * 120, 110 + (i % 3) * 40, cols[i % len(cols)], z=3 + i % 3))
for i in range(3):
    crowd.append(runner(f"s04-z{i}", 0, 860 + i * 110, 140 + i * 30, "#5b4a3a", zombie=True, z=4 + i))
old, _ = char("s04-old", "old", 560, 1080, 520, mouth="o", glow=True, z=10)
add("s04", D04,
    f'''      <div style="position:absolute;inset:0;background:linear-gradient(180deg,#5a1f22,#a8492f 45%,#2a1a22 70%)" data-layout-ignore></div>
      {city(11, 420, 560, 0.25, "#2b1720", "#ffb347", 1, "s04-city")}
      <div style="position:absolute;left:0;right:0;top:980px;height:940px;background:#3a2a2e;border-top:8px solid #111" data-layout-ignore></div>
      <div id="s04-smoke" style="position:absolute;left:520px;top:520px;width:420px;height:420px;border-radius:50%;background:radial-gradient(circle,rgba(40,30,30,0.9),rgba(40,30,30,0) 70%);z-index:2" data-layout-ignore></div>
      {"".join(crowd)}
      {window_frame(cid="s04-frame", z=8)}
      {old}''',
    """    tl.fromTo("#s04-cam", { x: -300, opacity: 0 }, { x: 0, opacity: 1, duration: 0.4, ease: "power3.out" }, 0);
    tl.fromTo("#s04-smoke", { scale: 0.8 }, { scale: 1.3, duration: 6.5, ease: "none" }, 0);
    const R = [[0.1,2.6],[0.4,2.1],[0.9,2.8],[1.3,1.9],[2.0,2.4],[2.6,2.0],[3.3,2.6]];
    R.forEach(([t, d], i) => {
      tl.fromTo("#s04-r" + i, { x: 1150 }, { x: -220, duration: d, ease: "none" }, t);
      tl.fromTo("#s04-r" + i + "-s", { y: 0 }, { y: -16, duration: 0.12, yoyo: true, repeat: Math.floor(d / 0.12), ease: "sine.out" }, t);
    });
    [[1.0,4.2],[2.2,4.0],[3.2,3.4]].forEach(([t, d], i) => {
      tl.fromTo("#s04-z" + i, { x: 1150 }, { x: -260, duration: d, ease: "none" }, t);
      tl.fromTo("#s04-z" + i + "-s", { rotation: -6 }, { rotation: 6, duration: 0.4, yoyo: true, repeat: Math.floor(d / 0.4), ease: "sine.inOut", transformOrigin: "50% 100%" }, t);
    });
    brows("s04-old", "fear", 0); tremble("s04-old", 0.4, 6.0);
    look("s04-old", 16, -10, 0.5); look("s04-old", -16, -10, 2.5, 0.6);
    tl.to("#s04-cam", { opacity: 0, duration: 0.25, ease: "steps(2)" }, 6.25);""",
    [("Терезеден қарасаң...", 0.3, 1.8, "#fff"), ("Адамдар айқайлап", 2.1, 1.6, "#fff"), ("қашып жүр!", 3.7, 2.5, RED)],
    audio=[("static.wav", 0.3, 0.35, 5), ("impact.wav", 3.7, 0.6, 2.2)])

# ================================================================ S05 TV news (VO b05)
D05 = 6.2
old, _ = char("s05-old", "old", 380, 1060, 560, mouth="n", glow=True, z=6)
kid, _ = char("s05-kid", "kid", 40, 1180, 430, mouth="n", z=7)
add("s05", D05,
    f'''      {room("s05-bg", wall="#1f2747", floor="#141933", window=False)}
      <div id="s05-tv" style="position:absolute;left:150px;top:330px;width:780px;height:560px;background:#222;border:10px solid #111;border-radius:30px;z-index:3" data-layout-ignore>
        <div style="position:absolute;inset:26px;background:#2b3b5c;border:6px solid #111;overflow:hidden">
          <div style="position:absolute;left:24px;top:24px;padding:8px 18px;background:#d3141f;color:#fff;font-weight:900;font-size:34px">ШҰҒЫЛ ХАБАР</div>
          <div style="position:absolute;left:24px;top:110px;font-family:'OswK';font-weight:700;font-size:74px;line-height:1;color:#fff">ЗОМБИ<br>ВИРУСЫ!</div>
          <svg viewBox="0 0 200 260" style="position:absolute;right:30px;bottom:0;width:200px;height:260px"><g stroke="#111" stroke-width="6"><path d="M30 260 L40 160 Q100 130 160 160 L170 260 Z" fill="#555"/><circle cx="100" cy="90" r="58" fill="#f2d2b0"/><path d="M48 70 Q100 10 152 70 Q100 50 48 70Z" fill="#222"/><circle cx="80" cy="92" r="8" fill="#111"/><circle cx="120" cy="92" r="8" fill="#111"/></g><ellipse id="s05-rep-m" cx="100" cy="122" rx="14" ry="8" fill="#5a1a1f" stroke="#111" stroke-width="4"/></svg>
          <div id="s05-noise" style="position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(255,255,255,0.08) 0 3px,rgba(0,0,0,0) 3px 7px)"></div>
        </div></div>
      <div id="s05-glow" style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 30%,rgba(143,200,255,0.35),rgba(0,0,0,0) 60%);z-index:4" data-layout-ignore></div>
      {old}
      {kid}''',
    f"""    tl.fromTo("#s05-cam", {{ scale: 1.15, opacity: 0 }}, {{ scale: 1.0, opacity: 1, duration: 0.6, ease: "power2.out" }}, 0);
    tl.fromTo("#s05-glow", {{ opacity: 0.6 }}, {{ opacity: 1, duration: 0.18, yoyo: true, repeat: 33, ease: "steps(2)" }}, 0);
    tl.fromTo("#s05-rep-m", {{ scaleY: 0.3 }}, {{ scaleY: 1, transformOrigin: "50% 50%", duration: 0.12, yoyo: true, repeat: 34, ease: "none" }}, 0.3);
    look("s05-old", 0, -14, 0); look("s05-kid", 10, -14, 0);
    breathe("s05-old", 6); breathe("s05-kid", 6);
    mouth("s05-old", "o", 2.4); mouth("s05-kid", "o", 2.5); brows("s05-old", "fear", 2.4); brows("s05-kid", "fear", 2.5);
    tl.fromTo("#s05-tv", {{ scale: 1 }}, {{ scale: 1.05, duration: 0.15, yoyo: true, repeat: 1, immediateRender: false }}, 2.4);
    arm("s05-kid", "r", -20, 2.8); tl.to("#s05-kid", {{ x: 60, duration: 0.4, ease: "power2.out" }}, 2.8);
    blink("s05-old", 4.6);
    tl.to("#s05-cam", {{ opacity: 0, duration: 0.3 }}, 5.9);""",
    caps_from("b05", 0.3),
    audio=[("vo/b05.mp3", 0.3, 1.0, vo("b05")), ("static.wav", 0.0, 0.3, 5), ("impact.wav", 2.4, 0.6, 2.2)])

# ================================================================ S06 sofa (VO b06)
D06 = 10.0
old, _ = char("s06-old", "old", 420, 930, 600, mouth="f", glow=True, z=5)
kid, _ = char("s06-kid", "kid", 70, 1080, 470, mouth="f", z=6)
kid_ranges = talk_ranges("b06", 0.3, [2, 3, 4])
old_ranges = talk_ranges("b06", 0.3, [5, 6, 7])
add("s06", D06,
    f'''      {room("s06-bg", wall="#2a3156", floor="#171c38", night=False, wx=620, wy=300, ww=330, wh=430)}
      {old}
      {kid}
      <div style="position:absolute;left:-20px;top:1500px;width:1120px;height:620px;background:#7a4d3a;border:8px solid #111;border-radius:50px 50px 0 0;z-index:8" data-layout-ignore>
        <div style="position:absolute;left:40px;right:40px;top:40px;height:14px;background:#6a4232"></div></div>''',
    f"""    tl.fromTo("#s06-cam", {{ scale: 1.0 }}, {{ scale: 1.14, duration: {D06}, ease: "sine.inOut" }}, 0);
    breathe("s06-old", {D06}); breathe("s06-kid", {D06});
    brows("s06-kid", "sad", 0); brows("s06-old", "sad", 0);
    look("s06-kid", 16, -10, 0); look("s06-old", -14, 6, 0);
    // tears
    for (let k = 0; k < 4; k++) tl.fromTo("#s06-kid-tear", {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: 90, duration: 1.1, ease: "power1.in", immediateRender: false }}, 0.3 + k * 1.3);
    tremble("s06-kid", 0.3, 5.6);
    arm("s06-kid", "r", -32, 1.2);
{chr(10).join(f'    talk("s06-kid", {a:.2f}, {b:.2f}, "f");' for a, b in kid_ranges)}
    look("s06-old", -20, 8, 5.6); brows("s06-old", "calm", 5.7);
{chr(10).join(f'    talk("s06-old", {a:.2f}, {b:.2f}, "s");' for a, b in old_ranges)}
    arm("s06-old", "l", 46, 6.4, 0.6);
    tl.to("#s06-kid", {{ x: 50, rotation: 4, duration: 0.6, ease: "power2.out" }}, 6.6);
    blink("s06-kid", 7.4); blink("s06-old", 8.9);
    tl.to("#s06-cam", {{ opacity: 0, duration: 0.3 }}, 9.7);""",
    caps_from("b06", 0.3, {2: YEL, 3: YEL, 4: YEL, 5: CYA, 6: CYA, 7: CYA}),
    audio=[("vo/b06.mp3", 0.3, 1.0, vo("b06"))])

# ================================================================ S07 barricade (VO b07)
D07 = 6.6
old, _ = char("s07-old", "old", 520, 960, 560, mouth="f", glow=True, z=6)
kid, _ = char("s07-kid", "kid", 600, 1380, 330, mouth="f", z=7)
add("s07", D07,
    f'''      <div style="position:absolute;inset:0;background:#2a2230" data-layout-ignore></div>
      <div style="position:absolute;left:0;right:0;top:1380px;bottom:0;background:#1a1520;border-top:8px solid #111" data-layout-ignore></div>
      <div style="position:absolute;left:150px;top:420px;width:400px;height:960px;background:#6b4a33;border:10px solid #111" data-layout-ignore>
        <div style="position:absolute;left:300px;top:470px;width:44px;height:44px;border-radius:50%;background:#d8b35a;border:6px solid #111"></div></div>
      <div id="s07-ward" style="position:absolute;left:0;top:360px;width:460px;height:1030px;background:#8b5e3c;border:10px solid #111;z-index:5" data-layout-ignore>
        <div style="position:absolute;left:50%;top:0;bottom:0;width:8px;background:#111"></div>
        <div style="position:absolute;left:190px;top:480px;width:16px;height:70px;background:#d8b35a;border:4px solid #111"></div>
        <div style="position:absolute;left:250px;top:480px;width:16px;height:70px;background:#d8b35a;border:4px solid #111"></div></div>
      {old}
      {kid}''',
    """    tl.fromTo("#s07-cam", { scale: 1.08 }, { scale: 1.0, duration: 6.6, ease: "power1.out" }, 0);
    breathe("s07-old", 6.6);
    brows("s07-old", "angry", 0); look("s07-old", -18, 0, 0);
    arm("s07-old", "l", 50, 0.2); arm("s07-old", "r", 20, 0.2);
    tl.fromTo("#s07-ward", { x: 560 }, { x: 150, duration: 1.2, ease: "power2.in" }, 0.4);
    tl.fromTo("#s07-old", { x: 420 }, { x: 0, duration: 1.2, ease: "power2.in" }, 0.4);
    shake("#s07-cam", 1.6, 7, 12);
    mouth("s07-old", "n", 1.7);
    tl.fromTo("#s07-kid", { y: 300 }, { y: 0, duration: 0.5, ease: "back.out(1.4)" }, 2.4);
    look("s07-kid", -16, -6, 2.8); look("s07-old", 16, 6, 3.0); brows("s07-old", "fear", 3.0); brows("s07-kid", "fear", 2.8);
    look("s07-kid", 16, -6, 4.0, 0.4); look("s07-kid", -16, -6, 5.0, 0.4);
    blink("s07-old", 4.4);
    tl.to("#s07-cam", { opacity: 0, duration: 0.3 }, 6.3);""",
    caps_from("b07", 0.3),
    audio=[("vo/b07.mp3", 0.3, 1.0, vo("b07")), ("lock.wav", 1.25, 1.0, 0.9), ("impact.wav", 1.6, 0.7, 2.2), ("heartbeat.wav", 2.5, 0.5, 4)], captop=330)

# ================================================================ S08 kitchen -> empty room (VO b08)
D08 = 12.4
old_a, _ = char("s08-olda", "old", 440, 1010, 540, mouth="f", glow=True, z=6)
old_b, _ = char("s08-oldb", "old", 520, 1010, 560, mouth="n", glow=True, z=6)
T_SW = 0.3 + 6.6
add("s08", D08,
    f'''      <div id="s08-a" style="position:absolute;inset:0" data-layout-ignore>
        <div style="position:absolute;inset:0;background:#141a2c"></div>
        <div style="position:absolute;left:0;right:0;top:1380px;bottom:0;background:#0d111e;border-top:8px solid #111"></div>
        <div style="position:absolute;left:60px;top:360px;width:420px;height:1030px;background:#c9d1d8;border:10px solid #111;border-radius:20px">
          <div id="s08-fdoor" style="position:absolute;left:-10px;top:-10px;width:420px;height:1030px;background:#dfe5ea;border:10px solid #111;border-radius:20px;transform-origin:0% 50%"></div>
          <div style="position:absolute;left:30px;right:30px;top:300px;height:10px;background:#888"></div><div style="position:absolute;left:30px;right:30px;top:600px;height:10px;background:#888"></div></div>
        <div id="s08-flight" style="position:absolute;left:80px;top:380px;width:400px;height:1000px;background:radial-gradient(ellipse at 30% 40%,rgba(255,250,220,0.65),rgba(255,250,220,0) 70%);opacity:0"></div>
        {old_a}
      </div>
      <div id="s08-b" style="position:absolute;inset:0;opacity:0" data-layout-ignore>
        {room("s08-bg", wall="#1c2342", floor="#11152a", night=True, wx=80, wy=320, ww=300, wh=420)}
        <div style="position:absolute;left:540px;top:500px;width:400px;height:880px;background:#05060c;border:10px solid #111"></div>
        <div id="s08-door" style="position:absolute;left:540px;top:500px;width:400px;height:880px;background:#6b4a33;border:10px solid #111;transform-origin:100% 50%"></div>
        <div id="s08-shaft" style="position:absolute;left:470px;top:1370px;width:520px;height:560px;background:linear-gradient(180deg,rgba(255,220,150,0.5),rgba(255,220,150,0));clip-path:polygon(15% 0,85% 0,100% 100%,0 100%);opacity:0"></div>
        <div style="position:absolute;left:30px;top:1240px;width:560px;height:200px;background:#3d4f86;border:8px solid #111;border-radius:40px 40px 0 0"></div>
        {old_b}
      </div>''',
    f"""    tl.fromTo("#s08-cam", {{ scale: 1.0 }}, {{ scale: 1.08, duration: 6.6, ease: "sine.inOut" }}, 0);
    breathe("s08-olda", 6.9);
    tl.fromTo("#s08-fdoor", {{ scaleX: 1 }}, {{ scaleX: 0.12, duration: 0.7, ease: "power2.out" }}, 2.2);
    tl.to("#s08-flight", {{ opacity: 1, duration: 0.3 }}, 2.3);
    look("s08-olda", -22, 6, 2.4); brows("s08-olda", "sad", 2.6); mouth("s08-olda", "f", 2.6);
    blink("s08-olda", 4.2); look("s08-olda", 0, 0, 5.0);
    // switch to the empty bedroom
    tl.to("#s08-a", {{ opacity: 0, duration: 0.25 }}, {T_SW - 0.6:.2f});
    tl.to("#s08-b", {{ opacity: 1, duration: 0.25 }}, {T_SW - 0.6:.2f});
    tl.fromTo("#s08-cam", {{ scale: 1.25 }}, {{ scale: 1.0, duration: 0.6, ease: "power3.out", immediateRender: false }}, {T_SW - 0.6:.2f});
    tl.fromTo("#s08-oldb", {{ x: 500 }}, {{ x: 0, duration: 0.6, ease: "power2.out" }}, {T_SW - 0.4:.2f});
    look("s08-oldb", -20, 4, {T_SW + 0.4:.2f}); brows("s08-oldb", "fear", {T_SW + 1.4:.2f}); mouth("s08-oldb", "o", {T_SW + 1.4:.2f});
    tl.fromTo("#s08-door", {{ scaleX: 1 }}, {{ scaleX: 0.25, duration: 1.0, ease: "power2.inOut" }}, {T_SW + 2.2:.2f});
    tl.to("#s08-shaft", {{ opacity: 1, duration: 0.6 }}, {T_SW + 2.4:.2f});
    look("s08-oldb", 22, 0, {T_SW + 2.6:.2f});
    shake("#s08-cam", {T_SW + 1.5:.2f}, 7, 10);
    tl.to("#s08-cam", {{ opacity: 0, duration: 0.3 }}, {D08 - 0.3:.2f});""",
    caps_from("b08", 0.3, {6: RED, 7: RED}),
    audio=[("vo/b08.mp3", 0.3, 1.0, vo("b08")), ("steps.wav", 3.6, 0.5, 2), ("hum.wav", 2.3, 0.6, 4.2), ("impact.wav", T_SW + 1.5, 0.8, 2.2), ("creak.wav", T_SW + 2.2, 0.8, 1.6)])

# ================================================================ S09 search -> wardrobe (VO b09)
D09 = 9.8
old, _ = char("s09-old", "old", 600, 900, 500, mouth="o", glow=True, z=6)
kid, _ = char("s09-kid", "kid", 135, 760, 300, mouth="f", z=3)
add("s09", D09,
    f'''      <div style="position:absolute;inset:0;background:#232a44" data-layout-ignore></div>
      <div style="position:absolute;left:0;right:0;top:1380px;bottom:0;background:#171c30;border-top:8px solid #111" data-layout-ignore></div>
      <div style="position:absolute;left:90px;top:400px;width:440px;height:990px;background:#1a0f0a;border:10px solid #111" data-layout-ignore></div>
      {kid}
      <div id="s09-wl" style="position:absolute;left:90px;top:400px;width:220px;height:990px;background:#8b5e3c;border:10px solid #111;transform-origin:0% 50%;z-index:4" data-layout-ignore></div>
      <div id="s09-wr" style="position:absolute;left:310px;top:400px;width:220px;height:990px;background:#8b5e3c;border:10px solid #111;transform-origin:100% 50%;z-index:4" data-layout-ignore></div>
      {old}
      <div id="s09-dark" style="position:absolute;left:-600px;top:-600px;width:2280px;height:3120px;z-index:20;background:radial-gradient(circle at 50% 50%,rgba(0,0,0,0) 0,rgba(0,0,0,0) 230px,rgba(2,3,10,0.93) 380px)" data-layout-ignore></div>''',
    """    breathe("s09-old", 9.8);
    // flashlight sweep across the room
    tl.fromTo("#s09-dark", { x: 300, y: -100 }, { x: -300, y: 0, duration: 2.0, ease: "sine.inOut" }, 0);
    tl.to("#s09-dark", { x: 200, y: 100, duration: 1.4, ease: "sine.inOut" }, 2.0);
    tl.to("#s09-dark", { x: -230, y: 0, duration: 0.9, ease: "power2.inOut" }, 3.4);
    talk("s09-old", 0.4, 1.2, "o"); talk("s09-old", 1.6, 2.2, "f");
    brows("s09-old", "fear", 0); look("s09-old", -18, 0, 0.2); look("s09-old", 18, 0, 1.4, 0.5); look("s09-old", -22, 0, 3.4);
    // wardrobe opens slowly (creak)
    tl.fromTo("#s09-wl", { scaleX: 1 }, { scaleX: 0.15, duration: 1.6, ease: "power1.inOut" }, 3.9);
    tl.fromTo("#s09-wr", { scaleX: 1 }, { scaleX: 0.15, duration: 1.6, ease: "power1.inOut" }, 4.0);
    tl.to("#s09-dark", { x: -250, y: -60, scale: 1.5, duration: 1.4, ease: "power2.out" }, 5.6);
    brows("s09-kid", "fear", 5.0); tremble("s09-kid", 5.4, 9.6); look("s09-kid", 18, -6, 5.6);
    mouth("s09-old", "o", 5.8);
    tl.fromTo("#s09-cam", { scale: 1.0 }, { scale: 1.12, duration: 4, ease: "power1.inOut", transformOrigin: "30% 50%", immediateRender: false }, 5.6);
    tl.to("#s09-cam", { opacity: 0, duration: 0.3 }, 9.5);""",
    caps_from("b09", 0.3),
    audio=[("vo/b09.mp3", 0.3, 1.0, vo("b09")), ("click.wav", 0.05, 0.8, 0.08), ("steps.wav", 0.2, 0.4, 2), ("creak.wav", 3.9, 1.0, 1.6), ("heartbeat.wav", 5.4, 0.6, 4)])

# ================================================================ S10 whisper close-up (VO b10)
D10 = 5.6
kid, _ = char("s10-kid", "kid", 60, 360, 900, mouth="f", z=5)
add("s10", D10,
    f'''      <div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 30%,#2a3358,#07080f 70%)" data-layout-ignore></div>
      {kid}''',
    f"""    tl.fromTo("#s10-cam", {{ scale: 1.0 }}, {{ scale: 1.1, duration: 5.6, ease: "sine.inOut", transformOrigin: "50% 25%" }}, 0);
    brows("s10-kid", "fear", 0); tremble("s10-kid", 0, 5.4);
    look("s10-kid", 0, -4, 0);
{chr(10).join(f'    talk("s10-kid", {a:.2f}, {b:.2f}, "f");' for a, b in talk_ranges("b10", 0.3, [0,1,2,3]))}
    tl.to(["#s10-kid-pl", "#s10-kid-pr"], {{ scale: 0.6, transformOrigin: "50% 50%", duration: 0.3 }}, 3.0);
    tl.fromTo("#s10-kid-tear", {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: 100, duration: 1.4, ease: "power1.in" }}, 1.0);
    tl.to("#s10-cam", {{ opacity: 0, duration: 0.25 }}, 5.35);""",
    caps_from("b10", 0.3, {0: YEL, 1: YEL, 2: YEL, 3: YEL}),
    audio=[("vo/b10.mp3", 0.3, 1.0, vo("b10")), ("breath.wav", 0.0, 0.5, 3)])

# ================================================================ S11 phone message (VO b11)
D11 = 11.2
old, _ = char("s11-old", "old", 140, 960, 560, mouth="n", glow=True, z=4)
B1 = 0.3 + 6.96; B2 = 0.3 + 9.25
add("s11", D11,
    f'''      <div style="position:absolute;inset:0;background:#0c1024" data-layout-ignore></div>
      {old}
      <div id="s11-phone" style="position:absolute;left:470px;top:560px;width:520px;height:900px;border-radius:60px;background:#111317;border:10px solid #000;z-index:8;box-shadow:0 0 80px rgba(143,200,255,0.35)" data-layout-ignore>
        <div style="position:absolute;inset:18px;border-radius:44px;background:#1a2233;overflow:hidden">
          <div style="position:absolute;left:30px;top:30px;font-weight:900;font-size:26px;color:#ff4b53">✕ ИНТЕРНЕТ ЖОҚ</div>
          <div style="position:absolute;left:0;right:0;top:100px;text-align:center"><div style="width:96px;height:96px;margin:0 auto;border-radius:50%;background:#2f3a4f;border:5px solid #000;color:#9fb0c4;font-weight:900;font-size:58px;line-height:88px">?</div>
            <div style="margin-top:12px;font-weight:900;font-size:32px;color:#fff">Белгісіз нөмір</div></div>
          <div id="s11-b1" style="position:absolute;left:24px;right:40px;top:330px;padding:22px 26px;border-radius:30px 30px 30px 8px;background:#2c3548;border:5px solid #000;font-weight:900;font-size:36px;line-height:1.2;color:#fff;opacity:0">Біз сенің қайда екеніңді білеміз.</div>
          <div id="s11-b2" style="position:absolute;left:24px;right:80px;top:560px;padding:22px 26px;border-radius:30px 30px 30px 8px;background:#8a0f16;border:5px solid #000;font-weight:900;font-size:44px;color:#fff;opacity:0">Терезеге қара.</div>
        </div></div>''',
    f"""    tl.fromTo("#s11-cam", {{ scale: 1.0 }}, {{ scale: 1.12, duration: {D11}, ease: "sine.inOut", transformOrigin: "70% 50%" }}, 0);
    breathe("s11-old", {D11});
    shake("#s11-phone", 0.8, 11, 7); shake("#s11-phone", 1.6, 9, 7);
    look("s11-old", 22, 8, 0.6); brows("s11-old", "fear", 0.8); mouth("s11-old", "o", 3.3);
    tl.fromTo("#s11-b1", {{ opacity: 0, y: 40, scale: 0.8 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(2)" }}, {B1:.2f});
    tl.fromTo("#s11-b2", {{ opacity: 0, scale: 1.5 }}, {{ opacity: 1, scale: 1, duration: 0.2, ease: "power4.in" }}, {B2:.2f});
    shake("#s11-cam", {B2 + 0.2:.2f}, 7, 12);
    blink("s11-old", 5.0);
    tl.to("#s11-cam", {{ opacity: 0, x: -400, duration: 0.35, ease: "power3.in" }}, {D11 - 0.35:.2f});""",
    caps_from("b11", 0.3, {4: RED, 5: RED, 6: RED}),
    audio=[("vo/b11.mp3", 0.3, 1.0, vo("b11")), ("buzz.wav", 0.8, 0.8, 1.3), ("ping.wav", B1, 0.7, 0.9), ("impact.wav", B2 + 0.2, 0.8, 2.2)], captop=300)

# ================================================================ S12 the double in the street (VO b12)
D12 = 9.6
dbl, _ = char("s12-dbl", "double", 330, 760, 420, mouth="n", z=5)
zs = "".join(runner(f"s12-z{i}", 0, 1060 + i * 90, 150 + i * 30, "#4b5a3a", zombie=True, z=6 + i) for i in range(3))
WAVE = 0.3 + 5.4
add("s12", D12,
    f'''      <div style="position:absolute;inset:0;background:linear-gradient(180deg,#060a1c,#121a3a 60%,#0a0d18)" data-layout-ignore></div>
      {city(23, 380, 560, 0.18, "#0e1530", "#c9a54a", 1, "s12-city")}
      <div style="position:absolute;left:0;right:0;top:940px;bottom:0;background:#1b2034;border-top:8px solid #111" data-layout-ignore></div>
      <div id="s12-cone" style="position:absolute;left:250px;top:470px;width:580px;height:1000px;z-index:2;background:linear-gradient(180deg,rgba(255,230,160,0.45),rgba(255,230,160,0.05));clip-path:polygon(42% 0,58% 0,100% 100%,0 100%)" data-layout-ignore></div>
      <div style="position:absolute;left:770px;top:460px;width:22px;height:900px;background:#0a0a0e;border:5px solid #111;z-index:3" data-layout-ignore></div>
      <div style="position:absolute;left:520px;top:450px;width:270px;height:20px;background:#0a0a0e;border:5px solid #111;z-index:3" data-layout-ignore></div>
      <div id="s12-lamp" style="position:absolute;left:500px;top:462px;width:90px;height:30px;border-radius:0 0 40px 40px;background:#ffe9a8;border:5px solid #111;box-shadow:0 0 60px 20px rgba(255,233,168,0.6);z-index:3" data-layout-ignore></div>
      {dbl}
      {zs}
      {window_frame(cid="s12-frame", z=12)}''',
    f"""    tl.fromTo("#s12-cam", {{ x: 400, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.45, ease: "power3.out" }}, 0);
    tl.fromTo("#s12-cam", {{ scale: 1.0 }}, {{ scale: 1.35, duration: 9, ease: "power1.inOut", transformOrigin: "50% 55%", immediateRender: false }}, 0.5);
    breathe("s12-dbl", {D12});
    [[0.4, 7.5], [1.6, 6.2], [3.0, 5.6]].forEach(([t, d], i) => {{
      tl.fromTo("#s12-z" + i, {{ x: -260 }}, {{ x: 1180, duration: d, ease: "none" }}, t);
      tl.fromTo("#s12-z" + i + "-s", {{ rotation: -6 }}, {{ rotation: 6, duration: 0.45, yoyo: true, repeat: Math.floor(d / 0.45), ease: "sine.inOut", transformOrigin: "50% 100%" }}, t);
    }});
    [[2.0, 0.3], [2.08, 1], [6.9, 0.25], [6.98, 1]].forEach(([t, o]) => tl.to(["#s12-cone", "#s12-lamp"], {{ opacity: o, duration: 0.03, ease: "none" }}, t));
    look("s12-dbl", 0, -6, 0);
    mouth("s12-dbl", "s", {WAVE - 0.4:.2f}); mouth("s12-dbl", "c", {WAVE + 0.3:.2f});
    for (let k = 0; k < 6; k++) arm("s12-dbl", "r", k % 2 ? -150 : -120, {WAVE:.2f} + k * 0.3, 0.28);
    tl.to("#s12-cam", {{ opacity: 0, duration: 0.15, ease: "steps(2)" }}, {D12 - 0.15:.2f});""",
    caps_from("b12", 0.3, {4: RED, 5: RED}),
    audio=[("vo/b12.mp3", 0.3, 1.0, vo("b12")), ("heartbeat.wav", 1.0, 0.6, 4), ("riser.wav", 6.4, 0.7, 3)], captop=300)

# ================================================================ S13 twist (VO b13)
D13 = 9.2
old, _ = char("s13-old", "old", 360, 930, 620, mouth="n", glow=True, z=5)
kid, _ = char("s13-kid", "kid", -60, 1150, 420, mouth="f", z=6)
TURN = 0.3 + 6.4
add("s13", D13,
    f'''      {room("s13-bg", wall="#151a30", floor="#0c0f1d", night=True, wx=520, wy=300, ww=440, wh=520)}
      {old}
      {kid}
      <div id="s13-red" style="position:absolute;inset:0;background:radial-gradient(ellipse at 60% 40%,rgba(200,20,30,0.0),rgba(120,0,8,0.75));opacity:0;z-index:15" data-layout-ignore></div>''',
    f"""    tl.fromTo("#s13-cam", {{ scale: 1.0 }}, {{ scale: 1.1, duration: 6.5, ease: "sine.inOut" }}, 0);
    breathe("s13-old", {D13});
    look("s13-old", 22, -14, 0); brows("s13-old", "fear", 0);
    brows("s13-kid", "fear", 0); look("s13-kid", 22, -10, 0); tremble("s13-kid", 0.2, {D13 - 0.3:.2f});
{chr(10).join(f'    talk("s13-kid", {a:.2f}, {b:.2f}, "f");' for a, b in talk_ranges("b13", 0.3, [1,2,3,4]))}
    // the one beside him turns: red pupils, too-wide smile
    look("s13-old", 0, 0, {TURN:.2f}, 0.6);
    tl.to(["#s13-old-pl", "#s13-old-pr"], {{ fill: "#c1121f", scale: 0.45, transformOrigin: "50% 50%", duration: 0.2 }}, {TURN + 0.6:.2f});
    brows("s13-old", "angry", {TURN + 0.6:.2f});
    mouth("s13-old", "c", {TURN + 0.7:.2f});
    tl.to("#s13-red", {{ opacity: 1, duration: 0.15 }}, {TURN + 0.7:.2f});
    tl.fromTo("#s13-cam", {{ scale: 1.1 }}, {{ scale: 1.45, duration: 0.25, ease: "power4.in", transformOrigin: "62% 35%", immediateRender: false }}, {TURN + 0.6:.2f});
    shake("#s13-cam", {TURN + 0.85:.2f}, 9, 14);
    tl.to("#s13-cam", {{ opacity: 0, duration: 0.08 }}, {D13 - 0.1:.2f});""",
    caps_from("b13", 0.3, {1: YEL, 2: YEL, 3: YEL, 4: YEL}),
    audio=[("vo/b13.mp3", 0.3, 1.0, vo("b13")), ("breath.wav", 0.2, 0.5, 3), ("sting.wav", TURN + 0.7, 0.8, 3), ("impact.wav", TURN + 0.7, 1.0, 2.2)])

# ================================================================ S14 ending question (VO b14)
D14 = 6.5
add("s14", D14,
    '''      <div style="position:absolute;inset:0;background:#06060a" data-layout-ignore></div>
      <svg id="s14-eyes" viewBox="0 0 1080 400" style="position:absolute;left:0;top:1340px;width:1080px;height:400px" data-layout-ignore>
        <g id="s14-e1"><circle cx="330" cy="150" r="40" fill="#fff"/><circle cx="450" cy="150" r="40" fill="#fff"/><circle cx="335" cy="152" r="15" fill="#111"/><circle cx="455" cy="152" r="15" fill="#111"/></g>
        <g id="s14-e2"><circle cx="630" cy="150" r="40" fill="#fff"/><circle cx="750" cy="150" r="40" fill="#fff"/><circle cx="628" cy="152" r="7" fill="#c1121f"/><circle cx="748" cy="152" r="7" fill="#c1121f"/></g>
      </svg>
      <div id="s14-q" style="position:absolute;left:120px;width:768px;top:420px;text-align:center;font-weight:900;font-size:80px;line-height:1.08;color:#fff;text-transform:uppercase">Сен оның<br><span style="font-family:'OswK';font-size:230px;color:#ff2b36;line-height:1">КІМ</span><br>екенін білгің<br>келе ме?</div>
      <div id="s14-cta" style="position:absolute;left:120px;width:768px;top:1180px;text-align:center;font-weight:900;font-size:52px;color:#ffd84a">ПІКІРГЕ ЖАЗ ↓</div>''',
    """    tl.fromTo("#s14-q", { opacity: 0, scale: 1.4 }, { opacity: 1, scale: 1, duration: 0.3, ease: "power4.out" }, 0.3);
    shake("#s14-cam", 0.6, 7, 10);
    tl.fromTo("#s14-cta", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.4, ease: "back.out(2)" }, 2.6);
    tl.fromTo("#s14-eyes", { opacity: 0 }, { opacity: 1, duration: 0.8 }, 1.2);
    tl.to("#s14-e1", { scaleY: 0.1, transformOrigin: "50% 37%", duration: 0.06, yoyo: true, repeat: 1 }, 3.4);
    tl.fromTo("#s14-cam", { scale: 1 }, { scale: 1.04, duration: 6, ease: "sine.out", immediateRender: false }, 0.5);""",
    [],
    audio=[("vo/b14.mp3", 0.3, 1.0, vo("b14")), ("impact.wav", 0.3, 0.9, 2.2)])

# ---------------------------------------------------------------- index.html
starts, t = {}, 0.0
for sid, dur in SCENES:
    starts[sid] = t; t += dur
TOTAL = round(t, 2)
hosts = "\n".join(
    f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{starts[sid]:.2f}" data-duration="{dur:.2f}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920"></div>'
    for sid, dur in SCENES)
# lanes: voice 10, music 11, sfx 12+ (greedy)
lanes = []; aud = []
for i, (sid, f, at, vol, dur) in enumerate(sorted(AUDIO, key=lambda a: starts[a[0]] + a[2])):
    a0 = starts[sid] + at; a1 = a0 + dur
    if f.startswith("vo/"):
        lane = 10
    else:
        lane = None
        for li, end in enumerate(lanes):
            if end <= a0 + 1e-6: lane = li; break
        if lane is None: lanes.append(0); lane = len(lanes) - 1
        lanes[lane] = a1; lane = 12 + lane
    a1 = min(a1, TOTAL)
    src = "assets/" + f if f.startswith("vo/") else "assets/sfx/" + f
    vid = "vo-" + f[3:-4] if f.startswith("vo/") else f"sfx-{sid}-{i}"
    aud.append(f'      <audio id="{vid}" class="clip" src="{src}" data-start="{a0:.3f}" data-duration="{a1 - a0:.3f}" data-track-index="{lane}" data-volume="{vol}"></audio>')

index = f"""<!doctype html>
<html lang="kk">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "MontK"; src: url("assets/fonts/mont-700.woff2") format("woff2"); font-weight: 700; }}
      @font-face {{ font-family: "MontK"; src: url("assets/fonts/mont-900.woff2") format("woff2"); font-weight: 900; }}
      @font-face {{ font-family: "OswK"; src: url("assets/fonts/oswald-700.woff2") format("woff2"); font-weight: 700; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #05060a; }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; font-family: "MontK", sans-serif; }}
      #vignette {{ position: absolute; inset: 0; z-index: 51; pointer-events: none; background: radial-gradient(ellipse 80% 65% at 50% 48%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.7) 100%); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1080" data-height="1920">
{hosts}
      <div id="vignette" data-layout-ignore></div>
      <audio id="bed" class="clip" src="assets/sfx/drone.wav" data-start="0" data-duration="{TOTAL}" data-track-index="11" data-volume="0.35" data-fade-out="2"></audio>
{chr(10).join(aud)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
open(os.path.join(ROOT, "index.html"), "w").write(index)
json.dump({"total": TOTAL, "starts": starts}, open(os.path.join(ROOT, "tools", "timing.json"), "w"), indent=1)
print("total", TOTAL, "scenes", len(SCENES))
