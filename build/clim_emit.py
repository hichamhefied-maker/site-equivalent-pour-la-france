# -*- coding: utf-8 -*-
"""Interpole les normales 1991-2020 sur les casiers : regression altitude + IDW des residus."""
import sys, json, math, pickle
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
from geo import to_l93
G=pickle.load(open('grid.pkl','rb')); P=pickle.load(open('world_parts.pkl','rb'))
R,COLS,ROWS,OX,OY=G['R'],G['COLS'],G['ROWS'],G['OX'],G['OY']
N=COLS*ROWS; SQ3=math.sqrt(3.0); HSP=SQ3*R; VSP=1.5*R
water=P['water']; elev=P['elev']
def centre(i):
    r,c=divmod(i,COLS)
    return ((c+0.5*(r&1))*HSP+HSP/2, r*VSP+R)
S=json.load(open('/home/user/site-equivalent-pour-la-france/raw/clim_stations.json'))
for s in S:
    X,Y=to_l93(s['lon'],s['lat']); s['x']=X/1000.0-OX; s['y']=OY-Y/1000.0

def fit(pts):                      # v = a + b*alt, moindres carres
    n=len(pts); sa=sb=saa=sab=0.0
    for a,v in pts: sa+=a; sb+=v; saa+=a*a; sab+=a*v
    den=n*saa-sa*sa
    if abs(den)<1e-9: return (sb/n,0.0)
    b=(n*sab-sa*sb)/den; return ((sb-b*sa)/n, b)

K=12; SOFT=6.0
def interp(key):
    pts=[s for s in S if key in s]
    a,b=fit([(s['alt'],s[key]) for s in pts])
    for s in pts: s['_r']=s[key]-(a+b*s['alt'])
    out=[None]*N
    for i in range(N):
        if water[i]: continue
        cx,cy=centre(i)
        best=[]
        for s in pts:
            d2=(s['x']-cx)**2+(s['y']-cy)**2
            if len(best)<K: best.append((d2,s['_r'])); best.sort()
            elif d2<best[-1][0]: best[-1]=(d2,s['_r']); best.sort()
        num=den=0.0
        for d2,r_ in best:
            w=1.0/(d2+SOFT*SOFT)
            num+=w*r_; den+=w
        out[i]=a+b*(elev[i] or 0)+(num/den if den else 0.0)
    # jamais au-dela de ce que les stations ont reellement mesure
    lo=min(s[key] for s in pts); hi=max(s[key] for s in pts)
    if key in ('gel','tx30'): lo=max(0.0,lo)
    for i in range(N):
        if out[i] is not None: out[i]=max(lo,min(hi,out[i]))
    return out,a,b,len(pts)

RES={}
for key,lib in [('tm','temperature'),('rr','pluie'),('gel','gel'),('tx30','chaleur'),('inst','soleil')]:
    v,a,b,n=interp(key)
    RES[key]=v
    vals=[x for x in v if x is not None]
    print('%-5s %4d stations  a=%.2f b=%.5f/m  min %.1f  max %.1f  moy %.1f'%(key,n,a,b,min(vals),max(vals),sum(vals)/len(vals)))
json.dump(RES,open('/home/user/site-equivalent-pour-la-france/build/clim_hex.json','w'),separators=(',',':'))
# controles
from math import inf
def near(nom,lat,lon):
    X,Y=to_l93(lon,lat); x=X/1000.0-OX; y=OY-Y/1000.0
    bi,bd=-1,inf
    for i in range(N):
        if water[i]: continue
        cx,cy=centre(i); d=(cx-x)**2+(cy-y)**2
        if d<bd: bd,bi=d,i
    print('  %-12s alt %4d m  T %.1f C  pluie %4d mm  gel %2d j  >=30C %2d j  soleil %4d h'%(
        nom,elev[bi] or 0,RES['tm'][bi],RES['rr'][bi],RES['gel'][bi],RES['tx30'][bi],RES['inst'][bi]))
print('--- controles ---')
for nom,la,lo in [('Brest',48.39,-4.49),('Nice',43.70,7.26),('Strasbourg',48.58,7.75),
                  ('Lille',50.63,3.06),('Marseille',43.30,5.37),('Clermont-Fd',45.78,3.08),
                  ('Briancon',44.90,6.64),('Perpignan',42.70,2.90),('Paris',48.86,2.35)]:
    near(nom,la,lo)
