"""Part 2 score + SFX. PART=2 python3 audio2.py -> out/mix2.wav"""
import os
os.environ.setdefault('PART', '2')
import numpy as np, subprocess
import audio as A
from audio import *
from timeline import SCENES, TOTAL, gt

GAIN = dict(recap=0.5, retreat=0.45, knock=0.5, voice=0.45, future=0.6, offer=0.45, doubt=0.45, test=0.4,
            answer=0.4, open=0.65, twist=0.7, final=0.5)


def music2():
    out = np.zeros(N)
    dark = [[45, 57, 60, 64], [41, 53, 57, 60], [38, 50, 53, 57], [40, 52, 56, 59]]
    light = [[48, 60, 64, 67], [43, 55, 59, 62], [45, 57, 60, 64], [41, 53, 57, 60]]
    tb = gt('final', 'Бірақ')
    for sc in SCENES:
        k, s0, d = sc['key'], sc['start'], sc['dur']
        bar = 3.2
        for b in range(int(np.ceil(d / bar))):
            at = s0 + b * bar
            is_light = k == 'final' and gt('final', 'Таңертең') <= at < tb
            prog = light if is_light else dark
            add(out, pad(bar + 0.8, prog[b % 4], 1500 if is_light else 700), at, GAIN[k] * 0.5)
        if k in ('knock', 'future', 'open', 'twist'):
            bpm = 110
            for i in range(int(d * bpm / 60)):
                tt = tl(0.3)
                add(out, np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 12), s0 + i * 60 / bpm, 0.35)
        if k in ('voice', 'offer', 'doubt', 'test', 'answer', 'twist'):
            tt = tl(d)
            add(out, np.sin(2 * np.pi * (note(88) + 4 * np.sin(2 * np.pi * 0.3 * tt)) * tt) *
                np.minimum(1, tt / 2) * np.minimum(1, (d - tt) / 0.5), s0, 0.03)
    fade = np.ones(N); fl = int(1.2 * SR); fade[-fl:] = np.linspace(1, 0, fl)
    return out * fade


def knock():
    t = tl(0.35)
    return lp(noise(0.35), 900) * np.exp(-t * 30) * 1.2 + np.sin(2 * np.pi * 110 * t) * np.exp(-t * 25)


def sfx2():
    out = np.zeros(N)
    P = lambda x, at, g=1.0: add(out, x, at, g)
    S = {s['key']: s for s in SCENES}
    P(boom(), 0.0, 0.7)
    P(whoosh(0.5), gt('recap', 'Ол') - 0.3, 0.4)
    P(hit(), gt('recap', 'Ал'), 0.5)
    P(whoosh(0.8, False), gt('retreat', 'жауып') - 0.4, 0.5)
    t = gt('retreat', 'Жүрегің')
    while t < S['knock']['start']:
        P(heartbeat(), t, 0.8); t += 0.8
    for i in range(3):
        P(knock(), gt('knock', 'Тық', i) - 0.05, 1.0)
    P(hit(), gt('knock', 'өз'), 0.6)
    P(riser(1.5), S['voice']['start'] - 1.0, 0.3)
    P(static(0.4), S['future']['start'], 0.6)
    P(groan(2.0, 90), gt('future', 'зомби') - 0.3, 0.5)
    P(hit(), gt('future', 'зомби') + 0.5, 0.9)
    P(screams(1.5), gt('future', 'зомби') + 0.5, 0.6)
    P(riser(2.0), gt('future', 'патша') - 2.0, 0.4)
    P(boom(2.0), gt('future', 'патша'), 0.8)
    for i in range(6):
        P(groan(2.5, 70 + i * 8), gt('future', 'патша') + 0.2 + i * 0.3, 0.3)
    P(static(0.3), S['offer']['start'], 0.4)
    P(ding(1500, 0.8), gt('offer', 'вакцина'), 0.4)
    P(pop(), gt('doubt', 'күлімсір') - 0.2, 0.6)
    P(groan(2.0, 80), gt('doubt', 'бағын'), 0.4)
    P(hit(), gt('test', 'Бала'), 0.4)
    t = gt('test', 'Ұзақ')
    while t < S['answer']['start']:
        P(click(), t, 0.5); t += 1.0
    P(hit(), S['answer']['start'] + 0.3, 0.7)
    P(ding(990, 0.6), gt('answer', 'Дұрыс'), 0.4)
    P(drag(gt('open', 'есікті') - gt('open', 'шкаф')), gt('open', 'шкаф'), 0.7)
    P(click(), gt('open', 'есікті') + 0.2, 0.8)
    P(whoosh(1.0, True), gt('open', 'есікті') + 0.3, 0.4)
    P(riser(1.5), gt('open', 'жасыл') - 1.5, 0.5)
    P(boom(2.0), gt('open', 'жасыл'), 0.9); P(hit(), gt('open', 'жасыл'), 0.6)
    P(hit(), S['twist']['start'] + 0.6, 0.5)
    P(riser(2.0), gt('twist', 'орныңды') - 2.0, 0.5)
    P(boom(2.5), gt('twist', 'орныңды') + 0.3, 1.0)
    P(thud(), S['final']['start'] + 0.7, 0.8)
    P(birds(5), gt('final', 'Таңертең'), 0.6)
    P(hit(), gt('final', 'көшірме') + 0.3, 0.8); P(boom(2.0), gt('final', 'көшірме') + 0.3, 0.7)
    P(hit(), gt('final', 'Жалғасы'), 0.7)
    return out


def main():
    voice = np.zeros(N)
    for sc in SCENES:
        add(voice, load(sc['voice']), sc['vstart'])
    voice = voice / np.max(np.abs(voice)) * 0.89
    m, s = music2(), sfx2()
    k = int(0.15 * SR)
    sm = np.convolve(np.abs(voice), np.ones(k) / k, mode='same')
    m = m / (np.max(np.abs(m)) + 1e-9) * 0.30 * (1 - 0.65 * np.clip(sm / 0.05, 0, 1))
    s = s / (np.max(np.abs(s)) + 1e-9) * 0.55
    mx = voice + m + s
    pk = np.max(np.abs(mx))
    if pk > 0.97:
        mx = np.tanh(mx / pk * 1.4) / np.tanh(1.4) * 0.97
    pcm = (np.clip(np.stack([mx, mx], 1), -1, 1) * 32767).astype('<i2').tobytes()
    p = os.path.join(A.ROOT, 'out/mix2.wav')
    subprocess.run(['ffmpeg', '-y', '-v', '0', '-f', 's16le', '-ac', '2', '-ar', str(SR), '-i', '-', p], input=pcm, check=True)
    print('wrote', p, len(mx) / SR)


if __name__ == '__main__':
    main()
