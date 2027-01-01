import sys, json, math, pickle, os, collections
sys.path.insert(0,'/home/user/site-equivalent-pour-la-france/build')
RAW='/home/user/site-equivalent-pour-la-france/raw/'; OUT='/home/user/site-equivalent-pour-la-france/site/data'
G=pickle.load(open('dom_grid.pkl','rb'))
COM=json.load(open(RAW+'dom_communes.json'))
B=json.load(open(RAW+'melodi_bulk.json')); B2=json.load(open(RAW+'melodi_bulk2.json'))
EL=json.load(open(RAW+'elec22.json'))
FD=json.load(open(RAW+'filosofi_dep.json'))
SQ3=math.sqrt(3.0)
# codes electoraux DOM -> INSEE
def elec_dom(prefix_dep):
    out={}
    for tour in ('t1','t2'):
        for k,v in EL[tour].items():
            if len(k)==5 and k[:2] in ('ZA','ZB','ZC','ZD','ZM'):
                out.setdefault(tour,{})['97'+k[2:]]=v
    return out
ED=elec_dom(None)
CLIM=json.load(open(RAW+'clim_dom.json'))
MHC=json.load(open('/home/user/site-equivalent-pour-la-france/build/mh_hex.json'))['com']
def clim_island(g, code):
    """Normales Meteo-France 1991-2020 interpolees sur les casiers de l'ile."""
    posts=CLIM.get(code) or []
    out={}
    for key in ('tm','rr','gel','tx30'):
        pts=[p_ for p_ in posts if key in p_]
        if len(pts)<3: out[key]=None; continue
        # regression sur l'altitude
        n=len(pts); sa=sb=saa=sab=0.0
        for p_ in pts:
            sa+=p_['alt']; sb+=p_[key]; saa+=p_['alt']**2; sab+=p_['alt']*p_[key]
        den=n*saa-sa*sa
        b=(n*sab-sa*sb)/den if abs(den)>1e-9 else 0.0
        a=(sb-b*sa)/n
        lo=min(p_[key] for p_ in pts); hi=max(p_[key] for p_ in pts)
        if key in ('gel','tx30'): lo=max(0.0,lo)
        K=min(5,len(pts)); vals=[None]*len(g['land'])
        for i,isl in enumerate(g['land']):
            if not isl: continue
            cx,cy=g['ctr'][i]
            la=g['lat0']-cy/g['ky']; lon=g['lon0']+cx/g['kx']
            best=[]
            for p_ in pts:
                dx=(p_['lon']-lon)*g['kx']; dy=(p_['lat']-la)*g['ky']
                d2=dx*dx+dy*dy
                if len(best)<K: best.append((d2,p_[key]-(a+b*p_['alt']))); best.sort()
                elif d2<best[-1][0]: best[-1]=(d2,p_[key]-(a+b*p_['alt'])); best.sort()
            num=d_=0.0
            for d2,r_ in best:
                w=1.0/(d2+4.0); num+=w*r_; d_+=w
            v=a+b*(g['elev'][i] or 0)+(num/d_ if d_ else 0.0)
            vals[i]=round(max(lo,min(hi,v)),1)
        out[key]=vals
    return out

LAYOUT={  # code : (ox, oy, largeur monde souhaitee)
 # colonne de gauche volontairement courte : la legende de lentille
 # occupe le bas-gauche de l'ecran dans la vue par defaut.
 '971':(-660,  50, 300), '972':(-660, 340, 300),
 '974':(-340,  50, 300), '976':(-340, 350, 300), '973':(-340, 755, 300)}
RAT=[('age65','pop_65','pop_t'),('jeunes','pop_lt15','pop_t'),('diplome','dip_sup','dip_t'),
     ('secondaires','dw_sec','dw_t'),('vacants','dw_vac','dw_t'),
     ('voiture','nav_car','nav_t'),('transports','nav_pub','nav_t'),('sur_place','nav_same','nav_t')]
CANDL={'MACRON':'Macron','LE PEN':'Le Pen','MÉLENCHON':'Mélenchon','ZEMMOUR':'Zemmour','PÉCRESSE':'Pécresse',
 'JADOT':'Jadot','LASSALLE':'Lassalle','ROUSSEL':'Roussel','DUPONT-AIGNAN':'Dupont-Aignan','HIDALGO':'Hidalgo',
 'POUTOU':'Poutou','ARTHAUD':'Arthaud'}
def stats_for(codes):
    o={}
    for name,a,b in RAT:
        na=sum(B[a].get(c,0) or 0 for c in codes); nb=sum(B[b].get(c,0) or 0 for c in codes)
        if nb>0: o[name]=round(na/nb,4)
    n=sum(B2['nais'].get(c,0) or 0 for c in codes); d=sum(B2['deces'].get(c,0) or 0 for c in codes)
    p=sum(POP.get(c,0) for c in codes)
    if p>0 and (n or d): o['solde_naturel']=round((n-d)/p*1000,2)
    mt=sum(B2['mig_tot'].get(c,0) or 0 for c in codes); mn=sum(B2['mig_new'].get(c,0) or 0 for c in codes)
    if mt>0: o['nouveaux']=round(mn/mt,4)
    num=den=0.0
    for c in codes:
        v=B['nv_med'].get(c); pp=POP.get(c,0)
        if v is not None and pp>0: num+=v*pp; den+=pp
    if den>0: o['niveau_vie']=round(num/den)
    ins=abst=exp1=0; cc=collections.Counter(); mac=lp=0
    for c in codes:
        r=ED.get('t1',{}).get(c)
        if r:
            ins+=r['ins']; abst+=r['abst']; exp1+=r['exp']
            for k,v in r['c'].items(): cc[k]+=v
        r2=ED.get('t2',{}).get(c)
        if r2: mac+=r2['c'].get('MACRON',0); lp+=r2['c'].get('LE PEN',0)
    if exp1>0:
        o['elec']={'ins':ins,'abst':round(abst/ins,4) if ins else None,
                   't1':[[CANDL.get(k,k),round(v/exp1,4)] for k,v in cc.most_common(6)],
                   't2':[round(mac/(mac+lp),4),round(lp/(mac+lp),4)] if mac+lp>0 else None}
    return o
POP={}
for dep,lst in COM.items():
    for c in lst: POP[c['code']]=c.get('population') or 0

islands=[]
for code in ['971','972','973','974','976']:
    g=G[code]; R=g['R']; COLS=g['cols']; ROWS=g['rows']; N=COLS*ROWS
    HSP=SQ3*R; VSP=1.5*R
    ox,oy,wantw = LAYOUT[code]
    realw = COLS*HSP + HSP/2; realh = ROWS*VSP + R
    mag = wantw/realw
    land=g['land']
    # eau : mer partout ailleurs, cote = mer voisine d'une terre
    def nb(i):
        r=i//COLS; c=i%COLS; odd=r&1; out=[]
        for dr,dc in ((0,-1),(0,1),(-1,0),(-1,1),(1,0),(1,1)) if odd else ((0,-1),(0,1),(-1,-1),(-1,0),(1,-1),(1,0)):
            rr=r+dr; cc2=c+dc
            if 0<=rr<ROWS and 0<=cc2<COLS: out.append(rr*COLS+cc2)
        return out
    water=[0 if land[i] else 1 for i in range(N)]
    for i in range(N):
        if water[i]==1 and any(land[j] for j in nb(i)): water[i]=2
    # communes
    cl=COM[code]
    pr=[]
    for c in cl:
        lon,lat=c['centre']['coordinates']
        pr.append(((lon-g['lon0'])*g['kx']-g['x0'], (g['lat0']-lat)*g['ky']-g['y0']))
    cell_com=[-1]*N; hexes=collections.defaultdict(list)
    for i in range(N):
        if not land[i]: continue
        r=i//COLS; c=i%COLS
        px=(c+0.5*(r&1))*HSP+HSP/2; py=r*VSP+R
        bi,bd=-1,1e18
        for k,(qx,qy) in enumerate(pr):
            d=(qx-px)**2+(qy-py)**2
            if d<bd: bd,bi=d,k
        cell_com[i]=bi; hexes[bi].append(i)
    pop=[0.0]*N
    for k,c in enumerate(cl):
        v=c.get('population') or 0
        hs=hexes.get(k)
        if hs:
            for i in hs: pop[i]+=v/len(hs)
        else:
            qx,qy=pr[k]
            bi,bd=-1,1e18
            for i in range(N):
                if not land[i]: continue
                r=i//COLS; cc2=i%COLS
                px=(cc2+0.5*(r&1))*HSP+HSP/2; py=r*VSP+R
                d=(qx-px)**2+(qy-py)**2
                if d<bd: bd,bi=d,i
            if bi>=0: pop[bi]+=v
    # lentilles par casier
    def cellval(fn,minden=0):
        out=[None]*N
        for i in range(N):
            if not land[i]: continue
            k=cell_com[i]
            if k<0: continue
            out[i]=fn(cl[k]['code'])
        return out
    lens={}
    lens['densite']=[round(pop[i]/ (1.5*SQ3*R*R),1) if land[i] else None for i in range(N)]
    lens['altitude']=[g['elev'][i] if land[i] else None for i in range(N)]
    for name,a,b in RAT:
        lens[name]=cellval(lambda cd,a=a,b=b: (round(B[a][cd]/B[b][cd],4) if (cd in B[a] and B[b].get(cd)) else None))
    lens['niveau_vie']=cellval(lambda cd: (round(B['nv_med'][cd]) if cd in B['nv_med'] else None))
    lens['pauvrete']=[ (FD['pauvre_dep'].get(code) if land[i] else None) for i in range(N)]
    lens['nouveaux']=cellval(lambda cd: (round(B2['mig_new'][cd]/B2['mig_tot'][cd],4)
                     if (cd in B2['mig_new'] and B2['mig_tot'].get(cd)) else None))
    lens['solde_naturel']=cellval(lambda cd: (round((B2['nais'].get(cd,0)-B2['deces'].get(cd,0))/POP[cd]*1000,2)
                     if POP.get(cd) else None))
    CAND=['MACRON','LE PEN','MÉLENCHON','ZEMMOUR','PÉCRESSE','JADOT','LASSALLE','ROUSSEL','DUPONT-AIGNAN','HIDALGO','POUTOU','ARTHAUD']
    def t1w(cd):
        r=ED.get('t1',{}).get(cd)
        if not r or not r['c']: return None
        best=max(r['c'].items(), key=lambda kv: kv[1])[0]
        return CAND.index(best) if best in CAND else None
    lens['t1_2022']=cellval(t1w)
    lens['t2_2022']=cellval(lambda cd: (lambda r: (round(r['c'].get('MACRON',0)/max(1,r['c'].get('MACRON',0)+r['c'].get('LE PEN',0)),4) if r else None))(ED.get('t2',{}).get(cd)))
    lens['abstention']=cellval(lambda cd: (lambda r: (round(r['abst']/r['ins'],4) if r and r['ins'] else None))(ED.get('t1',{}).get(cd)))
    mh=[None]*N
    for i in range(N):
        if land[i]: mh[i]=0
    for k,c in enumerate(cl):
        v=MHC.get(c['code'],0)
        if not v: continue
        hs=hexes.get(k)
        if hs:
            for i in hs: mh[i]+=v/len(hs)
        elif cell_com.count(k): pass
    lens['monuments']=[(round(x) if x is not None else None) for x in mh]
    CLM=clim_island(g,code)
    for k_,nom_ in (('tm','temperature'),('rr','pluie'),('gel','gel'),('tx30','chaleur')):
        if CLM.get(k_): lens[nom_]=CLM[k_]
    def cmoy(k_):
        v=CLM.get(k_)
        if not v: return None
        vv=[x for x in v if x is not None]
        return round(sum(vv)/len(vv),1) if vv else None
    CSTAT={'temperature':cmoy('tm'),'pluie':cmoy('rr'),'gel':cmoy('gel'),'chaleur':cmoy('tx30')}
    # villes de l'ile (communes >= 10 000 hab) + la prefecture
    cities=[]
    for k,c in enumerate(cl):
        p=c.get('population') or 0
        if p<10000: continue
        hs=hexes.get(k)
        cell = hs[0] if hs else None
        if cell is None: continue
        r=cell//COLS; cc2=cell%COLS
        px=(cc2+0.5*(r&1))*HSP+HSP/2; py=r*VSP+R
        st=stats_for([c['code']])
        for k_,nom_ in (('tm','temperature'),('rr','pluie'),('gel','gel'),('tx30','chaleur')):
            if CLM.get(k_) and CLM[k_][cell] is not None: st[nom_]=CLM[k_][cell]
        st['monuments']=MHC.get(c['code'])
        cities.append(dict(nom=c['nom'],code=c['code'],population=p,km2=round((c.get('surface') or 0)/100,2),
                           cell=cell,x=round(px,2),y=round(py,2),stats=st))
    cities.sort(key=lambda c:-c['population'])
    tot=sum((c.get('population') or 0) for c in cl)
    km2=sum((c.get('surface') or 0)/100 for c in cl)
    islands.append(dict(code=code,nom=g['nom'],R=R,cols=COLS,rows=ROWS,mag=round(mag,4),
        ox=ox,oy=oy,w=round(realw*mag,1),h=round(realh*mag,1),
        water=water,elev=g['elev'],relief=g['relief'],
        pop=[round(v) for v in pop],com=cell_com,
        communes=[[c['nom'],c['code'],c.get('population') or 0,round((c.get('surface') or 0)/100,2)] for c in cl],
        cities=cities,lens=lens,
        population=tot,km2=round(km2,1),ncom=len(cl),
        stats=dict(list(stats_for([c['code'] for c in cl]).items())+
                   [(k_,v_) for k_,v_ in CSTAT.items() if v_ is not None]+
                   [('monuments',sum(MHC.get(c['code'],0) for c in cl))]),
        hex_area_km2=round(1.5*SQ3*R*R,2)))
    print('%s %-12s %d casiers terre, %d hab, %d villes, alt max %d m'%(
        code,g['nom'],sum(land),tot,len(cities),max(g['elev'])))
json.dump({'islands':islands},open(OUT+'/drom.json','w'),ensure_ascii=False,separators=(',',':'))
print('drom.json',os.path.getsize(OUT+'/drom.json'))
