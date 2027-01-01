import json,time,ssl,urllib.request,urllib.parse,sys
ctx=ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
def get(u,n=5):
    last=None
    for i in range(n):
        try:
            r=urllib.request.Request(u,headers={'User-Agent':'franceciv-build/1.0','Accept':'application/json'})
            return json.load(urllib.request.urlopen(r,context=ctx,timeout=25))
        except Exception as e:
            last=e; time.sleep(0.8)
    return {'_err':str(last)[:90]}
for slug in ['delimitation-des-aires-geographiques-des-siqo',
             'produits-agroalimentaires-sous-signe-officiel-de-qualite-siqo',
             'aires-geographiques-des-aoc-viticoles',
             'donnees-geographiques-des-siqo']:
    d=get('https://www.data.gouv.fr/api/1/datasets/%s/'%slug,3)
    if d.get('title'):
        print('## OK',slug,'|',d['title'])
        for r in d.get('resources',[])[:12]:
            print('   -',r['format'],r['title'][:60],r.get('filesize'),r['url'][:120])
    else:
        print('--',slug,'->',str(d)[:70])
