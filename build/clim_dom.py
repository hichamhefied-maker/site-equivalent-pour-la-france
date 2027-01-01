# -*- coding: utf-8 -*-
"""Normales 1991-2020 outre-mer -> casiers des encarts."""
import os, gzip, csv, json, math, collections, pickle
D='/home/user/site-equivalent-pour-la-france/raw/mfdom'
MAP={'971':'971','972':'972','973':'973','974':'974','985':'976'}
VARS={'RR':'rr','NBJTX30':'tx30','NBJGELEE':'gel','TM':'tm','INST':'inst'}
MINY=15
st=collections.defaultdict(list)
for fn in sorted(os.listdir(D)):
    if not fn.endswith('.csv.gz'): continue
    dep=MAP[fn.split('_')[1].split('.')[0]]
    acc=collections.defaultdict(lambda: collections.defaultdict(lambda:[0.0]*13))
    cnt=collections.defaultdict(lambda: collections.defaultdict(lambda:[0]*13))
    meta={}
    with gzip.open(os.path.join(D,fn),'rt',encoding='utf-8',errors='replace',newline='') as fh:
        for row in csv.DictReader(fh,delimiter=';'):
            ym=row.get('AAAAMM') or ''
            if len(ym)!=6: continue
            y=int(ym[:4]); m=int(ym[4:6])
            if y<1991 or y>2020 or not 1<=m<=12: continue
            p=row['NUM_POSTE']
            if p not in meta:
                try: meta[p]=(float(row['LAT']),float(row['LON']),float(row['ALTI']))
                except (ValueError,TypeError): meta[p]=None
            if meta[p] is None: continue
            for col,key in VARS.items():
                v=row.get(col)
                if not v: continue
                try: v=float(v)
                except ValueError: continue
                acc[p][key][m]+=v; cnt[p][key][m]+=1
    for p,ll in meta.items():
        if ll is None: continue
        la,lo,al=ll
        rec={'lat':la,'lon':lo,'alt':al}; keep=False
        for key in VARS.values():
            c=cnt[p][key]; a=acc[p][key]
            if all(c[m]>=MINY for m in range(1,13)):
                mois=[a[m]/c[m] for m in range(1,13)]
                rec[key]= sum(mois)/12.0 if key in ('tm',) else (sum(mois)/60.0 if key=='inst' else sum(mois))
                keep=True
        if keep: st[dep].append(rec)
for d in sorted(st):
    n=collections.Counter()
    for r in st[d]:
        for k in VARS.values():
            if k in r: n[k]+=1
    print(d,len(st[d]),'postes ',dict(n))
json.dump({k:v for k,v in st.items()},open('/home/user/site-equivalent-pour-la-france/raw/clim_dom.json','w'),separators=(',',':'))
