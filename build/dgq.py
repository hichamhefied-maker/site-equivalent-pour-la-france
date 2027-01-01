import sys,json,time,ssl,urllib.request
import urllib.parse
ctx=ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
def get(u):
    for i in range(10):
        try:
            r=urllib.request.Request(u,headers={'User-Agent':'franceciv-build/1.0','Accept':'application/json'})
            return json.load(urllib.request.urlopen(r,context=ctx,timeout=60))
        except Exception as e:
            time.sleep(1.5+i)
    return None
for q in sys.argv[1:]:
    print('===',q)
    d=get('https://www.data.gouv.fr/api/1/datasets/?q='+urllib.parse.quote(q)+'&page_size=6')
    if not d: print('  (echec)'); continue
    for x in d.get('data',[]):
        print('##',x['title'],'|',(x.get('organization') or {}).get('name',''))
        for r in x.get('resources',[])[:5]:
            print('   -',r['format'],r['title'][:55],r.get('filesize'),r['url'][:115])
