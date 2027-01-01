# -*- coding: utf-8 -*-
"""Ajoute les lentilles climat + monuments, ecrit wonders.json, enrichit villes/departements/nation."""
import sys, json, math, pickle, collections
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
G=pickle.load(open('grid.pkl','rb')); P=pickle.load(open('world_parts.pkl','rb'))
COLS,ROWS=G['COLS'],G['ROWS']; N=COLS*ROWS
OUT='/home/user/site-equivalent-pour-la-france/site/data'
water=P['water']; com=P['com']; hexes_of=P['hexes_of']
CL=json.load(open('clim_hex.json'))
MH=json.load(open('mh_hex.json'))
L=json.load(open(OUT+'/lenses.json'))
lenses=L['lenses']
have={x['id'] for x in lenses}

def rnd(v,k):   return None if v is None else round(v,k)

NEW=[
 dict(id='temperature',groupe='Climat',nom='Température moyenne',emoji='\U0001F321',unit='°C',
      format='f1',scale='lin',by='cell',values=[rnd(v,1) for v in CL['tm']],domain=[4.0,16.0],
      ramp=['#2b4a8c','#4d84b8','#8fc0cf','#d8dfb0','#e8b46a','#d2663c','#9e2b2b'],
      source='Météo-France, données climatologiques mensuelles 1991-2020 (1 684 postes)',
      description='Température moyenne annuelle, normale 1991-2020. Interpolée depuis les postes Météo-France : régression sur l’altitude du casier, puis pondération par la distance aux douze postes les plus proches.'),
 dict(id='pluie',groupe='Climat',nom='Précipitations',emoji='\U0001F327',unit='mm/an',
      format='i',scale='lin',by='cell',values=[rnd(v,0) for v in CL['rr']],domain=[600,1700],
      ramp=['#6b5a2e','#a08c45','#cfc389','#a8c6c0','#5f9bb5','#2f6fa8','#1b3f86'],
      source='Météo-France, données climatologiques mensuelles 1991-2020 (3 151 postes)',
      description='Cumul annuel de précipitations, normale 1991-2020. Même interpolation que la température. Le relief ressort nettement : Vosges, Jura, Cévennes, Pays basque.'),
 dict(id='soleil',groupe='Climat',nom='Ensoleillement',emoji='☀',unit='h/an',
      format='i',scale='lin',by='cell',values=[rnd(v,0) for v in CL['inst']],domain=[1550,2850],
      ramp=['#273a52','#45587a','#7a7c8e','#b09b74','#dcb85c','#f5d861','#fff3b0'],
      source='Météo-France, durée d’insolation 1991-2020 (119 postes seulement)',
      description='Durée d’insolation annuelle, normale 1991-2020. À prendre avec précaution : Météo-France ne mesure l’insolation que sur 119 postes en métropole, la carte est donc beaucoup plus lissée que les autres.'),
 dict(id='gel',groupe='Climat',nom='Jours de gelée',emoji='❄',unit='j/an',
      format='i',scale='lin',by='cell',values=[rnd(v,0) for v in CL['gel']],domain=[0,150],
      ramp=['#5a2d2d','#9c5a3c','#c9a06a','#b9c8c6','#7fa8c9','#4a79b8','#1f3f8f'],
      source='Météo-France, nombre de jours avec gelée 1991-2020 (1 685 postes)',
      description='Nombre moyen de jours par an où la température minimale descend sous 0 °C.'),
 dict(id='chaleur',groupe='Climat',nom='Jours à 30 °C ou plus',emoji='\U0001F525',unit='j/an',
      format='i',scale='lin',by='cell',values=[rnd(v,0) for v in CL['tx30']],domain=[0,45],
      ramp=['#1f3b6e','#3f6fa0','#86a9b4','#d9cf9a','#e2a055','#cc5c33','#8f1d1d'],
      source='Météo-France, nombre de jours avec TX ≥ 30 °C 1991-2020 (1 686 postes)',
      description='Nombre moyen de jours par an où le thermomètre atteint 30 °C. Normale 1991-2020 : la décennie suivante est déjà plus chaude.'),
 dict(id='monuments',groupe='Patrimoine',nom='Monuments historiques',emoji='\U0001F3DB',unit='par casier',
      format='i',scale='log',by='cell',values=[(MH['cnt'][i] if not water[i] else None) for i in range(N)],
      domain=[1,60],
      ramp=['#15161f','#30283f','#58364c','#88494c','#b9713f','#e2ad4e','#ffe9a3'],
      source='Base Mérimée, ministère de la Culture — immeubles protégés au titre des monuments historiques',
      description='Nombre d’immeubles protégés (classés ou inscrits) dont la localisation tombe dans le casier. 43 342 monuments géolocalisés sur les 46 326 de la base.'),
]
for n in NEW:
    if n['id'] in have:
        lenses[[i for i,x in enumerate(lenses) if x['id']==n['id']][0]]=n
    else:
        lenses.append(n)
json.dump(L,open(OUT+'/lenses.json','w'),ensure_ascii=False,separators=(',',':'))
print('lenses.json',len(lenses),'lentilles')

# ---------------- merveilles ----------------
NOT={'cathedrale','chateau','abbaye','fort','megalithe','pont','jardin','industrie','civil','eglise'}
sel=[p for p in MH['pts'] if p['c']=='cathedrale' or (p['k'] and p['c'] in NOT)]
rank={c['k']:c['r'] for c in MH['cats']}
sel.sort(key=lambda p:(rank[p['c']], p['t']))
def comm(v):
    v=(v or '').split(';')
    return v[0].strip()+(' et %d autres communes'%(len(v)-1) if len(v)>1 else '')
items=[{'x':p['x'],'y':p['y'],'c':p['c'],'t':p['t'],'v':comm(p['v']),'s':p['s']} for p in sel]
json.dump({'cats':MH['cats'],'items':items},open(OUT+'/wonders.json','w'),
          ensure_ascii=False,separators=(',',':'))
print('wonders.json',len(items),'merveilles')

# ---------------- stats villes / departements / nation ----------------
PC0=MH['com']
# les monuments parisiens, lyonnais et marseillais sont codes par arrondissement
def fold(code):
    if len(code)==5 and code[:3]=='751': return '75056'
    if len(code)==5 and code[:4]=='6938': return '69123'
    if len(code)==5 and code[:3]=='132' and code[3:].isdigit() and 1<=int(code[3:])<=16: return '13055'
    return code
PC=collections.Counter()
for k,v in PC0.items(): PC[fold(k)]+=v
def cell_mean(cells,key):
    v=[CL[key][i] for i in cells if CL[key][i] is not None]
    return sum(v)/len(v) if v else None
C=json.load(open(OUT+'/cities.json'))
W=json.load(open(OUT+'/world.json'))
NA=json.load(open(OUT+'/nation.json'))
by_code={c['code']:c for c in com}
nmh=0
for c in C:
    st=c.setdefault('stats',{})
    cells=hexes_of.get(c.get('ci'),None)
    i=c.get('cell')
    if i is None: i=c.get('c')
    if isinstance(i,int) and 0<=i<N:
        for k in ('tm','rr','inst','gel','tx30'):
            st[{'tm':'temperature','rr':'pluie','inst':'soleil','gel':'gel','tx30':'chaleur'}[k]]=rnd(CL[k][i],1)
    m=PC.get(c.get('code'))
    if m: st['monuments']=m; nmh+=1
print('villes avec monuments',nmh,'/',len(C))
# departements
dep_mh=collections.Counter(); dep_cells=collections.defaultdict(list)
for code,v in PC.items():
    d=code[:3] if code[:2]=='97' else code[:2]
    dep_mh[d]+=v
import math as _m
SQ3=_m.sqrt(3.0); R=G['R']; HSP=SQ3*R; VSP=1.5*R
def cell_at(x,y):
    r=max(0,min(ROWS-1,int(round((y-R)/VSP)))); best,bd=-1,1e18
    for rr in (r-1,r,r+1):
        if not (0<=rr<ROWS): continue
        cc0=int(round((x-HSP/2)/HSP-0.5*(rr&1)))
        for cc in (cc0-1,cc0,cc0+1):
            if not (0<=cc<COLS): continue
            j=rr*COLS+cc
            px=(cc+0.5*(rr&1))*HSP+HSP/2; py=rr*VSP+R
            d=(px-x)**2+(py-y)**2
            if d<bd: bd,best=d,j
    return best
for k,c in enumerate(com):
    d=c['codeDepartement']
    hs=hexes_of.get(k) or [cell_at(c['mx'],c['my'])]
    for i in hs:
        if 0<=i<N: dep_cells[d].append(i)
for d in W['departements']:
    st=d.setdefault('stats',{})
    cs=dep_cells.get(d['code']) or []
    for k,nom in [('tm','temperature'),('rr','pluie'),('inst','soleil'),('gel','gel'),('tx30','chaleur')]:
        st[nom]=rnd(cell_mean(cs,k),1)
    st['monuments']=dep_mh.get(d['code'],0)
land=[i for i in range(N) if not water[i]]
ns=NA.setdefault('stats',{})
for k,nom in [('tm','temperature'),('rr','pluie'),('inst','soleil'),('gel','gel'),('tx30','chaleur')]:
    ns[nom]=rnd(cell_mean(land,k),1)
ns['monuments']=sum(MH['cnt'])
json.dump(C,open(OUT+'/cities.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(W,open(OUT+'/world.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(NA,open(OUT+'/nation.json','w'),ensure_ascii=False,separators=(',',':'))
print('nation',json.dumps({k:ns[k] for k in ['temperature','pluie','soleil','gel','chaleur','monuments']},ensure_ascii=False))
