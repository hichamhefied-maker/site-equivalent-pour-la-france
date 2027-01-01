"""Corine Land Cover 2018 (IGN Geoplateforme WMS) -> occupation du sol par casier."""
import sys, os, math, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import geo

RAW = "/home/user/site-equivalent-pour-la-france/raw/ign"
IMG = os.path.join(RAW, "clc18.png")
R6 = 6378137.0

# palette officielle CORINE Land Cover (code -> RGB)
CLC = {
 111:(230,0,77), 112:(255,0,0), 121:(204,77,242), 122:(204,0,0), 123:(230,204,204),
 124:(230,204,230), 131:(166,0,204), 132:(166,77,0), 133:(255,77,255), 141:(255,166,255),
 142:(255,230,255), 211:(255,255,168), 212:(255,255,0), 213:(230,230,0), 221:(230,128,0),
 222:(242,166,77), 223:(230,166,0), 231:(230,230,77), 241:(255,230,166), 242:(255,230,77),
 243:(230,204,77), 244:(242,204,166), 311:(128,255,0), 312:(0,166,0), 313:(77,255,0),
 321:(204,242,77), 322:(166,255,128), 323:(166,230,77), 324:(166,242,0), 331:(230,230,230),
 332:(204,204,204), 333:(204,255,204), 334:(0,0,0), 335:(166,230,204), 411:(166,166,255),
 412:(77,77,255), 421:(204,204,255), 422:(230,230,255), 423:(166,166,230), 511:(0,204,242),
 512:(128,242,230), 521:(0,255,166), 522:(166,255,230), 523:(230,242,255),
}
# 44 postes -> 12 familles de terrain
FAM = {
 'urbain':   [111,112,121,122,123,124,133,141,142],
 'carriere': [131,132],
 'champs':   [211,212,213,241,242,243],
 'vigne':    [221],
 'verger':   [222,223],
 'bocage':   [244],
 'prairie':  [231,321],
 'feuillus': [311],
 'coniferes':[312],
 'mixte':    [313],
 'garrigue': [322,323],
 'broussaille':[324],
 'roche':    [331,332,333,334],
 'neige':    [335],
 'marais':   [411,412,421,422,423],
 'eau':      [511,512,521,522,523],
}
FAMS = list(FAM)
CODE2FAM = {}
for fi, f in enumerate(FAMS):
    for c in FAM[f]:
        CODE2FAM[c] = fi

BOX = (-5.6, 41.0, 10.0, 51.4)          # lon0, lat0, lon1, lat1


def merc(lon, lat):
    return R6 * math.radians(lon), R6 * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def fetch():
    if os.path.exists(IMG) and os.path.getsize(IMG) > 100000:
        print("deja telecharge", os.path.getsize(IMG)); return
    x0, y0 = merc(BOX[0], BOX[1]); x1, y1 = merc(BOX[2], BOX[3])
    w = 5010
    h = int(round(w * (y1 - y0) / (x1 - x0)))
    url = ("https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap"
           "&LAYERS=LANDCOVER.CLC18_FR&STYLES=&CRS=EPSG:3857&FORMAT=image/png"
           "&WIDTH=%d&HEIGHT=%d&BBOX=%f,%f,%f,%f" % (w, h, x0, y0, x1, y1))
    print("GET", w, "x", h)
    import subprocess
    r = subprocess.run(["curl", "-sS", "--max-time", "600", "-o", IMG, url])
    print("rc", r.returncode, os.path.getsize(IMG) if os.path.exists(IMG) else 0)


def main():
    fetch()
    im = Image.open(IMG).convert("RGB")
    W, H = im.size
    print("image", W, H)
    a = np.asarray(im, dtype=np.uint8)
    key = (a[:, :, 0].astype(np.int32) << 16) | (a[:, :, 1].astype(np.int32) << 8) | a[:, :, 2]
    uniq, cnt = np.unique(key, return_counts=True)
    print("couleurs distinctes:", len(uniq))
    pal = {}
    for c, rgb in CLC.items():
        pal[(rgb[0] << 16) | (rgb[1] << 8) | rgb[2]] = c
    hit = sum(int(n) for k, n in zip(uniq, cnt) if int(k) in pal)
    print("pixels reconnus: %.2f %%" % (100.0 * hit / key.size))
    top_unknown = sorted(((int(n), int(k)) for k, n in zip(uniq, cnt) if int(k) not in pal), reverse=True)[:8]
    for n, k in top_unknown:
        print("  inconnu #%06x %d px (%.2f %%)" % (k, n, 100.0 * n / key.size))

    # plus proche couleur de la palette (le rendu WMS reechantillonne : +/- 3 par canal)
    codes = sorted(CLC)
    prgb = np.array([CLC[c] for c in codes], dtype=np.int32)
    urgb = np.stack([(uniq >> 16) & 255, (uniq >> 8) & 255, uniq & 255], axis=1).astype(np.int32)
    famu = np.full(len(uniq), -1, dtype=np.int8)
    STEP = 60000
    for i in range(0, len(uniq), STEP):
        u = urgb[i:i + STEP]
        d = ((u[:, None, :] - prgb[None, :, :]) ** 2).sum(2)
        bi = d.argmin(1); bd = d.min(1)
        f = np.array([CODE2FAM[codes[j]] for j in range(len(codes))], dtype=np.int8)[bi]
        famu[i:i + STEP] = np.where(bd <= 144, f, -1)
    famu[urgb.min(1) >= 248] = -1                      # fond blanc hors de France
    lut = np.full(1 << 24, -1, dtype=np.int8)
    lut[uniq] = famu
    fam = lut[key]                                     # (H, W) int8, -1 = inconnu
    print("pixels classes: %.2f %%" % (100.0 * (fam >= 0).sum() / fam.size))

    # grille
    g = pickle.load(open("/home/user/site-equivalent-pour-la-france/build/grid.pkl", "rb"))
    R, COLS, ROWS = g["R"], g["COLS"], g["ROWS"]
    OX, OY = g["OX"], g["OY"]
    HSP = math.sqrt(3) * R; VSP = 1.5 * R
    NC = COLS * ROWS
    hist = np.zeros((NC, len(FAMS)), dtype=np.int32)

    x0, y0 = merc(BOX[0], BOX[1]); x1, y1 = merc(BOX[2], BOX[3])
    xs = x0 + (np.arange(W) + 0.5) * (x1 - x0) / W
    lons = np.degrees(xs / R6)
    # constantes Lambert-93
    n, F, rho0 = geo._n, geo._F, geo._rho0
    E = geo.E
    CHUNK = 250
    for r0 in range(0, H, CHUNK):
        r1 = min(H, r0 + CHUNK)
        ys = y1 - (np.arange(r0, r1) + 0.5) * (y1 - y0) / H
        lats = np.degrees(2 * np.arctan(np.exp(ys / R6)) - math.pi / 2)
        LO = np.radians(lons)[None, :]
        LA = np.radians(lats)[:, None]
        s = np.sin(LA)
        t = np.tan(math.pi / 4 - LA / 2) / ((1 - E * s) / (1 + E * s)) ** (E / 2)
        rho = geo.A * F * t ** n
        th = n * (LO - geo.LON0)
        X = geo.X0 + rho * np.sin(th)
        Y = geo.Y0 + rho0 - rho * np.cos(th)
        mx = X / 1000.0 - OX
        my = OY - Y / 1000.0
        row = np.floor(my / VSP).astype(np.int32)
        ok = (row >= 0) & (row < ROWS)
        col = np.floor((mx - 0.5 * (row & 1) * HSP) / HSP).astype(np.int32)
        ok &= (col >= 0) & (col < COLS)
        f = fam[r0:r1]
        ok &= (f >= 0)
        idx = (row * COLS + col)[ok]
        np.add.at(hist, (idx, f[ok].astype(np.int32)), 1)
        if r0 % 1000 == 0: print(" ligne", r0, "/", H, flush=True)

    tot = hist.sum(axis=1)
    print("casiers avec donnee:", int((tot > 0).sum()))
    out = {"familles": FAMS, "n": NC, "dom": [], "part": [], "tot": []}
    dom = np.where(tot > 0, hist.argmax(axis=1), -1)
    part = np.zeros(NC)
    nz = tot > 0
    part[nz] = hist[nz, dom[nz]] / tot[nz]
    out["dom"] = dom.tolist()
    out["part"] = [round(float(v), 3) for v in part]
    out["tot"] = tot.tolist()
    out["hist"] = hist.tolist()
    json.dump(out, open("/home/user/site-equivalent-pour-la-france/build/clc_hex.json", "w"))
    print("ecrit build/clc_hex.json")
    # resume
    import collections
    cc = collections.Counter(int(d) for d in dom if d >= 0)
    for i, c in cc.most_common():
        print("  %-10s %6d casiers" % (FAMS[i], c))


main()
