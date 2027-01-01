import sys, json, os, threading, queue
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
from fetch import get
B='https://api.insee.fr/melodi/data/'
CACHE='/home/user/site-equivalent-pour-la-france/raw/melodi_bulk2.json'
Q={
 'nais': 'DS_ETAT_CIVIL_NAIS_COMMUNES?TIME_PERIOD=2024&EC_MEASURE=LVB',
 'deces':'DS_ETAT_CIVIL_DECES_COMMUNES?TIME_PERIOD=2024&EC_MEASURE=DTH',
 'mig_new':'DS_RP_MIGRES_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&AGE=Y_GE1&PREV_RES_AREA=20_30',
 'mig_tot':'DS_RP_MIGRES_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&AGE=Y_GE1&PREV_RES_AREA=_T',
}
res=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
lock=threading.Lock()
def pull(tag):
    out={}; page=1
    while page<12:
        try: d=json.loads(get(B+Q[tag]+'&maxResult=10000&page=%d'%page,tries=7,timeout=300))
        except Exception as e: print(tag,'p',page,'FAIL',str(e)[:60],flush=True); return None
        obs=d.get('observations',[])
        for o in obs:
            g=o['dimensions']['GEO']
            if '-COM-' not in g: continue
            v=o['measures']['OBS_VALUE_NIVEAU'].get('value')
            if v is not None: out[g.split('-COM-')[1]]=v
        print('  %-8s p%d rows=%d com=%d'%(tag,page,len(obs),len(out)),flush=True)
        if len(obs)<10000: break
        page+=1
    return out
qq=queue.Queue()
for t in Q:
    if t not in res: qq.put(t)
def work():
    while True:
        try: t=qq.get_nowait()
        except queue.Empty: return
        r=pull(t)
        if r is not None:
            with lock: res[t]=r; json.dump(res,open(CACHE,'w'))
ths=[threading.Thread(target=work,daemon=True) for _ in range(3)]
for t in ths: t.start()
for t in ths: t.join()
print('DONE',{k:len(v) for k,v in res.items()},flush=True)
