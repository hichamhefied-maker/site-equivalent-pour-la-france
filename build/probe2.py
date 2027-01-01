import sys, json, urllib.parse
sys.path.insert(0, '.')
from fetch import get
def j(u): return json.loads(get(u, tries=8, timeout=120))
org = None
for q in ['institut national de la statistique']:
    try:
        d = j('https://www.data.gouv.fr/api/1/organizations/?q=' + urllib.parse.quote(q) + '&page_size=5')
        for o in d['data']:
            print('ORG', o['id'], o['name'][:60], o.get('metrics', {}).get('datasets'))
            if 'statistique' in o['name'].lower(): org = o['id']
    except Exception as e: print('orgfail', e)
print('using org', org, flush=True)
if org:
    for q in ['emploi', 'activite', 'revenu', 'aires']:
        try:
            d = j('https://www.data.gouv.fr/api/1/datasets/?organization=%s&q=%s&page_size=10' % (org, urllib.parse.quote(q)))
            print('--- INSEE q=%s total %s' % (q, d.get('total')), flush=True)
            for ds in d['data']:
                print('  *', ds['title'][:95])
                for r in ds.get('resources', [])[:4]:
                    if (r.get('format') or '') in ('csv', 'zip', 'xlsx', 'xls', 'parquet'):
                        print('      ', r.get('format'), (r.get('title') or '')[:45], r.get('url', '')[:115])
        except Exception as e: print('  fail', q, e)
