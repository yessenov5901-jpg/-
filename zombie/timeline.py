"""Scene timeline built from the per-scene voice files and their word timings."""
import json, os, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
LEAD, TAIL = 0.35, 0.55
END_EXTRA = 2.6  # end card after the last line


def _dur(p):
    return float(subprocess.run(['ffprobe', '-v', '0', '-show_entries', 'format=duration',
                                 '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)


PART = os.environ.get('PART', '1')
SCRIPT, VDIR = ('script.json', 'voice') if PART == '1' else (f'script{PART}.json', f'voice{PART}')


def build():
    S = json.load(open(os.path.join(ROOT, SCRIPT)))
    scenes, cur = [], 0.0
    for i, (k, _) in enumerate(S):
        base = os.path.join(ROOT, VDIR, f'{i:02d}_{k}.mp3')
        vd = _dur(base)
        words = [w for w in json.load(open(base + '.json')) if w['t'] == 'WordBoundary']
        T = LEAD + vd + TAIL + (END_EXTRA if i == len(S) - 1 else 0)
        scenes.append(dict(key=k, start=cur, dur=T, voice=base, vstart=cur + LEAD,
                           words=[dict(w=w['w'], s=w['s'] + LEAD, e=w['e'] + LEAD, k=w.get('k', 'n')) for w in words]))
        cur += T
    return scenes, cur


SCENES, TOTAL = build()


def wt(scene, prefix, nth=0, end=False):
    """Local time (s) of the nth word in scene that starts with prefix (case-insensitive)."""
    p = prefix.lower()
    hits = [w for w in scene['words'] if w['w'].lower().startswith(p)]
    if not hits:
        raise KeyError(f"{scene['key']}: {prefix}")
    w = hits[min(nth, len(hits) - 1)]
    return w['e'] if end else w['s']


def gt(key, prefix, nth=0, end=False):
    sc = next(s for s in SCENES if s['key'] == key)
    return sc['start'] + wt(sc, prefix, nth, end)


if __name__ == '__main__':
    for s in SCENES:
        print(f"{s['key']:9s} {s['start']:7.2f} {s['dur']:6.2f}")
    print('TOTAL', TOTAL)
