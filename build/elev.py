import sys, json, math, pickle, os, time, urllib.parse
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
from geo import from_l93
from fetch import get

G = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/grid.pkl', 'rb'))
R, COLS, ROWS, OX, OY = G['R'], G['COLS'], G['ROWS'], G['OX'], G['OY']
SQ3 = math.sqrt(3.0); HSP = SQ3 * R; VSP = 1.5 * R
owner = G['owner']

def centre(i):
    r, c = divmod(i, COLS)
    return (c + 0.5 * (r & 1)) * HSP + HSP / 2, r * VSP + R

VERT = [(0, -R), (-SQ3*R/2, -R/2), (-SQ3*R/2, R/2), (0, R), (SQ3*R/2, R/2), (SQ3*R/2, -R/2)]
MIDS = [((VERT[k][0] + VERT[(k+1) % 6][0]) / 2, (VERT[k][1] + VERT[(k+1) % 6][1]) / 2) for k in range(6)]
OFFS = [(0.0, 0.0)] + [(vx*0.92, vy*0.92) for vx, vy in VERT] + [(mx*0.92, my*0.92) for mx, my in MIDS]

def key(x, y): return (round(x, 2), round(y, 2))

cells = [i for i in range(COLS*ROWS) if owner[i] >= 0]
pts = {}
cellpts = {}
for i in cells:
    cx, cy = centre(i)
    ks = []
    for dx, dy in OFFS:
        k = key(cx+dx, cy+dy)
        pts.setdefault(k, None)
        ks.append(k)
    cellpts[i] = ks
keys = list(pts.keys())
print('cells', len(cells), 'unique sample points', len(keys), 'calls', math.ceil(len(keys)/100), file=sys.stderr)

CACHE = '/home/user/site-equivalent-pour-la-france/build/elev_cache.json'
done = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
todo = [k for k in keys if ('%.2f,%.2f' % k) not in done]
print('todo', len(todo), file=sys.stderr)

B = 100
for s in range(0, len(todo), B):
    chunk = todo[s:s+B]
    lats, lons = [], []
    for x, y in chunk:
        lon, lat = from_l93((x + OX) * 1000.0, (OY - y) * 1000.0)
        lats.append('%.5f' % lat); lons.append('%.5f' % lon)
    url = ('https://api.open-meteo.com/v1/elevation?latitude=' + ','.join(lats)
           + '&longitude=' + ','.join(lons))
    try:
        d = json.loads(get(url, tries=5, timeout=90))
        ev = d['elevation']
    except Exception as e:
        print('chunk fail', s, e, file=sys.stderr); continue
    for k, v in zip(chunk, ev):
        done['%.2f,%.2f' % k] = v
    if (s // B) % 25 == 0:
        json.dump(done, open(CACHE, 'w'))
        print('  %d/%d points' % (s + len(chunk), len(todo)), file=sys.stderr, flush=True)
    time.sleep(0.12)

json.dump(done, open(CACHE, 'w'))
print('cached points', len(done), file=sys.stderr)
pickle.dump(cellpts, open('/home/user/site-equivalent-pour-la-france/build/cellpts.pkl', 'wb'))
