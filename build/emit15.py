# -*- coding: utf-8 -*-
"""Lentilles vignoble / terroirs + fichier terroirs.json."""
import sys, json, math, pickle, collections
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
G=pickle.load(open('grid.pkl','rb')); P=pickle.load(open('world_parts.pkl','rb'))
COLS,ROWS=G['COLS'],G['ROWS']; N=COLS*ROWS
OUT='/home/user/site-equivalent-pour-la-france/site/data'
water=P['water']
S=json.load(open('siqo_hex.json')); A=S['attrs']; H=S['hits']

def isvin(a):
    c=a['cat']
    if any(t.strip().startswith('Vin') for t in c.split(',')): return True
    return c.startswith('Eaux-de-vie de vin') or c.startswith('Eaux-de-vie de marc')
VIN=[1 if isvin(a) else 0 for a in A]
# categorie courte pour l'affichage des non-vins
def fam(a):
    c=a['cat'].lower()
    for mot,lib in [('pâte','Fromage'),('fromage','Fromage'),('beurre','Produit laitier'),
                    ('crème','Produit laitier'),('lait','Produit laitier'),
                    ('bovin','Viande'),('ovin','Viande'),('porc','Viande'),('caprin','Viande'),
                    ('chèvre','Viande'),('volaille','Viande'),('palmipède','Viande'),
                    ('viande','Viande'),('salaison','Charcuterie'),('charcuterie','Charcuterie'),
                    ('jambon','Charcuterie'),('eaux-de-vie','Eau-de-vie'),('cidre','Cidre et poiré'),
                    ('poiré','Cidre et poiré'),('bière','Bière'),('miel','Miel'),('huile','Huile'),
                    ('olive','Olive'),('fruit','Fruits et légumes'),('légume','Fruits et légumes'),
                    ('bulbe','Fruits et légumes'),('pomme','Fruits et légumes'),('noix','Fruits et légumes'),
                    ('mollusque','Produit de la mer'),('poisson','Produit de la mer'),
                    ('crustacé','Produit de la mer'),('sel','Sel'),('farine','Céréales et pains'),
                    ('pain','Céréales et pains'),('céréale','Céréales et pains'),('riz','Céréales et pains'),
                    ('lentille','Fruits et légumes'),('foin','Autre'),('plante','Autre')]:
        if mot in c: return lib
    return 'Autre'
FAM=[('Vin' if VIN[k] else fam(a)) for k,a in enumerate(A)]

nvin=[None]*N; nter=[None]*N
for i in range(N):
    if water[i]: continue
    nvin[i]=0; nter[i]=0
for k,v in H.items():
    i=int(k)
    if water[i]: continue
    nvin[i]=sum(VIN[j] for j in v)
    nter[i]=len(v)-nvin[i]

L=json.load(open(OUT+'/lenses.json')); lenses=L['lenses']
NEW=[
 dict(id='vignoble',groupe='Terroirs',nom='Appellations viticoles',emoji='\U0001F347',
      unit='AOC/IGP par casier',format='i',scale='log',by='cell',values=nvin,domain=[1,60],
      ramp=['#1b1420','#3a1f33','#5e2a3f','#86363f','#a8553c','#c98a45','#efd27a'],
      source='INAO — délimitation des aires géographiques des SIQO (30 novembre 2026)',
      description='Nombre d’appellations viticoles (AOC et IGP) dont l’aire délimitée touche le casier. '
                  'Un casier de Bourgogne peut en compter plus de cent : chaque climat y est une appellation à part.'),
 dict(id='terroirs',groupe='Terroirs',nom='Terroirs non viticoles',emoji='\U0001F9C0',
      unit='AOC/IGP par casier',format='i',scale='log',by='cell',values=nter,domain=[1,20],
      ramp=['#15191c','#223129','#2f4a33','#4a6b3b','#7d8c43','#b5a550','#ecdd94'],
      source='INAO — délimitation des aires géographiques des SIQO (30 novembre 2026)',
      description='Fromages, viandes, charcuteries, fruits, huiles, miels, cidres… : les appellations '
                  'non viticoles dont l’aire touche le casier.'),
]
have={x['id']:i for i,x in enumerate(lenses)}
for n in NEW:
    if n['id'] in have: lenses[have[n['id']]]=n
    else: lenses.append(n)
json.dump(L,open(OUT+'/lenses.json','w'),ensure_ascii=False,separators=(',',':'))
print('lenses.json',len(lenses),'lentilles')

json.dump({'apps':[{'d':a['denom'],'s':a['signe'],'f':FAM[k],'v':VIN[k]} for k,a in enumerate(A)],
           'hits':H},
          open(OUT+'/terroirs.json','w'),ensure_ascii=False,separators=(',',':'))
import os
print('terroirs.json',os.path.getsize(OUT+'/terroirs.json'),'octets')
print('appellations : %d viticoles, %d autres'%(sum(VIN),len(A)-sum(VIN)))
c=collections.Counter(FAM)
print({k:v for k,v in c.most_common()})
v=[x for x in nvin if x]
print('casiers avec au moins une AOC viticole :',len(v),'  max',max(v))
