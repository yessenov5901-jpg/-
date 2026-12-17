"""Cartoon drawing kit (pycairo). Characters are drawn in local units: feet at (0,0), head centre at (0,-725)."""
import cairo, math

INK = (0.06, 0.05, 0.07)
FONT = "DejaVu Sans"


def hx(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def C(col):
    return hx(col) if isinstance(col, str) else col


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease(t):
    t = clamp(t)
    return t * t * t * (t * (6 * t - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


def seg(t, a, b):
    return clamp((t - a) / (b - a)) if b != a else float(t >= a)


def mix(c1, c2, t):
    c1, c2 = C(c1), C(c2)
    return tuple(lerp(a, b, t) for a, b in zip(c1, c2))


def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def ell(c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(rx, ry); c.new_sub_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()


def fill(c, col, a=1.0):
    col = C(col)
    c.set_source_rgba(*col, a)
    c.fill()


def fs(c, col, lw=8, ink=INK):
    c.set_source_rgb(*C(col)); c.fill_preserve()
    c.set_source_rgb(*C(ink)); c.set_line_width(lw); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()


def font(c, size, bold=True):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def text(c, s, x, y, size, col=(1, 1, 1), stroke=INK, sw=None, align='c', bold=True, alpha=1.0):
    font(c, size, bold)
    xb, yb, w, h, xa, ya = c.text_extents(s)
    x0 = x - xa / 2 if align == 'c' else (x - xa if align == 'r' else x)
    c.move_to(x0, y); c.text_path(s)
    if stroke is not None:
        c.set_source_rgba(*C(stroke), alpha); c.set_line_width(sw if sw is not None else size * 0.2)
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*C(col), alpha); c.fill()
    return xa


def wrap(c, s, size, maxw, bold=True):
    font(c, size, bold)
    lines, cur = [], ''
    for w in s.split():
        t = (cur + ' ' + w).strip()
        if c.text_extents(t)[4] > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


# ----------------------------------------------------------------------------- characters
HERO = dict(skin='#ecd9b8', top='#2a3a6c', top2='#22305a', pants='#1c2133', hair='#141418', shoes='#e8e8ea',
            stripe='#8a95b5', glow='#f2b928', hoodie=True)


def _ik(sh, hand, L1, L2, bend):
    dx, dy = hand[0] - sh[0], hand[1] - sh[1]
    d = max(1e-3, min(math.hypot(dx, dy), L1 + L2 - 0.5))
    a = math.atan2(dy, dx)
    cosb = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1)
    b = math.acos(cosb) * bend
    el = (sh[0] + L1 * math.cos(a + b), sh[1] + L1 * math.sin(a + b))
    hd = (sh[0] + d * math.cos(a), sh[1] + d * math.sin(a))
    return el, hd


def _limb(c, mode, pts, w, col, glow, stripe=None):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    if mode == 'glow':
        c.set_source_rgb(*C(glow)); c.set_line_width(w + 18 + 30); c.stroke(); return
    c.set_source_rgb(*INK); c.set_line_width(w + 18); c.stroke_preserve()
    c.set_source_rgb(*C(col)); c.set_line_width(w)
    if stripe:
        c.stroke_preserve(); c.set_source_rgb(*C(stripe)); c.set_line_width(w * 0.18)
    c.stroke()


def _shape(c, mode, col, glow, lw=9):
    if mode == 'glow':
        c.set_source_rgb(*C(glow)); c.fill_preserve(); c.set_line_width(lw + 30)
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    else:
        fs(c, col, lw)


def hair_path(c, cx, cy, rx, ry, style='spiky'):
    pts = []
    n = 16
    for i in range(n + 1):
        a = math.radians(196 - i * (212 / n))
        deg = math.degrees(a)
        if style == 'spiky':
            r = 1.04 + (0.17 if (i % 2 == 1 and 35 < deg < 160) else 0.0)
        elif style == 'messy':
            r = 1.03 + (0.09 if i % 3 == 1 else 0.0)
        else:
            r = 1.04
        pts.append((cx + rx * r * math.cos(a), cy - ry * r * math.sin(a)))
    fr = [(0.99, -0.05), (0.84, -0.48), (0.50, -0.55), (0.22, -0.74), (-0.05, -0.58),
          (-0.32, -0.70), (-0.62, -0.57), (-0.88, -0.40), (-1.0, -0.06)]
    if style == 'messy':
        fr = [(0.99, 0.0), (0.7, -0.55), (0.4, -0.5), (0.1, -0.68), (-0.25, -0.52), (-0.6, -0.62), (-1.0, -0.05)]
    for fx, fy in fr:
        pts.append((cx + rx * fx, cy + ry * fy))
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()


def toon(c, x, y, s=1.0, expr='neutral', look=(0, 0), lh=None, rh=None, lbend=1, rbend=-1, back=False,
         glow=True, blink=False, walk=None, lean=0.0, flip=1, sit=False, legs=True, talk=0.0, sweat=False,
         zombie=False, pal=None, eyes_glow=None, hood_up=False, **kw):
    P = dict(HERO)
    if pal:
        P.update(pal)
    if zombie:
        P.update(dict(skin='#8db36b', hair='#2f3a2a', glow=None))
    P.update(kw)
    g = P['glow'] if glow else None
    c.save(); c.translate(x, y); c.scale(s * flip, s); c.rotate(math.radians(lean))
    bob = 0
    if walk is not None:
        bob = -abs(math.sin(walk)) * 18
    c.translate(0, bob)
    modes = (['glow'] if g else []) + ['main']
    for mode in modes:
        c.save()
        _body(c, mode, P, g, expr, look, lh, rh, lbend, rbend, back, blink, walk, sit, legs, talk, zombie,
              eyes_glow, hood_up)
        c.restore()
    if sweat and not back:
        if sit == 'floor':
            c.translate(0, 200)
        c.move_to(190, -860); c.curve_to(170, -820, 175, -790, 195, -790); c.curve_to(215, -790, 215, -820, 190, -860)
        fs(c, '#8fd3ff', 5)
    c.restore()


def _body(c, mode, P, g, expr, look, lh, rh, lbend, rbend, back, blink, walk, sit, legs, talk, zombie,
          eyes_glow, hood_up):
    HY = -725
    # legs
    if sit == 'floor':
        c.translate(0, 200)
    if legs and sit != 'floor':
        if sit:
            for sg in (-1, 1):
                _limb(c, mode, [(sg * 55, -235), (sg * 92, -190), (sg * 90, 50)], 70, P['pants'], g)
            for sg in (-1, 1):
                c.save(); ell(c, sg * 102, 72, 58, 28); _shape(c, mode, P['shoes'], g, 7); c.restore()
        else:
            sw = math.sin(walk) if walk is not None else 0
            for sg, ph in ((-1, 1), (1, -1)):
                k = sw * ph
                knee = (sg * 52 + k * 40, -115)
                foot = (sg * 50 + k * 90, -18 + (min(0, -abs(k) * 0) if True else 0))
                _limb(c, mode, [(sg * 50, -235), knee, foot], 66, P['pants'], g)
                c.save(); ell(c, foot[0] + sg * 14, foot[1] + 12, 56, 26); _shape(c, mode, P['shoes'], g, 7); c.restore()
    # hood behind neck
    if P.get('hoodie'):
        c.save(); ell(c, 0, -528, 128, 50); _shape(c, mode, P['top2'], g); c.restore()
    # torso
    c.move_to(-150, -520); c.curve_to(-60, -545, 60, -545, 150, -520)
    c.curve_to(165, -420, 150, -300, 142, -222); c.curve_to(60, -205, -60, -205, -142, -222)
    c.curve_to(-150, -300, -165, -420, -150, -520); c.close_path()
    _shape(c, mode, P['top'], g)
    if mode == 'main':
        if zombie:  # torn hem + stains
            c.set_source_rgba(*INK, 0.85)
            for i in range(6):
                bx = -130 + i * 50
                c.move_to(bx, -214); c.line_to(bx + 22, -250); c.line_to(bx + 44, -212)
            c.close_path(); c.fill()
            ell(c, 50, -400, 30, 18); fill(c, '#5b2620', 0.6)
            ell(c, -70, -320, 18, 26); fill(c, '#4c5a35', 0.7)
        elif P.get('hoodie') and not back:
            c.move_to(-82, -335); c.line_to(82, -335); c.line_to(105, -238); c.line_to(-105, -238); c.close_path()
            c.set_source_rgb(*C(P['top2'])); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
            c.set_line_width(7); c.set_source_rgb(0.93, 0.93, 0.95)
            for sx in (-34, 34):
                c.move_to(sx, -515); c.line_to(sx * 1.1, -420); c.stroke()
        elif P.get('tie'):
            c.move_to(0, -520); c.line_to(-20, -500); c.line_to(0, -360); c.line_to(20, -500); c.close_path()
            fs(c, P['tie'], 5)
            c.move_to(-60, -530); c.line_to(0, -505); c.line_to(60, -530); c.line_to(0, -470); c.close_path()
            fs(c, '#f2f2f2', 5)
    # arms
    for sg, hand, bend in ((-1, lh, lbend), (1, rh, rbend)):
        sh = (sg * 132, -495)
        hand = hand or (sg * 178, -238)
        el, hd = _ik(sh, hand, 160, 150, bend)
        col = P['skin'] if P.get('bare_arms') else P['top']
        _limb(c, mode, [sh, el, hd], 60, col, g, P.get('stripe') if P.get('hoodie') else None)
        c.save(); ell(c, hd[0], hd[1], 34, 34); _shape(c, mode, P['skin'], g, 7); c.restore()
    if sit == 'floor' and legs:
        for sg in (-1, 1):
            _limb(c, mode, [(sg * 55, -235), (sg * 82, -410), (sg * 92, -205)], 66, P['pants'], g)
            c.save(); ell(c, sg * 104, -190, 56, 26); _shape(c, mode, P['shoes'], g, 7); c.restore()
        for sg, hand in ((-1, lh), (1, rh)):
            if hand:
                c.save(); ell(c, hand[0], hand[1], 34, 34); _shape(c, mode, P['skin'], g, 7); c.restore()
    # ears
    for sg in (-1, 1):
        c.save(); ell(c, sg * 160, HY + 10, 26, 38); _shape(c, mode, P['skin'], g, 7); c.restore()
    # head
    c.save(); ell(c, 0, HY, 166, 174); _shape(c, mode, P['skin'], g, 9); c.restore()
    if back:
        c.save(); ell(c, 0, HY - 6, 172, 168)
        _shape(c, mode, P['hair'], g, 9); c.restore()
        if mode == 'main':
            for i in range(5):
                a = -2.6 + i * 0.35
                c.move_to(0, HY - 120); c.line_to(170 * math.cos(a) * 0.95, HY + 170 * math.sin(a) * 0.95)
            c.set_source_rgba(1, 1, 1, 0.12); c.set_line_width(6); c.stroke()
        if hood_up or P.get('hoodie'):
            c.save(); c.move_to(-140, -540); c.curve_to(-120, -620, 120, -620, 140, -540)
            c.curve_to(90, -500, -90, -500, -140, -540); c.close_path(); _shape(c, mode, P['top2'], g, 7); c.restore()
        return
    hair_path(c, 0, HY, 166, 174, 'messy' if zombie else 'spiky')
    _shape(c, mode, P['hair'], g, 9)
    if mode == 'main':
        _face(c, expr, look, blink, talk, zombie, eyes_glow)


def _face(c, expr, look, blink, talk, zombie, eyes_glow):
    HY = -725
    ex, ey, er = 64, HY - 2, 41
    pr = {'shock': 11, 'scared': 12, 'creepy': 7, 'stare': 13}.get(expr, 15)
    lx, ly = look
    # eyes
    for sg in (-1, 1):
        r = er * (1.08 if sg == 1 and zombie else (0.78 if zombie else 1.0))
        if expr == 'shock':
            r *= 1.08
        cx = sg * ex
        if blink or expr in ('sleep', 'yawn'):
            c.move_to(cx - r, ey + 4); c.curve_to(cx - r * 0.5, ey + 22, cx + r * 0.5, ey + 22, cx + r, ey + 4)
            c.set_source_rgb(*INK); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            continue
        if expr == 'happy':
            c.move_to(cx - r * 0.9, ey + 10); c.curve_to(cx - r * 0.5, ey - 30, cx + r * 0.5, ey - 30, cx + r * 0.9, ey + 10)
            c.set_source_rgb(*INK); c.set_line_width(9); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            continue
        ell(c, cx, ey, r, r * 1.05)
        fs(c, '#fff8e8' if zombie else '#ffffff', 7)
        px, py = cx + lx * r * 0.45, ey + ly * r * 0.45
        ell(c, px, py, pr, pr)
        if eyes_glow:
            c.set_source_rgb(*C(eyes_glow)); c.fill()
        else:
            c.set_source_rgb(*INK); c.fill()
    # brows
    brow = {'shock': (-16, 0), 'scared': (-6, 14), 'creepy': (6, -16), 'confused': (-10, 0), 'angry': (6, -18)}.get(expr, (0, 0))
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(13); c.set_source_rgb(*INK)
    for sg in (-1, 1):
        lift, tilt = brow
        if expr == 'confused' and sg == 1:
            lift, tilt = -24, -6
        x1, x2 = sg * 30, sg * 100
        y0 = HY - 66 + lift
        c.move_to(x1, y0 - tilt / 2); c.line_to(x2, y0 + tilt / 2); c.stroke()
    # mouth
    my = HY + 108
    m = expr
    if talk > 0 and expr not in ('shock', 'yawn'):
        m = 'talk'
    c.set_line_width(8)
    if m in ('shock', 'yawn'):
        rx, ry = (30, 40) if m == 'shock' else (40, 52)
        ell(c, 0, my, rx, ry); fs(c, '#4a1f1c', 7)
        c.save(); ell(c, 0, my, rx, ry); c.clip(); ell(c, 0, my + ry * 0.75, rx * 0.8, ry * 0.45); fill(c, '#c9454a'); c.restore()
    elif m == 'talk':
        ry = 10 + 22 * talk
        ell(c, 0, my, 30, ry); fs(c, '#4a1f1c', 7)
    elif m == 'happy' or m == 'smile':
        c.move_to(-55, my - 10); c.curve_to(-30, my + 40, 30, my + 40, 55, my - 10); c.close_path(); fs(c, '#4a1f1c', 7)
    elif m == 'creepy':
        c.move_to(-95, my - 30); c.curve_to(-50, my + 45, 50, my + 45, 95, my - 30)
        c.curve_to(40, my - 5, -40, my - 5, -95, my - 30); c.close_path(); fs(c, '#ffffff', 7)
        c.set_line_width(4); c.set_source_rgb(*INK)
        for i in range(-3, 4):
            c.move_to(i * 24, my - 15 + abs(i) * -2); c.line_to(i * 24, my + 22 - abs(i) * 5); c.stroke()
    elif m == 'scared':
        c.move_to(-40, my)
        for i in range(1, 9):
            c.line_to(-40 + i * 10, my + (8 if i % 2 else -8))
        c.set_source_rgb(*INK); c.set_line_width(8); c.stroke()
    elif m == 'zombie':
        c.move_to(-50, my - 5)
        for i in range(1, 11):
            c.line_to(-50 + i * 10, my + (14 if i % 2 else -2))
        c.line_to(50, my + 25); c.line_to(-50, my + 25); c.close_path(); fs(c, '#3b1a1a', 6)
    elif m == 'confused':
        c.move_to(-35, my + 8); c.curve_to(-10, my - 8, 15, my + 12, 40, my - 4)
        c.set_source_rgb(*INK); c.stroke()
    elif m == 'sleep':
        ell(c, 0, my, 12, 14); fs(c, '#4a1f1c', 6)
    elif m == 'stare':
        c.move_to(-30, my); c.line_to(30, my); c.set_source_rgb(*INK); c.stroke()
    else:
        c.move_to(-32, my); c.curve_to(-10, my + 8, 10, my + 8, 32, my); c.set_source_rgb(*INK); c.stroke()
