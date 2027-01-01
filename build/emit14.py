# -*- coding: utf-8 -*-
"""Toutes les communes dans la recherche : fichier compact charge a la demande."""
import sys, json, math, pickle
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
G=pickle.load(open('grid.pkl','rb')); P=pickle.load(open('world_parts.pkl','rb'))
R,COLS,ROWS=G['R'],G['COLS'],G['ROWS']; N=COLS*ROWS
SQ3=math.sqrt(3.0); HSP=SQ3*R; VSP=1.5*R
OUT='/home/user/site-equivalent-pour-la-france/site/data'
com=P['com']; hexes_of=P['hexes_of']
MH=json.load(open('mh_hex.json'))['com']
def fold(code):
    if len(code)==5 and code[:3]=='751': return '75056'
    if len(code)==5 and code[:4]=='6938': return '69123'
    if len(code)==5 and code[:3]=='132' and code[3:].isdigit() and 1<=int(code[3:])<=16: return '13055'
    return code
import collections
MHC=collections.Counter()
for k,v in MH.items(): MHC[fold(k)]+=v

def cell_at(x,y):
    r=max(0,min(ROWS-1,int(round((y-R)/VSP)))); best,bd=-1,1e18
    for rr in (r-1,r,r+1):
        if not (0<=rr<ROWS): continue
        c0=int(round((x-HSP/2)/HSP-0.5*(rr&1)))
        for cc in (c0-1,c0,c0+1):
            if not (0<=cc<COLS): continue
            j=rr*COLS+cc
            px=(cc+0.5*(rr&1))*HSP+HSP/2; py=rr*VSP+R
            d=(px-x)**2+(py-y)**2
            if d<bd: bd,best=d,j
    return best

nom=[]; code=[]; cell=[]; pop=[]; km2=[]; dep=[]; mon=[]
for k,c in enumerate(com):
    hs=hexes_of.get(k)
    i=hs[0] if hs else cell_at(c['mx'],c['my'])
    nom.append(c['nom']); code.append(c['code']); cell.append(i)
    pop.append(c.get('population') or 0)
    km2.append(round(c.get('km2') or 0,1))
    dep.append(c['codeDepartement'])
    mon.append(MHC.get(c['code'],0))
out={'n':nom,'c':code,'h':cell,'p':pop,'s':km2,'d':dep,'m':mon}
json.dump(out,open(OUT+'/communes.json','w'),ensure_ascii=False,separators=(',',':'))
import os
print('communes.json',len(nom),'communes,',os.path.getsize(OUT+'/communes.json'),'octets')
print('Chauvigny ->', [ (nom[i],code[i],cell[i],pop[i],km2[i],mon[i]) for i in range(len(nom)) if nom[i]=='Chauvigny'])
