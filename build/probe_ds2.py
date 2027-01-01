import sys, json
from fetch import get
B='https://api.insee.fr/melodi/data/'
for ds in sys.argv[1:]:
    try:
        d=json.loads(get(B+ds+'?GEO=2026-COM-75056&maxResult=400',tries=4,timeout=150))
    except Exception as e:
        print('##',ds,'ERR',str(e)[:70]); continue
    obs=d['observations']
    print('##',ds,'rows',len(obs))
    keys=sorted(obs[0]['dimensions'])
    vals={k:set() for k in keys}
    for o in obs:
        for k in keys: vals[k].add(o['dimensions'].get(k))
    for k in keys: print('   ',k,':',sorted(str(x) for x in vals[k])[:25])
