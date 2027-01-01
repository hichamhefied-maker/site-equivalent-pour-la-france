import sys, json, math, pickle, collections, os
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
G = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/grid.pkl', 'rb'))
P = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/world_parts.pkl', 'rb'))
R, COLS, ROWS = G['R'], G['COLS'], G['ROWS']; N = COLS * ROWS
SQ3 = math.sqrt(3.0); HSP = SQ3 * R; VSP = 1.5 * R
OUT = '/home/user/site-equivalent-pour-la-france/site/data'
com = {c['code']: c for c in P['com']}
water = P['water']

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

TYPES = {
 'nucleaire': {'nom': "Centrale nucléaire", 'emoji': '☢️', 'color': '#e8d44d', 'unit': 'MW', 'minzoom': 0,
   'description': "Réacteurs raccordés au réseau, regroupés par site. La puissance est la puissance maximale installée déclarée au registre."},
 'hydraulique': {'nom': "Hydroélectricité", 'emoji': '💧', 'color': '#4fa3e0', 'unit': 'MW', 'minzoom': 120,
   'description': "Barrages, usines de basse chute et stations de transfert d'énergie par pompage, regroupés par commune."},
 'thermique': {'nom': "Thermique fossile", 'emoji': '🔥', 'color': '#d9823b', 'unit': 'MW', 'minzoom': 150,
   'description': "Centrales à gaz, charbon et fioul, cogénérations industrielles, regroupées par commune."},
 'eolien': {'nom': "Éolien", 'emoji': '🌬️', 'color': '#9fd7e8', 'unit': 'MW', 'minzoom': 90,
   'description': "Parcs éoliens terrestres et en mer, regroupés par commune d'implantation."},
 'solaire': {'nom': "Solaire", 'emoji': '☀️', 'color': '#f2c94c', 'unit': 'MW', 'minzoom': 60,
   'description': "Centrales photovoltaïques au sol et grandes toitures, regroupées par commune."},
 'bioenergie': {'nom': "Bioénergies", 'emoji': '🌱', 'color': '#7fbf3f', 'unit': 'MW', 'minzoom': 120,
   'description': "Biomasse, biogaz et déchets, regroupés par commune."},
 'marine': {'nom': "Énergies marines", 'emoji': '🌊', 'color': '#59c2c9', 'unit': 'MW', 'minzoom': 0,
   'description': "Hydrolien et houlomoteur raccordés au réseau."},
 'geothermie': {'nom': "Géothermie", 'emoji': '♨️', 'color': '#e06c6c', 'unit': 'MW', 'minzoom': 0,
   'description': "Centrales géothermiques raccordées au réseau."},
 'stockage': {'nom': "Stockage (batteries)", 'emoji': '🔋', 'color': '#c77fd0', 'unit': 'MW', 'minzoom': 120,
   'description': "Stockage non hydraulique : batteries raccordées au réseau."},
}
MAP = {'Nucléaire': 'nucleaire', 'Hydraulique': 'hydraulique', 'Thermique non renouvelable': 'thermique',
       'Eolien': 'eolien', 'Solaire': 'solaire', 'Bioénergies': 'bioenergie',
       'Energies Marines': 'marine', 'Géothermie': 'geothermie', 'Stockage non hydraulique': 'stockage'}

inst = json.load(open('/home/user/site-equivalent-pour-la-france/raw/odre_installations.json'))
agg = {}
skipped = 0
for r in inst:
    t = MAP.get(r.get('filiere'))
    code = r.get('codeinseecommune')
    if not t or not code or code not in com: skipped += 1; continue
    k = (code, t)
    a = agg.setdefault(k, {'mw': 0.0, 'n': 0, 'best': None, 'bestmw': -1, 'tech': collections.Counter(), 'groupes': 0})
    mw = (r.get('puismaxinstallee') or 0) / 1000.0
    a['mw'] += mw; a['n'] += 1
    a['groupes'] += r.get('nbgroupes') or 0
    if r.get('technologie'): a['tech'][r['technologie']] += 1
    if mw > a['bestmw']: a['bestmw'] = mw; a['best'] = r.get('nominstallation') or ''

items = []
for (code, t), a in agg.items():
    c = com[code]
    cell = cell_at(c['mx'], c['my'])
    if cell < 0: continue
    nm = (a['best'] or '').strip()
    if not nm or nm.lower().startswith('agrégation'): nm = c['nom']
    nm = nm[:46]
    detail = c['nom'] + ' (' + c['codeDepartement'] + ')'
    if a['n'] > 1: detail += ' · %d installations' % a['n']
    if a['tech']: detail += ' · ' + a['tech'].most_common(1)[0][0][:28]
    items.append({'type': t, 'nom': nm, 'x': round(c['mx'], 1), 'y': round(c['my'], 1),
                  'cell': cell, 'value': round(a['mw'], 1), 'detail': detail,
                  'commune': c['nom'], 'dept': c['codeDepartement']})
items.sort(key=lambda x: -x['value'])
tot = collections.Counter()
for it in items: tot[it['type']] += it['value']
res = {'types': TYPES, 'items': items,
       'note': "Registre national des installations de production et de stockage d'électricité (ODRÉ — RTE, Enedis, "
               "EDF-SEI et les autres gestionnaires de réseau). Seules les installations d'au moins 10 MW sont "
               "portées sur la carte, regroupées par commune et par filière : ce ne sont donc pas les totaux du parc "
               "français, mais la part qui tient dans des sites importants. Position : centre de la commune "
               "d'implantation, pas coordonnées exactes du site.",
       'totaux': {k: round(v) for k, v in tot.items()}}
json.dump(res, open(OUT + '/resources.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('items', len(items), 'skipped', skipped, os.path.getsize(OUT + '/resources.json'), file=sys.stderr)
for k, v in tot.most_common(): print('  %-12s %8.0f MW  (%d sites)' % (k, v, sum(1 for i in items if i['type'] == k)), file=sys.stderr)
