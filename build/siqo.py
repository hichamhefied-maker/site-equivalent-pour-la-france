# -*- coding: utf-8 -*-
"""INAO : aires geographiques AOC/IGP -> casiers (point dans polygone, index par bandes)."""
import sys, os, json, math, struct, pickle, collections, time
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
from dbf import read_dbf
BASE='/home/user/site-equivalent-pour-la-france/raw/inao/x/2026-11-30_delim-aire-geographique-shp'
G=pickle.load(open('grid.pkl','rb')); P=pickle.load(open('world_parts.pkl','rb'))
R,COLS,ROWS,OX,OY=G['R'],G['COLS'],G['ROWS'],G['OX'],G['OY']
N=COLS*ROWS; SQ3=math.sqrt(3.0); HSP=SQ3*R; VSP=1.5*R
water=P['water']
# centres des casiers de terre, en metres Lambert-93
# 7 points par casier : le centre + 6 points a 0,62 R, pour representer les 93,5 km2
OFF=[(0.0,0.0)]+[(0.62*R*math.cos(math.radians(a)), 0.62*R*math.sin(math.radians(a))) for a in (0,60,120,180,240,300)]
pts=[]; owner=[]
for i in range(N):
    if water[i]: continue
    r,c=divmod(i,COLS)
    cx=(c+0.5*(r&1))*HSP+HSP/2; cy=r*VSP+R
    for dx,dy in OFF:
        pts.append((i,((cx+dx)+OX)*1000.0,(OY-(cy+dy))*1000.0))
print('points a tester',len(pts))
# index spatial grossier des casiers : cases de 20 km
CS=20000.0
cellidx=collections.defaultdict(list)
for k,(i,x,y) in enumerate(pts): cellidx[(int(x//CS),int(y//CS))].append(k)

nrec,fields,attrs=read_dbf(BASE+'.dbf')
print('enregistrements dbf',len(attrs))
shp=open(BASE+'.shp','rb')
shx=open(BASE+'.shx','rb'); shx.read(100)
offs=[]
while True:
    b=shx.read(8)
    if len(b)<8: break
    o,l=struct.unpack('>I I',b)
    offs.append((o*2,l*2))
shx.close()
print('enregistrements shx',len(offs))

BAND=3000.0   # bandes horizontales de 3 km pour l'index des aretes
hits=collections.defaultdict(set)   # casier -> ensemble d'appellations
t0=time.time()
for rec in range(len(offs)):
    off,ln=offs[rec]
    shp.seek(off+8)
    buf=shp.read(ln)
    typ=struct.unpack_from('<i',buf,0)[0]
    if typ!=5:              # 5 = Polygon
        continue
    xmin,ymin,xmax,ymax=struct.unpack_from('<4d',buf,4)
    # casiers candidats par boite englobante
    cand=[]
    for gx in range(int(xmin//CS),int(xmax//CS)+1):
        for gy in range(int(ymin//CS),int(ymax//CS)+1):
            for k in cellidx.get((gx,gy),()):
                _,x,y=pts[k]
                if xmin<=x<=xmax and ymin<=y<=ymax: cand.append(k)
    if not cand: continue
    nparts,npoints=struct.unpack_from('<2i',buf,36)
    parts=struct.unpack_from('<%di'%nparts,buf,44)
    po=44+4*nparts
    co=struct.unpack_from('<%dd'%(2*npoints),buf,po)
    # index des aretes par bande
    bands=collections.defaultdict(list)
    for p in range(nparts):
        a=parts[p]; b=parts[p+1] if p+1<nparts else npoints
        for j in range(a,b-1):
            x1=co[2*j]; y1=co[2*j+1]; x2=co[2*j+2]; y2=co[2*j+3]
            if y1==y2: continue
            lo=int(min(y1,y2)//BAND); hi=int(max(y1,y2)//BAND)
            e=(x1,y1,x2,y2)
            for bb in range(lo,hi+1): bands[bb].append(e)
    for k in cand:
        _,x,y=pts[k]
        cnt=0
        for (x1,y1,x2,y2) in bands.get(int(y//BAND),()):
            if (y1>y)!=(y2>y):
                if x < x1+(y-y1)*(x2-x1)/(y2-y1): cnt^=1
        if cnt: hits[pts[k][0]].add(rec)
    if rec%150==0:
        print('  %d/%d  %.0fs'%(rec,len(offs),time.time()-t0),flush=True)
shp.close()
print('termine en %.0fs'%(time.time()-t0))
json.dump({'attrs':[{'app':a['app'],'denom':a['denom'],'signe':a['signe'],'cat':a['categorie']} for a in attrs],
           'hits':{str(i):sorted(v) for i,v in hits.items() if v}},
          open('/home/user/site-equivalent-pour-la-france/build/siqo_hex.json','w'),ensure_ascii=False,separators=(',',':'))
print('casiers couverts par au moins une AOC/IGP :',len(hits))
print('appellations par casier : moyenne %.1f, max %d'%(
    sum(len(v) for v in hits.values())/max(1,len(hits)), max(len(v) for v in hits.values())))
