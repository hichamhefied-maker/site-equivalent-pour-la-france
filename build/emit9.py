import sys, json, pickle, collections
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
OUT='/home/user/site-equivalent-pour-la-france/site/data'; RAW='/home/user/site-equivalent-pour-la-france/raw/'
P=pickle.load(open('world_parts.pkl','rb')); com=P['com']
B=json.load(open(RAW+'melodi_bulk.json')); EL=json.load(open(RAW+'elec22.json'))
W=json.load(open(OUT+'/world.json')); C=json.load(open(OUT+'/cities.json')); NAT=json.load(open(OUT+'/nation.json'))
CAND=['MACRON','LE PEN','MÉLENCHON','ZEMMOUR','PÉCRESSE','JADOT','LASSALLE','ROUSSEL','DUPONT-AIGNAN','HIDALGO','POUTOU','ARTHAUD']
LBL={'MACRON':'Macron','LE PEN':'Le Pen','MÉLENCHON':'Mélenchon','ZEMMOUR':'Zemmour','PÉCRESSE':'Pécresse','JADOT':'Jadot',
     'LASSALLE':'Lassalle','ROUSSEL':'Roussel','DUPONT-AIGNAN':'Dupont-Aignan','HIDALGO':'Hidalgo','POUTOU':'Poutou','ARTHAUD':'Arthaud'}
bycode={c['code']:c for c in com}
def g(k,code):
    v=B[k].get(code); return v
RAT=[('age65','pop_65','pop_t'),('jeunes','pop_lt15','pop_t'),('diplome','dip_sup','dip_t'),
     ('secondaires','dw_sec','dw_t'),('vacants','dw_vac','dw_t'),
     ('voiture','nav_car','nav_t'),('transports','nav_pub','nav_t'),('sur_place','nav_same','nav_t')]
def stats_for(codes):
    o={}
    for name,a,b in RAT:
        na=sum(B[a].get(c,0) or 0 for c in codes); nb=sum(B[b].get(c,0) or 0 for c in codes)
        if nb>0: o[name]=round(na/nb,4)
    num=0.0; den=0.0
    for c in codes:
        v=B['nv_med'].get(c); p=(bycode.get(c) or {}).get('population') or 0
        if v is not None and p>0: num+=v*p; den+=p
    if den>0: o['niveau_vie']=round(num/den)
    num=0.0; den=0.0
    for c in codes:
        v=B['pauvre'].get(c); p=(bycode.get(c) or {}).get('population') or 0
        if v is not None and p>0: num+=v*p; den+=p
    if den>0: o['pauvrete']=round(num/den,1)
    # elections
    ins=abst=exp1=0; cc=collections.Counter(); mac=lp=exp2=0
    for c in codes:
        r=EL['t1'].get(c)
        if r:
            ins+=r['ins']; abst+=r['abst']; exp1+=r['exp']
            for k,v in r['c'].items(): cc[k]+=v
        r2=EL['t2'].get(c)
        if r2:
            mac+=r2['c'].get('MACRON',0); lp+=r2['c'].get('LE PEN',0); exp2+=r2['exp']
    if exp1>0:
        o['elec']={'ins':ins,'abst':round(abst/ins,4) if ins else None,
                   't1':[[LBL.get(k,k),round(v/exp1,4)] for k,v in cc.most_common(6)],
                   't2':[round(mac/(mac+lp),4),round(lp/(mac+lp),4)] if mac+lp>0 else None}
    return o
nc=0
for c in C:
    s=stats_for([c['code']])
    if s: c['stats']=s; nc+=1
print('villes enrichies',nc,'/',len(C), file=sys.stderr)
bydep=collections.defaultdict(list)
for cm in com: bydep[cm['codeDepartement']].append(cm['code'])
nd=0
for d in W['departements']:
    s=stats_for(bydep.get(d['code'],[]))
    if s: d['stats']=s; nd+=1
print('departements enrichis',nd,'/',len(W['departements']), file=sys.stderr)
NAT['stats']=stats_for([cm['code'] for cm in com])
print('FRANCE', json.dumps({k:v for k,v in NAT['stats'].items() if k!='elec'},ensure_ascii=False), file=sys.stderr)
print('  elec T1', NAT['stats']['elec']['t1'][:4], 'abst', NAT['stats']['elec']['abst'], 'T2', NAT['stats']['elec']['t2'], file=sys.stderr)
NAT['sources']=NAT.get('sources',[])+[
 ["Élection présidentielle 2022 (résultats par commune)","Ministère de l'intérieur, résultats définitifs des 10 et 24 avril 2022","Licence ouverte"],
 ["Niveau de vie et pauvreté","INSEE-DGFiP-Cnaf-Cnav-CCMSA, Filosofi 2023 (API Melodi)","Licence ouverte"],
 ["Âge, diplômes, logement, déplacements domicile-travail","INSEE, recensement 2023 (API Melodi)","Licence ouverte"],
]
json.dump(C,open(OUT+'/cities.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(W,open(OUT+'/world.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(NAT,open(OUT+'/nation.json','w'),ensure_ascii=False)
import os
for f in ('cities.json','world.json','nation.json','lenses.json'): print(' ',f,os.path.getsize(OUT+'/'+f), file=sys.stderr)
