import csv,sys,collections
csv.field_size_limit(10**9)
P='/home/user/site-equivalent-pour-la-france/raw/mh.csv'
f=open(P,encoding='utf-8-sig',newline='')
r=csv.DictReader(f,delimiter=';')
print(len(r.fieldnames),'colonnes')
n=0; den=collections.Counter(); nat=collections.Counter(); nocoord=0; nocog=0
ex=[]
for row in r:
    n+=1
    den[(row.get('Denomination_de_l_edifice') or '').strip().lower()]+=1
    nat[(row.get('Nature_de_la_protection') or '').strip()]+=1
    if not (row.get('coordonnees_au_format_WGS84') or '').strip(): nocoord+=1
    if not (row.get('COG_Insee_lors_de_la_protection') or '').strip(): nocog+=1
    if len(ex)<3: ex.append({k:row.get(k) for k in ['Titre_editorial_de_la_notice','Denomination_de_l_edifice','COG_Insee_lors_de_la_protection','coordonnees_au_format_WGS84','Nature_de_la_protection','Siecle_de_la_campagne_principale_de_construction','Commune_forme_editoriale']})
print('lignes',n,'sans coord',nocoord,'sans COG',nocog)
print('--- natures ---'); [print(' ',k,v) for k,v in nat.most_common(12)]
print('--- denominations ---'); [print(' ',k,v) for k,v in den.most_common(30)]
print('--- exemples ---')
for e in ex: print(e)
