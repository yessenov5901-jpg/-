"""Part 2 of the zombie short. Run: PART=2 python3 render2.py [out.mp4] [--stills ...]"""
import os, sys, re, json, math, random
os.environ.setdefault('PART', '2')
import cairo
import render as R
from render import (cam, keys, kick, blink_at, sky, city, bench, room, window_overlay, corner_room, night_street,
                    zombie, vignette, tint, street_scene, W, H, FPS)
from toon import *
from timeline import SCENES, wt, ROOT

SCRIPT = {k: segs for k, segs in json.load(open(os.path.join(ROOT, 'script2.json')))}
GREEN = '#7dff4f'
TWIN_EYES = '#39ff14'


# ----------------------------------------------------------------------------- helpers
def spoken(sc, t, kind='t'):
    """Current sentence of `kind` speech, cut to the words already spoken."""
    text = ' '.join(tx for k, tx in SCRIPT[sc['key']] if k == kind)
    sents = [s.strip() for s in re.split(r'(?<=[.!?:])\s+', text) if s.strip()]
    ws = [w for w in sc['words'] if w['k'] == kind]
    n = sum(1 for w in ws if t >= w['s'] - 0.02)
    if n == 0:
        return '', 0
    acc = 0
    for i, s in enumerate(sents):
        cnt = len(s.split())
        if n <= acc + cnt or i == len(sents) - 1:
            k = min(cnt, n - acc)
            return ' '.join(s.split()[:k]), i
        acc += cnt
    return '', 0


def bubble(c, x, y, w, txt, size=54, kind='hero', tail=None, alpha=1.0):
    if not txt:
        return
    lines = wrap(c, txt, size, w - 80)
    h = len(lines) * size * 1.25 + 60
    bg, fg, ed = ('#ffffff', INK, INK) if kind == 'hero' else ('#122012', '#b9ff9c', GREEN)
    if tail:
        c.move_to(x + w * 0.35, y + h - 4); c.line_to(*tail); c.line_to(x + w * 0.55, y + h - 4); c.close_path()
        c.set_source_rgba(*C(bg), alpha); c.fill_preserve(); c.set_source_rgba(*C(ed), alpha); c.set_line_width(7); c.stroke()
    rrect(c, x, y, w, h, 40)
    c.set_source_rgba(*C(bg), alpha); c.fill_preserve(); c.set_source_rgba(*C(ed), alpha); c.set_line_width(7); c.stroke()
    if tail:
        c.move_to(x + w * 0.35 + 6, y + h - 4); c.line_to(x + w * 0.55 - 6, y + h - 4)
        c.set_source_rgba(*C(bg), alpha); c.set_line_width(10); c.stroke()
    for i, ln in enumerate(lines):
        text(c, ln, x + w / 2, y + 30 + size + i * size * 1.25, size, col=fg, stroke=None, alpha=alpha)


def crown(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-110, 0); c.line_to(-130, -120); c.line_to(-65, -60); c.line_to(0, -150); c.line_to(65, -60)
    c.line_to(130, -120); c.line_to(110, 0); c.close_path(); fs(c, '#f5c518', 8)
    for xx, col in ((-60, '#d32f2f'), (0, '#2e7dd7'), (60, '#d32f2f')):
        ell(c, xx, -30, 14, 14); fs(c, col, 4)
    c.restore()


def dog_photo(c, x, y, s=1.0, label=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-140, -170, 280, 300); fs(c, '#7a4b2a', 8)
    c.rectangle(-112, -142, 224, 244); fill(c, '#bfe3ff')
    c.rectangle(-112, 40, 224, 62); fill(c, '#7cc36a')
    for sg in (-1, 1):
        c.save(); c.translate(sg * 55, -55); c.rotate(sg * 0.35); ell(c, 0, 0, 24, 48); fs(c, '#6b3f1f', 5); c.restore()
    ell(c, 0, -20, 70, 62); fs(c, '#c98a4b', 6)
    ell(c, 0, 15, 40, 28); fs(c, '#f2d3a6', 5)
    for sg in (-1, 1):
        ell(c, sg * 26, -35, 9, 10); fill(c, INK)
    ell(c, 0, 2, 13, 9); fill(c, INK)
    c.move_to(0, 12); c.line_to(0, 26); c.set_source_rgb(*INK); c.set_line_width(4); c.stroke()
    if label > 0:
        rrect(c, -110, 150, 220, 70, 14); c.set_source_rgba(0.95, 0.73, 0.16, label); c.fill()
        text(c, 'БАРЫС', 0, 202, 46, col=INK, stroke=None, alpha=label)
    c.restore()


DX0, DX1, DY0, FLOOR = 690, 1000, 640, 1600


def hall(c, t, wx=650, open_k=0.0, shake=(0, 0), under=0.0, twin=None, photo_label=0.0, dark=0.35):
    room(c, '#c9b394', '#8a6a4a', FLOOR, dark=dark)
    dog_photo(c, 230, 520, 0.8, photo_label)
    c.rectangle(DX0 - 30, DY0 - 30, DX1 - DX0 + 60, FLOOR - DY0 + 30); fs(c, mix('#efe6d6', '#0b0e1c', dark), 7)
    if open_k > 0:
        g = cairo.LinearGradient(0, DY0, 0, FLOOR)
        g.add_color_stop_rgb(0, *C('#2a0508')); g.add_color_stop_rgb(1, *C('#7a1018'))
        c.rectangle(DX0, DY0, DX1 - DX0, FLOOR - DY0); c.set_source(g); c.fill()
        if twin:
            twin(c)
        lw = (DX1 - DX0) * (1 - 0.82 * open_k)
        c.move_to(DX1 - lw, DY0 - 30 * open_k); c.line_to(DX1, DY0); c.line_to(DX1, FLOOR); c.line_to(DX1 - lw, FLOOR + 30 * open_k)
        c.close_path(); fs(c, mix('#8a5434', '#0b0e1c', dark), 8)
    else:
        c.save(); c.translate(*shake)
        c.rectangle(DX0, DY0, DX1 - DX0, FLOOR - DY0); fs(c, mix('#8a5434', '#0b0e1c', dark), 8)
        for yy in (700, 1110):
            rrect(c, DX0 + 40, yy, DX1 - DX0 - 80, 340, 12); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
        c.restore()
    if under > 0:
        c.rectangle(DX0, FLOOR - 8, DX1 - DX0, 14); fill(c, GREEN, under * (0.6 + 0.4 * math.sin(t * 7)))
        g = cairo.RadialGradient(845, FLOOR, 10, 845, FLOOR, 400)
        g.add_color_stop_rgba(0, 0.4, 1, 0.3, 0.3 * under); g.add_color_stop_rgba(1, 0.4, 1, 0.3, 0)
        c.set_source(g); c.rectangle(400, FLOOR - 300, 900, 600); c.fill()
    if wx is not None:
        c.save(); c.translate(*shake)
        c.rectangle(wx, 560, 380, 1040); fs(c, mix('#6a4029', '#0b0e1c', dark), 9)
        c.rectangle(wx + 20, 600, 165, 960); fs(c, mix('#7d4d32', '#0b0e1c', dark), 6)
        c.rectangle(wx + 195, 600, 165, 960); fs(c, mix('#7d4d32', '#0b0e1c', dark), 6)
        for xx in (wx + 165, wx + 215):
            ell(c, xx, 1080, 9, 9); fs(c, '#e2b93b', 4)
        c.restore()


def twin_toon(c, x, y, s, expr='stare', **kw):
    toon(c, x, y, s, expr, eyes_glow=TWIN_EYES, blink=False, **kw)
    # eye glow
    for sg in (-1, 1):
        ex, ey = x + sg * 64 * s, y - 737 * s
        g = cairo.RadialGradient(ex, ey, 2, ex, ey, 60 * s)
        g.add_color_stop_rgba(0, 0.3, 1, 0.2, 0.55); g.add_color_stop_rgba(1, 0.3, 1, 0.2, 0)
        c.set_source(g); c.arc(ex, ey, 60 * s, 0, 7); c.fill()


def heartbeat_vig(c, t, period=0.8, a=0.35):
    beat = t % period
    p = math.exp(-beat * 9) + 0.6 * math.exp(-max(0, beat - 0.2) * 9) * (beat > 0.2)
    vignette(c, 0.5 + a * p, (0.45, 0, 0.02))


# ----------------------------------------------------------------------------- scenes
def S_recap(c, t, sc):
    T = sc['dur']; to = wt(sc, 'Ол'); ta = wt(sc, 'Ал')
    z = keys(t, [(0, (1.0, 540, 960)), (ta, (1.1, 540, 930)), (T, (1.3, 540, 880))])
    cam(c, *z, shake=kick(t, ta, 14))
    sky(c, '#14061a', '#4a1a30')
    ell(c, 820, 280, 90, 90); fs(c, '#e0473a', 6)
    city(c, t, 1000, red=0.5)
    if t > to - 0.3:
        twin_toon(c, 170, 1010, 0.17, 'creepy', rh=(280 + math.sin(t * 9) * 60, -860))
    bench(c)
    toon(c, 540, 1575, 1.05, 'shock', sit=True, look=(-0.6, 0) if t > to else (0, 0), blink=blink_at(t, 31),
         lh=(-200, -250), rh=(205, -250), sweat=t > to)
    c.identity_matrix()
    a = ease(seg(t, 0.15, 0.55)) * (1 - ease(seg(t, T - 0.6, T - 0.2)))
    if a > 0:
        c.save(); c.translate(540, 250); s = 0.6 + 0.4 * a; c.scale(s, s)
        rrect(c, -400, -125, 800, 250, 30); c.set_source_rgba(0.95, 0.73, 0.16, a); c.fill()
        text(c, '2-БӨЛІМ', 0, -15, 96, col='#b3171b', stroke=None, alpha=a)
        text(c, 'ЕГІЗ', 0, 85, 80, col=INK, stroke=None, alpha=a)
        c.restore()
    vignette(c, 0.45)


def S_retreat(c, t, sc):
    T = sc['dur']; tj = wt(sc, 'жауып'); th = wt(sc, 'Жүрегің'); tb = wt(sc, 'Бұл')
    z = keys(t, [(0, (1.0, 540, 960)), (T, (1.12, 540, 900))])
    cam(c, *z)
    op = 1 - ease(seg(t, tj - 0.5, tj + 0.4))
    c.rectangle(-600, -800, W + 1200, H + 1600); fill(c, '#0c0f1c')
    c.save(); c.rectangle(160, 300, 760, 1000); c.clip()
    sky(c, '#14040c', '#5a1018', 300, 1300); ell(c, 700, 470, 70, 70); fill(c, '#e0473a')
    city(c, t, 1300, red=0.9, lit=0.15)
    c.restore()
    window_overlay(c, 160, 300, 920, 1300, wall='#22283e', dark=0.6, curtains=op)
    c.rectangle(-600, 1700, W + 1200, 900); fill(c, '#100c12')
    k = ease(seg(t, tj, T - 0.3))
    y = lerp(1780, 2100, k); s = lerp(0.85, 1.15, k)
    ex = 'confused' if t > tb + 0.3 else 'scared'
    toon(c, 540 + math.sin(t * 45) * 3, y, s, ex, walk=t * 3 if 0 < k < 1 else None, look=(0, 0),
         lh=(-175, -240), rh=(175, -240), sweat=True, blink=blink_at(t, 32))
    c.identity_matrix()
    if t > tb + 0.3:
        a = ease(seg(t, tb + 0.3, tb + 0.7))
        for i, (bx, by, r) in enumerate(((330, 560, 26), (290, 470, 38))):
            ell(c, bx, by, r, r); c.set_source_rgba(1, 1, 1, a); c.fill()
        bubble(c, 90, 180, 520, 'Бұл түс қой...', 58, alpha=a)
    if t > th:
        heartbeat_vig(c, t - th)
    vignette(c, 0.5)


def S_knock(c, t, sc):
    T = sc['dur']; tk = [wt(sc, 'Тық', i) for i in range(3)]; tt = wt(sc, 'таныс'); to = wt(sc, 'өз')
    sh = (0, 0)
    for x in tk:
        k = kick(t, x, 16); sh = (sh[0] + k[0], sh[1] + k[1])
    z = keys(t, [(0, (1.0, 540, 960)), (tk[2], (1.06, 600, 960)), (to, (1.12, 450, 930)), (T, (1.35, 330, 880))])
    cam(c, *z)
    dsh = (0, 0)
    for x in tk:
        k = kick(t, x, 10); dsh = (dsh[0] + k[0], dsh[1] + k[1])
    hall(c, t, 650, shake=dsh)
    expr = 'shock' if t > to else 'scared'
    toon(c, 300, 1640, 0.95, expr, look=(1, 0) if t > tk[0] else (0, 0), sweat=True, lh=(-175, -240), rh=(175, -240),
         blink=blink_at(t, 33) and t < tk[0])
    for i, x in enumerate(tk):
        a = 1 - seg(t, x + 0.4, x + 0.8)
        if t > x and a > 0:
            p = 1 + 0.4 * (1 - ease(seg(t, x, x + 0.12)))
            c.save(); c.translate(840 + (i - 1) * 60, 500 + i * 70); c.scale(p, p); c.rotate((i - 1) * 0.15)
            text(c, 'ТЫҚ!', 0, 0, 90, col='#ffe066', alpha=a, sw=18); c.restore()
    c.identity_matrix()
    vignette(c, 0.45)


def S_voice(c, t, sc):
    T = sc['dur']
    z = keys(t, [(0, (1.15, 650, 980)), (T, (1.3, 640, 940))])
    cam(c, *z)
    hall(c, t, 650, under=1.0)
    toon(c, 300, 1640, 0.95, 'scared', look=(1, 0), sweat=True, lh=(-120, -480), rh=(120, -480),
         blink=blink_at(t, 34))
    c.identity_matrix()
    s, _ = spoken(sc, t)
    bubble(c, 300, 240, 720, s, 58, kind='twin', tail=(840, 760))
    vignette(c, 0.5)


def S_future(c, t, sc):
    T = sc['dur']; tz = wt(sc, 'зомби'); tb = wt(sc, 'Бірақ'); tp = wt(sc, 'патша')
    z = keys(t, [(0, (1.0, 540, 1150)), (tz, (1.15, 600, 1150)), (tb, (1.5, 560, 1100)), (tp - 0.3, (1.5, 560, 1100)),
                 (tp + 0.8, (1.05, 540, 1100)), (T, (1.1, 540, 1080))])
    cam(c, *z, shake=kick(t, tz + 0.5, 18))
    street_scene(c, t, 0.35, ground=1150, lit=0.1)
    G = 1500; s = 0.6
    if t < tz:
        x = lerp(160, 520, ease(seg(t, 0, tz)))
        toon(c, x, G, s, 'neutral', walk=t * 7, look=(0.6, 0), lh=(-175, -240), rh=(175, -240))
        zombie(c, 1150 - (t * 20), G + 20, s * 0.95, t, 1, dir=-1)
    elif t < tb:
        u = seg(t, tz, tz + 0.5)
        zx = lerp(950, 650, ease(u))
        toon(c, 520, G, s, 'shock', look=(1, 0), lh=(-180, -560), rh=(180, -560), lbend=-1, rbend=1, sweat=True)
        zombie(c, zx, G + 20, s * 0.95, t, 1, dir=-1)
        if t > tz + 0.5:
            c.identity_matrix()
            a = 1 - seg(t, tz + 0.5, tz + 1.4)
            text(c, 'ҚАРШ!', 540, 600, 120, col='#ff4040', alpha=a, sw=20)
            tint(c, '#ff0000', 0.35 * a)
            return frame_overlay(c, t)
    else:
        green = ease(seg(t, tb, tb + 2.0))
        skin = mix(HERO['skin'], '#8db36b', green)
        king = t > tp
        if king:
            r = random.Random(4)
            for i in range(8):
                ang = i / 8 * math.pi * 2
                zx = 540 + math.cos(ang) * 380; zy = G + 40 + math.sin(ang) * 60
                if math.sin(ang) < 0:
                    zombie(c, zx, zy - 50, s * 0.8, t, i, walking=False, still=True, eyes='#ff3030')
        toon(c, 540, G, s, 'creepy' if king else 'stare', eyes_glow='#ff3030', skin=skin, blink=False,
             lh=(-260, -700) if king else (-175, -240), rh=(260, -700) if king else (175, -240))
        if king:
            k = ease(seg(t, tp, tp + 0.4))
            crown(c, 540, G - s * 900 - (1 - k) * 200, s * 0.9)
            for i in range(8):
                ang = i / 8 * math.pi * 2
                zx = 540 + math.cos(ang) * 380; zy = G + 40 + math.sin(ang) * 60
                if math.sin(ang) >= 0:
                    toon(c, zx, zy + 60, s * 0.85, 'zombie', zombie=True, pal=R.ZPAL[i % 4], lean=28 * (1 if zx < 540 else -1),
                         lh=(-120, -330), rh=(120, -330), eyes_glow='#ff3030', look=(0, 0.8))
    c.identity_matrix()
    frame_overlay(c, t)


def frame_overlay(c, t):
    tint(c, '#3a5a20', 0.22)
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    c.rectangle(0, 0, W, H); rrect(c, 50, 150, W - 100, H - 300, 60)
    c.set_source_rgba(0.02, 0.03, 0.02, 0.92); c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
    rrect(c, 50, 150, W - 100, H - 300, 60); c.set_source_rgb(*C(GREEN)); c.set_line_width(6); c.stroke()
    text(c, 'ЕРТЕҢ...', 540, 115, 64, col=GREEN, stroke=None)
    r = random.Random(int(t * FPS))
    for _ in range(14):
        c.rectangle(r.uniform(50, W - 50), r.uniform(150, H - 150), r.uniform(2, 5), r.uniform(30, 200))
        c.set_source_rgba(1, 1, 1, 0.08); c.fill()


def syringe(c, x, y, s, a):
    c.save(); c.translate(x, y); c.rotate(-0.6); c.scale(s, s)
    rrect(c, -90, -28, 180, 56, 10); c.set_source_rgba(0.85, 0.95, 1, a); c.fill_preserve()
    c.set_source_rgba(*INK, a); c.set_line_width(7); c.stroke()
    c.rectangle(-80, -18, 110, 36); c.set_source_rgba(0.3, 1, 0.3, a); c.fill()
    c.rectangle(90, -6, 80, 12); c.set_source_rgba(0.7, 0.7, 0.75, a); c.fill()
    c.rectangle(-130, -40, 40, 80); c.set_source_rgba(0.4, 0.4, 0.45, a); c.fill()
    c.restore()


def S_offer(c, t, sc):
    T = sc['dur']; tv = wt(sc, 'вакцина'); ta = wt(sc, 'Есікті')
    z = keys(t, [(0, (1.2, 640, 980)), (ta, (1.3, 640, 960)), (T, (1.2, 500, 960))])
    cam(c, *z)
    hall(c, t, 650, under=1.0)
    toon(c, 300, 1640, 0.95, 'scared' if t < ta else 'confused', look=(1, 0), sweat=True,
         lh=(-175, -240), rh=(220, -560) if t > ta + 0.5 else (175, -240), blink=blink_at(t, 35))
    c.identity_matrix()
    s, _ = spoken(sc, t)
    bubble(c, 300, 240, 720, s, 58, kind='twin', tail=(840, 760))
    if t > tv:
        syringe(c, 800, 1180, 1.2, ease(seg(t, tv, tv + 0.3)))
    vignette(c, 0.5)


def thought(c, x, y, w, h, t, fn):
    for bx, by, r in ((x + w * 0.75, y + h + 70, 22), (x + w * 0.85, y + h + 130, 14)):
        ell(c, bx, by, r, r); fs(c, '#ffffff', 6)
    for i in range(10):
        a = i / 10 * math.pi * 2
        ell(c, x + w / 2 + math.cos(a) * w * 0.47, y + h / 2 + math.sin(a) * h * 0.45, 80, 80); fs(c, '#ffffff', 6)
    ell(c, x + w / 2, y + h / 2, w * 0.5, h * 0.48); fill(c, '#ffffff')
    c.save(); ell(c, x + w / 2, y + h / 2, w * 0.46, h * 0.44); c.clip()
    c.rectangle(x, y, w, h); fill(c, '#3a0a14')
    fn(c)
    c.restore()


def S_doubt(c, t, sc):
    T = sc['dur']; tk = wt(sc, 'күлімсір'); tz = wt(sc, 'бағын')
    z = keys(t, [(0, (1.0, 540, 960)), (T, (1.15, 540, 1000))])
    cam(c, *z)
    hall(c, t, 650, under=0.6)
    toon(c, 540, 1900, 1.25, 'confused', look=(-0.5, -0.6), rh=(60, -620), rbend=1, lh=(-175, -240),
         blink=blink_at(t, 36))
    c.identity_matrix()
    for i in range(3):
        ph = (t * 0.5 + i / 3) % 1
        text(c, '?', 820 + i * 60, 1050 - ph * 300, 90 + 30 * ph, col='#ffd23f', alpha=1 - ph)
    a = ease(seg(t, tk - 0.2, tk + 0.2))
    if a > 0.02:

        def inner(c):
            if t < tz - 0.1:
                twin_toon(c, 340, 640, 0.55, 'creepy')
            else:
                night_street(c, t, 520)
                for i in range(5):
                    toon(c, 120 + i * 110, 600, 0.22, 'zombie', zombie=True, pal=R.ZPAL[i % 4], lean=25,
                         lh=(-120, -330), rh=(120, -330), eyes_glow='#ff3030', look=(0, 0.8))
                twin_toon(c, 340, 560, 0.3, 'creepy', rh=(260, -860))
        c.save(); c.translate(540, 450); c.scale(a, a); c.translate(-540, -450)
        thought(c, 140, 140, 520, 440, t, inner)
        c.restore()
    vignette(c, 0.5)


def S_test(c, t, sc):
    T = sc['dur']; tb = wt(sc, 'Бала'); ti = wt(sc, 'итім'); tu = wt(sc, 'Ұзақ')
    z = keys(t, [(0, (1.0, 540, 960)), (ti, (1.0, 540, 960)), (ti + 0.5, (1.45, 330, 760)), (tu - 0.2, (1.45, 330, 760)),
                 (tu + 0.4, (1.2, 760, 1000)), (T, (1.35, 800, 1000))])
    cam(c, *z)
    hall(c, t, 650, under=0.5)
    sh = t > tb and t < tu
    toon(c, 330, 1640, 0.95, 'shock' if sh else 'scared', look=(1, -0.2), lh=(-60, -620), rh=(70, -610),
         lbend=1, rbend=-1, talk=0.0, blink=False)
    c.identity_matrix()
    if t > tb - 0.1 and t < tu + 0.6:
        a = 1 - seg(t, tu + 0.3, tu + 0.6)
        bubble(c, 60, 150, 720, 'Бала кезімде итімнің аты кім еді?', 58, tail=(330, 820), alpha=a)
    if t > tu + 0.2:
        n = 1 + int((t - tu) * 2) % 3
        bubble(c, 420, 300, 600, '.' * n, 90, kind='twin', tail=(840, 760))
    vignette(c, 0.5)


def S_answer(c, t, sc):
    T = sc['dur']; td = wt(sc, 'Дұрыс')
    z = keys(t, [(0, (1.25, 760, 1000)), (td - 0.3, (1.3, 760, 1000)), (td + 0.3, (1.55, 260, 650)), (T, (1.65, 250, 640))])
    cam(c, *z, shake=kick(t, 0.4, 12))
    hall(c, t, 650, under=0.8, photo_label=ease(seg(t, td, td + 0.3)))
    toon(c, 330, 1640, 0.95, 'shock', look=(-0.6, -0.8) if t > td else (1, 0), sweat=True)
    c.identity_matrix()
    if t < td + 0.2:
        bubble(c, 380, 260, 600, 'Барыс.', 110, kind='twin', tail=(840, 760), alpha=1 - seg(t, td - 0.1, td + 0.2))
    vignette(c, 0.5)


def S_open(c, t, sc):
    T = sc['dur']; ts = wt(sc, 'шкаф'); te = wt(sc, 'есікті'); tal = wt(sc, 'Алдың'); tj = wt(sc, 'жасыл')
    wk = ease(seg(t, ts, te))
    ok = ease(seg(t, te + 0.3, tal + 0.3))
    eyes = (845, 1600 - 737 * 0.8)
    z = keys(t, [(0, (1.0, 540, 960)), (te + 0.3, (1.0, 560, 960)), (tal + 0.3, (1.25, 760, 1100)),
                 (tj - 0.3, (1.35, 800, 1080)), (tj + 0.25, (3.6, *eyes)), (T, (4.0, *eyes))])
    cam(c, *z, shake=kick(t, tj, 14))
    wx = lerp(650, 120, wk)
    tw = lambda c: twin_toon(c, 845, 1600, 0.8, 'stare' if t < tj else 'creepy')
    hall(c, t, wx, open_k=ok, twin=tw, under=0.0 if ok > 0 else 0.7)
    if t < te + 0.3:
        hx_ = wx + 380 + 120
        toon(c, hx_, 1640, 0.95, 'scared', flip=-1, lh=(100, -520), rh=(150, -470), lbend=-1, rbend=1, lean=12,
             walk=(t * 6 if 0 < wk < 1 else None), sweat=True, look=(1, 0))
    else:
        toon(c, 470, 1660, 0.98, 'shock' if t > tal else 'scared', look=(1, 0), sweat=True,
             rh=(230, -560) if t < tal else (175, -240))
    c.identity_matrix()
    if t > tj:
        tint(c, '#0a3a05', 0.18)
    vignette(c, 0.5)


def S_twist(c, t, sc):
    T = sc['dur']; tk = wt(sc, 'Кешір'); tor = wt(sc, 'орныңды')
    green = ease(seg(t, tk, T - 0.8))
    z = keys(t, [(0, (1.0, 540, 1000)), (tk, (1.15, 540, 1000)), (tor - 0.4, (1.35, 640, 950)),
                 (tor + 0.3, (2.2, 760, 1040)), (T, (2.5, 760, 1040))])
    cam(c, *z, shake=kick(t, 0.6, 14))
    c.rectangle(-600, -800, W + 1200, H + 1600); fill(c, '#1a0a10')
    g = cairo.RadialGradient(540, 900, 50, 540, 900, 1100)
    g.add_color_stop_rgba(0, 0.6, 0.05, 0.1, 0.55); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.paint()
    c.rectangle(-600, 1700, W + 1200, 900); fill(c, '#0e0709')
    s = 0.9
    talking = any(w['s'] <= t <= w['e'] and w['k'] == 't' for w in sc['words'])
    twin_toon(c, 300, 1720, s, 'creepy', look=(1, 0), rh=(250, -450), rbend=1)
    skin = mix(HERO['skin'], '#8db36b', green)
    eg = TWIN_EYES if t > tor + 0.2 else None
    toon(c, 780, 1720, s, 'shock' if t > tk else 'scared', look=(-1, 0), lh=(-260, -455), lbend=-1, skin=skin,
         sweat=True, eyes_glow=eg, blink=False)
    # grip
    ell(c, 532, 1316, 40, 36); fs(c, HERO['skin'], 7)
    c.identity_matrix()
    tint(c, '#0a3a05', 0.1 + 0.2 * green)
    vignette(c, 0.6)


def bedroom(c, t, door=0.0):
    room(c, '#f1d9b0', '#b98a5b', 1560)
    c.rectangle(110, 300, 450, 560); fill(c, '#8cc8f2')
    ell(c, 420, 420, 70, 70); fs(c, '#ffd54a', 6)
    for k in range(2):
        cx = 120 + ((t * 25 + k * 260) % 560)
        for dx, r in ((0, 40), (40, 52), (85, 38)):
            ell(c, cx + dx - 60, 700 + k * 60, r, r * 0.8); fill(c, '#ffffff')
    R.window_frame(c, 110, 300, 560, 860)
    rrect(c, 700, 330, 260, 340, 10); fs(c, '#d9534a', 6)
    text(c, 'GAME', 830, 470, 52, col='#ffffff', stroke=None); text(c, 'OVER', 830, 540, 52, col='#ffe08a', stroke=None)
    c.rectangle(860, 1180, 220, 380); fs(c, '#8a5a3a', 7)
    rrect(c, 880, 1060, 170, 110, 20); fs(c, '#2b2b2b', 6)
    text(c, '08:00', 965, 1135, 46, col='#ff4b4b', stroke=None)
    if door > 0:
        g = cairo.LinearGradient(1080, 0, 700, 0)
        g.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.5 * door); g.add_color_stop_rgba(1, 1, 0.95, 0.8, 0)
        c.move_to(1080, 300); c.line_to(1080, 1600); c.line_to(500, 1900); c.line_to(700, 1100); c.close_path()
        c.set_source(g); c.fill()
    rrect(c, 140, 930, 800, 520, 40); fs(c, '#6f4a33', 8)
    ell(c, 540, 1040, 250, 80); fs(c, '#ffffff', 7)


def S_final(c, t, sc):
    T = sc['dur']; tm = wt(sc, 'Таңертең'); tb = wt(sc, 'Бірақ'); tk = wt(sc, 'көшірме'); tc = wt(sc, 'Комментари')
    tj = wt(sc, 'Жалғасы')
    if t < tm:
        z = keys(t, [(0, (1.3, 640, 950)), (tm, (1.4, 640, 950))])
        cam(c, *z)
        fl = t < 0.7 or (1.0 < t < 1.15) or (1.4 < t < 1.5)
        if fl:
            c.rectangle(-600, -800, W + 1200, H + 1600); fill(c, '#1a0a10')
            twin_toon(c, 300, 1720, 0.9, 'creepy', look=(1, 0), rh=(250, -450), rbend=1)
            toon(c, 780, 1720, 0.9, 'shock', look=(-1, 0), lh=(-260, -455), lbend=-1, skin='#8db36b', eyes_glow=TWIN_EYES)
            c.identity_matrix(); tint(c, '#000000', 0.3)
        else:
            c.identity_matrix(); tint(c, '#000000', 1.0)
            if t > 1.5:
                for sg in (-1, 1):
                    for xx in (420, 660):
                        ell(c, xx + sg * 30, 900, 10, 10); fill(c, TWIN_EYES, 0.7 * (1 - seg(t, 2.2, 2.8)))
        return
    sm = t > tk + 0.3
    z = keys(t, [(tm, (1.0, 540, 960)), (tb, (1.1, 540, 900)), (tk + 0.2, (2.0, 540, 830)), (T, (2.2, 540, 830))])
    cam(c, *z, shake=kick(t, tk + 0.3, 14))
    bedroom(c, t, door=ease(seg(t, tm + 0.3, tm + 1.2)))
    toon(c, 540, 1560, 1.0, 'creepy' if sm else 'sleep', legs=False, lh=(-185, -250), rh=(185, -250),
         eyes_glow=TWIN_EYES if sm else None, blink=False)
    if sm:
        for sg in (-1, 1):
            ex, ey = 540 + sg * 64, 1560 - 737
            g = cairo.RadialGradient(ex, ey, 2, ex, ey, 60)
            g.add_color_stop_rgba(0, 0.3, 1, 0.2, 0.55); g.add_color_stop_rgba(1, 0.3, 1, 0.2, 0)
            c.set_source(g); c.arc(ex, ey, 60, 0, 7); c.fill()
    rrect(c, 100, 1270, 880, 330, 50); fs(c, '#4c7fd0', 9)
    c.identity_matrix()
    if sm:
        tint(c, '#0a3a05', 0.15)
    a = ease(seg(t, tc - 0.2, tc + 0.3))
    if a > 0:
        c.save(); c.translate(540, 260); s = 0.7 + 0.3 * a; c.scale(s, s)
        rrect(c, -470, -120, 940, 240, 34); c.set_source_rgba(0.95, 0.73, 0.16, a); c.fill()
        text(c, 'ҚАЙСЫСЫ', 0, -20, 86, col=INK, stroke=None, alpha=a)
        text(c, 'ШЫН СЕН?', 0, 80, 86, col='#b3171b', stroke=None, alpha=a)
        c.restore()
    a2 = ease(seg(t, tj, tj + 0.4))
    if a2 > 0:
        text(c, 'ЖАЛҒАСЫ БАР...', 540, 1760, 92, col='#ff4040', alpha=a2, sw=16)
    vignette(c, 0.4)
    if t > T - 1.0:
        tint(c, '#000000', ease(seg(t, T - 1.0, T - 0.1)))


R.DRAW.clear()
R.DRAW.update(recap=S_recap, retreat=S_retreat, knock=S_knock, voice=S_voice, future=S_future, offer=S_offer,
              doubt=S_doubt, test=S_test, answer=S_answer, open=S_open, twist=S_twist, final=S_final)
R.SKIP_CAPS.clear()
from timeline import gt
_cut = gt('final', 'Комментари') - 0.05
R.CHUNKS[:] = [ch for ch in R.CHUNKS if ch['s'] < _cut]
for ch in R.CHUNKS:
    ch['until'] = min(ch['until'], _cut) if ch['s'] < _cut <= ch['until'] else ch['until']

if __name__ == '__main__':
    if '--stills' not in sys.argv and len(sys.argv) < 2:
        sys.argv.append(os.path.join(ROOT, 'out/video2_noaudio.mp4'))
    R.main()
