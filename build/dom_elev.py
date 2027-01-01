import sys, json, math, pickle, os, threading, queue
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
from fetch import get
G=pickle.load(open('dom_grid.pkl','rb'))
SQ3=math.sqrt(3.0)
VERT=[(0,-1),(SQ3/2,-0.5),(SQ3/2,0.5),(0,1),(-SQ3/2,0.5),(-SQ3/2,-0.5)]
EDG=[((VERT[i][0]+VERT[(i+1)%6][0])/2,(VERT[i][1]+VERT[(i+1)%6][1])/2) for i in range(6)]
CACHE='/home/user/site-equivalent-pour-la-france/raw/dom_elev.json'
cache=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
pts=set(); need={}
for code,g in G.items():
    R=g['R']; lon0=g['lon0']; lat0=g['lat0']; kx=g['kx']; ky=g['ky']
    for i,(px,py) in enumerate(g['ctr']):
        if not g['land'][i]: continue
        ps=[(px,py)]+[(px+vx*R*0.72,py+vy*R*0.72) for vx,vy in VERT]+[(px+ex*R*0.92,py+ey*R*0.92) for ex,ey in EDG]
        key=[]
        for qx,qy in ps:
            lon=lon0+qx/kx; lat=lat0-qy/ky
            k='%.4f,%.4f'%(lat,lon); key.append(k); pts.add(k)
        need[(code,i)]=key
todo=[p for p in pts if p not in cache]
print('points',len(pts),'a chercher',len(todo),flush=True)
qq=queue.Queue()
for i in range(0,len(todo),100): qq.put(todo[i:i+100])
lock=threading.Lock()
def work():
    while True:
        try: b=qq.get_nowait()
        except queue.Empty: return
        lats=','.join(p.split(',')[0] for p in b); lons=','.join(p.split(',')[1] for p in b)
        try:
            d=json.loads(get('https://api.open-meteo.com/v1/elevation?latitude=%s&longitude=%s'%(lats,lons),tries=8,timeout=120))
            e=d['elevation']
            with lock:
                for k,v in zip(b,e): cache[k]=v
        except Exception as ex: print('fail',str(ex)[:50],flush=True)
ths=[threading.Thread(target=work,daemon=True) for _ in range(5)]
for t in ths: t.start()
for t in ths: t.join()
json.dump(cache,open(CACHE,'w'))
print('cache',len(cache),flush=True)
# altitude + relief
for code,g in G.items():
    elev=[0.0]*(g['cols']*g['rows']); relief=[0]*(g['cols']*g['rows'])
    for i in range(len(elev)):
        if not g['land'][i]: elev[i]=0; continue
        ks=need[(code,i)]; vs=[cache.get(k) for k in ks]; vs=[v for v in vs if v is not None]
        if not vs: continue
        m=sum(vs)/len(vs); elev[i]=m
        sd=(sum((v-m)**2 for v in vs)/len(vs))**0.5
        relief[i]=3 if m>=2000 else 2 if (sd>=200 or m>=1200) else 1 if sd>=60 else 0
    g['elev']=[round(v) for v in elev]; g['relief']=relief
    print(code,g['nom'],'alt max %d m'%max(elev),flush=True)
pickle.dump(G,open('dom_grid.pkl','wb'))
