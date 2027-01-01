import sys, re, urllib.parse
sys.path.insert(0, '.')
from fetch import get
for q in sys.argv[1:]:
    u = 'https://www.insee.fr/fr/recherche?q=' + urllib.parse.quote(q)
    try:
        h = get(u, tries=4, timeout=90).decode('utf-8', 'replace')
    except Exception as e:
        print('###', q, 'FAIL', e); continue
    print('###', q, 'len', len(h))
    links = sorted(set(re.findall(r'/fr/statistiques/(?:fichier/)?[0-9]+[^"\'> ]*', h)))
    for m in links[:45]:
        print('   ', m)
