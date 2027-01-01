import json, sys, time, urllib.request, urllib.error
def get(u, tries=5):
    for t in range(tries):
        try:
            r = urllib.request.Request(u, headers={'User-Agent':'franceciv-build/1.0','Accept':'application/json'})
            return urllib.request.urlopen(r, timeout=40).read()
        except Exception as e:
            print('  retry', t, type(e).__name__, str(e)[:60], file=sys.stderr); time.sleep(2+2*t)
    return None
for s in sys.argv[1:]:
    print('===', s)
    b = get('https://www.data.gouv.fr/api/1/datasets/%s/' % s)
    if not b: print('  FAIL'); continue
    d = json.loads(b)
    print(' title:', d.get('title'))
    for r in d.get('resources', []):
        print('  -', r.get('format'), (r.get('filesize') or 0)//1048576, 'MB |', (r.get('title') or '')[:80])
        print('     ', (r.get('url') or '')[:150])
