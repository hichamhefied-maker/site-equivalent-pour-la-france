# -*- coding: utf-8 -*-
"""Systeme economique : lentilles du groupe "Economie" + classements nationaux.

Tout vient de l'emploi au lieu de travail par secteur (NAF A38), recensement
INSEE 2023, deja present dans world.json (par departement) et cities.json.
Aucun chiffre n'est modelise : on regroupe des secteurs et on divise par
l'emploi total ou la population, rien de plus.

Ecrit : site/data/lenses.json (ajout des lentilles eco_*), site/data/nation.json
(bloc "eco" : classements et agregats nationaux).
"""
import json

B = "/home/user/site-equivalent-pour-la-france/build"
S = "/home/user/site-equivalent-pour-la-france/site"

W = json.load(open(S + "/data/world.json"))
CIT = json.load(open(S + "/data/cities.json"))
NAT = json.load(open(S + "/data/nation.json"))
LF = json.load(open(S + "/data/lenses.json"))

DEPS = W["departements"]

# --- regroupements de secteurs -------------------------------------------
# Chaque groupe est une somme de secteurs A38 tels que nommes dans nation.industries.
GRP = {
    "agri":       ["agriculture"],
    "manuf":      ["agro", "industrie", "transport_mat"],
    "energie":    ["energie"],
    "batiment":   ["construction"],
    "metro":      ["information", "finance", "scientifique"],
    "presentiel": ["commerce", "hcr", "sante", "enseignement", "public"],
    "tourisme":   ["hcr"],
    "logistique": ["transports"],
    "public":     ["public", "enseignement", "sante"],
}


def part(jobs, keys, tot):
    if not tot:
        return None
    return 100.0 * sum(jobs.get(k, 0) for k in keys) / tot


# --- valeurs par departement ---------------------------------------------
vals = {k: {} for k in ["emploi_dens", "eco_manuf", "eco_agri", "eco_metro",
                        "eco_public", "eco_tourisme", "eco_logistique"]}
spec = {}          # code dept -> index du secteur dominant (quotient de localisation)
spec_detail = {}

NJ = NAT["jobs"]
NTOT = float(sum(NJ.values()))
nat_share = {k: v / NTOT for k, v in NJ.items()}
SECT_ORDER = [k for k, _ in sorted(NJ.items(), key=lambda t: -t[1])]

for d in DEPS:
    j = d.get("jobs") or {}
    tot = float(d.get("emplois") or sum(j.values()))
    pop = d.get("population") or 0
    c = d["code"]
    if tot and pop:
        vals["emploi_dens"][c] = round(100.0 * tot / pop, 1)
    vals["eco_manuf"][c] = round(part(j, GRP["manuf"], tot), 1)
    vals["eco_agri"][c] = round(part(j, GRP["agri"], tot), 1)
    vals["eco_metro"][c] = round(part(j, GRP["metro"], tot), 1)
    vals["eco_public"][c] = round(part(j, GRP["public"], tot), 1)
    vals["eco_tourisme"][c] = round(part(j, GRP["tourisme"], tot), 1)
    vals["eco_logistique"][c] = round(part(j, GRP["logistique"], tot), 1)
    # secteur ou le departement pese le plus par rapport a la moyenne nationale
    best, bq = None, 0
    for k, v in j.items():
        sh = v / tot if tot else 0
        if sh < 0.02 or not nat_share.get(k):
            continue
        q = sh / nat_share[k]
        if q > bq:
            bq, best = q, k
    if best:
        spec[c] = SECT_ORDER.index(best)
        spec_detail[c] = [best, round(bq, 2)]

CATCOL = NAT["industry_colors"]
CATS = [{"nom": NAT["industries"][k], "col": CATCOL.get(k, "#c9a45c")} for k in SECT_ORDER]

SRC = ("INSEE, recensement 2023 — emploi au lieu de travail par secteur (NAF A38), "
       "jeu DS_RP_TD_EMPLOI_LT_EMPFORMACTIVITY_COMP (API Melodi)")
DEPT_NOTE = (" L'emploi par secteur n'est publié à ce niveau de détail qu'au département : "
             "la lentille est donc uniforme à l'intérieur de chaque département.")

RAMP_CHAUD = ["#11303a", "#1d5560", "#3f7d6a", "#8aa85a", "#d4a94a", "#d2722f", "#a8352a"]
RAMP_FROID = ["#1a1730", "#27304f", "#2f5070", "#3f7a92", "#69a5a6", "#a8c98c", "#e4dc92"]

NEW = [
    {"id": "emploi_dens", "nom": "Emplois pour 100 habitants", "emoji": "\U0001F4BC",
     "unit": "emplois au lieu de travail pour 100 habitants", "format": "f1",
     "ramp": RAMP_FROID, "domain": [25, 70],
     "description": "Nombre d'emplois situés dans le département pour 100 habitants. "
                    "Au-dessus de 45, le département fait travailler plus de monde qu'il n'en loge "
                    "en âge de travailler : c'est un pôle d'emploi. En dessous de 35, il est "
                    "surtout résidentiel." + DEPT_NOTE},
    {"id": "eco_manuf", "nom": "Poids de l'industrie", "emoji": "\U0001F3ED",
     "unit": "part de l'emploi dans l'industrie manufacturière", "format": "pct100",
     "ramp": RAMP_CHAUD, "domain": [3, 25],
     "description": "Part des emplois dans l'industrie manufacturière : agroalimentaire, "
                    "industrie manufacturière hors matériels de transport, et matériels de "
                    "transport. L'énergie, l'eau, les déchets et la construction sont comptés à part."
                    + DEPT_NOTE},
    {"id": "eco_agri", "nom": "Poids de l'agriculture", "emoji": "\U0001F33E",
     "unit": "part de l'emploi dans l'agriculture", "format": "pct100",
     "ramp": ["#1b2418", "#2d3d22", "#49622e", "#6d8a3a", "#9fb74e", "#d2d56a"],
     "domain": [0.3, 12],
     "description": "Part des emplois dans l'agriculture, la sylviculture et la pêche. "
                    "Il s'agit des emplois au lieu de travail, donc des actifs agricoles, "
                    "pas de la surface cultivée — pour celle-ci, voir la lentille Cultures."
                    + DEPT_NOTE},
    {"id": "eco_metro", "nom": "Fonctions métropolitaines", "emoji": "\U0001F52C",
     "unit": "part de l'emploi dans l'information, la finance et les études", "format": "pct100",
     "ramp": RAMP_FROID, "domain": [6, 30],
     "description": "Part des emplois dans l'information-communication, la finance-assurance "
                    "et les activités spécialisées, scientifiques et techniques. Ce sont les "
                    "fonctions qui se concentrent dans les grandes aires urbaines." + DEPT_NOTE},
    {"id": "eco_public", "nom": "Économie publique et sociale", "emoji": "\U0001F3DB",
     "unit": "part de l'emploi dans l'administration, l'enseignement et la santé", "format": "pct100",
     "ramp": ["#1a1b2b", "#2b3350", "#3f5573", "#5d7f8d", "#8aa894", "#c2cc9a"],
     "domain": [28, 50],
     "description": "Part des emplois dans l'administration publique, l'enseignement et la "
                    "santé-action sociale. Cette part monte là où l'emploi privé est rare : "
                    "elle mesure autant le poids du secteur public que la faiblesse du reste."
                    + DEPT_NOTE},
    {"id": "eco_tourisme", "nom": "Poids du tourisme", "emoji": "\U0001F37D",
     "unit": "part de l'emploi dans l'hébergement et la restauration", "format": "pct100",
     "ramp": ["#1d1726", "#3a2138", "#5f3044", "#8c4848", "#bd7144", "#e2ab58"],
     "domain": [2, 14],
     "description": "Part des emplois dans l'hébergement et la restauration. C'est le meilleur "
                    "indicateur de l'économie touristique disponible à l'échelle du département : "
                    "il culmine sur le littoral, en montagne et à Paris." + DEPT_NOTE},
    {"id": "eco_logistique", "nom": "Poids de la logistique", "emoji": "\U0001F69B",
     "unit": "part de l'emploi dans les transports et l'entreposage", "format": "pct100",
     "ramp": ["#161d28", "#23354a", "#325270", "#4a7490", "#7c9ea8", "#bdc8b0"],
     "domain": [2.5, 12],
     "description": "Part des emplois dans les transports et l'entreposage : ports, aéroports, "
                    "plateformes logistiques, fret ferroviaire et routier." + DEPT_NOTE},
]

for L in NEW:
    L.update({"groupe": "\u00c9conomie", "scale": "linear", "by": "dept",
              "source": SRC, "values": vals[L["id"]]})

NEW.append({
    "id": "eco_spec", "groupe": "\u00c9conomie", "nom": "Spécialisation dominante",
    "emoji": "\U0001F9ED", "unit": "secteur où le département pèse le plus",
    "format": "cat", "scale": "cat", "cats": CATS, "domain": [0, len(CATS) - 1],
    "ramp": [c["col"] for c in CATS[:2]], "by": "dept", "values": spec, "source": SRC,
    "description": "Secteur dont la part dans l'emploi du département dépasse le plus "
                   "la part de ce même secteur dans l'emploi national (quotient de "
                   "localisation). Seuls les secteurs pesant au moins 2 % de l'emploi local "
                   "sont retenus, pour éviter qu'un secteur minuscule ne l'emporte." + DEPT_NOTE})

# remplace les versions precedentes s'il y en a, puis ajoute
ids = set(L["id"] for L in NEW)
LF["lenses"] = [l for l in LF["lenses"] if l["id"] not in ids] + NEW

# --- classements nationaux pour l'almanach --------------------------------
def top(key, n=6, rev=True):
    rows = [(d["code"], d["nom"], vals[key].get(d["code"])) for d in DEPS]
    rows = [r for r in rows if r[2] is not None]
    rows.sort(key=lambda r: r[2], reverse=rev)
    return [[r[0], r[1], r[2]] for r in rows[:n]]


villes = sorted((c for c in CIT if c.get("emplois")), key=lambda c: -c["emplois"])[:12]

NAT["eco"] = {
    "emplois": NAT["emplois"],
    "actifs_pour_100": round(100.0 * NAT["emplois"] / NAT["population"], 1),
    "secteurs": [[k, NJ[k], round(100.0 * NJ[k] / NTOT, 1)] for k in SECT_ORDER],
    "tops": {k: top(k) for k in vals},
    "flops": {"emploi_dens": top("emploi_dens", 6, False)},
    "villes": [[c["nom"], c["emplois"], round(100.0 * c["emplois"] / c["population"], 0)]
               for c in villes],
    "spec": spec_detail,
    "note": "Emploi au lieu de travail : une personne est comptée là où elle travaille, "
            "pas là où elle habite.",
}

json.dump(LF, open(S + "/data/lenses.json", "w"), ensure_ascii=False, separators=(",", ":"))
json.dump(NAT, open(S + "/data/nation.json", "w"), ensure_ascii=False, separators=(",", ":"))

print("lentilles economiques :", len(NEW), "— total", len(LF["lenses"]))
print("emplois nationaux", NAT["emplois"], "soit", NAT["eco"]["actifs_pour_100"], "pour 100 hab.")
print("top emplois/100 hab :", [(r[1], r[2]) for r in NAT["eco"]["tops"]["emploi_dens"][:3]])
print("top industrie       :", [(r[1], r[2]) for r in NAT["eco"]["tops"]["eco_manuf"][:3]])
print("top tourisme        :", [(r[1], r[2]) for r in NAT["eco"]["tops"]["eco_tourisme"][:3]])
print("specialisations     :", len(spec), "departements")
