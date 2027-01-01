import csv, json, io, collections
RAW='/home/user/site-equivalent-pour-la-france/raw/'
def parse(path, ncand):
    rows={}
    with open(path, encoding='latin-1') as f:
        rd=csv.reader(f, delimiter=';')
        head=next(rd)
        for r in rd:
            if len(r) < 19+7: continue
            dep=r[0].strip(); com=r[2].strip()
            code = dep + com.zfill(3) if len(dep)==2 else dep+com
            ins=int(r[5] or 0); abst=int(r[6] or 0); vot=int(r[8] or 0)
            blancs=int(r[10] or 0); nuls=int(r[13] or 0); exp=int(r[16] or 0)
            cands={}
            i=19
            while i+6 < len(r)+1 and i+4 <= len(r)-1:
                nom=r[i+2].strip()
                try: voix=int(r[i+4] or 0)
                except ValueError: break
                if nom: cands[nom]=cands.get(nom,0)+voix
                i+=7
            rows[code]=dict(ins=ins,abst=abst,vot=vot,blancs=blancs,nuls=nuls,exp=exp,c=cands)
    return rows
t1=parse(RAW+'pres22_t1.txt',12)
t2=parse(RAW+'pres22_t2.txt',2)
print('T1 communes',len(t1),'T2',len(t2))
tot=collections.Counter()
ins=0; exp=0
for k,v in t1.items():
    ins+=v['ins']; exp+=v['exp']
    for n,x in v['c'].items(): tot[n]+=x
print('T1 inscrits',f"{ins:,}",'exprimes',f"{exp:,}")
for n,x in tot.most_common(): print(f"  {n:12s} {x:>10,} {100*x/exp:5.2f}%")
tot2=collections.Counter(); ins2=0; exp2=0; blancs2=0
for k,v in t2.items():
    ins2+=v['ins']; exp2+=v['exp']; blancs2+=v['blancs']
    for n,x in v['c'].items(): tot2[n]+=x
print('T2 inscrits',f"{ins2:,}",'exprimes',f"{exp2:,}", 'blancs',f"{blancs2:,}")
for n,x in tot2.most_common(): print(f"  {n:12s} {x:>10,} {100*x/exp2:5.2f}%")
json.dump({'t1':t1,'t2':t2}, open(RAW+'elec22.json','w'))
