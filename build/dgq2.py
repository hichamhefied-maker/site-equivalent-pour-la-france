import json,time,ssl,urllib.request,urllib.parse
ctx=ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
def get(u):
    for i in range(8):
        try:
            r=urllib.request.Request(u,headers={'User-Agent':'franceciv-build/1.0','Accept':'application/json'})
            return json.load(urllib.request.urlopen(r,context=ctx,timeout=50))
        except Exception as e:
            last=e; time.sleep(1+i)
    return {'_err':str(last)}
# 1. organisation INAO
for slug in ['institut-national-de-l-origine-et-de-la-qualite','inao']:
    d=get('https://www.data.gouv.fr/api/1/organizations/%s/datasets/?page_size=50'%slug)
    if d.get('data'):
        print('ORG',slug,len(d['data']))
        for x in d['data']:
            print('  #',x['title'][:80])
            for r in x.get('resources',[])[:3]:
                print('     -',r['format'],r['title'][:50],r.get('filesize'),r['url'][:120])
        break
    else:
        print('org',slug,'->',str(d)[:120])
# 2. recherche v2
for q in ['vigne','viticole','AOC','INAO','vignoble']:
    d=get('https://www.data.gouv.fr/api/2/datasets/search/?q=%s&page_size=5'%urllib.parse.quote(q))
    print('=== v2',q,'->',len(d.get('data',[])) if 'data' in d else str(d)[:80])
    for x in d.get('data',[])[:5]:
        print('  #',x['title'][:80],'|',(x.get('organization') or {}).get('name','')[:40])
