import sys, json, math, pickle, statistics, collections
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
from geo import to_l93, rings_of, ring_bbox, in_ring

G = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/grid.pkl', 'rb'))
R, COLS, ROWS, W, H, OX, OY = G['R'], G['COLS'], G['ROWS'], G['W'], G['H'], G['OX'], G['OY']
owner, dcodes, dnames, depts = G['owner'], G['dcodes'], G['dnames'], G['depts']
N = COLS * ROWS
SQ3 = math.sqrt(3.0); HSP = SQ3 * R; VSP = 1.5 * R
HEX_AREA = 1.5 * SQ3 * R * R          # km^2 per hex = 93.53
def centre(i):
    r, c = divmod(i, COLS); return (c + 0.5 * (r & 1)) * HSP + HSP / 2, r * VSP + R
def to_map(X, Y): return X / 1000.0 - OX, OY - Y / 1000.0

def neigh(i):
    r, c = divmod(i, COLS); odd = r & 1
    out = []
    for dc, dr in ((+1, 0), (-1, 0), (odd, -1), (odd - 1, -1), (odd, +1), (odd - 1, +1)):
        nc, nr = c + dc, r + dr
        if 0 <= nc < COLS and 0 <= nr < ROWS: out.append(nr * COLS + nc)
    return out

# ---- elevation / relief -------------------------------------------------------
ev = json.load(open('/home/user/site-equivalent-pour-la-france/build/elev_cache.json'))
cellpts = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/cellpts.pkl', 'rb'))
elev = [0] * N; relief = [0] * N; elevmax = [0] * N
for i, ks in cellpts.items():
    vals = [ev['%.2f,%.2f' % k] for k in ks if ('%.2f,%.2f' % k) in ev]
    vals = [v for v in vals if v is not None]
    if not vals: continue
    m = sum(vals) / len(vals)
    sd = statistics.pstdev(vals) if len(vals) > 1 else 0.0
    elev[i] = int(round(m)); elevmax[i] = int(round(max(vals)))
    if m >= 2000: relief[i] = 3
    elif sd >= 200 or m >= 1200: relief[i] = 2
    elif sd >= 60: relief[i] = 1
    else: relief[i] = 0
print('relief hist', collections.Counter(relief[i] for i in cellpts), file=sys.stderr)

# ---- foreign land + lakes ----------------------------------------------------
def load_mask(path, namekey=None, filt=None):
    g = json.load(open(path)); out = []
    for f in g['features']:
        p = f['properties']
        if filt and not filt(p): continue
        for o, hs in rings_of(f['geometry']):
            om = [to_map(*to_l93(q[0], q[1])) for q in o]
            bb = ring_bbox(om)
            if bb[2] < -50 or bb[0] > W + 50 or bb[3] < -50 or bb[1] > H + 50: continue
            hm = [[to_map(*to_l93(q[0], q[1])) for q in h] for h in hs]
            out.append((om, bb, hm, p.get(namekey) if namekey else None))
    return out

ctry = load_mask('/home/user/site-equivalent-pour-la-france/raw/ne_10m_countries.geojson', 'ADMIN',
                 lambda p: p.get('ADMIN') not in ('France',))
print('foreign rings', len(ctry), file=sys.stderr)
lakes = load_mask('/home/user/site-equivalent-pour-la-france/raw/ne_10m_lakes_europe.geojson', 'name')
lakes += load_mask('/home/user/site-equivalent-pour-la-france/raw/ne_10m_lakes.geojson', 'name')
print('lake rings', len(lakes), file=sys.stderr)

def hit(x, y, rings):
    for o, bb, hs, nm in rings:
        if bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3]:
            if in_ring(x, y, o) and not any(in_ring(x, y, h) for h in hs):
                return nm if nm is not None else True
    return None

foreign = [None] * N
lake_name = [None] * N
for i in range(N):
    if owner[i] >= 0: continue
    cx, cy = centre(i)
    ln = hit(cx, cy, lakes)
    if ln: lake_name[i] = ln; continue
    fn = hit(cx, cy, ctry)
    if fn: foreign[i] = fn

print('foreign cells', sum(1 for x in foreign if x), 'lake cells', sum(1 for x in lake_name if x), file=sys.stderr)

# ---- water classification ----------------------------------------------------
# 0 land(FR) 1 ocean 2 coast 3 lake 4 foreign land
water = [0] * N
for i in range(N):
    if owner[i] >= 0: water[i] = 0
    elif foreign[i]: water[i] = 4
    elif lake_name[i]: water[i] = 3
    else: water[i] = 1
# flood fill sea from the border through water cells (1)
sea = [False] * N
stack = []
for i in range(N):
    r, c = divmod(i, COLS)
    if (r in (0, ROWS - 1) or c in (0, COLS - 1)) and water[i] == 1:
        sea[i] = True; stack.append(i)
while stack:
    i = stack.pop()
    for n in neigh(i):
        if not sea[n] and water[n] == 1:
            sea[n] = True; stack.append(n)
for i in range(N):
    if water[i] == 1 and not sea[i]: water[i] = 3     # enclosed water -> lake
for i in range(N):
    if water[i] == 1 and any(water[n] in (0, 4) for n in neigh(i)): water[i] = 2
print('water hist', collections.Counter(water), file=sys.stderr)

# ---- communes ----------------------------------------------------------------
com = json.load(open('/home/user/site-equivalent-pour-la-france/raw/communes.json'))
com = [c for c in com if c.get('centre') and c.get('codeDepartement') in dnames]
for c in com:
    lon, lat = c['centre']['coordinates']
    c['mx'], c['my'] = to_map(*to_l93(lon, lat))
    c['km2'] = (c.get('surface') or 0) / 100.0        # geo.api surface is hectares
print('communes metro', len(com), 'pop', sum(c.get('population') or 0 for c in com), file=sys.stderr)

# bucket communes into a coarse grid for nearest-neighbour search
CELL = 20.0
buck = collections.defaultdict(list)
for k, c in enumerate(com):
    buck[(int(c['mx'] // CELL), int(c['my'] // CELL))].append(k)

def nearest_commune(x, y, dept):
    best, bd = -1, 1e18
    for rad in range(1, 7):
        gx, gy = int(x // CELL), int(y // CELL)
        for ax in range(gx - rad, gx + rad + 1):
            for ay in range(gy - rad, gy + rad + 1):
                for k in buck.get((ax, ay), ()):
                    c = com[k]
                    d = (c['mx'] - x) ** 2 + (c['my'] - y) ** 2
                    if c['codeDepartement'] != dept: d *= 4.0
                    if d < bd: bd, best = d, k
        if best >= 0 and rad >= 2: break
    return best

cell_com = [-1] * N
hexes_of = collections.defaultdict(list)
land = [i for i in range(N) if owner[i] >= 0]
for i in land:
    cx, cy = centre(i)
    k = nearest_commune(cx, cy, dcodes[owner[i]])
    cell_com[i] = k
    if k >= 0: hexes_of[k].append(i)

# population: spread each commune over its hexes; orphans go to the hex holding the centroid
hexpop = [0.0] * N
def cell_at(x, y):
    r = int(round((y - R) / VSP))
    r = max(0, min(ROWS - 1, r))
    c = int(round((x - HSP / 2) / HSP - 0.5 * (r & 1)))
    c = max(0, min(COLS - 1, c))
    best, bd = -1, 1e18
    for rr in (r - 1, r, r + 1):
        if not (0 <= rr < ROWS): continue
        for cc in (c - 1, c, c + 1):
            if not (0 <= cc < COLS): continue
            j = rr * COLS + cc
            px, py = centre(j)
            d = (px - x) ** 2 + (py - y) ** 2
            if d < bd: bd, best = d, j
    return best
orph = 0
for k, c in enumerate(com):
    p = c.get('population') or 0
    hs = hexes_of.get(k)
    if hs:
        share = p / len(hs)
        for i in hs: hexpop[i] += share
    else:
        j = cell_at(c['mx'], c['my'])
        if j >= 0: hexpop[j] += p; orph += 1
print('orphan communes', orph, 'mapped pop', round(sum(hexpop)), file=sys.stderr)

# ---- rivers ------------------------------------------------------------------
def load_lines(path):
    g = json.load(open(path)); out = []
    for f in g['features']:
        p = f['properties']
        nm = p.get('name') or p.get('name_en') or ''
        sr = p.get('scalerank') or 10
        geo = f['geometry']
        segs = geo['coordinates'] if geo['type'] == 'MultiLineString' else [geo['coordinates']]
        for s in segs:
            pts = [to_map(*to_l93(q[0], q[1])) for q in s]
            pts = [(round(x, 1), round(y, 1)) for x, y in pts]
            keep = [q for q in pts if -20 <= q[0] <= W + 20 and -20 <= q[1] <= H + 20]
            if len(keep) < 2: continue
            # only rivers that touch France
            if not any(0 <= cell_at(x, y) < N and water[cell_at(x, y)] in (0, 2, 3) for x, y in keep[::3]):
                continue
            out.append({'name': nm, 'rank': int(sr), 'pts': [v for q in pts if -20 <= q[0] <= W + 20 and -20 <= q[1] <= H + 20 for v in q]})
    return out
rivers = load_lines('/home/user/site-equivalent-pour-la-france/raw/ne_10m_rivers_europe.geojson')
rivers += [r for r in load_lines('/home/user/site-equivalent-pour-la-france/raw/ne_10m_rivers_lake_centerlines.geojson') if r['name']]
rivers = [r for r in rivers if len(r['pts']) >= 6]
print('river segments', len(rivers), file=sys.stderr)

pickle.dump({'elev': elev, 'elevmax': elevmax, 'relief': relief, 'water': water,
             'foreign': foreign, 'lake_name': lake_name, 'cell_com': cell_com,
             'hexpop': hexpop, 'rivers': rivers, 'com': com, 'hexes_of': dict(hexes_of)},
            open('/home/user/site-equivalent-pour-la-france/build/world_parts.pkl', 'wb'))
print('ok', file=sys.stderr)
