"""Builds audio/mix.wav (48 kHz stereo, exactly 30.000 s) for Sunny Duck and the Little Star.

Sources (ElevenLabs, generated for this short): src/row.mp3, src/twinkle.mp3, src/look.mp3.
Synthesized here: the opening plip, paddle splashes, the three bridge bells.
Placement is locked to the picture (see ../timing.js):
  look.mp3    at 1.00 s
  row.mp3     at 2.00 s  (vocal lines land at 2/4/6/8 s; faded out 9.8-10.5 s)
  bells       at 10.2 / 10.8 / 11.4 s  (F5, Bb5, D6 -> into Twinkle in Bb)
  twinkle.mp3 at 11.77 s (its lines start 0.23 s in -> 12/16/20/24 s; faded out 28.3-29.6 s)
"""
import subprocess, numpy as np, soundfile as sf, os

SR = 48000; DUR = 30.0; N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)

def load(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'src', name), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()

def db(x): return 10 ** (x / 20)

def place(bus, clip, at, gain=1.0):
    i = int(round(at * SR)); j = min(N, i + len(clip))
    if j > i: bus[i:j] += clip[: j - i] * gain

def fade(clip, start, end, sr_off=0.0, kind='out'):
    """Linear-in-dB-ish (cosine) fade of `clip` between absolute clip times start..end."""
    t = np.arange(len(clip)) / SR
    if kind == 'out': g = np.where(t < start, 1.0, np.where(t > end, 0.0, 0.5 + 0.5 * np.cos(np.pi * (t - start) / (end - start))))
    else: g = np.where(t < start, 0.0, np.where(t > end, 1.0, 0.5 - 0.5 * np.cos(np.pi * (t - start) / (end - start))))
    return clip * g[:, None]

def mono2(x, pan=0.0):
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    return np.stack([x * l * 1.414, x * r * 1.414], axis=1)

def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y

def plip():
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 520 + 900 * (1 - np.exp(-t / 0.03))  # upward water "bloop"
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.045)
    return mono2(np.sin(ph) * env * 0.5, 0.15)

def splash(seed):
    r = np.random.default_rng(seed); n = int(0.35 * SR); t = np.arange(n) / SR
    noise = r.standard_normal(n)
    hp = noise - lowpass(noise, 900)  # bright water hiss
    body = lowpass(noise, 1800)
    env = (1 - np.exp(-t / 0.004)) * np.exp(-t / 0.07)
    drip = np.sin(2 * np.pi * (700 + 500 * t / 0.35) * t) * np.exp(-((t - 0.12) / 0.02) ** 2) * 0.25
    return (hp * 0.35 + body * 0.5) * env * 0.35 + drip

def bell(freq, dur=2.2):
    n = int(dur * SR); t = np.arange(n) / SR
    partials = [(1.0, 1.0, 1.2), (2.0, 0.35, 0.6), (3.01, 0.16, 0.35), (4.17, 0.08, 0.22), (5.43, 0.04, 0.15)]
    x = sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t / d) for m, a, d in partials)
    x *= (1 - np.exp(-t / 0.002))
    return x * 0.28

def main():
    music = np.zeros((N, 2), np.float32); voice = np.zeros((N, 2), np.float32); sfx = np.zeros((N, 2), np.float32)

    # Songs (vocal + arrangement in one stem each)
    row = fade(load('row.mp3'), 7.8, 8.5)  # abs 9.8–10.5: nothing sung carries past 10 s
    place(music, row, 2.00)
    tw = load('twinkle.mp3')
    tw = fade(tw, 0.0, 0.06, kind='in')
    tw = fade(tw, 16.53, 17.83)            # abs 28.3–29.6: silent before the loop point
    place(music, tw, 11.77)

    # Sunny: "Look!"
    place(voice, load('look.mp3'), 1.00, db(-1))

    # Bridge bells (quiet, ascending)
    for at, f, pan in [(10.2, 698.46, -0.25), (10.8, 932.33, 0.0), (11.4, 1174.66, 0.25)]:
        place(music, mono2(bell(f), pan), at, db(-4))

    # SFX: opening plip, paddle splashes under the first song
    place(sfx, plip(), 0.0, db(-6))
    for k, s in enumerate([2.05, 2.55, 3.03]):
        sp = splash(10 + k)
        place(sfx, mono2(sp, 0.3), s + 0.08, db(-14))
        place(sfx, mono2(splash(20 + k), -0.3), s + 0.10, db(-16))
    # glide ripple on "gently"
    place(sfx, mono2(splash(31) * 0.6, 0.0), 4.05, db(-20))

    mix = music + voice + sfx
    # final safety: silent last 0.1 s and first sample, soft limiter
    t = np.arange(N) / SR
    mix *= np.where(t > 29.85, 0.0, 1.0)[:, None]
    peak = np.max(np.abs(mix));
    if peak > 0.98: mix *= 0.98 / peak
    os.makedirs(os.path.join(HERE, 'stems'), exist_ok=True)
    for name, b in [('music', music), ('voice', voice), ('sfx', sfx)]: sf.write(os.path.join(HERE, 'stems', name + '.wav'), b, SR)
    sf.write(os.path.join(HERE, 'mix_raw.wav'), mix, SR)
    # loudness to the YouTube target (-14 LUFS integrated, -1.5 dBTP), two-pass
    import json
    m = subprocess.run(['ffmpeg', '-v', 'info', '-i', os.path.join(HERE, 'mix_raw.wav'), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    js = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
    af = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true"
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(HERE, 'mix_raw.wav'), '-af', af + ',aresample=48000', '-t', '30', '-c:a', 'pcm_s16le', os.path.join(HERE, 'mix.wav')], check=True)
    print('wrote mix.wav', js['input_i'], 'LUFS in')

if __name__ == '__main__':
    main()
