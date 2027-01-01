"""clc_hex.json -> site/data/terrain.json + lentilles d'occupation du sol."""
import json, pickle, os
B = "/home/user/site-equivalent-pour-la-france/build"; S = "/home/user/site-equivalent-pour-la-france/site"
d = json.load(open(B + "/clc_hex.json"))
F = d["familles"]; hist = d["hist"]; NC = d["n"]
g = pickle.load(open(B + "/grid.pkl", "rb"))
Wp = pickle.load(open(B + "/world_parts.pkl", "rb"))
water = Wp["water"]
IX = {f: i for i, f in enumerate(F)}
GRP = {
 "foret":    ["feuillus", "coniferes", "mixte", "broussaille"],
 "cultures": ["champs", "vigne", "verger", "bocage"],
 "urbain":   ["urbain", "carriere"],
 "naturel":  ["prairie", "garrigue", "roche", "neige", "marais"],
}
dom = [-1] * NC; part = [0] * NC
share = {k: [None] * NC for k in GRP}
nz = 0
for i in range(NC):
    if water[i] != 0:
        continue
    h = hist[i]; t = sum(h)
    if t < 30:
        continue
    nz += 1
    b = max(range(len(F)), key=lambda k: h[k])
    dom[i] = b; part[i] = int(round(100.0 * h[b] / t))
    for k, fams in GRP.items():
        share[k][i] = int(round(100.0 * sum(h[IX[f]] for f in fams) / t))
print("casiers terrestres classes:", nz)
det = [0] * NC
for i in range(NC):
    if dom[i] < 0:
        continue
    h = hist[i]; t = sum(h)
    pr = sorted(((v, k) for k, v in enumerate(h) if v), reverse=True)[:4]
    det[i] = [[k, int(round(100.0 * v / t))] for v, k in pr if round(100.0 * v / t) >= 3]
json.dump({"fams": F, "dom": dom, "part": part, "det": det}, open(S + "/data/terrain.json", "w"), separators=(",", ":"))
print("terrain.json", os.path.getsize(S + "/data/terrain.json"))

L = json.load(open(S + "/data/lenses.json"))
META = {
 "foret":    ("foret", "\U0001F333", "Forêt", "Terrain",
   "Part du casier couverte par la forêt — feuillus, conifères, forêt mixte et jeunes peuplements — d'après Corine Land Cover 2018.",
   ["#f3efe2", "#c9dfae", "#8fc878", "#4ca04c", "#1d6b35"]),
 "cultures": ("cultures", "\U0001F33E", "Terres cultivées", "Terrain",
   "Part du casier en cultures : terres arables, vignes, vergers et systèmes culturaux complexes (Corine Land Cover 2018).",
   ["#f3efe2", "#f0e4b0", "#e2c667", "#c89c38", "#9a6f1d"]),
 "urbain":   ("urbain", "\U0001F3D7", "Sols artificialisés", "Terrain",
   "Part du casier bâtie ou artificialisée : tissu urbain, zones d'activité, infrastructures, carrières (Corine Land Cover 2018).",
   ["#f3efe2", "#eccdd2", "#df9aa6", "#c75f74", "#8e2340"]),
 "naturel":  ("naturel", "\U0001FAA8", "Milieux naturels ouverts", "Terrain",
   "Part du casier en prairies naturelles, landes et garrigues, rochers, glaciers et zones humides (Corine Land Cover 2018).",
   ["#f3efe2", "#dfe3c8", "#bcc79a", "#93a271", "#657349"]),
}
keep = [x for x in L["lenses"] if x["id"] not in META]
for k, (lid, emo, nom, grp, desc, ramp) in META.items():
    vals = share[k]
    keep.append({"id": lid, "emoji": emo, "nom": nom, "groupe": grp, "unit": "%",
                 "description": desc, "scale": "lin", "by": "cell", "format": "f0", "ramp": ramp,
                 "source": "Corine Land Cover 2018, IGN G\u00e9oplateforme (Minist\u00e8re de la Transition \u00e9cologique)",
                 "domain": [0, 100], "values": vals})
L["lenses"] = keep
json.dump(L, open(S + "/data/lenses.json", "w"), separators=(",", ":"))
print("lentilles:", len(keep), "taille", os.path.getsize(S + "/data/lenses.json"))
