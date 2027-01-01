import sys, json, math, pickle
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
from geo import to_l93
G = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/grid.pkl', 'rb'))
P = pickle.load(open('/home/user/site-equivalent-pour-la-france/build/world_parts.pkl', 'rb'))
R, COLS, ROWS, W, H, OX, OY = G['R'], G['COLS'], G['ROWS'], G['W'], G['H'], G['OX'], G['OY']
SQ3 = math.sqrt(3); HSP = SQ3 * R; VSP = 1.5 * R; N = COLS * ROWS
water = P['water']
def to_map(X, Y): return X / 1000.0 - OX, OY - Y / 1000.0
def cell_at(x, y):
    r = max(0, min(ROWS - 1, int(round((y - R) / VSP))))
    c = max(0, min(COLS - 1, int(round((x - HSP / 2) / HSP - 0.5 * (r & 1)))))
    return r * COLS + c
FIX = {'Rhne': 'Rhône', 'Sane': 'Saône', 'Rhin': 'Rhin', 'Rhein': 'Rhin',
       'Mosel': 'Moselle', 'Maas': 'Meuse', 'Schelde': 'Escaut', 'Le gave de Pau': 'Gave de Pau'}
DROP = {'Adda', 'Oglio', 'Ticino', 'Limmat', 'Aare', 'Ebro', 'Segre', 'Wye', 'Cinca', 'Thielle', 'Aire'}

def simplify(pts, tol):
    if len(pts) < 3: return pts
    out = [pts[0]]
    for q in pts[1:-1]:
        if (q[0] - out[-1][0]) ** 2 + (q[1] - out[-1][1]) ** 2 >= tol * tol: out.append(q)
    out.append(pts[-1]); return out

def load(path, minshare):
    g = json.load(open(path)); out = []
    for f in g['features']:
        p = f['properties']
        nm = (p.get('name') or p.get('name_en') or '').strip()
        nm = FIX.get(nm, nm)
        if nm in DROP: continue
        sr = p.get('scalerank') or 10
        geo = f['geometry']
        segs = geo['coordinates'] if geo['type'] == 'MultiLineString' else [geo['coordinates']]
        for s in segs:
            pts = [to_map(*to_l93(q[0], q[1])) for q in s]
            pts = [q for q in pts if -15 <= q[0] <= W + 15 and -15 <= q[1] <= H + 15]
            if len(pts) < 3: continue
            samp = pts[::2] or pts
            fr = sum(1 for q in samp if water[cell_at(*q)] in (0, 2, 3))
            if fr / len(samp) < minshare: continue
            pts = simplify(pts, 1.2)
            if len(pts) < 2: continue
            out.append({'name': nm, 'rank': int(sr),
                        'pts': [round(v, 1) for q in pts for v in q]})
    return out

big = load('/home/user/site-equivalent-pour-la-france/raw/ne_10m_rivers_lake_centerlines.geojson', 0.45)
for r in big: r['rank'] = min(r['rank'], 4)
small = load('/home/user/site-equivalent-pour-la-france/raw/ne_10m_rivers_europe.geojson', 0.6)
bignames = {r['name'] for r in big if r['name']}
small = [r for r in small if r['name'] not in bignames]
for r in small: r['rank'] = max(r['rank'], 7)
rivers = big + small
print('big', len(big), 'small', len(small), 'total pts', sum(len(r['pts']) // 2 for r in rivers), file=sys.stderr)
print('named', len({r['name'] for r in rivers if r['name']}), file=sys.stderr)
P['rivers'] = rivers
pickle.dump(P, open('/home/user/site-equivalent-pour-la-france/build/world_parts.pkl', 'wb'))
