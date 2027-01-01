import sys, json, urllib.parse
sys.path.insert(0, '.')
from fetch import get
def j(u, **kw):
    return json.loads(get(u, **kw))

print('--- orgs insee ---', flush=True)
try:
    d = j('https://www.data.gouv.fr/api/1/organizations/?q=insee&page_size=5', tries=6, timeout=90)
    for o in d['data']: print(' ', o['id'], o['name'], o.get('metrics', {}).get('datasets'))
except Exception as e: print('fail', e)

for q in ['registre', 'emploi', 'eolien', 'nucleaire', 'revenus']:
    print('--- q=%s ---' % q, flush=True)
    try:
        d = j('https://www.data.gouv.fr/api/1/datasets/?q=' + q + '&page_size=8', tries=6, timeout=90)
        print('  total', d.get('total'))
        for ds in d['data']:
            print('  *', ds['title'][:85], '|', (ds.get('organization') or {}).get('name', '?')[:24], '|', ds['slug'][:50])
    except Exception as e: print('  fail', e)
