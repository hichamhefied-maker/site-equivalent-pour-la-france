import sys, json
from fetch import get
q = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv)>2 else 6
d = json.loads(get("https://www.data.gouv.fr/api/1/datasets/?q=%s&page_size=%d" % (q.replace(' ','%20'), n)))
for r in d.get('data',[]):
    print('##', r['title'], '|', r.get('organization',{}).get('name') if r.get('organization') else '')
    print('   id:', r['id'], ' res:', len(r.get('resources',[])))
    for res in r.get('resources',[])[:6]:
        print('     -', res.get('format'), (res.get('title') or '')[:70], res.get('filesize'), res.get('url')[:110])
