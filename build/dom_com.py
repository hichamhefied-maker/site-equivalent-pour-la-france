import sys, json
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
from fetch import get
out={}
for d in ['971','972','973','974','976']:
    u=('https://geo.api.gouv.fr/communes?codeDepartement=%s&fields=nom,code,codeDepartement,'
       'codeRegion,population,surface,centre&format=json'%d)
    r=json.loads(get(u,tries=8,timeout=180))
    out[d]=r
    print(d,len(r),'communes, pop',sum(c.get('population') or 0 for c in r), flush=True)
json.dump(out,open('/home/user/site-equivalent-pour-la-france/raw/dom_communes.json','w'))
