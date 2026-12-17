"""Render the zombie short: python3 render.py [out.mp4] [--stills t1,t2,...]"""
import cairo, math, random, sys, os, subprocess, json
from multiprocessing import Pool
from toon import *
from timeline import SCENES, TOTAL, wt

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))


# ----------------------------------------------------------------------------- camera
def cam(c, zoom=1.0, fx=540, fy=960, rot=0.0, shake=(0, 0)):
    c.translate(W / 2 + shake[0], H / 2 + shake[1])
    c.rotate(math.radians(rot))
    c.scale(zoom, zoom)
    c.translate(-fx, -fy)


def keys(t, ks):
    """ks: list of (time, value tuple); smootherstep between keys."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t < t1:
            u = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return tuple(lerp(a, b, u) for a, b in zip(v0, v1))
    return ks[-1][1]


def kick(t, t0, amp=18, n=8):
    f = (t - t0) * FPS
    if f < 0 or f > n:
        return (0, 0)
    d = amp * (1 - f / n)
    sg = 1 if int(f) % 2 == 0 else -1
    return (sg * d, -sg * d * 0.6)


def blink_at(t, seed=0):
    r = random.Random(seed)
    tt = 0.3
    while tt < t + 1:
        tt += r.uniform(1.4, 3.2)
        if tt <= t < tt + 0.13:
            return True
    return False


# ----------------------------------------------------------------------------- backgrounds
def sky(c, top, bot, y0=-400, y1=1400):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *C(top)); g.add_color_stop_rgb(1, *C(bot))
    c.rectangle(-600, -800, W + 1200, H + 1600); c.set_source(g); c.fill()


_R = random.Random(7)
FAR = [(x, _R.randint(380, 700), _R.randint(110, 190)) for x in range(-500, 1600, 130)]
NEAR = [(x, _R.randint(150, 520), _R.randint(150, 230)) for x in range(-560, 1700, 175)]
STARS = [(_R.uniform(-500, 1600), _R.uniform(-600, 600), _R.uniform(1.5, 3.5)) for _ in range(110)]


def city(c, t, ground=1000, red=0.0, lit=0.55, hazy=False):
    for x, y, r in STARS:
        tw = 0.55 + 0.45 * math.sin(t * 2.3 + x)
        ell(c, x, y, r, r); fill(c, (1, 1, 0.9), 0.6 * tw * (1 - red * 0.6))
    # far
    for i, (x, h, w) in enumerate(FAR):
        c.rectangle(x, ground - h - 260, w, h + 260); fill(c, mix('#1a2346', '#2a1522', red))
    # near with windows
    rr = random.Random(3)
    for i, (x, h, w) in enumerate(NEAR):
        top = ground - h - 380
        c.rectangle(x, top, w, ground - top); fill(c, mix('#141b38', '#1d0f18', red))
        c.set_source_rgb(*INK); c.set_line_width(5); c.rectangle(x, top, w, ground - top); c.stroke()
        for wy in range(int(top) + 30, ground - 30, 46):
            for wx in range(int(x) + 22, int(x + w) - 30, 40):
                on = rr.random() < lit
                if on and rr.random() < 0.08:
                    on = int(t * 1.3 + wx) % 3 != 0
                c.rectangle(wx, wy, 20, 26)
                if on:
                    fill(c, mix('#f4cd62', '#d9534a', red * 0.7))
                else:
                    fill(c, mix('#26305a', '#2b1520', red))
    c.rectangle(-600, ground, W + 1200, 2000); fill(c, mix('#0e1226', '#120a10', red))


def bench(c, front=False):
    if not front:
        for i, y in enumerate((1060, 1150, 1240)):
            rrect(c, -80, y, W + 160, 70, 10); fs(c, '#6f4b33' if i % 2 else '#7d5639', 7)
        rrect(c, -80, 1330, W + 160, 60, 8); fs(c, '#5c3d2a', 7)
        for x in (40, 1000):
            c.rectangle(x, 1390, 40, 260); fs(c, '#2a2a30', 6)
        c.rectangle(-600, 1650, W + 1200, 10); fill(c, '#000000', 0.4)
    else:
        rrect(c, -80, 1380, W + 160, 50, 8); fs(c, '#4b3222', 7)


def room(c, wall='#e9d3ae', floor='#b88a5c', fy=1520, dark=0.0):
    c.rectangle(-600, -800, W + 1200, fy + 800); fill(c, mix(wall, '#0b0e1c', dark))
    c.rectangle(-600, fy, W + 1200, H + 800); fill(c, mix(floor, '#0a0b14', dark))
    c.move_to(-600, fy); c.line_to(W + 600, fy); c.set_source_rgb(*INK); c.set_line_width(7); c.stroke()
    c.rectangle(-600, fy - 40, W + 1200, 40); fs(c, mix('#f6ead5', '#10131f', dark), 6)


def window_frame(c, x0, y0, x1, y1, col='#f5f0e6', cross=True):
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    c.rectangle(x0 - 40, y0 - 40, x1 - x0 + 80, y1 - y0 + 80); c.rectangle(x0, y0, x1 - x0, y1 - y0)
    fs(c, col, 7); c.set_fill_rule(cairo.FILL_RULE_WINDING)
    if cross:
        c.rectangle((x0 + x1) / 2 - 14, y0, 28, y1 - y0); fs(c, col, 6)
        c.rectangle(x0, (y0 + y1) / 2 - 14, x1 - x0, 28); fs(c, col, 6)
    c.rectangle(x0 - 70, y1 + 30, x1 - x0 + 140, 40); fs(c, col, 6)


def phone_obj(c, x, y, w, h, screen='#1b2540', glow=0.0):
    if glow > 0:
        g = cairo.RadialGradient(x + w / 2, y + h / 2, 10, x + w / 2, y + h / 2, max(w, h) * 2.2)
        g.add_color_stop_rgba(0, 0.6, 0.8, 1, 0.35 * glow); g.add_color_stop_rgba(1, 0.6, 0.8, 1, 0)
        c.set_source(g); c.arc(x + w / 2, y + h / 2, max(w, h) * 2.2, 0, 7); c.fill()
    rrect(c, x, y, w, h, w * 0.14); fs(c, '#16161a', 7)
    rrect(c, x + w * 0.06, y + w * 0.06, w * 0.88, h - w * 0.12, w * 0.1); fill(c, screen)


def wifi_icon(c, x, y, r, col='#ffffff', crossed=True, lw=None):
    lw = lw or r * 0.16
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(lw); c.set_source_rgb(*C(col))
    for k in (1.0, 0.68, 0.36):
        c.arc(x, y, r * k, math.radians(-135), math.radians(-45)); c.stroke()
    ell(c, x, y - 2, lw * 0.7, lw * 0.7); fill(c, col)
    if crossed:
        c.set_source_rgb(*C('#ff3b3b')); c.set_line_width(lw * 1.1)
        c.move_to(x - r * 0.8, y - r * 1.05); c.line_to(x + r * 0.8, y + r * 0.1); c.stroke()


def big_phone(c, t, screen_fn, shake=0.0):
    """Close-up: a hand holding a phone, filling the frame."""
    sx = math.sin(t * 70) * shake * 8
    c.save(); c.translate(sx, 0)
    # hand behind
    c.move_to(250, 2000); c.curve_to(200, 1500, 240, 1300, 330, 1250); c.line_to(760, 1250)
    c.curve_to(860, 1350, 880, 1600, 860, 2000); c.close_path(); fs(c, HERO['skin'], 9)
    c.rectangle(230, 1700, 640, 400); fs(c, HERO['top'], 9)
    x, y, w, h = 230, 260, 620, 1280
    phone_obj(c, x, y, w, h, glow=0.9)
    c.save(); rrect(c, x + 37, y + 37, w - 74, h - 74, 60); c.clip()
    screen_fn(c, x + 37, y + 37, w - 74, h - 74)
    c.restore()
    # thumb + fingers in front
    c.move_to(860, 1300); c.curve_to(930, 1250, 960, 1150, 900, 1100); c.curve_to(860, 1090, 830, 1150, 820, 1200)
    c.close_path(); fs(c, HERO['skin'], 8)
    for i in range(3):
        ell(c, 222, 900 + i * 130, 40, 58); fs(c, HERO['skin'], 8)
    c.restore()


def status_bar(c, x, y, w, t, alarm=False):
    text(c, '08:14', x + 70, y + 60, 34, col='#ffffff', stroke=None, align='l')
    col = '#ff3b3b' if alarm and int(t * 4) % 2 == 0 else '#ffffff'
    wifi_icon(c, x + w - 80, y + 62, 34, col=col)
    for i in range(4):
        c.rectangle(x + w - 200 + i * 16, y + 60 - (i + 1) * 9, 10, (i + 1) * 9)
        fill(c, '#ffffff', 0.25)


def vignette(c, a=0.55, col=(0, 0, 0)):
    g = cairo.RadialGradient(W / 2, H * 0.47, H * 0.25, W / 2, H * 0.5, H * 0.78)
    g.add_color_stop_rgba(0, *col, 0); g.add_color_stop_rgba(1, *col, a)
    c.set_source(g); c.paint()


def tint(c, col, a):
    c.set_source_rgba(*C(col), a); c.paint()


def smoke(c, t, x, base, scale=1.0, col='#555060'):
    for i in range(9):
        ph = (t * 0.22 + i / 9) % 1
        r = (40 + ph * 120) * scale
        ell(c, x + math.sin(i * 2.1 + t) * 30 * ph * scale, base - ph * 700 * scale, r, r)
        fill(c, col, 0.55 * (1 - ph))


ZPAL = [dict(top='#6b6f5a', hoodie=False, pants='#3b3a33'), dict(top='#7a5a4a', hoodie=False, pants='#2d2f3c'),
        dict(top='#4f5f6e', hoodie=False, pants='#3a2f2a'), dict(top='#8a8270', hoodie=False, pants='#22252c')]
PPAL = [dict(top='#d9534a', hoodie=False, pants='#2f3b56', hair='#3b2412', skin='#f0d0a8'),
        dict(top='#4caf7a', hoodie=False, pants='#24324a', hair='#18120c', skin='#d9b48a'),
        dict(top='#f0b43c', hoodie=False, pants='#3a3a40', hair='#5b3a1e', skin='#f2d6b4'),
        dict(top='#7f5bd6', hoodie=False, pants='#1f2230', hair='#121212', skin='#e8c49c'),
        dict(top='#3aa0d8', hoodie=False, pants='#3b2e2a', hair='#2a1a10', skin='#c99a70')]


def zombie(c, x, y, s, t, i=0, walking=True, eyes='#ff4040', dir=1, still=False):
    ph = t * 3.2 + i * 1.7
    sway = math.sin(t * 1.3 + i) * 4
    if dir == 1:
        lh, rh = (90, -520), (260, -540)
    else:
        lh, rh = (-260, -540), (-90, -520)
    if still:
        lh, rh = (-170 + sway * 2, -300), (170 + sway * 2, -300)
    toon(c, x, y, s, 'zombie', zombie=True, pal=ZPAL[i % 4], lh=lh, rh=rh, lbend=1, rbend=-1,
         walk=(ph if walking else None), lean=(6 * dir if walking else sway * 0.6), eyes_glow=eyes,
         look=(0.3 * dir, 0.1))


def runner(c, x, y, s, t, i=0, dir=1):
    ph = t * 11 + i
    a = math.sin(ph)
    toon(c, x, y, s, 'shock', pal=PPAL[i % 5], glow=False, walk=ph, lean=-9 * dir,
         lh=(-170 + a * 80, -330 - abs(a) * 120), rh=(170 - a * 80, -330 - abs(a) * 120), look=(-0.8 * dir, 0))


# ----------------------------------------------------------------------------- scenes
def S_hook(c, t, sc):
    T = sc['dur']; tz = wt(sc, 'зомби')
    z = keys(t, [(0, (1.0, 540, 960)), (tz, (1.08, 540, 930)), (T, (1.2, 540, 900))])
    red = ease(seg(t, tz - 0.2, tz + 1.2)) * 0.7
    cam(c, z[0], z[1], z[2], 0, kick(t, tz, 14))
    sky(c, mix('#0a1230', '#2a0a14', red), mix('#26386c', '#6a1f22', red))
    mo = mix('#f5f0d8', '#e0473a', red)
    ell(c, 820, 280, 90, 90); fs(c, mo, 6)
    city(c, t, 1000, red)
    if t > tz - 0.1:
        for i in range(7):
            x = -120 + ((t - tz) * 45 + i * 190) % 1400
            zombie(c, x, 1050, 0.2, t, i, eyes='#ff5050')
    bench(c)
    bl = blink_at(t, 1)
    look = keys(t, [(0, (0.0, 0.0)), (3, (-0.5, 0.0)), (5, (0.5, -0.1)), (7, (0.0, 0.1))])
    toon(c, 540, 1575, 1.05, 'shock', look=look, sit=True, blink=bl, lh=(-200, -250), rh=(205, -250))
    pass
    c.identity_matrix()
    # title
    a = ease(seg(t, 0.2, 0.6))
    if a > 0:
        c.save(); c.translate(540, 250); c.scale(0.6 + 0.4 * a, 0.6 + 0.4 * a)
        lines = ['ЕГЕР ӘЛЕМ', 'ЗОМБИГЕ ТОЛСА...']
        rrect(c, -470, -120, 940, 250, 30); c.set_source_rgba(0.95, 0.73, 0.16, a); c.fill()
        text(c, lines[0], 0, -20, 86, col=INK, stroke=None, alpha=a)
        text(c, lines[1], 0, 90, 86, col='#b3171b', stroke=None, alpha=a)
        c.restore()


def S_wake(c, t, sc):
    T = sc['dur']
    t_open = wt(sc, 'оянды', end=True)
    t_str = wt(sc, 'керіл')
    z = keys(t, [(0, (1.12, 540, 900)), (T, (1.0, 540, 960))])
    cam(c, *z)
    room(c, '#f1d9b0', '#b98a5b', 1560)
    # window with sky and sun
    c.rectangle(110, 300, 450, 560); fill(c, '#8cc8f2')
    ell(c, 420, 420, 70, 70); fs(c, '#ffd54a', 6)
    for i in range(10):
        a = t * 0.4 + i * math.pi / 5
        c.move_to(420 + 90 * math.cos(a), 420 + 90 * math.sin(a)); c.line_to(420 + 125 * math.cos(a), 420 + 125 * math.sin(a))
    c.set_source_rgb(*C('#ffb52e')); c.set_line_width(8); c.stroke()
    for k in range(2):
        cx = 120 + ((t * 25 + k * 260) % 560)
        for dx, r in ((0, 40), (40, 52), (85, 38)):
            ell(c, cx + dx - 60, 700 + k * 60, r, r * 0.8); fill(c, '#ffffff')
    window_frame(c, 110, 300, 560, 860)
    # birds
    for i in range(3):
        bx = 150 + ((t * 60 + i * 140) % 400); by = 560 + math.sin(t * 3 + i) * 20
        c.move_to(bx - 18, by); c.line_to(bx, by + 10 + 6 * math.sin(t * 14 + i)); c.line_to(bx + 18, by)
        c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
    # poster
    rrect(c, 700, 330, 260, 340, 10); fs(c, '#d9534a', 6)
    text(c, 'GAME', 830, 470, 52, col='#ffffff', stroke=None); text(c, 'OVER', 830, 540, 52, col='#ffe08a', stroke=None)
    # nightstand + clock
    c.rectangle(860, 1180, 220, 380); fs(c, '#8a5a3a', 7)
    rrect(c, 880, 1060, 170, 110, 20); fs(c, '#2b2b2b', 6)
    text(c, '08:00', 965, 1135, 46, col='#ff4b4b' if int(t * 2) % 2 or t > t_open else '#5a1010', stroke=None)
    # bed
    rrect(c, 140, 930, 800, 520, 40); fs(c, '#6f4a33', 8)
    ell(c, 540, 1040, 250, 80); fs(c, '#ffffff', 7)
    stretch = ease(seg(t, t_str - 0.1, t_str + 0.6)) * (1 - ease(seg(t, t_str + 2.3, t_str + 2.9)))
    if t < t_open:
        expr = 'sleep'
    elif stretch > 0.3:
        expr = 'yawn'
    elif t > t_str + 2.6:
        expr = 'happy'
    else:
        expr = 'neutral'
    lh = (lerp(-185, -230, stretch), lerp(-250, -1010, stretch))
    rh = (lerp(185, 230, stretch), lerp(-250, -1010, stretch))
    toon(c, 540, 1560, 1.0, expr, legs=False, lh=lh, rh=rh, blink=blink_at(t, 2) and t > t_open,
         look=(0.3, -0.2))
    rrect(c, 100, 1270, 880, 330, 50); fs(c, '#4c7fd0', 9)
    for i in range(5):
        c.move_to(150 + i * 170, 1290); c.line_to(150 + i * 170, 1580)
    c.set_source_rgba(1, 1, 1, 0.3); c.set_line_width(14); c.stroke()
    if t < t_open + 0.3:
        for i in range(3):
            ph = (t * 0.6 + i / 3) % 1
            text(c, 'Z', 700 + ph * 120, 650 - ph * 260, 50 + ph * 40, col='#ffffff', alpha=1 - ph)


def phone_screen_noinet(t, t_msg):
    def f(c, x, y, w, h):
        g = cairo.LinearGradient(0, y, 0, y + h)
        g.add_color_stop_rgb(0, *C('#24345e')); g.add_color_stop_rgb(1, *C('#121a30'))
        c.rectangle(x, y, w, h); c.set_source(g); c.fill()
        status_bar(c, x, y, w, t, alarm=True)
        cx = x + w / 2
        pul = 1 + 0.05 * math.sin(t * 8)
        wifi_icon(c, cx, y + 520, 170 * pul, col='#ffffff', lw=30)
        text(c, 'ИНТЕРНЕТ', cx, y + 690, 68, col='#ffffff', stroke=None)
        text(c, 'ЖОҚ', cx, y + 780, 76, col='#ff4b4b', stroke=None)
        if t > t_msg:
            a = ease(seg(t, t_msg, t_msg + 0.3))
            rrect(c, x + 40, y + 880, w - 80, 120, 30); fill(c, '#ffffff', 0.14 * a)
            text(c, 'Хабарламалар: 0', cx, y + 958, 44, col='#ffffff', stroke=None, alpha=a)
    return f


def S_phone(c, t, sc):
    T = sc['dur']; tb = wt(sc, 'Бірақ'); td = wt(sc, 'Достар'); te = wt(sc, 'Ешкім')
    if tb <= t < td:
        z = keys(t, [(tb, (1.0, 540, 960)), (td, (1.06, 540, 900))])
        cam(c, *z)
        c.rectangle(-600, -800, W + 1200, H + 1600); fill(c, '#e3c9a0')
        big_phone(c, t, phone_screen_noinet(t, wt(sc, 'хабарлама')))
        return
    room(c, '#e9cfa6', '#b0825a', 1700)
    rrect(c, 680, 300, 300, 400, 10); fs(c, '#d9534a', 6)
    text(c, 'GAME', 830, 480, 52, col='#ffffff', stroke=None); text(c, 'OVER', 830, 550, 52, col='#ffe08a', stroke=None)
    if t < tb:
        z = keys(t, [(0, (1.0, 540, 1000)), (tb, (1.12, 540, 900))])
        cam(c, *z)
        ex = 'neutral' if t < tb - 1.2 else 'confused'
        toon(c, 540, 1950, 1.25, ex, rh=(40, -420), rbend=1, lh=(-180, -240), look=(0.2, 0.8), blink=blink_at(t, 4))
        phone_obj(c, 540 + 40 * 1.25 - 45, 1950 - 420 * 1.25 - 150, 90, 160, glow=0.6)
        return
    # calling
    z = keys(t, [(td, (1.05, 540, 1000)), (T, (1.18, 540, 900))])
    cam(c, *z, shake=kick(t, te, 10))
    scared = t > te
    toon(c, 540, 1950, 1.25, 'scared' if scared else 'neutral', rh=(150, -690), rbend=1, look=(-0.4, 0),
         lh=(-180, -240), sweat=scared, blink=blink_at(t, 5) and not scared)
    c.save(); c.translate(540 + 150 * 1.25, 1950 - 690 * 1.25); c.rotate(-0.3)
    rrect(c, -30, -90, 60, 140, 14); fs(c, '#16161a', 6); c.restore()
    # speech bubble
    c.identity_matrix()
    rrect(c, 140, 230, 800, 230, 50); fs(c, '#ffffff', 8)
    if not scared:
        text(c, 'Қоңырау...', 540, 330, 62, col=INK, stroke=None)
        n = int(t * 3) % 4
        text(c, '•' * n, 540, 410, 62, col='#4c7fd0', stroke=None)
    else:
        text(c, 'ЖАУАП ЖОҚ', 540, 375, 84, col='#d32020', stroke=None)


def street_scene(c, t, mood=0.0, ground=1150, lit=0.3):
    sky(c, mix('#6d6a7a', '#1a0814', mood), mix('#e39a5c', '#5a1820', mood), 200, 1150)
    for i, (x, h, w) in enumerate(NEAR[3:11]):
        top = ground - h - 220
        c.rectangle(x, top, w + 30, ground - top); fs(c, mix('#5c5468', '#1c1020', mood), 6)
        for wy in range(int(top) + 30, ground - 40, 60):
            for wx in range(int(x) + 25, int(x + w) - 10, 50):
                c.rectangle(wx, wy, 24, 30); fill(c, mix('#3c3548', '#f1c45a', lit * ((wx + wy) % 7 < 2)))
    for x in (260, 760):
        smoke(c, t, x, 900, 0.8, mix('#4a4450', '#2a1015', mood))
    c.rectangle(-600, ground, W + 1200, 120); fs(c, mix('#a09a94', '#3a3036', mood), 6)
    c.rectangle(-600, ground + 120, W + 1200, 900); fill(c, mix('#55525a', '#1d1a20', mood))
    for i in range(-2, 8):
        c.rectangle(i * 220 + 40, ground + 300, 120, 18); fill(c, '#e8e0c8', 0.8)


def window_overlay(c, x0=110, y0=250, x1=970, y1=1420, wall='#d8c09a', dark=0.0, curtains=0.0):
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    c.rectangle(-600, -800, W + 1200, H + 1600); c.rectangle(x0, y0, x1 - x0, y1 - y0)
    c.set_source_rgb(*mix(wall, '#07080f', dark)); c.fill()
    c.set_fill_rule(cairo.FILL_RULE_WINDING)
    window_frame(c, x0, y0, x1, y1, mix('#f5efe2', '#1a1c28', dark), cross=False)
    # curtains (curtains=0 closed .. 1 open)
    cw = lerp((x1 - x0) / 2 + 40, 150, curtains)
    for sg in (-1, 1):
        if sg == -1:
            xa, xb = x0 - 80, x0 - 80 + cw
        else:
            xa, xb = x1 + 80 - cw, x1 + 80
        c.rectangle(xa, y0 - 90, xb - xa, y1 - y0 + 200); fs(c, mix('#a8323a', '#3a0f14', dark), 7)
        for k in range(1, 5):
            xx = xa + (xb - xa) * k / 5
            c.move_to(xx, y0 - 80); c.line_to(xx, y1 + 100)
        c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(10); c.stroke()
    c.rectangle(x0 - 140, y0 - 110, x1 - x0 + 280, 34); fs(c, mix('#6b4a32', '#120c08', dark), 6)


def S_window(c, t, sc):
    T = sc['dur']; tr = wt(sc, 'көшеде') - 0.6; tz = wt(sc, 'артынан')
    z = keys(t, [(0, (1.0, 540, 960)), (tz, (1.08, 540, 900)), (T, (1.2, 500, 880))])
    cam(c, *z, shake=kick(t, wt(sc, 'айқай'), 10))
    street_scene(c, t, 0.15)
    # runners: depth sorted
    lanes = [(1240, .19), (1300, .21), (1360, .23), (1420, .25), (1270, .2), (1390, .24), (1330, .22)]
    figs = []
    if t > tr:
        for i, (y, s) in enumerate(lanes):
            x = -150 + (t - tr - i * 0.55) * (330 + 30 * (i % 3))
            if -200 < x < 1300:
                figs.append((y, 'r', x, s, i))
    if t > tz - 0.3:
        for i in range(6):
            y, s = lanes[(i * 2 + 1) % 7]
            x = -150 + (t - tz + 0.3 - i * 0.6) * (80 + 10 * (i % 3))
            if x > -200:
                figs.append((y + 5, 'z', x, s * 1.05, i))
    for y, k, x, s, i in sorted(figs):
        if k == 'r':
            runner(c, x, y, s, t, i)
        else:
            zombie(c, x, y, s, t, i, eyes='#ff5050')
    window_overlay(c, wall='#d8bf98', curtains=1.0)
    toon(c, 540, 2270, 1.1, back=True, glow=False)


def S_news(c, t, sc):
    T = sc['dur']; tend = wt(sc, 'шықпа', end=True); tu = wt(sc, 'Шұғыл')
    if t > tend:
        z = keys(t, [(tend, (1.6, 540, 1050)), (T, (1.9, 540, 1050))])
        cam(c, *z, shake=kick(t, tend, 16))
        c.rectangle(-600, -800, W + 1200, H + 1600); fill(c, '#1c2236')
        toon(c, 540, 1780, 1.0, 'shock', look=(0, -0.1), sweat=True)
        tint(c, '#3a7bd5', 0.18 + 0.08 * math.sin(t * 25))
        return
    z = keys(t, [(0, (1.0, 540, 960)), (tu, (1.06, 540, 900)), (tend, (1.16, 540, 820))])
    cam(c, *z, shake=kick(t, tu, 12))
    room(c, '#2c3145', '#1a1d29', 1400)
    g = cairo.RadialGradient(540, 700, 50, 540, 800, 900)
    g.add_color_stop_rgba(0, 0.4, 0.6, 1, 0.35); g.add_color_stop_rgba(1, 0.4, 0.6, 1, 0)
    c.set_source(g); c.paint()
    c.rectangle(380, 1080, 320, 340); fs(c, '#3b2c22', 7)
    rrect(c, 70, 380, 940, 700, 30); fs(c, '#111114', 10)
    x0, y0, x1, y1 = 110, 420, 970, 1040
    c.save(); c.rectangle(x0, y0, x1 - x0, y1 - y0); c.clip()
    sg = cairo.LinearGradient(0, y0, 0, y1); sg.add_color_stop_rgb(0, *C('#1f4f9a')); sg.add_color_stop_rgb(1, *C('#0f2550'))
    c.set_source(sg); c.paint()
    for i in range(8):
        c.rectangle(x0 + i * 120, y0, 60, y1 - y0); fill(c, '#ffffff', 0.04)
    # map inset with spreading infection
    rrect(c, 640, 460, 300, 260, 16); fs(c, '#d7e4ef', 5)
    c.save(); rrect(c, 640, 460, 300, 260, 16); c.clip()
    for i in range(6):
        c.move_to(640, 480 + i * 45); c.line_to(940, 470 + i * 50); c.set_source_rgb(0.6, 0.65, 0.7); c.set_line_width(5); c.stroke()
    rad = 30 + 220 * ease(seg(t, tu, T))
    ell(c, 790, 590, rad, rad * 0.85); fill(c, '#e02424', 0.55)
    c.restore()
    talk = 0.0
    for w in sc['words']:
        if w['s'] <= t <= w['e'] and t > wt(sc, 'Жаңалық'):
            talk = 0.5 + 0.5 * math.sin(t * 28)
    toon(c, 360, 1180, 0.62, 'scared' if t > tu else 'neutral', glow=False, talk=talk, look=(0.1, 0),
         pal=dict(top='#2d2f38', hoodie=False, hair='#3a2512', skin='#e8c9a0', tie='#c62828'),
         blink=blink_at(t, 9))
    # banner
    if t > tu - 0.1:
        fl = 1 if int(t * 3) % 2 == 0 else 0.75
        c.rectangle(x0, 860, x1 - x0, 90); fill(c, mix('#c51d1d', '#8f0f0f', 1 - fl))
        text(c, 'ШҰҒЫЛ ХАБАР', 540, 925, 60, col='#ffffff', stroke=None)
    c.rectangle(x0, 950, x1 - x0, 90); fill(c, '#f4c430')
    tick = 'ЗОМБИ ВИРУСЫ БҮКІЛ ҚАЛАҒА ТАРАЛДЫ!  •  ҮЙДЕН ШЫҚПАҢЫЗДАР!  •  '
    off = (t * 260) % 1900
    for k in range(3):
        text(c, tick, x1 - off + k * 1900, 1012, 46, col=INK, stroke=None, align='l')
    rrect(c, 130, 445, 250, 60, 10); fill(c, '#c51d1d')
    ell(c, 160, 475, 10, 10); fill(c, '#ffffff', 1 if int(t * 2) % 2 else 0.3)
    text(c, 'ТІКЕЛЕЙ', 270, 490, 36, col='#ffffff', stroke=None)
    # static
    if t < 0.5 or abs(t - tu) < 0.12:
        r = random.Random(int(t * FPS))
        for _ in range(500):
            c.rectangle(r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(4, 40), 4)
            v = r.random(); c.set_source_rgba(v, v, v, 0.9); c.fill()
    c.restore()
    toon(c, 540, 2250, 1.05, back=True, glow=False)
    tint(c, '#1a2a5a', 0.15)


def S_door(c, t, sc):
    T = sc['dur']; tl = wt(sc, 'құлып'); tlk = wt(sc, 'бекітті'); tw = wt(sc, 'Шкаф')
    room(c, '#c9b394', '#8a6a4a', 1600)
    # door
    dx0, dx1, dy0 = 690, 1000, 640
    c.rectangle(dx0 - 30, dy0 - 30, dx1 - dx0 + 60, 1600 - dy0 + 30); fs(c, '#efe6d6', 7)
    c.rectangle(dx0, dy0, dx1 - dx0, 1600 - dy0); fs(c, '#8a5434', 8)
    for yy in (700, 1110):
        rrect(c, dx0 + 40, yy, dx1 - dx0 - 80, 340, 12); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
    ell(c, dx0 + 45, 1120, 22, 22); fs(c, '#e2b93b', 5)
    locked = ease(seg(t, tlk, tlk + 0.15))
    c.rectangle(dx0 + 25, 1020, 40, 26); fs(c, '#b0b0b0', 4)
    c.rectangle(dx0 + 25 - 50 * locked, 1026, 40, 14); fs(c, '#d8d8d8', 4)
    if t < tw:
        z = keys(t, [(0, (1.0, 540, 960)), (tl, (1.05, 620, 960)), (tw, (1.22, 680, 900))])
        cam_shake = kick(t, tlk, 12)
        c.identity_matrix(); cam(c, *z, shake=cam_shake)
        room(c, '#c9b394', '#8a6a4a', 1600)
        c.rectangle(dx0 - 30, dy0 - 30, dx1 - dx0 + 60, 1600 - dy0 + 30); fs(c, '#efe6d6', 7)
        c.rectangle(dx0, dy0, dx1 - dx0, 1600 - dy0); fs(c, '#8a5434', 8)
        for yy in (700, 1110):
            rrect(c, dx0 + 40, yy, dx1 - dx0 - 80, 340, 12); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
        ell(c, dx0 + 45, 1120, 22, 22); fs(c, '#e2b93b', 5)
        c.rectangle(dx0 + 25, 1020, 40, 26); fs(c, '#b0b0b0', 4)
        c.rectangle(dx0 + 25 - 50 * locked, 1026, 40, 14); fs(c, '#d8d8d8', 4)
        x = lerp(80, 560, ease(seg(t, 0.2, tl)))
        running = 0.2 < t < tl
        reach = ease(seg(t, tl - 0.3, tl + 0.1))
        rh = (lerp(170, 175, reach), lerp(-240, -560, reach)) if not running else None
        a = math.sin(t * 12)
        if running:
            lh, rh = (-170 + a * 70, -300 - abs(a) * 80), (170 - a * 70, -300 - abs(a) * 80)
        else:
            lh = (-175, -240)
        toon(c, x, 1640, 0.95, 'scared', walk=(t * 12 if running else None), lean=(8 if running else 0),
             lh=lh, rh=rh, look=(1, 0), sweat=True, blink=False)
        if t > tlk:
            a2 = 1 - seg(t, tlk + 0.5, tlk + 0.9)
            text(c, 'ШЫРҚ!', dx0 + 120, 980, 64, col='#ffe066', alpha=a2)
        return
    # wardrobe push
    z = keys(t, [(tw, (1.0, 540, 960)), (T, (1.1, 620, 960))])
    k = ease(seg(t, tw + 0.2, T - 0.5))
    shake = (math.sin(t * 40) * 3 * (0 < k < 1), 0)
    c.identity_matrix(); cam(c, *z, shake=kick(t, T - 0.5, 16) if t > T - 0.5 else shake)
    room(c, '#c9b394', '#8a6a4a', 1600)
    c.rectangle(dx0 - 30, dy0 - 30, dx1 - dx0 + 60, 1600 - dy0 + 30); fs(c, '#efe6d6', 7)
    c.rectangle(dx0, dy0, dx1 - dx0, 1600 - dy0); fs(c, '#8a5434', 8)
    wx = lerp(160, 650, k)
    c.rectangle(wx, 560, 380, 1040); fs(c, '#6a4029', 9)
    c.rectangle(wx + 20, 600, 165, 960); fs(c, '#7d4d32', 6); c.rectangle(wx + 195, 600, 165, 960); fs(c, '#7d4d32', 6)
    for xx in (wx + 165, wx + 215):
        ell(c, xx, 1080, 9, 9); fs(c, '#e2b93b', 4)
    if 0 < k < 1:
        for i in range(3):
            c.move_to(wx - 30 - i * 40, 1560 + i * 10); c.line_to(wx - 90 - i * 40, 1560 + i * 10)
        c.set_source_rgba(*INK, 0.5); c.set_line_width(6); c.stroke()
    toon(c, wx - 120, 1640, 0.95, 'scared', lh=(100, -520), rh=(150, -470), lbend=-1, rbend=1, lean=12,
         walk=(t * 6 if 0 < k < 1 else None), sweat=True, look=(1, 0))


def corner_room(c, t, dark=0.75, door_shake=0.0, scratches=0.0, red=0.0):
    c.rectangle(-600, -800, 1140, 2400); fill(c, mix('#3a4466', '#0d1020', dark - 0.1))
    c.rectangle(540, -800, 1200, 2400); fill(c, mix('#4a5578', '#12152a', dark - 0.1))
    c.move_to(-600, 1650); c.line_to(540, 1400); c.line_to(1700, 1650); c.line_to(1700, 2800); c.line_to(-600, 2800)
    c.close_path(); fill(c, mix('#5a4a40', '#0c0a10', dark))
    c.move_to(540, -800); c.line_to(540, 1400); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    # moonlight patch
    c.move_to(80, 1620); c.line_to(380, 1560); c.line_to(470, 1760); c.line_to(140, 1840); c.close_path()
    fill(c, '#9fb7ff', 0.18)
    # door on right wall
    sx = math.sin(t * 50) * 6 * door_shake
    c.move_to(860 + sx, 520); c.line_to(1080 + sx, 470); c.line_to(1080 + sx, 1680); c.line_to(860 + sx, 1560); c.close_path()
    fs(c, mix('#6a4029', '#1a0f0a', dark - 0.2), 7)
    if red > 0:
        c.move_to(860, 1560); c.line_to(1080, 1680); c.line_to(1080, 1700); c.line_to(860, 1580); c.close_path()
        fill(c, '#ff3030', red * (0.5 + 0.5 * math.sin(t * 9)))
    if scratches > 0:
        c.set_source_rgba(0.85, 0.8, 0.7, 0.85); c.set_line_width(6)
        for i in range(int(scratches * 8)):
            xx = 900 + (i % 4) * 40; yy = 900 + (i // 4) * 160
            c.move_to(xx + sx, yy); c.line_to(xx + 30 + sx, yy + 120); c.stroke()


def S_hide(c, t, sc):
    T = sc['dur']; th = wt(sc, 'Тек'); tk = wt(sc, 'Кенет'); ts = wt(sc, 'тырна')
    z = keys(t, [(0, (1.0, 540, 1000)), (th, (1.1, 540, 1000)), (tk, (1.16, 560, 980)), (T, (1.32, 560, 950))])
    cam(c, *z, shake=kick(t, ts, 12))
    sc_ = ease(seg(t, ts, T))
    corner_room(c, t, door_shake=seg(t, tk, tk + 0.4) * (0.6 + 0.4 * math.sin(t * 7)), scratches=sc_,
                red=seg(t, tk, tk + 1))
    trem = math.sin(t * 55) * 3
    look = (1, 0) if t > tk else (math.sin(t * 0.8) * 0.4, 0.2)
    expr = 'shock' if t > ts else 'scared'
    toon(c, 500 + trem, 1480, 1.0, expr, sit='floor', lh=(-88, -405), rh=(88, -405), lbend=1, rbend=-1,
         look=look, blink=blink_at(t, 11) and t < tk, sweat=t > tk)
    c.identity_matrix()
    if t > th:
        beat = (t - th) % 0.85
        p = math.exp(-beat * 9) + 0.6 * math.exp(-max(0, beat - 0.2) * 9) * (beat > 0.2)
        vignette(c, 0.55 + 0.35 * p, (0.45, 0, 0.02))
    vignette(c, 0.5)


def chat_screen(t, sc, t1, t2, t_net):
    def f(c, x, y, w, h):
        c.rectangle(x, y, w, h); fill(c, '#0f1422')
        status_bar(c, x, y, w, t, alarm=t > t_net)
        c.rectangle(x, y + 100, w, 140); fill(c, '#1c2438')
        ell(c, x + 90, y + 170, 45, 45); fs(c, '#3a3f52', 4)
        text(c, '?', x + 90, y + 190, 54, col='#ffffff', stroke=None)
        text(c, 'Белгісіз нөмір', x + 160, y + 160, 40, col='#ffffff', stroke=None, align='l')
        text(c, '+7 ••• ••• •• ••', x + 160, y + 210, 30, col='#8a93ad', stroke=None, align='l', bold=False)
        if t > t_net and t < t1:
            a = 0.6 + 0.4 * math.sin(t * 12)
            rrect(c, x + 60, y + 300, w - 120, 90, 40); fill(c, '#c51d1d', a)
            text(c, 'ЖЕЛІ ЖОҚ', x + w / 2, y + 362, 44, col='#ffffff', stroke=None)
        if t < t1:
            n = int(t * 3) % 4
            if t > t1 - 2:
                rrect(c, x + 40, y + 450, 160, 80, 40); fill(c, '#2a3350')
                text(c, '•' * max(1, n), x + 120, y + 505, 50, col='#ffffff', stroke=None)
            return
        # bubble 1 typed by words
        msg1 = 'Біз сенің қайда екеніңді білеміз.'
        ws = [w for w in sc['words'] if w['s'] >= t1 - 0.05 and w['s'] < t2 - 0.05]
        shown = sum(1 for w in ws if t >= w['s'])
        part = ' '.join(msg1.split()[:max(1, shown)])
        lines = wrap(c, part, 50, w - 160)
        bh = 70 * len(lines) + 50
        rrect(c, x + 40, y + 300, w - 100, bh, 36); fill(c, '#2a3350')
        for i, ln in enumerate(lines):
            text(c, ln, x + 80, y + 370 + i * 70, 50, col='#ffffff', stroke=None, align='l')
        if t > t2:
            a = ease(seg(t, t2, t2 + 0.25))
            yy = y + 300 + bh + 40
            rrect(c, x + 40, yy, w - 100, 120, 36); fill(c, '#b3171b', a)
            text(c, 'Терезеге қара.', x + 80, yy + 78, 56, col='#ffffff', stroke=None, align='l', alpha=a)
    return f


def S_sms(c, t, sc):
    T = sc['dur']; tv = wt(sc, 'діріл'); tb = wt(sc, 'Белгісіз'); tn = wt(sc, 'Интернет')
    t1 = wt(sc, 'Біз'); t2 = wt(sc, 'Терезеге')
    buzz = (tv - 0.4 < t < tb + 0.2)
    if t < tb:
        z = keys(t, [(0, (1.15, 560, 980)), (tb, (1.3, 640, 1100))])
        cam(c, *z)
        corner_room(c, t, dark=0.8)
        bx = math.sin(t * 80) * 5 * buzz
        phone_obj(c, 780 + bx, 1620, 150, 80, screen='#cfe4ff' if t > tv - 0.4 else '#1b2540', glow=1.0 if buzz else 0)
        toon(c, 500, 1480, 1.0, 'shock' if t > tv else 'scared', sit='floor', lh=(-88, -405), rh=(88, -405),
             look=(1, 0.6) if t > tv - 0.2 else (0, 0.2), sweat=True)
        c.identity_matrix(); vignette(c, 0.7)
        return
    z = keys(t, [(tb, (1.0, 540, 960)), (t2, (1.08, 540, 900)), (T, (1.2, 540, 850))])
    cam(c, *z, shake=kick(t, t2, 14))
    c.rectangle(-600, -800, W + 1200, H + 1600); fill(c, '#0a0c16')

    def notif(c, x, y, w, h):
        c.rectangle(x, y, w, h); fill(c, '#16203a')
        status_bar(c, x, y, w, t, alarm=t > tn)
        text(c, '08:14', x + w / 2, y + 360, 150, col='#ffffff', stroke=None, bold=False)
        a = ease(seg(t, tb, tb + 0.3))
        rrect(c, x + 30, y + 470, w - 60, 200, 34); fill(c, '#ffffff', 0.9 * a)
        text(c, 'Белгісіз нөмір', x + 70, y + 545, 42, col=INK, stroke=None, align='l', alpha=a)
        text(c, 'Жаңа хабарлама (1)', x + 70, y + 615, 36, col='#444444', stroke=None, align='l', bold=False, alpha=a)
        if t > tn:
            a = 0.6 + 0.4 * math.sin(t * 12)
            rrect(c, x + 60, y + 730, w - 120, 90, 40); fill(c, '#c51d1d', a)
            text(c, 'ЖЕЛІ ЖОҚ', x + w / 2, y + 792, 44, col='#ffffff', stroke=None)
    big_phone(c, t, notif if t < t1 - 0.3 else chat_screen(t, sc, t1, t2, tn), shake=0.0)
    c.identity_matrix()
    if t > t2:
        tint(c, '#8f0000', 0.12 + 0.08 * math.sin(t * 6))
    vignette(c, 0.6)


def S_approach(c, t, sc):
    T = sc['dur']; tp = wt(sc, 'Перде'); tq = wt(sc, 'қарадың')
    z = keys(t, [(0, (1.0, 540, 1000)), (T, (1.25, 540, 900))])
    cam(c, *z)
    op = ease(seg(t, tp, tq + 0.4))
    c.rectangle(-600, -800, W + 1200, H + 1600); fill(c, '#0c0f1c')
    # outside view through window
    c.save(); c.rectangle(160, 300, 760, 1000); c.clip()
    sky(c, '#14040c', '#5a1018', 300, 1300)
    ell(c, 700, 470, 70, 70); fill(c, '#e0473a')
    city(c, t, 1300, red=0.9, lit=0.15)
    c.restore()
    window_overlay(c, 160, 300, 920, 1300, wall='#22283e', dark=0.6, curtains=op)
    c.rectangle(-600, 1700, W + 1200, 900); fill(c, '#100c12')
    k = ease(seg(t, 0, T - 0.5))
    y = lerp(2250, 1950, k); s = lerp(1.25, 0.95, k)
    reach = ease(seg(t, tp - 0.4, tp)) * (1 - ease(seg(t, tq, tq + 0.6)))
    toon(c, 540 + math.sin(t * 40) * 2, y, s, back=True, glow=False, walk=t * 3.2 if t < T - 0.7 else None,
         rh=(lerp(178, 260, reach), lerp(-238, -760, reach)), rbend=1)
    c.identity_matrix()
    beat = t % 0.62
    p = math.exp(-beat * 10) + 0.6 * math.exp(-max(0, beat - 0.18) * 10) * (beat > 0.18)
    vignette(c, 0.5 + 0.3 * p, (0.45, 0, 0.02)); vignette(c, 0.5)


def night_street(c, t, ground=1300, fog=0.0):
    sky(c, '#12040e', '#4a1020', 0, ground)
    ell(c, 820, 330, 80, 80); fs(c, '#e0473a', 5)
    city(c, t, ground - 50, red=0.9, lit=0.12)
    c.rectangle(-600, ground - 50, W + 1200, 2000); fill(c, '#1a1418')
    c.rectangle(-600, ground - 50, W + 1200, 70); fs(c, '#2a2228', 5)
    for i in range(-2, 8):
        c.rectangle(i * 240 + 30, ground + 260, 130, 20); fill(c, '#c9c0a8', 0.5)
    # street light
    c.rectangle(860, ground - 700, 22, 700); fs(c, '#2a2a30', 5)
    c.move_to(871, ground - 700); c.curve_to(871, ground - 760, 760, ground - 760, 740, ground - 720)
    c.set_source_rgb(*INK); c.set_line_width(14); c.stroke()
    g = cairo.RadialGradient(740, ground - 700, 10, 600, ground + 200, 700)
    g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.45); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
    c.move_to(740, ground - 700); c.line_to(250, ground + 500); c.line_to(1100, ground + 500); c.close_path()
    c.set_source(g); c.fill()
    ell(c, 740, ground - 705, 36, 18); fs(c, '#fff2b0', 5)


def S_twin(c, t, sc):
    T = sc['dur']
    t_ol = wt(sc, 'Ол'); ts0 = wt(sc, 'сол', 0); ts1 = wt(sc, 'сол', 1); ts2 = wt(sc, 'сол', 2)
    tb = wt(sc, 'Бұл'); tsn = wt(sc, 'сенсің')
    G = 1400; s = 0.3
    head = (540, G - 725 * s); eyes = (540, G - 735 * s); body = (540, G - 400 * s); hair = (540, G - 840 * s)
    ks = [(0, (1.0, 540, 960)), (t_ol, (1.0, 540, 960)), (ts0 - 0.4, (1.7, 540, 1150)),
          (ts0 + 0.05, (3.2, *hair)), (ts1 + 0.05, (4.6, *eyes)), (ts2 + 0.05, (2.6, *body)),
          (tb + 0.05, (3.4, *head)), (tsn + 0.05, (6.2, *eyes)), (T, (6.8, *eyes))]
    def fast(tt):
        # punch-in: 7-frame glides into each key
        for tk, v in ks[::-1]:
            pass
        return keys(tt, ks)
    z = fast(t)
    sh = (0, 0)
    for tk in (ts0, ts1, ts2):
        k = kick(t, tk, 10)
        sh = (sh[0] + k[0], sh[1] + k[1])
    k = kick(t, tsn, 22); sh = (sh[0] + k[0], sh[1] + k[1])
    cam(c, *z, shake=sh)
    night_street(c, t, G)
    toon(c, 540, G, s, 'stare', look=(0, 0), blink=False)
    c.identity_matrix()
    if t < ts0 - 0.5:
        window_overlay_screen(c, t)
    tint(c, '#5a0010', 0.12)
    if t > tsn:
        tint(c, '#ffffff', 0.7 * (1 - seg(t, tsn, tsn + 0.25)))
    vignette(c, 0.6)


def window_overlay_screen(c, t):
    window_overlay(c, 90, 200, 990, 1500, wall='#1b1f30', dark=0.6, curtains=1.0)


def S_wave(c, t, sc):
    T = sc['dur']; tsm = wt(sc, 'күлім'); tw = wt(sc, 'қол'); tz = wt(sc, 'жүздеген')
    G = 1700
    z = keys(t, [(0, (1.7, 540, 1050)), (tw, (1.55, 600, 1000)), (tz - 0.1, (1.5, 600, 1000)),
                 (tz + 1.6, (1.0, 540, 960)), (T, (1.06, 540, 940))])
    cam(c, *z)
    night_street(c, t, 1300)
    # horde
    r = random.Random(5)
    rows = [(1280, 0.22, 14), (1330, 0.27, 11), (1390, 0.33, 9), (1460, 0.4, 7)]
    for y, s, n in rows:
        for i in range(n):
            x = (i + 0.5) * W / n + r.uniform(-30, 30)
            if abs(x - 540) < 120 and s > 0.3:
                continue
            zombie(c, x, y + r.uniform(-10, 10), s, t + i, i + int(y), walking=False, still=True, eyes='#ff3030')
    fogg = cairo.LinearGradient(0, 1150, 0, 1600)
    fogg.add_color_stop_rgba(0, 0.3, 0.05, 0.1, 0); fogg.add_color_stop_rgba(0.6, 0.35, 0.08, 0.12, 0.35)
    fogg.add_color_stop_rgba(1, 0.3, 0.05, 0.1, 0)
    c.rectangle(-600, 1100, W + 1200, 600); c.set_source(fogg); c.fill()
    smile = t > tsm
    wv = ease(seg(t, tw - 0.2, tw + 0.3))
    rh = (lerp(178, 280, wv) + math.sin(t * 9) * 60 * wv, lerp(-238, -860, wv))
    toon(c, 540, G, 1.0, 'creepy' if smile else 'stare', look=(0, 0), rh=rh, rbend=-1, glow=True,
         glow_color=None)
    c.identity_matrix()
    tint(c, '#5a0010', 0.14)
    vignette(c, 0.65)


def S_ask(c, t, sc):
    T = sc['dur']; tq = wt(sc, 'Сен'); tc = wt(sc, 'Комментари'); tj = wt(sc, 'Жалғасы')
    z = keys(t, [(0, (1.5, 540, 820)), (tc, (1.35, 540, 880)), (T, (1.25, 540, 900))])
    cam(c, *z, shake=kick(t, 0.02, 14))
    sky(c, '#0a1230', '#26386c')
    ell(c, 820, 280, 90, 90); fs(c, '#e0473a', 6)
    city(c, t, 1000, red=0.4)
    # the twin waving far away in the skyline
    if t > tc:
        toon(c, 160, 1010, 0.16, 'creepy', rh=(280 + math.sin(t * 9) * 60, -860), glow=True)
    bench(c)
    toon(c, 540, 1575, 1.05, 'shock', sit=True, look=(-0.6, 0) if t > tc else (0, 0), blink=blink_at(t, 21),
         lh=(-200, -250), rh=(205, -250), sweat=True)
    pass
    c.identity_matrix()
    vignette(c, 0.5)
    a = ease(seg(t, tq, tq + 0.4))
    if a > 0:
        c.save(); c.translate(540, 300); sc_ = 0.7 + 0.3 * a; c.scale(sc_, sc_)
        rrect(c, -480, -170, 960, 360, 34); c.set_source_rgba(0.95, 0.73, 0.16, a); c.fill()
        for i, ln in enumerate(['СЕН ОНЫҢ КІМ', 'ЕКЕНІН БІЛГІҢ', 'КЕЛЕ МЕ?']):
            text(c, ln, 0, -70 + i * 100, 82, col=INK if i < 2 else '#b3171b', stroke=None, alpha=a)
        c.restore()
    a2 = ease(seg(t, tj, tj + 0.4))
    if a2 > 0:
        text(c, 'ЖАЛҒАСЫ БАР...', 540, 1700, 92, col='#ff4040', alpha=a2, sw=16)
    if t > T - 1.0:
        tint(c, '#000000', ease(seg(t, T - 1.0, T - 0.1)))


DRAW = dict(hook=S_hook, wake=S_wake, phone=S_phone, window=S_window, news=S_news, door=S_door, hide=S_hide,
            sms=S_sms, approach=S_approach, twin=S_twin, wave=S_wave, ask=S_ask)

# ----------------------------------------------------------------------------- captions
SKIP_CAPS = {'ask'}
CHUNKS = []
for sc in SCENES:
    if sc['key'] in SKIP_CAPS:
        continue
    ws = sc['words']
    cur = []
    for i, w in enumerate(ws):
        cur.append(w)
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        chars = sum(len(x['w']) + 1 for x in cur)
        if nxt is None or nxt['s'] - w['e'] > 0.22 or len(cur) >= 3 or chars + len(nxt['w']) > 20:
            CHUNKS.append(dict(s=sc['start'] + cur[0]['s'], e=sc['start'] + cur[-1]['e'],
                               words=[(x['w'].upper(), sc['start'] + x['s'], x.get('k', 'n')) for x in cur]))
            cur = []
for i, ch in enumerate(CHUNKS):
    nx = CHUNKS[i + 1]['s'] if i + 1 < len(CHUNKS) else ch['e'] + 0.5
    ch['until'] = min(nx, ch['e'] + 0.6)


def captions(c, T):
    for ch in CHUNKS:
        if ch['s'] - 0.03 <= T < ch['until']:
            size = 76
            font(c, size)
            sp = c.text_extents(' ')[4]
            widths = [c.text_extents(w[0])[4] for w in ch['words']]
            tot = sum(widths) + sp * (len(widths) - 1)
            if tot > 940:
                size = 76 * 940 / tot
                font(c, size)
                sp = c.text_extents(' ')[4]
                widths = [c.text_extents(w[0])[4] for w in ch['words']]
                tot = sum(widths) + sp * (len(widths) - 1)
            pop = 1 + 0.12 * (1 - ease(seg(T, ch['s'], ch['s'] + 0.12)))
            c.save(); c.translate(540, 1560); c.scale(pop, pop)
            x = -tot / 2
            for (w, ws, kd), ww in zip(ch['words'], widths):
                col = ('#ffd23f' if kd == 'n' else '#86ff5c') if T >= ws else ('#ffffff' if kd == 'n' else '#d8ffd0')
                text(c, w, x, 0, size, col=col, align='l', sw=17)
                x += ww + sp
            c.restore()
            return


# ----------------------------------------------------------------------------- frame
def frame(fi):
    T = fi / FPS
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    sc = SCENES[-1]
    for x in SCENES:
        if x['start'] <= T < x['start'] + x['dur']:
            sc = x; break
    t = T - sc['start']
    c.save()
    DRAW[sc['key']](c, t, sc)
    c.restore()
    c.identity_matrix()
    if sc['key'] not in SKIP_CAPS:
        captions(c, T)
    if t < 0.18 and sc is not SCENES[0]:
        tint(c, '#000000', 0.6 * (1 - t / 0.18))
    if T < 0.25:
        tint(c, '#000000', 1 - T / 0.25)
    s.flush()
    return bytes(s.get_data())


def stills(times, prefix):
    for tt in times:
        fi = int(tt * FPS)
        data = frame(fi)
        s = cairo.ImageSurface.create_for_data(bytearray(data), cairo.FORMAT_ARGB32, W, H)
        s.write_to_png(f'{prefix}{tt:06.2f}.png')


def main():
    if '--stills' in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')]
        os.makedirs(os.path.join(ROOT, 'out/stills'), exist_ok=True)
        with Pool(4) as p:
            p.starmap(stills, [([x], os.path.join(ROOT, 'out/stills/s_')) for x in ts])
        return
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out/video_noaudio.mp4')
    n = int(math.ceil(TOTAL * FPS))
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
                           '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    with Pool(4) as p:
        for i, data in enumerate(p.imap(frame, range(n), chunksize=8)):
            ff.stdin.write(data)
            if i % 300 == 0:
                print(f'{i}/{n}', flush=True)
    ff.stdin.close(); ff.wait()
    print('done', out)


if __name__ == '__main__':
    main()
