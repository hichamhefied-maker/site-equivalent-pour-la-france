# -*- coding: utf-8 -*-
"""Monuments historiques (base Merimee, ministere de la Culture) -> casiers."""
import sys, csv, json, math, pickle, collections, re
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
from geo import to_l93
csv.field_size_limit(10**9)
G = pickle.load(open('grid.pkl','rb'))
R,COLS,ROWS,OX,OY = G['R'],G['COLS'],G['ROWS'],G['OX'],G['OY']
N=COLS*ROWS; SQ3=math.sqrt(3.0); HSP=SQ3*R; VSP=1.5*R
P = pickle.load(open('world_parts.pkl','rb')); water=P['water']

def cell_at(x,y):
    r=max(0,min(ROWS-1,int(round((y-R)/VSP)))); best,bd=-1,1e18
    for rr in (r-1,r,r+1):
        if not (0<=rr<ROWS): continue
        c=int(round((x-HSP/2)/HSP-0.5*(rr&1)))
        for cc in (c-1,c,c+1):
            if not (0<=cc<COLS): continue
            j=rr*COLS+cc
            px=(cc+0.5*(rr&1))*HSP+HSP/2; py=rr*VSP+R
            d=(px-x)**2+(py-y)**2
            if d<bd: bd,best=d,j
    return best

# ---- categories : (cle, emoji, libelle, rang) ; rang = importance a l'affichage
CATS=[
 ('cathedrale','⛪','Cathédrale',0),
 ('chateau','\U0001F3F0','Château',1),
 ('abbaye','\U0001F54D','Abbaye, prieuré, couvent',2),
 ('fort','\U0001F6E1','Fortification',3),
 ('megalithe','\U0001F5FF','Mégalithe, site archéologique',4),
 ('eglise','✝','Église, chapelle',5),
 ('pont','\U0001F309','Pont, aqueduc, ouvrage d’art',6),
 ('industrie','⚙','Usine, moulin, mine',7),
 ('jardin','\U0001F333','Jardin, parc',8),
 ('civil','\U0001F3DB','Édifice public',9),
 ('maison','\U0001F3E0','Maison, hôtel, demeure',10),
 ('autre','\U0001F5FF','Autre',11),
]
def categorie(d, titre):
    s=(d+' '+titre).lower()
    if 'cathédrale' in s or 'cathedrale' in s: return 'cathedrale'
    if re.search(r'\bbasilique\b',s): return 'cathedrale'
    if 'abbaye' in s or 'abbatial' in s or 'prieuré' in s or 'couvent' in s or 'monastère' in s or 'chartreuse' in s or 'commanderie' in s: return 'abbaye'
    if 'château' in s or 'chateau' in s or 'manoir' in s or 'palais' in s: return 'chateau'
    if ('fortifi' in s or 'enceinte' in s or 'citadelle' in s or 'donjon' in s or 'porte de ville' in s
        or 'tour ' in s or 'rempart' in s or 'bastion' in s or 'redoute' in s or 'blockhaus' in s or 'batterie' in s): return 'fort'
    if ('dolmen' in s or 'menhir' in s or 'tumulus' in s or 'site archéologique' in s or 'oppidum' in s
        or 'alignement' in s or 'cromlech' in s or 'grotte' in s or 'villa gallo' in s or 'théâtre antique' in s
        or 'amphithéâtre' in s or 'aqueduc antique' in s or 'nécropole' in s): return 'megalithe'
    if 'église' in s or 'eglise' in s or 'chapelle' in s or 'temple' in s or 'synagogue' in s or 'mosquée' in s or 'collégiale' in s or 'cloître' in s: return 'eglise'
    if 'pont' in s or 'aqueduc' in s or 'viaduc' in s or 'écluse' in s or 'phare' in s or 'canal' in s: return 'pont'
    if ('usine' in s or 'moulin' in s or 'mine' in s or 'four' in s or 'forge' in s or 'manufacture' in s
        or 'haut fourneau' in s or 'tuilerie' in s or 'verrerie' in s or 'saline' in s or 'gare' in s): return 'industrie'
    if 'jardin' in s or 'parc ' in s or 'fontaine' in s or 'square' in s: return 'jardin'
    if ('hôtel de ville' in s or 'mairie' in s or 'halle' in s or 'théâtre' in s or 'musée' in s or 'hôpital' in s
        or 'lycée' in s or 'école' in s or 'bibliothèque' in s or 'prison' in s or 'préfecture' in s
        or 'palais de justice' in s or 'beffroi' in s or 'monument' in s): return 'civil'
    if 'maison' in s or 'hôtel' in s or 'immeuble' in s or 'demeure' in s or 'ferme' in s or 'logis' in s: return 'maison'
    return 'autre'

SIE=re.compile(r'(\d{1,2})e si')
def siecle(*vals):
    best=None
    for v in vals:
        if not v: continue
        for m in SIE.finditer(v.lower()):
            k=int(m.group(1))
            if best is None or k<best: best=k
    return best

f=open('/home/user/site-equivalent-pour-la-france/raw/mh.csv',encoding='utf-8-sig',newline='')
rd=csv.DictReader(f,delimiter=';')
cnt=[0]*N; cls=[0]*N
pts=[]; bycat=collections.Counter(); nb=0; nocoord=0; outside=0
per_com=collections.Counter(); per_com_cls=collections.Counter()
for row in rd:
    nb+=1
    cog0=(row.get('COG_Insee_lors_de_la_protection') or '').strip()
    typ0=(row.get('Typologie_de_la_protection') or '')
    cls0=1 if 'classé' in typ0 else 0
    if cog0:
        per_com[cog0]+=1
        if cls0: per_com_cls[cog0]+=1
    co=(row.get('coordonnees_au_format_WGS84') or '').strip()
    if ',' not in co: nocoord+=1; continue
    try:
        la,lo=[float(t) for t in co.split(',')[:2]]
    except ValueError: nocoord+=1; continue
    if not (41.0<la<51.5 and -5.5<lo<10.0): outside+=1; continue   # metropole seule
    X,Y=to_l93(lo,la); x=X/1000.0-OX; y=OY-Y/1000.0
    if not (0<=x<=G['W'] and 0<=y<=G['H']): outside+=1; continue
    i=cell_at(x,y)
    if i<0 or water[i]: 
        # tolere : rattache quand meme au casier le plus proche s'il est a terre
        if i<0: outside+=1; continue
    cnt[i]+=1
    cog=(row.get('COG_Insee_lors_de_la_protection') or '').strip()
    typ=(row.get('Typologie_de_la_protection') or '')
    classe = 1 if 'classé' in typ or 'classe' in typ.lower().replace('é','e') and 'classe' in typ.lower() else 0
    if classe: cls[i]+=1
    titre=(row.get('Titre_editorial_de_la_notice') or '').strip()
    den=(row.get('Denomination_de_l_edifice') or '').strip()
    cat=categorie(den,titre)
    bycat[cat]+=1
    pts.append({'x':round(x,2),'y':round(y,2),'t':titre or den or 'Monument',
                'c':cat,'k':classe,'v':(row.get('Commune_forme_editoriale') or '').strip(),
                's':siecle(row.get('Siecle_de_la_campagne_principale_de_construction'),
                           row.get('Format_abrege_du_siecle_de_construction'))})
print('lignes',nb,'sans coord',nocoord,'hors metropole/boite',outside,'retenus',len(pts))
print('total casiers avec monument', sum(1 for v in cnt if v))
print('classes', sum(cls))
for k,e,l,r_ in CATS: print('  %-12s %5d  %s' % (k,bycat[k],l))
json.dump({'cnt':cnt,'cls':cls,'com':dict(per_com),'com_cls':dict(per_com_cls),'pts':pts,'cats':[{'k':k,'e':e,'l':l,'r':r_} for k,e,l,r_ in CATS]},
          open('/home/user/site-equivalent-pour-la-france/build/mh_hex.json','w'),ensure_ascii=False,separators=(',',':'))
print('mh_hex.json ecrit')
