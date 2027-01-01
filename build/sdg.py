import sys, json, urllib.parse
sys.path.insert(0,'.')
from fetch import get
for q in sys.argv[1:]:
    u='https://www.data.gouv.fr/api/1/datasets/?q='+urllib.parse.quote(q)+'&page_size=5'
    try: d=json.loads(get(u,tries=8,timeout=90))
    except Exception as e: print('\n###',q,'FAIL',e); continue
    print('\n###',q,'-> total',d.get('total'))
    for ds in d['data']:
        print(' *',ds['title'][:88],'|',(ds.get('organization') or {}).get('name','?')[:26])
        for r in ds.get('resources',[])[:5]:
            if (r.get('format') or '') in ('csv','xls','xlsx','zip','json','geojson','parquet'):
                print('    -',r.get('format'),(r.get('title') or '')[:50],r.get('url','')[:115])
