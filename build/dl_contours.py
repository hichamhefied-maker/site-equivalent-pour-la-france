import sys, json, os, time
sys.path.insert(0,'.')
from fetch import get
meta = json.load(open('../raw/dept_meta.json'))
METRO = [d for d in meta if len(d['code'])==2]  # 01..95 + 2A/2B ; exclude 971..976
os.makedirs('../raw/dept', exist_ok=True)
out=[]
for i,d in enumerate(METRO):
    p = '../raw/dept/%s.json' % d['code']
    if not (os.path.exists(p) and os.path.getsize(p)>100):
        b = get('https://geo.api.gouv.fr/departements/%s?geometry=contour&format=geojson' % d['code'])
        open(p,'wb').write(b)
        print(i, d['code'], d['nom'], len(b), flush=True)
    out.append(d['code'])
print('total', len(out))
