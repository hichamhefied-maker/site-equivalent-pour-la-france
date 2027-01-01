import sys, json
sys.path.insert(0, '.')
from fetch import get
SL = [
 'registre-national-des-installations-de-production-et-de-stockage-delectricite-au-31-12-2022',
 'registre-national-des-installations-de-production-et-de-stockage-delectricite-agrege-au-31-12-2022',
 'registre-national-des-installations-de-production-et-de-stockage-delectricite',
 'registre-national-des-installations-de-production-et-de-stockage-delectricite-agrege',
]
for s in SL:
    try:
        d = json.loads(get('https://www.data.gouv.fr/api/1/datasets/%s/' % s, tries=3, timeout=90))
        print('OK', s[:60], '|', d['title'][:70], flush=True)
        for r in d.get('resources', [])[:10]:
            print('   -', r.get('format'), (r.get('title') or '')[:55], r.get('url', '')[:130])
    except Exception as e:
        print('--', s[:60], str(e)[:60], flush=True)
