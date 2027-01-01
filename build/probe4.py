import sys, json, urllib.parse
sys.path.insert(0, '.')
from fetch import get
ORG = '534fff81a3a7292c64a77e5c'
for q in ['revenu', 'population', 'diplome', 'logement', 'chomage']:
    try:
        d = json.loads(get('https://www.data.gouv.fr/api/1/datasets/?organization=%s&q=%s&page_size=6' % (ORG, q), tries=6, timeout=120))
        print('--- INSEE q=%s total %s' % (q, d.get('total')), flush=True)
        for ds in d['data']:
            print('  *', ds['title'][:90])
            for r in ds.get('resources', [])[:3]:
                u = r.get('url', '')
                if 'melodi' in u: print('      ', u.split('/file/')[-1][:90])
    except Exception as e: print('  fail', q, str(e)[:70], flush=True)
print('=== registre ===', flush=True)
for q in ['registre installations', 'installations production stockage electricite']:
    try:
        d = json.loads(get('https://www.data.gouv.fr/api/1/datasets/?q=' + urllib.parse.quote(q) + '&page_size=8', tries=6, timeout=120))
        print('q=%s total %s' % (q, d.get('total')), flush=True)
        for ds in d['data']:
            print('  *', ds['title'][:95], '|', ds['slug'][:60])
    except Exception as e: print('  fail', str(e)[:70], flush=True)
