import sys, json, urllib.parse
sys.path.insert(0,'.')
from fetch import get
qs = sys.argv[1:]
for q in qs:
    u = 'https://www.data.gouv.fr/api/1/datasets/?q=' + urllib.parse.quote(q) + '&page_size=6'
    try:
        d = json.loads(get(u, tries=3, timeout=60))
    except Exception as e:
        print('##', q, 'FAIL', e); continue
    print('\n### QUERY:', q, '-> total', d.get('total'))
    for ds in d.get('data', []):
        print('  *', ds['title'][:95], '| org:', (ds.get('organization') or {}).get('name','?')[:30], '| id:', ds['id'])
        for r in ds.get('resources', [])[:6]:
            print('      -', r.get('format'), (r.get('title') or '')[:60], r.get('url','')[:120])
