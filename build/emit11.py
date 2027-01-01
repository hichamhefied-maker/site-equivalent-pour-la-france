import sys, json, math, pickle, os
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
G=pickle.load(open('grid.pkl','rb')); P=pickle.load(open('world_parts.pkl','rb'))
R,COLS,ROWS=G['R'],G['COLS'],G['ROWS']; N=COLS*ROWS
SQ3=math.sqrt(3.0); HSP=SQ3*R; VSP=1.5*R
OUT='/home/user/site-equivalent-pour-la-france/site/data'; RAW='/home/user/site-equivalent-pour-la-france/raw/'
com=P['com']; hexes_of=P['hexes_of']; water=P['water']
B2=json.load(open(RAW+'melodi_bulk2.json'))
A=json.load(open('aux7.json')); CELLS=A['CELLS']; S=A['S']
def spread(series):
    acc=[0.0]*N; hit=0
    for k,c in enumerate(com):
        v=series.get(c['code'])
        if v is None: continue
        hit+=1
        hs=hexes_of.get(k) or ([CELLS[k]] if CELLS[k]>=0 else [])
        if not hs: continue
        n=len(hs)
        for i in hs: acc[i]+=v/n
    return acc,hit
T={}
for k in B2: T[k],h=spread(B2[k]); print('  %-8s %d communes, total %s'%(k,h,round(sum(T[k]))), file=sys.stderr)
pop=S['pop_t']
solde=[None]*N; newc=[None]*N
for i in range(N):
    if water[i]!=0: continue
    if pop[i]>=400: solde[i]=round((T['nais'][i]-T['deces'][i])/pop[i]*1000,2)
    if T['mig_tot'][i]>=400: newc[i]=round(T['mig_new'][i]/T['mig_tot'][i],4)
def q(v,p):
    s=sorted(x for x in v if x is not None); return s[min(len(s)-1,max(0,int(len(s)*p)))] if s else 0
L=json.load(open(OUT+'/lenses.json'))
NEW=[
 dict(id='solde_naturel',groupe='Société',nom='Naissances moins décès',emoji='👶',
      unit='solde naturel pour 1 000 habitants et par an',format='f1',scale='linear',by='cell',
      ramp=['#5e1b2e','#a33c4a','#d98a6a','#e9e3c9','#8fc08a','#2f8b5a','#0f5e40'],
      domain=[-10,10],values=solde,
      source="INSEE, état civil 2024 (API Melodi, DS_ETAT_CIVIL_NAIS_COMMUNES et DS_ETAT_CIVIL_DECES_COMMUNES) ; population : recensement 2023",
      description="Naissances vivantes moins décès domiciliés en 2024, pour 1 000 habitants. "
                  "Rouge : il meurt plus de monde qu'il n'en naît. Casiers de moins de 400 habitants laissés vides."),
 dict(id='nouveaux',groupe='Société',nom='Nouveaux arrivants',emoji='📦',
      unit="part des habitants qui vivaient ailleurs un an avant",format='pct',scale='linear',by='cell',
      ramp=['#15293a','#1f4a63','#2f7490','#59a3a6','#9fc98f','#dbd98a','#f0b85e'],
      domain=[q(newc,.03),q(newc,.97)],values=newc,
      source="INSEE, recensement 2023 (API Melodi, DS_RP_MIGRES_PRINC)",
      description="Part des habitants d'un an ou plus qui résidaient dans une autre commune un an auparavant. "
                  "Les villes étudiantes et les côtes ressortent."),
]
L['lenses']=[l for l in L['lenses'] if l['id'] not in {d['id'] for d in NEW}]+NEW
json.dump(L,open(OUT+'/lenses.json','w'),ensure_ascii=False,separators=(',',':'))
for d in NEW:
    v=[x for x in d['values'] if x is not None]
    print('  %-14s %d casiers  %s..%s'%(d['id'],len(v),min(v),max(v)), file=sys.stderr)
print('lentilles',len(L['lenses']),os.path.getsize(OUT+'/lenses.json'), file=sys.stderr)
# fiches : solde naturel et nouveaux arrivants par ville / dept
C=json.load(open(OUT+'/cities.json')); W=json.load(open(OUT+'/world.json')); NAT=json.load(open(OUT+'/nation.json'))
import collections
bydep=collections.defaultdict(list)
for cm in com: bydep[cm['codeDepartement']].append(cm['code'])
bycode={c['code']:c for c in com}
def st(codes):
    n=sum(B2['nais'].get(c,0) or 0 for c in codes); d=sum(B2['deces'].get(c,0) or 0 for c in codes)
    p=sum((bycode[c]['population'] or 0) for c in codes if c in bycode)
    mt=sum(B2['mig_tot'].get(c,0) or 0 for c in codes); mn=sum(B2['mig_new'].get(c,0) or 0 for c in codes)
    o={}
    if p>0: o['solde_naturel']=round((n-d)/p*1000,2)
    if mt>0: o['nouveaux']=round(mn/mt,4)
    return o
for c in C:
    c['stats'].update(st([c['code']]))
for d in W['departements']:
    d['stats'].update(st(bydep.get(d['code'],[])))
allc=[cm['code'] for cm in com]
NAT['stats'].update(st(allc))
print('FRANCE solde %.2f pour mille, nouveaux %.1f %%'%(NAT['stats']['solde_naturel'],NAT['stats']['nouveaux']*100), file=sys.stderr)
NAT['sources'].append(["Naissances, décès et migrations résidentielles","INSEE, état civil 2024 et recensement 2023 (API Melodi)","Licence ouverte"])
json.dump(C,open(OUT+'/cities.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(W,open(OUT+'/world.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(NAT,open(OUT+'/nation.json','w'),ensure_ascii=False)
