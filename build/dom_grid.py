import sys, json, math, pickle
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
RAW='/home/user/site-equivalent-pour-la-france/raw/'
SQ3=math.sqrt(3.0)
SPEC={  # code: (rayon km, nom)
 '971':(2.4,'Guadeloupe'), '972':(2.2,'Martinique'), '973':(16.0,'Guyane'),
 '974':(2.8,'La Réunion'), '976':(1.3,'Mayotte')}
geo=json.load(open(RAW+'dom_contours.geojson'))
def rings_of(g):
    if g['type']=='Polygon': return [g['coordinates'][0]]
    out=[]
    for poly in g['coordinates']: out.append(poly[0])
    return out
def inring(x,y,r):
    c=False; n=len(r); j=n-1
    for i in range(n):
        xi,yi=r[i]; xj,yj=r[j]
        if (yi>y)!=(yj>y) and x < (xj-xi)*(y-yi)/(yj-yi)+xi: c=not c
        j=i
    return c
out={}
for f in geo['features']:
    code=f['properties']['code']; R,nom=SPEC[code]
    rings=rings_of(f['geometry'])
    xs=[p[0] for r in rings for p in r]; ys=[p[1] for r in rings for p in r]
    lon0=(min(xs)+max(xs))/2; lat0=(min(ys)+max(ys))/2
    kx=111.320*math.cos(math.radians(lat0)); ky=110.574
    def P(lon,lat): return ((lon-lon0)*kx, (lat0-lat)*ky)
    pr=[[P(*p) for p in r] for r in rings]
    bx=[p[0] for r in pr for p in r]; by=[p[1] for r in pr for p in r]
    x0,x1=min(bx)-R*2,max(bx)+R*2; y0,y1=min(by)-R*2,max(by)+R*2
    HSP=SQ3*R; VSP=1.5*R
    COLS=int((x1-x0)/HSP)+2; ROWS=int((y1-y0)/VSP)+2
    rb=[]
    for r in pr:
        rb.append((min(p[0] for p in r),max(p[0] for p in r),min(p[1] for p in r),max(p[1] for p in r),r))
    VERT=[(0,-1),(SQ3/2,-0.5),(SQ3/2,0.5),(0,1),(-SQ3/2,0.5),(-SQ3/2,-0.5)]
    land=[]; ctr=[]
    for rr in range(ROWS):
        for cc in range(COLS):
            px=x0+(cc+0.5*(rr&1))*HSP+HSP/2; py=y0+rr*VSP+R
            ctr.append((px,py))
            hit=0
            pts=[(px,py)]+[(px+vx*R*0.72,py+vy*R*0.72) for vx,vy in VERT]
            for qx,qy in pts:
                inside=False
                for mnx,mxx,mny,mxy,r in rb:
                    if mnx<=qx<=mxx and mny<=qy<=mxy and inring(qx,qy,r): inside=True; break
                if inside: hit+=1
            land.append(1 if hit>=3 else 0)
    # lon/lat des points a sonder
    def inv(px,py): return (lon0+px/kx, lat0-py/ky)
    out[code]=dict(nom=nom,R=R,cols=COLS,rows=ROWS,x0=x0,y0=y0,lon0=lon0,lat0=lat0,kx=kx,ky=ky,
                   land=land,ctr=ctr,w=COLS*HSP+HSP/2,h=ROWS*VSP+R)
    print('%s %-12s %dx%d=%d casiers, %d terre, R=%.1f km'%(code,nom,COLS,ROWS,COLS*ROWS,sum(land),R))
pickle.dump(out,open('dom_grid.pkl','wb'))
