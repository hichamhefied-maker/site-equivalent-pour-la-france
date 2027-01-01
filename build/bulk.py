import sys, json, os, threading, queue
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
from fetch import get
B='https://api.insee.fr/melodi/data/'
CACHE='/home/user/site-equivalent-pour-la-france/raw/melodi_bulk.json'
Q = {
 'nv_med':   'DS_FILOSOFI_CC?TIME_PERIOD=2023&FILOSOFI_MEASURE=MED_SL',
 'pauvre':   'DS_FILOSOFI_CC?TIME_PERIOD=2023&FILOSOFI_MEASURE=PR_MD60',
 'pop_t':    'DS_RP_POPULATION_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&SEX=_T&AGE=_T',
 'pop_65':   'DS_RP_POPULATION_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&SEX=_T&AGE=Y_GE65',
 'pop_lt15': 'DS_RP_POPULATION_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&SEX=_T&AGE=Y_LT15',
 'dip_t':    'DS_RP_DIPLOMES_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&SEX=_T&AGE=Y_GE15&EDUC=_T',
 'dip_sup':  'DS_RP_DIPLOMES_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&SEX=_T&AGE=Y_GE15&EDUC=500T702_RP',
 'dw_t':     'DS_RP_LOGEMENT_PRINC?TIME_PERIOD=2023&RP_MEASURE=DWELLINGS&OCS=_T&CARS=_T&CARPARK=_T&BUILD_END=_T&L_STAY=_T&NOR=_T&NRG_SRC=_T&TDW=_T&TSH=_T',
 'dw_sec':   'DS_RP_LOGEMENT_PRINC?TIME_PERIOD=2023&RP_MEASURE=DWELLINGS&OCS=DW_SEC_DW_OCC&CARS=_T&CARPARK=_T&BUILD_END=_T&L_STAY=_T&NOR=_T&NRG_SRC=_T&TDW=_T&TSH=_T',
 'dw_vac':   'DS_RP_LOGEMENT_PRINC?TIME_PERIOD=2023&RP_MEASURE=DWELLINGS&OCS=DW_VAC&CARS=_T&CARPARK=_T&BUILD_END=_T&L_STAY=_T&NOR=_T&NRG_SRC=_T&TDW=_T&TSH=_T',
 'nav_t':    'DS_RP_NAVETTES_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&AGE=Y_GE15&EMPSTA_ENQ=1&TRANS=_T&WORK_AREA=_T',
 'nav_car':  'DS_RP_NAVETTES_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&AGE=Y_GE15&EMPSTA_ENQ=1&TRANS=5&WORK_AREA=_T',
 'nav_pub':  'DS_RP_NAVETTES_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&AGE=Y_GE15&EMPSTA_ENQ=1&TRANS=6&WORK_AREA=_T',
 'nav_same': 'DS_RP_NAVETTES_PRINC?TIME_PERIOD=2023&RP_MEASURE=POP&AGE=Y_GE15&EMPSTA_ENQ=1&TRANS=_T&WORK_AREA=10',
}
res = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
lock=threading.Lock()
def pull(tag):
    out={}; page=1
    while page<12:
        try:
            d=json.loads(get(B+Q[tag]+'&maxResult=10000&page=%d'%page, tries=7, timeout=300))
        except Exception as e:
            print(tag,'page',page,'FAIL',str(e)[:60],flush=True); return None
        obs=d.get('observations',[])
        for o in obs:
            g=o['dimensions']['GEO']
            if '-COM-' not in g: continue
            v=o['measures']['OBS_VALUE_NIVEAU'].get('value')
            if v is not None: out[g.split('-COM-')[1]]=v
        print('  %-9s p%d rows=%d communes=%d'%(tag,page,len(obs),len(out)),flush=True)
        if len(obs)<10000: break
        page+=1
    return out
todo=[k for k in Q if k not in res]
print('todo:',todo,flush=True)
qq=queue.Queue()
for t in todo: qq.put(t)
def work():
    while True:
        try: t=qq.get_nowait()
        except queue.Empty: return
        r=pull(t)
        if r is not None:
            with lock:
                res[t]=r; json.dump(res,open(CACHE,'w'))
        qq.task_done()
ths=[threading.Thread(target=work,daemon=True) for _ in range(3)]
for t in ths: t.start()
for t in ths: t.join()
print('DONE', {k:len(v) for k,v in res.items()}, flush=True)
