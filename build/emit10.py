import sys, json, os
OUT='/home/user/site-equivalent-pour-la-france/site/data'; RAW='/home/user/site-equivalent-pour-la-france/raw/'
W=json.load(open(OUT+'/world.json')); L=json.load(open(OUT+'/lenses.json')); NAT=json.load(open(OUT+'/nation.json'))
F=json.load(open(RAW+'filosofi_dep.json'))
pd=F['pauvre_dep']; nd=F['nvmed_dep']
deps=W['departements']
idx={d['code']:i for i,d in enumerate(deps)}
# indexe par CODE de departement, pas par position : la liste deps n'est pas dans
# l'ordre numerique (2A et 2B sont inseres apres 06), et expandLens lit values[code].
vals={}; nvd=[None]*len(deps)
num=den=0.0; num2=0.0
for d in deps:
    v=pd.get(d['code']); m=nd.get(d['code'])
    if v is not None:
        vals[d['code']]=v; num+=v*d['population']; den+=d['population']; 
    if m is not None: nvd[idx[d['code']]]=m; num2+=m*d['population']
    d.setdefault('stats',{})
    if v is not None: d['stats']['pauvrete']=v
    if m is not None: d['stats']['niveau_vie']=round(m)
nat_pauv=round(num/den,1); nat_nv=round(num2/den)
print('depts avec taux', len(vals), 'national pondere %.1f %%'%nat_pauv, 'nv moy dep %d'%nat_nv, file=sys.stderr)
for l in L['lenses']:
    if l['id']=='pauvrete':
        l['by']='dept'; l['values']=vals; l['domain']=[8,24]
        l['description']=("Part de la population vivant sous le seuil de pauvreté (60 % du niveau de vie médian national), "
                          "par département. L'INSEE ne publie ce taux que pour les communes assez peuplées : il est donc "
                          "cartographié ici au département, où il est complet.")
        l['source']="INSEE-DGFiP-Cnaf-Cnav-CCMSA, Filosofi 2023 (API Melodi, DS_FILOSOFI_CC)"
NAT.setdefault('stats',{})['pauvrete']=nat_pauv
NAT['stats']['niveau_vie']=None
json.dump(W,open(OUT+'/world.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(L,open(OUT+'/lenses.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(NAT,open(OUT+'/nation.json','w'),ensure_ascii=False)
print('ok', os.path.getsize(OUT+'/lenses.json'), file=sys.stderr)
