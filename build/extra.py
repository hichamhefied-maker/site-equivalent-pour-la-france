import sys, json, os, time
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
from fetch import get
B = 'https://api.insee.fr/melodi/data/'

def pull(url, total, tag):
    out = {}
    page = 1
    while len(out) < total and page < 20:
        try:
            d = json.loads(get(url + '&maxResult=10000&page=%d' % page, tries=6, timeout=300))
        except Exception as e:
            print('page %d fail %s' % (page, str(e)[:70]), flush=True); break
        obs = d.get('observations', [])
        if not obs: break
        for o in obs:
            g = o['dimensions']['GEO']
            if '-COM-' not in g: continue
            out[g.split('-COM-')[1]] = o['measures']['OBS_VALUE_NIVEAU']['value']
        print('  %s page %d -> %d communes' % (tag, page, len(out)), flush=True)
        if len(obs) < 10000: break
        page += 1
    return out

res = {}
res['chom'] = pull(B + 'DS_RP_EMPLOI_LR_PRINC?TIME_PERIOD=2023&SEX=_T&EDUC=_T&AGE=Y15T64&EMPSTA_ENQ=2', 41769, 'chomeurs')
res['act'] = pull(B + 'DS_RP_EMPLOI_LR_PRINC?TIME_PERIOD=2023&SEX=_T&EDUC=_T&AGE=Y15T64&EMPSTA_ENQ=1T2', 41769, 'actifs')
res['p1968'] = pull(B + 'DS_POPULATIONS_HISTORIQUES?TIME_PERIOD=1968&POPREF_MEASURE=PSDC', 35358, 'pop1968')
res['p2023'] = pull(B + 'DS_POPULATIONS_HISTORIQUES?TIME_PERIOD=2023&POPREF_MEASURE=PMUN', 35358, 'pop2023')
json.dump(res, open('/home/user/site-equivalent-pour-la-france/build/extra.json', 'w'))
for k in res: print(k, len(res[k]), flush=True)
