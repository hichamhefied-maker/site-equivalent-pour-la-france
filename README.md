# franceciv — la France comme un jeu de stratégie

Une carte de la France métropolitaine et des cinq départements d'outre-mer dessinée
en cases hexagonales, à la manière d'un jeu de stratégie au tour par tour, et remplie
**uniquement de données publiques réelles**. Rien n'est inventé : chaque chiffre affiché
vient d'une source citée dans l'Almanach du site.

Inspiré de [usaciv](https://karpathy.ai/usaciv/) d'Andrej Karpathy, pour la France.

Page publiée : <https://claude.ai/artifact/CVZohgFf6ke9QEorWvQxKk>

---

## Ce qu'il y a dans la carte

| | |
|---|---|
| Grille | **17 399 casiers** (127 × 137), dont **5 932 terrestres** |
| Casier | hexagone pointe en haut, rayon 6 km, **93,53 km²** |
| Projection | **Lambert-93 (EPSG:2154)**, implémentée à la main dans `build/geo.py` |
| Communes | **34 746**, toutes cherchables |
| Villes portées | **988** (plus de 10 000 hab.), avec bannière, population et secteur de spécialisation |
| Lentilles | **42** variables thématiques recolorant les casiers, dont 8 économiques |
| Merveilles | **11 168** monuments historiques, en 12 catégories |
| Ressources | **1 716** installations électriques, 8 filières |
| Outre-mer | 5 encarts : Guadeloupe, Martinique, Guyane, La Réunion, Mayotte |

Le tout tient dans une page statique : pas de serveur, pas de dépendance, pas de
bibliothèque. `index.html` + une feuille de style + un fichier JavaScript + des JSON.

## Organisation du dépôt

```
site/                 la page, telle qu'elle est publiée
  index.html
  css/style.css
  js/app.js           ~2 800 lignes, canvas 2D, aucune dépendance
  data/*.json         ~8,5 Mo de données prêtes à servir
build/                la chaîne de fabrication des données (60 scripts Python)
raw/                  sources téléchargées — NON versionné, voir plus bas
```

### Servir la page en local

```bash
cd site && python3 -m http.server 8777
```

Puis <http://localhost:8777/>. Il faut un serveur HTTP : la page charge ses JSON
en `fetch`, donc `file://` ne marche pas.

## Sources des données

Toutes publiques, toutes françaises ou européennes, toutes citées dans l'Almanach
de la page (bouton **Almanach → Sources**) :

- **INSEE** — populations légales, recensement, emploi au lieu de travail, niveau de
  vie et taux de pauvreté (Filosofi), diplômes, logements, mobilités (API Melodi)
- **IGN Géoplateforme** — contours administratifs, altimétrie, **Corine Land Cover 2018**
  (occupation du sol, 44 postes regroupés en 16 familles)
- **Ministère de l'Intérieur** — résultats de l'élection présidentielle 2022, par commune
- **Météo-France** — normales climatiques 1991-2020 (température, pluie, ensoleillement,
  jours de gel, jours de chaleur)
- **Base Mérimée** (ministère de la Culture) — 46 326 monuments historiques protégés
- **INAO** — 1 853 aires d'appellation (AOC/AOP/IGP viticoles et agroalimentaires)
- **ODRE / RTE** — registre des installations de production d'électricité
- **Natural Earth** — réseau hydrographique et contours des pays voisins

## Reconstruire les données

`raw/` (≈ 740 Mo de fichiers sources téléchargés) et les intermédiaires de `build/`
(`*.pkl`, caches JSON) ne sont pas versionnés : ils sont volumineux et entièrement
reconstructibles. Les scripts les retéléchargent depuis les sources ci-dessus.

L'ordre des étapes, en gros :

```
fetch.py, dl.sh, dl_contours.py    téléchargement des sources dans raw/
grid.py                            construction de la grille hexagonale → grid.pkl
elev2.py, world_build.py           altitude, relief, eau, communes par casier
rivers2.py                         rivières
emit*.py                           écriture de site/data/*.json
clim.py + clim_emit.py             lentilles climatiques
mh.py                              merveilles (Mérimée)
siqo.py                            terroirs (INAO)
clc.py + terr_emit.py              occupation du sol (Corine Land Cover)
eco.py                             système économique (emploi par secteur NAF A38)
dom_grid.py, dom_elev2.py, dom_emit.py   les cinq encarts d'outre-mer
```

Les scripts utilisent des chemins absolus vers ce dépôt
(`/home/user/site-equivalent-pour-la-france/...`) : à adapter si vous le clonez ailleurs.

Dépendances de build : Python 3, `numpy`, `Pillow` (pour Corine Land Cover).
La page, elle, n'en a aucune.

## Licence

Le code est libre d'usage. Les données restent sous les licences de leurs producteurs —
Licence Ouverte / Etalab pour l'essentiel des sources françaises, ODbL pour Natural Earth.
