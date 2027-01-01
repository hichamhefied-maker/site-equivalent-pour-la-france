import sys, json, os, threading, queue, time
sys.path.insert(0, '/home/user/site-equivalent-pour-la-france/build')
from fetch import get
B = 'https://api.insee.fr/melodi/data/DS_RP_TD_EMPLOI_LT_EMPFORMACTIVITY_COMP'
CACHE = '/home/user/site-equivalent-pour-la-france/build/emp_cache.json'
done = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

depts = [d['code'] for d in json.load(open('/home/user/site-equivalent-pour-la-france/raw/dept_meta.json')) if len(d['code']) == 2]
cities = json.load(open('/home/user/site-equivalent-pour-la-france/site/data/cities.json'))
targets = ['DEP-' + c for c in depts] + ['COM-' + c['code'] for c in cities]
targets = [t for t in targets if t not in done]
print('targets', len(targets), flush=True)

q = queue.Queue()
for t in targets: q.put(t)
lock = threading.Lock(); n = [0]

def work():
    while True:
        try: g = q.get_nowait()
        except queue.Empty: return
        try:
            d = json.loads(get(B + '?GEO=%s&SEX=_T&EMPFORM=_T&maxResult=100' % g, tries=6, timeout=90))
            rec = {}
            for o in d.get('observations', []):
                rec[o['dimensions']['EMP_ACTIVITY']] = round(o['measures']['OBS_VALUE_NIVEAU']['value'], 1)
        except Exception as e:
            sys.stderr.write('fail %s %s\n' % (g, str(e)[:70])); continue
        with lock:
            done[g] = rec; n[0] += 1
            if n[0] % 100 == 0:
                json.dump(done, open(CACHE, 'w'))
                print('  %d/%d' % (n[0], len(targets)), flush=True)

ts = [threading.Thread(target=work, daemon=True) for _ in range(5)]
for t in ts: t.start()
for t in ts: t.join()
json.dump(done, open(CACHE, 'w'))
print('cached', len(done), flush=True)
