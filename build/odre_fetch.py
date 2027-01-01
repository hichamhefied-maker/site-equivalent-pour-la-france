import sys, json, urllib.parse, time
sys.path.insert(0, '.')
from fetch import get
D = 'registre-national-installation-production-stockage-electricite-agrege'
B = 'https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/%s/records?' % D
SEL = 'nominstallation,codeinseecommune,commune,departement,filiere,technologie,puismaxinstallee,datemiseenservice_date,nbgroupes'
out = []
off = 0
while off < 9000:
    u = (B + 'where=' + urllib.parse.quote('puismaxinstallee>=10000')
         + '&select=' + urllib.parse.quote(SEL) + '&order_by=' + urllib.parse.quote('puismaxinstallee DESC')
         + '&limit=100&offset=%d' % off)
    try:
        d = json.loads(get(u, tries=6, timeout=120))
    except Exception as e:
        print('offset %d fail %s' % (off, str(e)[:70]), flush=True); break
    r = d.get('results', [])
    out.extend(r)
    print('  %d records' % len(out), flush=True)
    if len(r) < 100: break
    off += 100
json.dump(out, open('/home/user/site-equivalent-pour-la-france/raw/odre_installations.json', 'w'), ensure_ascii=False)
print('total', len(out), flush=True)
