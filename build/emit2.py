import sys, json, math, pickle, collections, os
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
G = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/grid.pkl', 'rb'))
P = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/world_parts.pkl', 'rb'))
A = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/emit_aux.pkl', 'rb'))
R, COLS, ROWS, W, H = G['R'], G['COLS'], G['ROWS'], G['W'], G['H']
owner, dcodes, dnames = G['owner'], G['dcodes'], G['dnames']
N = COLS * ROWS
SQ3 = math.sqrt(3.0); HSP = SQ3 * R; VSP = 1.5 * R
com = P['com']; water = P['water']
OUT = '/home/user/site-equivalent-pour-la-france/site/data'
didx = {c: i for i, c in enumerate(dcodes)}

def cell_at(x, y):
    r = max(0, min(ROWS - 1, int(round((y - R) / VSP))))
    best, bd = -1, 1e18
    for rr in (r - 1, r, r + 1):
        if not (0 <= rr < ROWS): continue
        c = int(round((x - HSP / 2) / HSP - 0.5 * (rr & 1)))
        for cc in (c - 1, c, c + 1):
            if not (0 <= cc < COLS): continue
            j = rr * COLS + cc
            px = (cc + 0.5 * (rr & 1)) * HSP + HSP / 2; py = rr * VSP + R
            d = (px - x) ** 2 + (py - y) ** 2
            if d < bd: bd, best = d, j
    return best

CELL = 20.0
buck = collections.defaultdict(list)
for c in com: buck[(int(c['mx'] // CELL), int(c['my'] // CELL))].append(c)

def pop_within(x, y, km):
    tot = 0; rad = int(km // CELL) + 1
    gx, gy = int(x // CELL), int(y // CELL)
    for ax in range(gx - rad, gx + rad + 1):
        for ay in range(gy - rad, gy + rad + 1):
            for c in buck.get((ax, ay), ()):
                if (c['mx'] - x) ** 2 + (c['my'] - y) ** 2 <= km * km:
                    tot += c.get('population') or 0
    return tot

CAPREG = {'75056': 'capitale', '69123': 'region', '13055': 'region', '33063': 'region',
          '31555': 'region', '44109': 'region', '35238': 'region', '59350': 'region',
          '67482': 'region', '21231': 'region', '45234': 'region', '76540': 'region',
          '2A004': 'region'}
MIN = 10000
cities = []
for c in com:
    p = c.get('population') or 0
    if p < MIN and c['code'] not in CAPREG: continue
    cell = cell_at(c['mx'], c['my'])
    if cell < 0 or water[cell] != 0: 
        # commune littorale dont le centre tombe en mer : rattache au casier de terre le plus proche
        best, bd = -1, 1e18
        for j in range(N):
            if water[j] != 0: continue
            px = ((j % COLS) + 0.5 * ((j // COLS) & 1)) * HSP + HSP / 2; py = (j // COLS) * VSP + R
            d = (px - c['mx']) ** 2 + (py - c['my']) ** 2
            if d < bd: bd, best = d, j
        cell = best
    cities.append({
        'nom': c['nom'], 'code': c['code'],
        'dept': didx[c['codeDepartement']],
        'x': round(c['mx'], 1), 'y': round(c['my'], 1), 'cell': cell,
        'population': p, 'km2': round(c['km2'], 2),
        'pop15': pop_within(c['mx'], c['my'], 15.0),
        'capitale': CAPREG.get(c['code']) == 'capitale',
        'prefecture': CAPREG.get(c['code']) == 'region',
    })
cities.sort(key=lambda c: -c['population'])
json.dump(cities, open(OUT + '/cities.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('cities', len(cities), os.path.getsize(OUT + '/cities.json'), file=sys.stderr)
print('top', [(c['nom'], c['population'], c['pop15']) for c in cities[:8]], file=sys.stderr)

by_dept = A['by_dept']
nation = {
    'vintage': 'populations légales INSEE (millésime diffusé par l’API Géo, Etalab)',
    'population': sum(d['pop'] for d in by_dept.values()),
    'km2': round(sum(d['km2'] for d in by_dept.values())),
    'communes': sum(d['ncom'] for d in by_dept.values()),
    'departements': len(dcodes),
    'regions': len(A['regcodes']),
    'villes': len(cities),
    'sources': [],
}
json.dump(nation, open(OUT + '/nation.json', 'w'), ensure_ascii=False)
print('nation', nation, file=sys.stderr)
