import sys, json, math, pickle, os, collections
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
G=pickle.load(open('grid.pkl','rb')); P=pickle.load(open('world_parts.pkl','rb'))
R,COLS,ROWS=G['R'],G['COLS'],G['ROWS']; N=COLS*ROWS
OUT='/home/user/site-equivalent-pour-la-france/site/data'; RAW='/home/user/site-equivalent-pour-la-france/raw/'
com=P['com']; hexes_of=P['hexes_of']; water=P['water']
A=json.load(open('aux7.json')); S=A['S']; CAND=A['CAND']; CELLS=A['CELLS']
B=json.load(open(RAW+'melodi_bulk.json')); EL=json.load(open(RAW+'elec22.json'))
W=json.load(open(OUT+'/world.json')); C=json.load(open(OUT+'/cities.json'))
L=json.load(open(OUT+'/lenses.json')); NAT=json.load(open(OUT+'/nation.json'))

# ---------- moyenne ponderee d'une serie communale (pour les medianes) ----------
def wmean(series):
    num=[0.0]*N; den=[0.0]*N
    for k,c in enumerate(com):
        v=series.get(c['code'])
        if v is None: continue
        p=c['population'] or 0
        if p<=0: continue
        hs=hexes_of.get(k) or ([CELLS[k]] if CELLS[k]>=0 else [])
        if not hs: continue
        n=len(hs)
        for i in hs: num[i]+=v*p/n; den[i]+=p/n
    return [ (num[i]/den[i] if den[i]>=150 else None) for i in range(N) ]

nvm=wmean(B['nv_med']); pau=wmean(B['pauvre'])

def ratio(a,b,minden):
    A_,B_=S[a],S[b]
    return [ (round(A_[i]/B_[i],4) if (water[i]==0 and B_[i]>=minden) else None) for i in range(N) ]

vals={
 'age65':  ratio('pop_65','pop_t',150),
 'jeunes': ratio('pop_lt15','pop_t',150),
 'diplome':ratio('dip_sup','dip_t',150),
 'secondaires': ratio('dw_sec','dw_t',80),
 'vacants': ratio('dw_vac','dw_t',80),
 'voiture': ratio('nav_car','nav_t',80),
 'transports': ratio('nav_pub','nav_t',80),
 'sur_place': ratio('nav_same','nav_t',80),
}
# elections
hc=A['hx_cand']; hmac=A['hx_mac']; hlp=A['hx_lp']; habs=A['hx_abs']; hins=A['hx_ins']
t2v=[None]*N; t1w=[None]*N; absv=[None]*N
for i in range(N):
    if water[i]!=0: continue
    if hmac[i]+hlp[i] >= 120: t2v[i]=round(hmac[i]/(hmac[i]+hlp[i]),4)
    tot=sum(hc[i])
    if tot>=120:
        t1w[i]=max(range(len(CAND)), key=lambda j: hc[i][j])
    if hins[i]>=150: absv[i]=round(habs[i]/hins[i],4)
vals['t2_2022']=t2v; vals['t1_2022']=t1w; vals['abstention']=absv
vals['niveau_vie']=[ (round(v) if v is not None else None) for v in nvm ]
vals['pauvrete']=[ (round(v,2) if v is not None else None) for v in pau ]

def q(v,p):
    s=sorted(x for x in v if x is not None)
    return s[min(len(s)-1,max(0,int(len(s)*p)))] if s else 0

GREEN=['#123b2e','#2f7a5c','#b7c45a','#e8933f','#c9372c','#7d1d1d']
BLUE =['#10243a','#1d4e6e','#2f7fa0','#62b0bd','#a8d8d2','#e6f2ea']
WARM =['#1d2a3a','#2c4f6b','#4e7e8e','#8fae8a','#d6c279','#e8933f','#c9372c']
PURP =['#1b1630','#39265c','#5e3a86','#8f5aa8','#c089bd','#e8c3d8','#f7e9ef']
MONEY=['#2a1d10','#5c3f1d','#8c6a2a','#b99a48','#d9c47c','#efe3b4','#fbf6e2']
SEC  =['#15293a','#1f4a63','#2f7490','#59a3a6','#9fc98f','#dbd98a','#f0b85e','#d97a3a']
DIVM =['#7d1d1d','#b5422f','#dd8f5f','#efe3c6','#8fb6d8','#3f78aa','#1b4570']   # Le Pen -> Macron

NEW=[
 dict(id='niveau_vie',groupe='Niveau de vie',nom='Niveau de vie médian',emoji='💶',unit='€ par an et par unité de consommation',
      format='eur',scale='linear',ramp=MONEY,
      domain=[q(vals['niveau_vie'],.03),q(vals['niveau_vie'],.97)],
      source="INSEE-DGFiP-Cnaf-Cnav-CCMSA, Filosofi 2023 (API Melodi, DS_FILOSOFI_CC)",
      description="Médiane communale du niveau de vie, moyennée sur les communes du casier en les pondérant par leur population. "
                  "Le niveau de vie est le revenu disponible du ménage divisé par son nombre d'unités de consommation. "
                  "L'INSEE ne publie pas la médiane des très petites communes : les casiers concernés restent vides."),
 dict(id='pauvrete',groupe='Niveau de vie',nom='Taux de pauvreté',emoji='🪫',unit='part de la population sous 60 % du niveau de vie médian',
      format='pct100',scale='linear',ramp=GREEN,domain=[6,30],
      source="INSEE-DGFiP-Cnaf-Cnav-CCMSA, Filosofi 2023 (API Melodi, DS_FILOSOFI_CC)",
      description="Part de la population vivant sous le seuil de pauvreté (60 % du niveau de vie médian national). "
                  "L'INSEE ne diffuse ce taux que pour les communes assez peuplées : la carte est donc lacunaire hors des villes."),
 dict(id='age65',groupe='Société',nom='65 ans et plus',emoji='👵',unit='part de la population',format='pct',scale='linear',
      ramp=PURP,domain=[q(vals['age65'],.03),q(vals['age65'],.97)],
      source="INSEE, recensement 2023 (API Melodi, DS_RP_POPULATION_PRINC)",
      description="Part des habitants de 65 ans ou plus."),
 dict(id='jeunes',groupe='Société',nom='Moins de 15 ans',emoji='🧒',unit='part de la population',format='pct',scale='linear',
      ramp=['#2a1a2e','#4b3a63','#3f7a8c','#5fae8a','#b7d87a','#f0e9a8'],
      domain=[q(vals['jeunes'],.03),q(vals['jeunes'],.97)],
      source="INSEE, recensement 2023 (API Melodi, DS_RP_POPULATION_PRINC)",
      description="Part des habitants de moins de 15 ans."),
 dict(id='diplome',groupe='Société',nom='Diplômés du supérieur',emoji='🎓',unit='part des 15 ans et plus non scolarisés',
      format='pct',scale='linear',ramp=BLUE,domain=[q(vals['diplome'],.03),q(vals['diplome'],.97)],
      source="INSEE, recensement 2023 (API Melodi, DS_RP_DIPLOMES_PRINC)",
      description="Part des 15 ans ou plus titulaires d'un diplôme de l'enseignement supérieur (bac+2 et au-delà)."),
 dict(id='secondaires',groupe='Logement',nom='Résidences secondaires',emoji='🏖',unit='part des logements',format='pct',scale='linear',
      ramp=SEC,domain=[0,0.6],
      source="INSEE, recensement 2023 (API Melodi, DS_RP_LOGEMENT_PRINC)",
      description="Part des résidences secondaires et logements occasionnels dans l'ensemble des logements. "
                  "La carte dessine le littoral, la montagne et les campagnes de villégiature."),
 dict(id='vacants',groupe='Logement',nom='Logements vacants',emoji='🪟',unit='part des logements',format='pct',scale='linear',
      ramp=GREEN,domain=[0.03,0.22],
      source="INSEE, recensement 2023 (API Melodi, DS_RP_LOGEMENT_PRINC)",
      description="Part des logements vacants. Un taux élevé signale souvent un parc ancien et un marché peu tendu."),
 dict(id='voiture',groupe='Mobilité',nom='Voiture pour aller travailler',emoji='🚗',unit='part des actifs occupés',format='pct',scale='linear',
      ramp=['#10243a','#24506b','#4e8090','#9ab488','#d8c06a','#d4742f','#9e3a1e'],
      domain=[0.2,0.92],
      source="INSEE, recensement 2023 (API Melodi, DS_RP_NAVETTES_PRINC)",
      description="Part des actifs occupés qui se rendent au travail en voiture."),
 dict(id='transports',groupe='Mobilité',nom='Transports en commun',emoji='🚇',unit='part des actifs occupés',format='pct',scale='linear',
      ramp=['#121c2b','#1f3f5e','#2f6f93','#4ea3b0','#8fd0bb','#dcefd6'],domain=[0,0.5],
      source="INSEE, recensement 2023 (API Melodi, DS_RP_NAVETTES_PRINC)",
      description="Part des actifs occupés qui vont travailler en transports en commun."),
 dict(id='sur_place',groupe='Mobilité',nom='Travaillent dans leur commune',emoji='🏠',unit='part des actifs occupés',format='pct',scale='linear',
      ramp=WARM,domain=[0.1,0.75],
      source="INSEE, recensement 2023 (API Melodi, DS_RP_NAVETTES_PRINC)",
      description="Part des actifs occupés dont le lieu de travail est leur commune de résidence."),
 dict(id='t2_2022',groupe='Élections',nom='2022, 2e tour : Macron / Le Pen',emoji='🗳',unit='voix Macron sur les suffrages exprimés',
      format='pct',scale='linear',ramp=DIVM,domain=[0.25,0.75],
      source="Ministère de l'intérieur, élection présidentielle du 24 avril 2022, résultats définitifs par commune",
      description="Part d'Emmanuel Macron dans les suffrages exprimés au second tour. "
                  "Bleu : Macron en tête ; rouge : Marine Le Pen en tête. Le blanc du milieu est exactement 50 %."),
 dict(id='t1_2022',groupe='Élections',nom='2022, 1er tour : qui arrive en tête',emoji='🏁',unit='candidat arrivé en tête',
      format='cat',scale='cat',
      cats=[{'nom':'Macron','col':'#f0a73a'},{'nom':'Le Pen','col':'#2f4f8f'},{'nom':'Mélenchon','col':'#c2362c'},
            {'nom':'Zemmour','col':'#6d4b8f'},{'nom':'Pécresse','col':'#3f7fb5'},{'nom':'Jadot','col':'#4e9e52'},
            {'nom':'Lassalle','col':'#b98a3e'},{'nom':'Roussel','col':'#9e2b2b'},{'nom':'Dupont-Aignan','col':'#5f7f9e'},
            {'nom':'Hidalgo','col':'#d6618f'},{'nom':'Poutou','col':'#7a3030'},{'nom':'Arthaud','col':'#8f3b3b'}],
      domain=[0,11],ramp=['#f0a73a','#2f4f8f'],
      source="Ministère de l'intérieur, élection présidentielle du 10 avril 2022, résultats définitifs par commune",
      description="Candidat arrivé en tête au premier tour dans le casier, voix agrégées sur les communes du casier."),
 dict(id='abstention',groupe='Élections',nom='Abstention au 1er tour',emoji='🚫',unit='part des inscrits',format='pct',scale='linear',
      ramp=['#123b2e','#2f7a5c','#b7c45a','#e8933f','#c9372c','#7d1d1d'],domain=[0.12,0.38],
      source="Ministère de l'intérieur, élection présidentielle du 10 avril 2022, résultats définitifs par commune",
      description="Part des inscrits qui ne sont pas allés voter au premier tour."),
]
keep=[l for l in L['lenses'] if l['id'] not in {d['id'] for d in NEW}]
for d in NEW:
    d['by']='cell'; d['values']=vals[d['id']]
L['lenses']=keep+NEW
json.dump(L,open(OUT+'/lenses.json','w'),ensure_ascii=False,separators=(',',':'))
print('lentilles:',len(L['lenses']), os.path.getsize(OUT+'/lenses.json'), file=sys.stderr)
for d in NEW:
    v=[x for x in d['values'] if x is not None]
    print('  %-12s %5d casiers  min %s max %s'%(d['id'],len(v),min(v) if v else '-',max(v) if v else '-'), file=sys.stderr)
