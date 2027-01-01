import sys, json, math, pickle, collections, os
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
G = pickle.load(open('grid.pkl','rb')); P = pickle.load(open('world_parts.pkl','rb'))
R, COLS, ROWS = G['R'], G['COLS'], G['ROWS']; N = COLS*ROWS
SQ3 = math.sqrt(3.0); HSP = SQ3*R; VSP = 1.5*R
OUT = '/home/user/site-equivalent-pour-la-france/site/data'; RAW='/home/user/site-equivalent-pour-la-france/raw/'
com = P['com']; hexes_of = P['hexes_of']; water = P['water']
B = json.load(open(RAW+'melodi_bulk.json'))
EL = json.load(open(RAW+'elec22.json'))

def cell_at(x,y):
    r = max(0,min(ROWS-1,int(round((y-R)/VSP)))); best,bd=-1,1e18
    for rr in (r-1,r,r+1):
        if not (0<=rr<ROWS): continue
        c = int(round((x-HSP/2)/HSP - 0.5*(rr&1)))
        for cc in (c-1,c,c+1):
            if not (0<=cc<COLS): continue
            j = rr*COLS+cc
            px=(cc+0.5*(rr&1))*HSP+HSP/2; py=rr*VSP+R
            d=(px-x)**2+(py-y)**2
            if d<bd: bd,best=d,j
    return best

CELLS = [None]*len(com)          # casier "principal" de chaque commune
for k,c in enumerate(com):
    hs = hexes_of.get(k)
    CELLS[k] = hs[0] if hs else cell_at(c['mx'], c['my'])

def spread(series):
    acc=[0.0]*N; hit=0
    for k,c in enumerate(com):
        v = series.get(c['code'])
        if v is None: continue
        hit+=1
        hs = hexes_of.get(k)
        if hs:
            s=v/len(hs)
            for i in hs: acc[i]+=s
        else:
            j=CELLS[k]
            if j>=0: acc[j]+=v
    return acc,hit

S={}
for k in B: S[k],h = spread(B[k]); print('  spread %-9s %d communes'%(k,h), file=sys.stderr)

# ---- elections : par casier, par commune
CAND = ['MACRON','LE PEN','MÉLENCHON','ZEMMOUR','PÉCRESSE','JADOT','LASSALLE','ROUSSEL',
        'DUPONT-AIGNAN','HIDALGO','POUTOU','ARTHAUD']
t1,t2 = EL['t1'], EL['t2']
hx_t1 = [None]*N; hx_abs=[0.0]*N; hx_ins=[0.0]*N
hx_cand = [[0.0]*len(CAND) for _ in range(N)]
hx_mac=[0.0]*N; hx_lp=[0.0]*N; hx_exp2=[0.0]*N
nmatch=0
for k,c in enumerate(com):
    r1 = t1.get(c['code']); r2 = t2.get(c['code'])
    hs = hexes_of.get(k) or ([CELLS[k]] if CELLS[k]>=0 else [])
    if not hs: continue
    if r1:
        nmatch+=1; n=len(hs)
        for i in hs:
            hx_ins[i]+=r1['ins']/n; hx_abs[i]+=r1['abst']/n
            for ci,cn in enumerate(CAND): hx_cand[i][ci]+=r1['c'].get(cn,0)/n
    if r2:
        n=len(hs)
        for i in hs:
            hx_mac[i]+=r2['c'].get('MACRON',0)/n
            hx_lp[i]+=r2['c'].get('LE PEN',0)/n
            hx_exp2[i]+=r2['exp']/n
print('communes electorales appariees', nmatch, file=sys.stderr)
tot=[0.0]*len(CAND)
for i in range(N):
    for ci in range(len(CAND)): tot[ci]+=hx_cand[i][ci]
print('T1 total reparti', {CAND[i]: int(tot[i]) for i in range(3)}, file=sys.stderr)
print('T2 Macron %d / Le Pen %d => %.2f%%'%(sum(hx_mac),sum(hx_lp),100*sum(hx_mac)/(sum(hx_mac)+sum(hx_lp))), file=sys.stderr)
json.dump({'S':S,'hx_cand':hx_cand,'hx_abs':hx_abs,'hx_ins':hx_ins,
           'hx_mac':hx_mac,'hx_lp':hx_lp,'hx_exp2':hx_exp2,'CELLS':CELLS,'CAND':CAND},
          open('aux7.json','w'))
print('ok', file=sys.stderr)
