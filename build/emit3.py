import sys, json, math, pickle, os, statistics
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
G = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/grid.pkl', 'rb'))
P = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/world_parts.pkl', 'rb'))
R, COLS, ROWS = G['R'], G['COLS'], G['ROWS']
owner = G['owner']; N = COLS * ROWS
HEXA = 1.5 * math.sqrt(3) * R * R
OUT = '/home/user/site-equivalent-pour-la-france/site/data'
world = json.load(open(OUT + '/world.json'))
com = P['com']; cell_com = P['cell_com']
comlist = world['communes']            # [nom, code, pop, km2]
comidx = world['com']

def pct(vals, p):
    v = sorted(x for x in vals if x is not None)
    if not v: return 0
    return v[min(len(v) - 1, max(0, int(len(v) * p)))]

L = []
def add(**kw): L.append(kw)

# 1 densité du casier
dens = [None] * N
for i in range(N):
    if world['water'][i] == 0: dens[i] = round(world['pop'][i] / HEXA, 2)
add(id='densite', groupe='Population', nom='Densité', emoji='👥', unit='hab/km²', format='f1',
    scale='log', by='cell', values=dens,
    domain=[max(1.0, pct([d for d in dens if d], .02)), pct([d for d in dens if d], .985)],
    ramp=['#121a2e', '#35276b', '#7a3380', '#c4535f', '#f0923f', '#ffe9a3'],
    source='Populations légales INSEE réparties par commune (API Géo)',
    description="Habitants par km² dans le casier : population des communes rattachées au casier divisée par 93,5 km².")

# 2 altitude
alt = [None] * N
for i in range(N):
    if world['water'][i] == 0: alt[i] = world['elev'][i]
add(id='altitude', groupe='Terrain', nom='Altitude', emoji='⛰', unit='m', format='int',
    scale='linear', by='cell', values=alt, domain=[0, pct([a for a in alt if a is not None], .995)],
    ramp=['#2f6b45', '#74a254', '#b6a763', '#a8794f', '#9b8878', '#e8eaea'],
    source='Copernicus DEM GLO-90 (API Open-Meteo)',
    description="Altitude moyenne des 13 points échantillonnés dans le casier.")

# 3 dénivelé interne
rel = [None] * N
for i in range(N):
    if world['water'][i] == 0: rel[i] = max(0, P['elevmax'][i] - world['elev'][i])
add(id='denivele', groupe='Terrain', nom='Dénivelé', emoji='🏔', unit='m dans le casier', format='int',
    scale='linear', by='cell', values=rel, domain=[0, pct([r for r in rel if r is not None], .98)],
    ramp=['#1f2b24', '#3f6b43', '#9bb05a', '#c3a85e', '#d9c9a6', '#f3f1ea'],
    source='Copernicus DEM GLO-90',
    description="Écart entre le point le plus haut du casier et sa moyenne : la rugosité du terrain.")

# 4 taille de la commune
cp = [None] * N
ca = [None] * N
for i in range(N):
    if world['water'][i] != 0 or comidx[i] < 0: continue
    c = comlist[comidx[i]]
    cp[i] = c[2]; ca[i] = c[3]
add(id='commune_pop', groupe='Population', nom='Taille des communes', emoji='🏘', unit='habitants de la commune',
    format='int', scale='log', by='cell', values=cp,
    domain=[max(40, pct([x for x in cp if x], .02)), pct([x for x in cp if x], .99)],
    ramp=['#10243a', '#1f5570', '#3f9a9c', '#92c986', '#f0e08a'],
    source='Populations légales INSEE (API Géo)',
    description="Population de la commune dont le centre est le plus proche du casier. La France a 34 746 communes métropolitaines : la carte montre à quel point le maillage est fin.")
add(id='commune_km2', groupe='Population', nom='Étendue des communes', emoji='📐', unit='km² de la commune',
    format='f1', scale='log', by='cell', values=ca,
    domain=[max(1.0, pct([x for x in ca if x], .02)), pct([x for x in ca if x], .99)],
    ramp=['#261b3b', '#56386f', '#95558a', '#d4866a', '#f6d089'],
    source='Superficies communales (API Géo / IGN)',
    description="Superficie de la commune la plus proche. Les communes du Nord-Est et de Bretagne sont minuscules ; celles du Sud et de la Corse immenses — un héritage de 1790.")

out = {'vintage': 'variable selon la lentille', 'lenses': L}
json.dump(out, open(OUT + '/lenses.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('lenses', len(L), os.path.getsize(OUT + '/lenses.json'), file=sys.stderr)
for l in L: print(' ', l['id'], l['domain'], file=sys.stderr)
