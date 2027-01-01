import sys, json, math, pickle, collections, os
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')

G = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/grid.pkl', 'rb'))
P = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/world_parts.pkl', 'rb'))
R, COLS, ROWS, W, H, OX, OY = G['R'], G['COLS'], G['ROWS'], G['W'], G['H'], G['OX'], G['OY']
owner, dcodes, dnames = G['owner'], G['dcodes'], G['dnames']
N = COLS * ROWS
SQ3 = math.sqrt(3.0); HSP = SQ3 * R; VSP = 1.5 * R
HEX_AREA = 1.5 * SQ3 * R * R
elev, relief, water = P['elev'], P['relief'], P['water']
foreign, lake_name, cell_com, hexpop = P['foreign'], P['lake_name'], P['cell_com'], P['hexpop']
com = P['com']; rivers = P['rivers']
OUT = '/home/user/site-equivalent-pour-la-france/site/data'
os.makedirs(OUT, exist_ok=True)

def centre(i):
    r, c = divmod(i, COLS); return (c + 0.5 * (r & 1)) * HSP + HSP / 2, r * VSP + R

# ---- regions ---------------------------------------------------------------
regmeta = {r['code']: r['nom'] for r in json.load(open('/home/user/site-equivalent-pour-la-france/raw/regions.geojson'))['features'] and
           [f['properties'] for f in json.load(open('/home/user/site-equivalent-pour-la-france/raw/regions.geojson'))['features']]}
dmeta = {d['code']: d for d in json.load(open('/home/user/site-equivalent-pour-la-france/raw/dept_meta.json'))}
regcodes = sorted(set(dmeta[c]['codeRegion'] for c in dcodes))
ridx = {c: i for i, c in enumerate(regcodes)}

# ---- per-commune aggregation ------------------------------------------------
by_dept = collections.defaultdict(lambda: {'pop': 0, 'km2': 0.0, 'ncom': 0})
for c in com:
    d = by_dept[c['codeDepartement']]
    d['pop'] += c.get('population') or 0
    d['km2'] += c['km2']
    d['ncom'] += 1

# department hex stats
dept_cells = collections.defaultdict(list)
for i in range(N):
    if owner[i] >= 0: dept_cells[dcodes[owner[i]]].append(i)

# ---- countries index --------------------------------------------------------
CNAME = {'Belgium': 'Belgique', 'Luxembourg': 'Luxembourg', 'Germany': 'Allemagne',
         'Switzerland': 'Suisse', 'Italy': 'Italie', 'Spain': 'Espagne',
         'Andorra': 'Andorre', 'Monaco': 'Monaco', 'United Kingdom': 'Royaume-Uni',
         'Netherlands': 'Pays-Bas', 'Jersey': 'Jersey', 'Guernsey': 'Guernesey',
         'Isle of Man': 'Île de Man', 'Ireland': 'Irlande', 'Portugal': 'Portugal',
         'Austria': 'Autriche', 'San Marino': 'Saint-Marin', 'Liechtenstein': 'Liechtenstein'}
fnames = sorted({CNAME.get(f, f) for f in set(foreign) if f})
fidx = {n: i for i, n in enumerate(fnames)}

# ---- per-cell arrays --------------------------------------------------------
a_dept = [-1] * N; a_reg = [-1] * N; a_for = [-1] * N; a_pop = [0] * N; a_com = [-1] * N
used_com = {}
for i in range(N):
    if owner[i] >= 0:
        code = dcodes[owner[i]]
        a_dept[i] = owner[i]
        a_reg[i] = ridx[dmeta[code]['codeRegion']]
        a_pop[i] = int(round(hexpop[i]))
        k = cell_com[i]
        if k >= 0:
            if k not in used_com: used_com[k] = len(used_com)
            a_com[i] = used_com[k]
    elif foreign[i]:
        a_for[i] = fidx[CNAME.get(foreign[i], foreign[i])]

comlist = [None] * len(used_com)
for k, j in used_com.items():
    c = com[k]
    comlist[j] = [c['nom'], c['code'], c.get('population') or 0, round(c['km2'], 1)]

# ---- lake names -------------------------------------------------------------
lakes = {}
for i in range(N):
    if water[i] == 3 and lake_name[i]:
        nm = lake_name[i]
        if nm is True or not isinstance(nm, str): nm = 'Lac'
        lakes.setdefault(nm, []).append(i)
LKFIX = {'Lake Geneva': 'Lac Léman', 'Lac de Neuchatel': 'Lac de Neuchâtel',
         'Lake Neuchatel': 'Lac de Neuchâtel', 'Lac Leman': 'Lac Léman'}
lakenames = sorted(lakes)
a_lake = [-1] * N
for n, cells in lakes.items():
    for i in cells: a_lake[i] = lakenames.index(n)
lakenames = [LKFIX.get(n, n) for n in lakenames]

world = {
    'version': 1,
    'grid': {'radius': R, 'cols': COLS, 'rows': ROWS},
    'width': round(W, 1), 'height': round(H, 1),
    'hex_area_km2': round(HEX_AREA, 2),
    'dept': a_dept, 'reg': a_reg, 'etr': a_for, 'lake': a_lake,
    'elev': elev, 'relief': relief, 'water': water, 'pop': a_pop, 'com': a_com,
    'communes': comlist,
    'countries': fnames,
    'lakenames': lakenames,
    'departements': [{
        'code': c, 'nom': dnames[c], 'reg': ridx[dmeta[c]['codeRegion']],
        'population': by_dept[c]['pop'], 'km2': round(by_dept[c]['km2'], 1),
        'communes': by_dept[c]['ncom'],
        'alt_moy': int(round(sum(elev[i] for i in dept_cells[c]) / max(1, len(dept_cells[c])))),
        'alt_max': max([P['elevmax'][i] for i in dept_cells[c]] or [0]),
        'hexes': len(dept_cells[c]),
    } for c in dcodes],
    'regions': [{'code': rc, 'nom': regmeta.get(rc, rc)} for rc in regcodes],
    'rivers': rivers,
    'tables': {
        'water': [
            {'id': 0, 'nom': 'Terre (France)', 'regle': "Au moins 3 des 7 points d'échantillonnage du "
             "casier (centre + 6 sommets) tombent dans un contour départemental de l'IGN."},
            {'id': 1, 'nom': 'Haute mer', 'color': '#16405f', 'regle': "Mer reliée au bord de la carte, "
             "sans casier de terre adjacent."},
            {'id': 2, 'nom': 'Côte', 'color': '#2a6b94', 'regle': "Mer touchant au moins un casier de terre."},
            {'id': 3, 'nom': 'Lac', 'color': '#3781ad', 'regle': "Eau non reliée au bord de la carte, ou "
             "polygone lacustre Natural Earth (Léman, Neuchâtel, Bourget…)."},
            {'id': 4, 'nom': 'Étranger', 'color': '#4a4f46', 'regle': "Terre hors de France métropolitaine, "
             "d'après les contours de pays Natural Earth 1:10M."},
        ],
        'relief': [
            {'id': 0, 'nom': 'Plaine', 'regle': "Écart-type des 13 altitudes du casier < 60 m."},
            {'id': 1, 'nom': 'Collines', 'regle': "Écart-type ≥ 60 m."},
            {'id': 2, 'nom': 'Montagnes', 'regle': "Écart-type ≥ 200 m, ou altitude moyenne ≥ 1 200 m."},
            {'id': 3, 'nom': 'Hautes montagnes', 'regle': "Altitude moyenne ≥ 2 000 m."},
        ],
    },
}
json.dump(world, open(OUT + '/world.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('world.json', os.path.getsize(OUT + '/world.json'), file=sys.stderr)
pickle.dump({'ridx': ridx, 'regcodes': regcodes, 'regmeta': regmeta, 'dmeta': dmeta,
             'used_com': used_com, 'comlist': comlist, 'by_dept': dict(by_dept),
             'dept_cells': dict(dept_cells)}, open('/home/user/site-equivalent-pour-la-france/build/emit_aux.pkl', 'wb'))
