import sys, json, math, pickle, os, subprocess, concurrent.futures as cf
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
            k='%.4f,%.4f'%(lat0-qy/ky, lon0+qx/kx); key.append(k); pts.add(k)
        need[(code,i)]=key
todo=sorted(p for p in pts if p not in cache)
print('points',len(pts),'a chercher',len(todo),flush=True)
batches=[todo[i:i+40] for i in range(0,len(todo),40)]
def fetch(b):
    lats=','.join(p.split(',')[0] for p in b); lons=','.join(p.split(',')[1] for p in b)
    u='https://api.open-meteo.com/v1/elevation?latitude=%s&longitude=%s'%(lats,lons)
    for attempt in range(6):
        r=subprocess.run(['curl','-sS','--max-time','60',u],capture_output=True)
        if r.returncode==0 and r.stdout.startswith(b'{"elevation"'):
            try: return b,json.loads(r.stdout)['elevation']
            except Exception: pass
    return b,None
done=0
with cf.ThreadPoolExecutor(max_workers=3) as ex:
    for b,e in ex.map(fetch,batches):
        done+=1
        if e is None: print('batch FAIL',flush=True); continue
        for k,v in zip(b,e): cache[k]=v
        if done%10==0: print('  %d/%d'%(done,len(batches)),flush=True)
json.dump(cache,open(CACHE,'w'))
print('cache',len(cache),flush=True)
for code,g in G.items():
    n=g['cols']*g['rows']; elev=[0.0]*n; relief=[0]*n
    for i in range(n):
        if not g['land'][i]: continue
        vs=[cache.get(k) for k in need[(code,i)]]; vs=[v for v in vs if v is not None]
        if not vs: continue
        m=sum(vs)/len(vs); elev[i]=m
        sd=(sum((v-m)**2 for v in vs)/len(vs))**0.5
        relief[i]=3 if m>=2000 else 2 if (sd>=200 or m>=1200) else 1 if sd>=60 else 0
    g['elev']=[round(v) for v in elev]; g['relief']=relief
    print('%s %-12s alt moyenne %d m, max %d m'%(code,g['nom'],
        sum(elev)/max(1,sum(g['land'])), max(elev)),flush=True)
pickle.dump(G,open('dom_grid.pkl','wb'))
