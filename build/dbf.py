# -*- coding: utf-8 -*-
import struct, sys
def read_dbf(path, limit=None):
    f=open(path,'rb')
    hdr=f.read(32)
    nrec,hlen,rlen=struct.unpack('<I H H',hdr[4:12])
    nf=(hlen-33)//32
    fields=[]
    for i in range(nf):
        d=f.read(32)
        nom=d[:11].split(b'\0')[0].decode('latin-1')
        typ=chr(d[11]); ln=d[16]
        fields.append((nom,typ,ln))
    f.seek(hlen)
    out=[]
    n=nrec if limit is None else min(nrec,limit)
    for k in range(n):
        rec=f.read(rlen)
        if not rec or rec[:1]==b'\x1a': break
        o={}; p=1
        for nom,typ,ln in fields:
            v=rec[p:p+ln]; p+=ln
            try: v=v.decode('utf-8')
            except UnicodeDecodeError: v=v.decode('latin-1')
            o[nom]=v.strip()
        out.append(o)
    f.close()
    return nrec, fields, out
if __name__=='__main__':
    n,fl,rows=read_dbf(sys.argv[1], int(sys.argv[2]) if len(sys.argv)>2 else 8)
    print('enregistrements',n)
    print('champs:',[(a,b,c) for a,b,c in fl])
    for r in rows: print(r)
