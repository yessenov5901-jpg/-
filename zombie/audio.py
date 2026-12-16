"""Synthesized score + SFX, mixed under the Kazakh voice. Writes out/mix.wav (48 kHz stereo)."""
import numpy as np, subprocess, os
from scipy.signal import butter, sosfilt
from timeline import SCENES, TOTAL, gt

SR = 48000
ROOT = os.path.dirname(os.path.abspath(__file__))
N = int(np.ceil(TOTAL * SR))
rng = np.random.default_rng(3)


def load(p):
    raw = subprocess.run(['ffmpeg', '-v', '0', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def bp(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)


def lp(x, f, o=2):
    return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)


def hp(x, f, o=2):
    return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)


def tl(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, r=0.1):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e


def add(buf, x, at, g=1.0):
    i = int(at * SR)
    if i >= len(buf) or i + len(x) <= 0:
        return
    if i < 0:
        x = x[-i:]; i = 0
    x = x[:len(buf) - i]
    buf[i:i + len(x)] += x * g


def noise(d):
    return rng.standard_normal(int(d * SR))


# ----------------------------------------------------------------------------- sfx
def boom(d=2.0):
    t = tl(d); f = 38 + 60 * np.exp(-t * 6)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    return s + lp(noise(d), 200) * np.exp(-t * 8) * 0.6


def hit():
    t = tl(1.2)
    return lp(noise(1.2), 2500) * np.exp(-t * 14) * 0.8 + np.sin(2 * np.pi * 70 * t) * np.exp(-t * 5)


def whoosh(d=0.6, up=True):
    n = noise(d); t = tl(d)
    out = np.zeros_like(n)
    for k in range(6):
        seg = slice(int(k * len(n) / 6), int((k + 1) * len(n) / 6))
        f = 400 + (k if up else 5 - k) * 500
        out[seg] = bp(n, f, f * 2.2)[seg]
    return out * np.sin(np.pi * t / d) ** 2 * 0.7


def birds(d=5.0):
    out = np.zeros(int(d * SR))
    for k in range(9):
        at = rng.uniform(0, d - 0.4); dd = rng.uniform(0.06, 0.14)
        t = tl(dd); f = rng.uniform(3000, 4800) + 1800 * np.sin(np.pi * t / dd)
        add(out, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / dd), at, 0.25)
    return out


def ding(f=880, d=0.6):
    t = tl(d)
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t)) * env(len(t), 0.003, 0.18)


def error_tone():
    a = ding(520, 0.3); b = ding(390, 0.5)
    out = np.zeros(int(0.8 * SR)); add(out, a, 0); add(out, b, 0.18)
    return out


def ring(d):
    t = tl(d)
    on = ((t % 4.0) < 1.0).astype(float)
    return np.sin(2 * np.pi * 425 * t) * on * 0.35


def screams(d=6.0):
    out = np.zeros(int(d * SR))
    for k in range(7):
        at = rng.uniform(0, d - 1.2); dd = rng.uniform(0.6, 1.1)
        t = tl(dd); f0 = rng.uniform(500, 900)
        f = f0 * (1 + 0.25 * np.sin(np.pi * t / dd)) * (1 + 0.03 * np.sin(2 * np.pi * 6 * t))
        ph = np.cumsum(f) / SR
        v = np.sign(np.sin(2 * np.pi * ph)) * 0.5 + np.sin(2 * np.pi * ph)
        v = bp(v, 700, 3000) * np.sin(np.pi * t / dd) ** 1.5
        add(out, v, at, rng.uniform(0.15, 0.3))
    return lp(out, 3500)


def groan(d=2.5, f0=95):
    t = tl(d)
    f = f0 * (1 + 0.08 * np.sin(2 * np.pi * 3.3 * t)) * (1 - 0.15 * t / d)
    ph = np.cumsum(f) / SR
    saw = 2 * (ph % 1) - 1
    v = bp(saw, 150, 900) * np.sin(np.pi * t / d) ** 1.2 * (0.7 + 0.3 * np.sin(2 * np.pi * 5 * t))
    return v * 0.8


def static(d=0.5):
    return hp(noise(d), 2000) * 0.25


def jingle():
    out = np.zeros(int(1.6 * SR))
    for i, f in enumerate((587, 784, 1175)):
        t = tl(0.6)
        v = (np.sin(2 * np.pi * f * t) + 0.5 * np.sign(np.sin(2 * np.pi * f * t)) * 0.3) * env(len(t), 0.01, 0.25)
        add(out, v, i * 0.16, 0.5)
    return out


def step():
    t = tl(0.12)
    return lp(noise(0.12), 600) * np.exp(-t * 45)


def click():
    t = tl(0.08)
    return hp(noise(0.08), 3000) * np.exp(-t * 90) + np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 120) * 0.5


def drag(d):
    t = tl(d)
    n = lp(noise(d), 300) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 9 * t)))
    return n * np.minimum(1, t / 0.1) * np.minimum(1, (d - t) / 0.1) * 1.6


def thud():
    t = tl(0.8)
    return np.sin(2 * np.pi * (60 + 40 * np.exp(-t * 20)) * t) * np.exp(-t * 7) + lp(noise(0.8), 400) * np.exp(-t * 20)


def heartbeat():
    out = np.zeros(int(0.6 * SR))
    for at, g in ((0, 1.0), (0.2, 0.7)):
        t = tl(0.25)
        add(out, np.sin(2 * np.pi * (48 + 30 * np.exp(-t * 30)) * t) * np.exp(-t * 18), at, g)
    return out


def scratch(d=0.5):
    t = tl(d)
    return bp(noise(d), 1800, 5000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 14 * t))) * np.sin(np.pi * t / d) * 0.6


def buzz(d):
    t = tl(d)
    gate = ((t % 0.55) < 0.38).astype(float)
    return lp(np.sign(np.sin(2 * np.pi * 170 * t)), 700) * gate * 0.35


def pop():
    t = tl(0.15)
    return np.sin(2 * np.pi * np.cumsum(600 + 900 * t / 0.15) / SR) * env(len(t), 0.002, 0.05)


def riser(d=2.0):
    t = tl(d)
    f = 120 * 2 ** (3 * t / d)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4 + hp(noise(d), 1500) * 0.3) * (t / d) ** 2


# ----------------------------------------------------------------------------- music
def note(m):
    return 440 * 2 ** ((m - 69) / 12)


def pad(d, notes, bright=900):
    t = tl(d)
    v = np.zeros_like(t)
    for m in notes:
        for det in (-0.12, 0.0, 0.11):
            ph = (note(m) * 2 ** (det / 12)) * t + rng.random()
            v += 2 * (ph % 1) - 1
    v = lp(v / (3 * len(notes)), bright)
    a = np.minimum(1, t / 0.8) * np.minimum(1, (d - t) / 0.8)
    return v * a


def music():
    out = np.zeros(N)
    prog_dark = [[45, 57, 60, 64], [41, 53, 57, 60], [38, 50, 53, 57], [40, 52, 56, 59]]  # Am F Dm E
    prog_light = [[48, 60, 64, 67], [43, 55, 59, 62], [45, 57, 60, 64], [41, 53, 57, 60]]  # C G Am F
    for sc in SCENES:
        k = sc['key']; s0, d = sc['start'], sc['dur']
        light = k in ('wake',)
        prog = prog_light if light else prog_dark
        bar = 3.2
        nb = int(np.ceil(d / bar))
        for b in range(nb):
            ch = prog[b % 4]
            g = {'hook': 0.5, 'wake': 0.35, 'phone': 0.4, 'window': 0.55, 'news': 0.5, 'door': 0.6, 'hide': 0.45,
                 'sms': 0.55, 'approach': 0.5, 'twin': 0.65, 'wave': 0.75, 'ask': 0.55}[k]
            add(out, pad(bar + 0.8, ch, 700 if not light else 1500), s0 + b * bar, g * 0.5)
        if light:  # arpeggio plucks
            for i in range(int(d / 0.4)):
                ch = prog[int(i * 0.4 / bar) % 4]
                m = ch[1:][i % 3] + 12
                add(out, ding(note(m), 0.4) * 0.5, s0 + i * 0.4, 0.12)
        if k in ('window', 'door', 'twin', 'wave', 'sms'):  # tension pulse
            bpm = 100 if k != 'door' else 130
            for i in range(int(d * bpm / 60)):
                tt = tl(0.3)
                add(out, np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 12), s0 + i * 60 / bpm, 0.35)
        if k in ('hide', 'approach', 'sms', 'twin'):  # high eerie tone
            tt = tl(d)
            add(out, np.sin(2 * np.pi * (note(88) + 4 * np.sin(2 * np.pi * 0.3 * tt)) * tt) *
                np.minimum(1, tt / 2) * np.minimum(1, (d - tt) / 0.5), s0, 0.03)
    # final fade
    fade = np.ones(N); fl = int(1.2 * SR); fade[-fl:] = np.linspace(1, 0, fl)
    return out * fade


def sfx():
    out = np.zeros(N)
    A = lambda x, at, g=1.0: add(out, x, at, g)
    S = {s['key']: s for s in SCENES}
    A(boom(), 0.0, 0.7); A(hit(), gt('hook', 'зомби'), 0.6); A(groan(2.5, 90), gt('hook', 'зомби') + 0.3, 0.25)
    A(whoosh(0.5), S['wake']['start'] - 0.25, 0.5)
    A(birds(6), S['wake']['start'] + 0.3, 0.7)
    A(whoosh(0.4), S['phone']['start'] - 0.2, 0.4)
    A(error_tone(), gt('phone', 'интернет'), 0.6)
    A(ring(gt('phone', 'Ешкім') - gt('phone', 'Достар')), gt('phone', 'Достар') + 0.3, 0.5)
    A(hit(), gt('phone', 'Ешкім'), 0.4)
    A(screams(6), gt('window', 'айқай') - 0.2, 0.9)
    A(screams(5), gt('window', 'көшеде'), 0.7)
    for i in range(5):
        A(groan(2.4, 85 + i * 9), gt('window', 'артынан') + i * 0.9, 0.35)
    A(static(0.5), S['news']['start'], 0.8)
    A(jingle(), gt('news', 'Шұғыл') - 0.25, 0.6)
    A(static(0.25), gt('news', 'Шұғыл'), 0.5)
    A(hit(), gt('news', 'шықпа', end=True), 0.7)
    tl0, tlk, tw = gt('door', 'құлып'), gt('door', 'бекітті'), gt('door', 'Шкаф')
    t = S['door']['start'] + 0.2
    while t < tl0:
        A(step(), t, 0.9); t += 1 / 6
    A(click(), tlk, 0.9)
    A(drag(S['door']['start'] + S['door']['dur'] - 0.5 - (tw + 0.2)), tw + 0.2, 0.7)
    A(thud(), S['door']['start'] + S['door']['dur'] - 0.5, 0.9)
    th = gt('hide', 'Тек')
    t = th
    while t < S['approach']['start'] - 0.2 and t < S['sms']['start']:
        A(heartbeat(), t, 0.8); t += 0.85
    for i in range(6):
        A(scratch(rng.uniform(0.4, 0.7)), gt('hide', 'тырна') + i * 0.55, 0.6)
    A(buzz(gt('sms', 'Белгісіз') - gt('sms', 'діріл') + 0.6), gt('sms', 'діріл') - 0.4, 0.6)
    A(ding(1320, 0.5), gt('sms', 'Белгісіз'), 0.4)
    A(error_tone(), gt('sms', 'Интернет'), 0.4)
    for w in ('Біз', 'Терезеге'):
        A(pop(), gt('sms', w), 0.6)
    A(hit(), gt('sms', 'Терезеге'), 0.5)
    t = S['approach']['start']
    while t < S['twin']['start']:
        A(heartbeat(), t, 0.9); t += 0.62
    A(whoosh(0.9, True), gt('approach', 'Перде'), 0.5)
    A(riser(2.0), gt('twin', 'сол') - 2.0, 0.5)
    for i in range(3):
        A(hit(), gt('twin', 'сол', i), 0.55)
    A(riser(1.2), gt('twin', 'сенсің') - 1.2, 0.5)
    A(boom(2.5), gt('twin', 'сенсің'), 1.0)
    A(hit(), gt('twin', 'сенсің'), 0.6)
    for i in range(8):
        A(groan(3.0, 70 + i * 7), gt('wave', 'жүздеген') + i * 0.35, 0.3)
    A(whoosh(0.8, False), gt('wave', 'жүздеген') - 0.2, 0.5)
    A(boom(2.0), S['ask']['start'], 0.6)
    A(hit(), gt('ask', 'Жалғасы'), 0.7)
    return out


def main():
    voice = np.zeros(N)
    for sc in SCENES:
        add(voice, load(sc['voice']), sc['vstart'])
    vpk = np.max(np.abs(voice)); voice = voice / vpk * 0.89
    m = music(); s = sfx()
    # ducking: music under voice (-9 dB when speaking)
    envv = np.abs(voice)
    k = int(0.15 * SR)
    sm = np.convolve(envv, np.ones(k) / k, mode='same')
    duck = 1 - 0.65 * np.clip(sm / 0.05, 0, 1)
    m = m / (np.max(np.abs(m)) + 1e-9) * 0.30 * duck
    s = s / (np.max(np.abs(s)) + 1e-9) * 0.55
    mixm = voice + m + s
    pk = np.max(np.abs(mixm))
    if pk > 0.97:
        mixm = np.tanh(mixm / pk * 1.4) / np.tanh(1.4) * 0.97
    st = np.stack([mixm, mixm], 1)
    os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
    pcm = (np.clip(st, -1, 1) * 32767).astype('<i2').tobytes()
    p = os.path.join(ROOT, 'out/mix.wav')
    subprocess.run(['ffmpeg', '-y', '-v', '0', '-f', 's16le', '-ac', '2', '-ar', str(SR), '-i', '-', p], input=pcm, check=True)
    print('wrote', p, len(mixm) / SR)


if __name__ == '__main__':
    main()
