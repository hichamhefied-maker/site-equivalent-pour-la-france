import os, sys, time, urllib.request, ssl, gzip, io
CA = "/root/.ccr/ca-bundle.crt"
PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
ctx = ssl.create_default_context(cafile=CA)
def get(url, tries=6, timeout=180):
    last = None
    for i in range(tries):
        try:
            op = urllib.request.build_opener(
                urllib.request.ProxyHandler({"https": PROXY} if PROXY else {}),
                urllib.request.HTTPSHandler(context=ctx))
            req = urllib.request.Request(url, headers={
                "User-Agent": "franceciv-data-build/1.0",
                "Accept-Encoding": "gzip",
                "Accept": "*/*"})
            with op.open(req, timeout=timeout) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
                return data
        except Exception as e:
            last = e
            sys.stderr.write("retry %d %s: %s\n" % (i+1, url[:90], e))
            time.sleep(2 + 3*i)
    raise last
def save(url, path, **kw):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        sys.stderr.write("cached %s\n" % path); return path
    d = get(url, **kw)
    open(path, "wb").write(d)
    sys.stderr.write("saved %s (%d bytes)\n" % (path, len(d)))
    return path
