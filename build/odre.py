import sys, json, urllib.parse
sys.path.insert(0, '.')
from fetch import get
for q in ['odre', 'reseaux energies', 'registre electricite', 'production electricite']:
    try:
        d = json.loads(get('https://www.data.gouv.fr/api/1/datasets/?q=' + urllib.parse.quote(q) + '&page_size=8', tries=8, timeout=120))
        print('### q=%s total %s' % (q, d.get('total')), flush=True)
        for ds in d['data']:
            print('  *', ds['title'][:92], '|', (ds.get('organization') or {}).get('name', '?')[:26])
            for r in ds.get('resources', [])[:4]:
                if (r.get('format') or '') in ('csv', 'geojson', 'json', 'xlsx'):
                    print('      ', r.get('format'), (r.get('title') or '')[:45], r.get('url', '')[:110])
    except Exception as e: print('### q=%s FAIL %s' % (q, str(e)[:70]), flush=True)
