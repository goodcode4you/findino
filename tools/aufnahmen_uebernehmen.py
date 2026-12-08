"""Lädt die ElevenLabs-Aufnahmen herunter, schneidet Sammelaufnahmen in einzelne Sätze
und legt alles als www/audio/<id>.mp3 plus www/audio/clips.json ab.

Eingabe: tools/aufnahmen.json
  {"einzeln": {id: url}, "gebuendelt": {name: {"url":..., "ids":[...], "mode":"silence"|"guided", "cuts":[sek,...]}}}
- silence: schneidet an den (n-1) längsten Pausen (für Wortlisten)
- guided:  sucht in der Nähe der angegebenen Schnittzeit die leiseste Stelle (für Sätze)
"""
import json, os, subprocess, sys, urllib.request
import numpy as np

SR = 22050
FR = int(SR * 0.01)  # 10 ms
OUT = 'www/audio'
os.makedirs(OUT, exist_ok=True)
os.makedirs('/tmp/roh', exist_ok=True)
cfg = json.load(open('tools/aufnahmen.json'))


def download(url, path):
    req = urllib.request.Request(url, headers={'User-Agent': 'findino-build'})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, 'wb') as f:
        f.write(r.read())


def decode(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


def energy(x):
    n = len(x) // FR
    e = np.sqrt(np.mean(x[:n * FR].reshape(n, FR) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(e)


def silent_runs(db, thr):
    runs, start = [], None
    for i, v in enumerate(db):
        if v < thr and start is None:
            start = i
        elif v >= thr and start is not None:
            runs.append((start, i)); start = None
    if start is not None:
        runs.append((start, len(db)))
    return runs


def encode(x, path):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-',
                        '-af', 'afade=t=in:d=0.02,areverse,afade=t=in:d=0.04,areverse',
                        '-ar', '44100', '-codec:a', 'libmp3lame', '-b:a', '64k', path],
                       input=(np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes(), capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode())


def trim(x, pad=0.06):
    db = energy(x)
    thr = max(db.max() - 42, -60)
    loud = np.where(db > thr)[0]
    if not len(loud):
        return x
    a = max(0, loud[0] * FR - int(pad * SR))
    b = min(len(x), (loud[-1] + 1) * FR + int(pad * 2 * SR))
    return x[a:b]


clips, fehler = {}, []

for cid, url in cfg.get('einzeln', {}).items():
    try:
        p = f'/tmp/roh/{cid}.mp3'; download(url, p)
        encode(trim(decode(p)), f'{OUT}/{cid}.mp3'); clips[cid] = f'{cid}.mp3'
        print('✓', cid)
    except Exception as e:
        fehler.append(f'{cid}: {e}'); print('✗', cid, e)

for name, b in cfg.get('gebuendelt', {}).items():
    try:
        p = f'/tmp/roh/{name}.mp3'; download(b['url'], p)
        x = decode(p); db = energy(x); n = len(b['ids'])
        thr = max(db.max() - 38, -55)
        runs = [r for r in silent_runs(db, thr) if r[0] > 0 and r[1] < len(db)]
        if b.get('mode') == 'silence':
            longest = sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:n - 1]
            cuts = sorted(((r[0] + r[1]) / 2) * FR / SR for r in longest)
            if len(cuts) != n - 1:
                raise RuntimeError(f'{len(cuts) + 1} Teile gefunden, erwartet {n}')
        else:
            cuts = []
            for c in b['cuts']:
                lo, hi = int((c - 0.3) * 100), int((c + 0.3) * 100)
                cand = [r for r in runs if r[1] > lo and r[0] < hi]
                if cand:
                    r = max(cand, key=lambda r: min(r[1], hi) - max(r[0], lo))
                    cuts.append(((max(r[0], lo) + min(r[1], hi)) / 2) * FR / SR)
                else:
                    seg = db[max(lo, 0):min(hi, len(db))]
                    cuts.append((max(lo, 0) + int(np.argmin(seg))) * FR / SR)
        bounds = [0.0] + cuts + [len(x) / SR]
        for i, cid in enumerate(b['ids']):
            part = x[int(bounds[i] * SR):int(bounds[i + 1] * SR)]
            encode(trim(part), f'{OUT}/{cid}.mp3'); clips[cid] = f'{cid}.mp3'
        print('✓', name, n, 'Teile, Schnitte bei', [round(c, 2) for c in cuts])
    except Exception as e:
        fehler.append(f'{name}: {e}'); print('✗', name, e)

old = {}
try:
    old = json.load(open(f'{OUT}/clips.json'))
except Exception:
    pass
old.update(clips)
json.dump(old, open(f'{OUT}/clips.json', 'w'), indent=1, sort_keys=True)
print(f'{len(clips)} Clips übernommen, {len(old)} insgesamt, {len(fehler)} Fehler')
for f in fehler:
    print('  ', f)
sys.exit(1 if fehler and not clips else 0)
