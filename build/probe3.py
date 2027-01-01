import sys, json, urllib.parse
sys.path.insert(0, '.')
from fetch import get
ORG = '534fff81a3a7292c64a77e5c'
d = json.loads(get('https://www.data.gouv.fr/api/1/datasets/?organization=%s&q=emploi&page_size=10' % ORG, tries=8, timeout=120))
for ds in d['data']:
    t = ds['title']
    if 'EMP2' in t or 'dossier complet' in t.lower() or 'EMP3' in t:
        print('=== ', t[:100])
        print('    slug', ds['slug'])
        for r in ds.get('resources', []):
            print('     -', r.get('format'), '|', (r.get('title') or '')[:60], '|', r.get('url', '')[:130])
