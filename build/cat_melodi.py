import json, sys
from fetch import get
# Melodi catalogue of datasets
d = json.loads(get('https://api.insee.fr/melodi/catalog/all', tries=5, timeout=180))
print(type(d).__name__, len(d) if hasattr(d,'__len__') else '')
open('/home/user/site-equivalent-pour-la-france/raw/melodi_catalog.json','w').write(json.dumps(d))
