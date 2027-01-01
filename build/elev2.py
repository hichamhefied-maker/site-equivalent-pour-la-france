import sys, json, math, pickle, os, time, threading, queue
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
from geo import from_l93
from fetch import get

G = pickle.load(open('grid.pkl', 'rb'))
R, COLS, ROWS, OX, OY = G['R'], G['COLS'], G['ROWS'], G['OX'], G['OY']
SQ3 = math.sqrt(3.0); HSP = SQ3 * R; VSP = 1.5 * R
owner = G['owner']
def centre(i):
    r, c = divmod(i, COLS); return (c + 0.5*(r & 1))*HSP + HSP/2, r*VSP + R
VERT = [(0,-R),(-SQ3*R/2,-R/2),(-SQ3*R/2,R/2),(0,R),(SQ3*R/2,R/2),(SQ3*R/2,-R/2)]
MIDS = [((VERT[k][0]+VERT[(k+1)%6][0])/2,(VERT[k][1]+VERT[(k+1)%6][1])/2) for k in range(6)]
OFFS = [(0.0,0.0)] + [(v[0]*0.92,v[1]*0.92) for v in VERT] + [(m[0]*0.92,m[1]*0.92) for m in MIDS]
def key(x,y): return (round(x,2), round(y,2))

cells = [i for i in range(COLS*ROWS) if owner[i] >= 0]
cellpts, pts = {}, {}
for i in cells:
    cx, cy = centre(i); ks = []
    for dx,dy in OFFS:
        k = key(cx+dx, cy+dy); pts[k] = None; ks.append(k)
    cellpts[i] = ks
pickle.dump(cellpts, open('cellpts.pkl','wb'))
keys = list(pts)
CACHE = 'elev_cache.json'
done = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
todo = [k for k in keys if ('%.2f,%.2f'%k) not in done]
print('points', len(keys), 'todo', len(todo), 'calls', math.ceil(len(todo)/100), flush=True)

B = 100
chunks = [todo[s:s+B] for s in range(0, len(todo), B)]
q = queue.Queue()
for idx, c in enumerate(chunks): q.put((idx, c))
lock = threading.Lock()
res = {}
cnt = [0]

def worker():
    while True:
        try: idx, chunk = q.get_nowait()
        except queue.Empty: return
        lats, lons = [], []
        for x, y in chunk:
            lon, lat = from_l93((x+OX)*1000.0, (OY-y)*1000.0)
            lats.append('%.5f'%lat); lons.append('%.5f'%lon)
        url = 'https://api.open-meteo.com/v1/elevation?latitude='+','.join(lats)+'&longitude='+','.join(lons)
        try:
            ev = json.loads(get(url, tries=7, timeout=120))['elevation']
        except Exception as e:
            sys.stderr.write('chunk %d fail %s\n' % (idx, str(e)[:80])); q.task_done(); continue
        with lock:
            for k, v in zip(chunk, ev): res['%.2f,%.2f'%k] = v
            cnt[0] += 1
            if cnt[0] % 50 == 0:
                done.update(res); json.dump(done, open(CACHE,'w'))
                print('  %d/%d calls' % (cnt[0], len(chunks)), flush=True)
        q.task_done()

ts = [threading.Thread(target=worker, daemon=True) for _ in range(6)]
for t in ts: t.start()
for t in ts: t.join()
done.update(res); json.dump(done, open(CACHE,'w'))
print('done, cached', len(done), flush=True)
