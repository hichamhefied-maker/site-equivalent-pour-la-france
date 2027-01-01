import sys, json
from fetch import get
for slug in sys.argv[1:]:
    try:
        r = json.loads(get("https://www.data.gouv.fr/api/1/datasets/%s/" % slug))
    except Exception as e:
        print('##', slug, 'ERR', e); continue
    print('##', r['title'], '|', (r.get('organization') or {}).get('name'))
    for res in r.get('resources', []):
        print('   -', res.get('format'), '|', (res.get('title') or '')[:75], '|', res.get('filesize'), '|', res.get('url')[:130])
