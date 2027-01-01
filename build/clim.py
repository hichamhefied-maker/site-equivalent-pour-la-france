# -*- coding: utf-8 -*-
"""Normales climatiques 1991-2020 par station Meteo-France (donnees mensuelles BASE/MENS)."""
import os, gzip, csv, json, collections, sys
D='/home/user/site-equivalent-pour-la-france/raw/mf'
VARS={'RR':'rr','NBJTX30':'tx30','NBJGELEE':'gel','TM':'tm','INST':'inst'}
acc=collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0]*13))  # poste -> var -> [12 sommes]+?
cntm=collections.defaultdict(lambda: collections.defaultdict(lambda: [0]*13))
meta={}
files=sorted(f for f in os.listdir(D) if f.endswith('.csv.gz'))
for fi,fn in enumerate(files):
    with gzip.open(os.path.join(D,fn),'rt',encoding='utf-8',errors='replace',newline='') as fh:
        rd=csv.DictReader(fh,delimiter=';')
        for row in rd:
            ym=row.get('AAAAMM') or ''
            if len(ym)!=6: continue
            y=int(ym[:4])
            if y<1991 or y>2020: continue
            m=int(ym[4:6])
            if not 1<=m<=12: continue
            p=row['NUM_POSTE']
            if p not in meta:
                try: meta[p]=(float(row['LAT']),float(row['LON']),float(row['ALTI']))
                except (ValueError,TypeError): meta[p]=None
            if meta[p] is None: continue
            for col,key in VARS.items():
                v=row.get(col)
                if v is None or v=='': continue
                try: v=float(v)
                except ValueError: continue
                acc[p][key][m]+=v; cntm[p][key][m]+=1
    if fi%20==0: print('  %d/%d fichiers'%(fi+1,len(files)),flush=True)

MINY=20
out=[]
stat=collections.Counter()
for p,la_lo_al in meta.items():
    if la_lo_al is None: continue
    la,lo,al=la_lo_al
    if not (41.0<la<51.5 and -5.5<lo<10.0): continue
    rec={'p':p,'lat':la,'lon':lo,'alt':al}
    keep=False
    for key in VARS.values():
        c=cntm[p][key]; a=acc[p][key]
        if all(c[m]>=MINY for m in range(1,13)):
            mois=[a[m]/c[m] for m in range(1,13)]
            if key=='tm': rec['tm']=sum(mois)/12.0
            elif key=='rr': rec['rr']=sum(mois)
            elif key=='gel': rec['gel']=sum(mois)
            elif key=='tx30': rec['tx30']=sum(mois)
            elif key=='inst': rec['inst']=sum(mois)/60.0   # minutes -> heures
            stat[key]+=1; keep=True
    if keep: out.append(rec)
print('stations retenues',len(out))
for k in VARS.values(): print('  %-6s %d stations'%(k,stat[k]))
json.dump(out,open('/home/user/site-equivalent-pour-la-france/raw/clim_stations.json','w'),ensure_ascii=False,separators=(',',':'))
print('clim_stations.json ecrit')
