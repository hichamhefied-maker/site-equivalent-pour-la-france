import json, math, sys, pickle
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
from geo import to_l93, rings_of, ring_bbox, in_ring

R = 6.0                 # hex radius, km (pointy-top)
MARGIN = 78.0           # km of sea around the country
SQ3 = math.sqrt(3.0)
HSP = SQ3 * R           # horizontal spacing
VSP = 1.5 * R           # vertical spacing

def load_polys(path, key='code'):
    g = json.load(open(path))
    out = []
    for f in g['features']:
        code = f['properties'][key]; nom = f['properties']['nom']
        parts = []
        for outer, holes in rings_of(f['geometry']):
            o = [to_l93(p[0], p[1]) for p in outer]
            hs = [[to_l93(p[0], p[1]) for p in h] for h in holes]
            parts.append((o, ring_bbox(o), hs))
        out.append({'code': code, 'nom': nom, 'parts': parts})
    return out

depts = load_polys('/home/user/site-equivalent-pour-la-france/raw/departements.geojson')
print('depts', len(depts), file=sys.stderr)

# --- world box ------------------------------------------------------------
xs0 = min(b[0] for d in depts for _, b, _ in d['parts'])
ys0 = min(b[1] for d in depts for _, b, _ in d['parts'])
xs1 = max(b[2] for d in depts for _, b, _ in d['parts'])
ys1 = max(b[3] for d in depts for _, b, _ in d['parts'])
print('L93 bbox', xs0, ys0, xs1, ys1, file=sys.stderr)

# map coords in km: x east from (xs0 - MARGIN), y south from (ys1 + MARGIN)
OX = xs0 / 1000.0 - MARGIN
OY = ys1 / 1000.0 + MARGIN
W = (xs1 - xs0) / 1000.0 + 2 * MARGIN
H = (ys1 - ys0) / 1000.0 + 2 * MARGIN
COLS = int(math.ceil(W / HSP)) + 1
ROWS = int(math.ceil(H / VSP)) + 1
W = COLS * HSP + HSP / 2
H = ROWS * VSP + R / 2
print('grid', COLS, 'x', ROWS, '=', COLS * ROWS, 'cells; world', round(W, 1), 'x', round(H, 1), file=sys.stderr)

def centre(i):
    r, c = divmod(i, COLS)
    return (c + 0.5 * (r & 1)) * HSP + HSP / 2, r * VSP + R

def to_map(X, Y):            # L93 metres -> map km
    return X / 1000.0 - OX, OY - Y / 1000.0

# department rings in map km
for d in depts:
    np = []
    for o, b, hs in d['parts']:
        om = [to_map(*p) for p in o]
        bm = ring_bbox(om)
        hm = [[to_map(*p) for p in h] for h in hs]
        np.append((om, bm, hm))
    d['parts'] = np
    d['bbox'] = (min(p[1][0] for p in np), min(p[1][1] for p in np),
                 max(p[1][2] for p in np), max(p[1][3] for p in np))

VERT = [(0, -R), (-SQ3 * R / 2, -R / 2), (-SQ3 * R / 2, R / 2),
        (0, R), (SQ3 * R / 2, R / 2), (SQ3 * R / 2, -R / 2)]

def dept_at(x, y):
    for d in depts:
        b = d['bbox']
        if not (b[0] <= x <= b[2] and b[1] <= y <= b[3]):
            continue
        for o, bb, hs in d['parts']:
            if not (bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3]):
                continue
            if in_ring(x, y, o) and not any(in_ring(x, y, h) for h in hs):
                return d['code']
    return None

N = COLS * ROWS
owner = [-1] * N          # department index, -1 = not France
dcodes = [d['code'] for d in depts]
didx = {c: i for i, c in enumerate(dcodes)}
land_votes = [0] * N

for i in range(N):
    cx, cy = centre(i)
    # 7 sample points: centre + 6 vertices
    hits = {}
    for k, (dx, dy) in enumerate([(0, 0)] + VERT):
        c = dept_at(cx + dx * 0.72, cy + dy * 0.72)
        if c: hits[c] = hits.get(c, 0) + 1
    if hits:
        land_votes[i] = sum(hits.values())
        if land_votes[i] >= 3:
            owner[i] = didx[max(hits, key=lambda k: hits[k])]
    if i % 2000 == 0: print('  cell', i, '/', N, file=sys.stderr)

land = sum(1 for o in owner if o >= 0)
print('land cells', land, file=sys.stderr)

pickle.dump({'R': R, 'COLS': COLS, 'ROWS': ROWS, 'W': W, 'H': H, 'OX': OX, 'OY': OY,
             'owner': owner, 'votes': land_votes, 'dcodes': dcodes,
             'dnames': {d['code']: d['nom'] for d in depts},
             'depts': depts},
            open('/home/user/site-equivalent-pour-la-france/build/grid.pkl', 'wb'))
print('ok', file=sys.stderr)
