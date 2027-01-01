import sys, json, math, pickle, collections, os
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
G = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/grid.pkl', 'rb'))
P = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/world_parts.pkl', 'rb'))
R, COLS, ROWS = G['R'], G['COLS'], G['ROWS']; N = COLS * ROWS
SQ3 = math.sqrt(3.0); HSP = SQ3 * R; VSP = 1.5 * R
OUT = '/home/user/site-equivalent-pour-la-france/site/data'
world = json.load(open(OUT + '/world.json'))
E = json.load(open('/home/user/site-equivalent-pour-la-france/build/extra.json'))
com = P['com']; hexes_of = P['hexes_of']; water = P['water']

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

def spread(series):
    """Repartit une serie communale sur les casiers, comme la population."""
    acc = [0.0] * N
    hit = 0
    for k, c in enumerate(com):
        v = series.get(c['code'])
        if v is None: continue
        hit += 1
        hs = hexes_of.get(k)
        if hs:
            share = v / len(hs)
            for i in hs: acc[i] += share
        else:
            j = cell_at(c['mx'], c['my'])
            if j >= 0: acc[j] += v
    return acc, hit

chom, h1 = spread(E['chom'])
act, h2 = spread(E['act'])
p68, h3 = spread(E['p1968'])
p23, h4 = spread(E['p2023'])
print('communes appariees', h1, h2, h3, h4, file=sys.stderr)
print('national: actifs %d, chomeurs %d, taux %.3f' % (sum(act), sum(chom), sum(chom) / sum(act)), file=sys.stderr)
print('pop 1968 %d -> 2023 %d' % (sum(p68), sum(p23)), file=sys.stderr)

def pct(vals, p):
    v = sorted(x for x in vals if x is not None)
    return v[min(len(v) - 1, max(0, int(len(v) * p)))] if v else 0

tx = [None] * N; ev = [None] * N
for i in range(N):
    if water[i] != 0: continue
    if act[i] >= 120: tx[i] = round(chom[i] / act[i], 4)
    if p68[i] >= 120 and p23[i] > 0: ev[i] = round(p23[i] / p68[i] - 1.0, 4)

L = json.load(open(OUT + '/lenses.json'))
L['lenses'] = [l for l in L['lenses'] if l['id'] not in ('chomage', 'evolution')]
L['lenses'].append({
    'id': 'chomage', 'groupe': 'Société', 'nom': 'Chômage', 'emoji': '📉',
    'unit': 'part des actifs de 15-64 ans', 'format': 'pct', 'scale': 'linear', 'by': 'cell',
    'values': tx, 'domain': [pct([v for v in tx if v is not None], .02), pct([v for v in tx if v is not None], .98)],
    'ramp': ['#123b2e', '#2f7a5c', '#b7c45a', '#e8933f', '#c9372c', '#7d1d1d'],
    'source': "INSEE, recensement 2023 (API Melodi, DS_RP_EMPLOI_LR_PRINC)",
    'description': "Chômeurs au sens du recensement rapportés aux actifs de 15 à 64 ans, agrégés par casier. "
                   "Casiers de moins de 120 actifs laissés vides."
})
L['lenses'].append({
    'id': 'evolution', 'groupe': 'Société', 'nom': 'Population depuis 1968', 'emoji': '📈',
    'unit': 'variation 1968 → 2023', 'format': 'pct', 'scale': 'linear', 'by': 'cell',
    'values': ev, 'domain': [-0.45, 1.6],
    'ramp': ['#5e1b2e', '#a33c4a', '#d98a6a', '#e9e3c9', '#8fc08a', '#2f8b5a', '#0f5e40'],
    'source': "INSEE, populations municipales 1968-2023 (API Melodi, DS_POPULATIONS_HISTORIQUES)",
    'description': "Variation de la population entre 1968 (population sans doubles comptes) et 2023 "
                   "(population municipale), agrégée par casier. Rouge : le casier s'est vidé."
})
json.dump(L, open(OUT + '/lenses.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('lenses', [l['id'] for l in L['lenses']], os.path.getsize(OUT + '/lenses.json'), file=sys.stderr)
