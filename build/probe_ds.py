import sys, json
from fetch import get
B='https://api.insee.fr/melodi/data/'
for ds in sys.argv[1:]:
    try:
        d=json.loads(get(B+ds+'?maxResult=1', tries=4, timeout=120))
    except Exception as e:
        print('##',ds,'ERR',str(e)[:60]); continue
    print('##',ds,'count',d.get('paging',{}).get('count'))
    o=d['observations'][0]
    print('   dims:',json.dumps(o['dimensions'],ensure_ascii=False))
    print('   meas:',json.dumps(o['measures'],ensure_ascii=False)[:300])
