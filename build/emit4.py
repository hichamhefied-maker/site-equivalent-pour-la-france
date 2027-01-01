import sys, json, os, collections
OUT = '/home/user/site-equivalent-pour-la-france/site/data'
emp = json.load(open('/home/user/site-equivalent-pour-la-france/build/emp_cache.json'))

A38 = {
 'AZ': "Agriculture, sylviculture et pêche", 'BZ': "Industries extractives",
 'CA': "Agroalimentaire", 'CB': "Textile, habillement, cuir", 'CC': "Bois, papier, imprimerie",
 'CD': "Cokéfaction et raffinage", 'CE': "Industrie chimique", 'CF': "Industrie pharmaceutique",
 'CG': "Plastique, caoutchouc, minéraux", 'CH': "Métallurgie", 'CI': "Informatique et électronique",
 'CJ': "Équipements électriques", 'CK': "Machines et équipements", 'CL': "Matériels de transport",
 'CM': "Autres industries, réparation", 'DZ': "Énergie", 'EZ': "Eau, déchets, dépollution",
 'FZ': "Construction", 'GZ': "Commerce et réparation automobile", 'HZ': "Transports et entreposage",
 'IZ': "Hébergement et restauration", 'JA': "Édition, audiovisuel", 'JB': "Télécommunications",
 'JC': "Services informatiques", 'KZ': "Finance et assurance", 'LZ': "Activités immobilières",
 'MA': "Droit, gestion, ingénierie", 'MB': "Recherche-développement", 'MC': "Autres activités scientifiques",
 'NZ': "Services administratifs et de soutien", 'OZ': "Administration publique", 'PZ': "Enseignement",
 'QA': "Santé humaine", 'QB': "Action sociale et médico-social", 'RZ': "Arts, spectacles, loisirs",
 'SZ': "Autres services", 'TZ': "Emplois à domicile", 'UZ': "Activités extra-territoriales",
}
GROUPS = [
 ('agriculture', "Agriculture, sylviculture, pêche", ['AZ'], '#7fbf3f'),
 ('agro', "Agroalimentaire", ['CA'], '#a8c24d'),
 ('industrie', "Industrie manufacturière", ['CB','CC','CD','CE','CF','CG','CH','CI','CJ','CK','CM'], '#d9823b'),
 ('transport_mat', "Matériels de transport", ['CL'], '#c96a2e'),
 ('energie', "Énergie, eau, déchets, mines", ['BZ','DZ','EZ'], '#e8c44d'),
 ('construction', "Construction", ['FZ'], '#b98b55'),
 ('commerce', "Commerce", ['GZ'], '#e0a24f'),
 ('transports', "Transports et entreposage", ['HZ'], '#9a8ad0'),
 ('hcr', "Hébergement et restauration", ['IZ'], '#df7b9a'),
 ('information', "Information et communication", ['JA','JB','JC'], '#4fa3e0'),
 ('finance', "Finance et assurance", ['KZ'], '#f2c94c'),
 ('immobilier', "Activités immobilières", ['LZ'], '#9fb0bf'),
 ('scientifique', "Activités scientifiques et techniques", ['MA','MB','MC'], '#59c2c9'),
 ('soutien', "Services administratifs et de soutien", ['NZ'], '#8d9aa6'),
 ('public', "Administration publique", ['OZ'], '#7f8fa6'),
 ('enseignement', "Enseignement", ['PZ'], '#6fa8dc'),
 ('sante', "Santé et action sociale", ['QA','QB'], '#e06c6c'),
 ('arts', "Arts, spectacles et loisirs", ['RZ'], '#c77fd0'),
 ('autres', "Autres services", ['SZ','TZ','UZ'], '#9c9c9c'),
]
YIELDS = [
 {'key':'food','emoji':'🌾','label':'Nourriture','color':'#7fbf3f','unit':'emplois','codes':['AZ'],
  'description':"Emplois au lieu de travail dans l'agriculture, la sylviculture et la pêche (NAF A38 : AZ)."},
 {'key':'production','emoji':'⚙️','label':'Production','color':'#d9823b','unit':'emplois',
  'codes':['BZ','CA','CB','CC','CD','CE','CF','CG','CH','CI','CJ','CK','CL','CM','DZ','EZ','FZ'],
  'description':"Industrie (extractive, manufacturière, énergie, eau et déchets) et construction (BZ à FZ)."},
 {'key':'gold','emoji':'💰','label':'Or','color':'#f2c94c','unit':'emplois',
  'codes':['GZ','HZ','IZ','KZ','LZ'],
  'description':"Commerce, transports, hébergement-restauration, finance-assurance et immobilier (GZ, HZ, IZ, KZ, LZ) : les secteurs marchands qui font circuler l'argent."},
 {'key':'science','emoji':'🔬','label':'Science','color':'#4fa3e0','unit':'emplois',
  'codes':['JA','JB','JC','MA','MB','MC'],
  'description':"Information-communication et activités spécialisées, scientifiques et techniques (JA-JC, MA-MC)."},
 {'key':'culture','emoji':'🎭','label':'Culture','color':'#c77fd0','unit':'emplois','codes':['RZ'],
  'description':"Arts, spectacles et activités récréatives (RZ)."},
]

def agg(rec):
    jobs = {}
    for key, lab, codes, col in GROUPS:
        v = sum(rec.get(c, 0) for c in codes)
        if v: jobs[key] = int(round(v))
    y = {}
    for Y in YIELDS:
        y[Y['key']] = int(round(sum(rec.get(c, 0) for c in Y['codes'])))
    tot = rec.get('_T')
    return y, jobs, int(round(tot)) if tot else sum(jobs.values())

world = json.load(open(OUT + '/world.json'))
cities = json.load(open(OUT + '/cities.json'))
nation = json.load(open(OUT + '/nation.json'))

nat = collections.Counter()
nd = 0
for d in world['departements']:
    rec = emp.get('DEP-' + d['code'])
    if not rec: continue
    nd += 1
    for k, v in rec.items(): nat[k] += v
    y, jobs, tot = agg(rec)
    d['yields'] = y; d['jobs'] = jobs; d['emplois'] = tot
nc = 0
for c in cities:
    rec = emp.get('COM-' + c['code'])
    if not rec: continue
    nc += 1
    y, jobs, tot = agg(rec)
    c['yields'] = y; c['jobs'] = jobs; c['emplois'] = tot
print('depts with employment', nd, '/', len(world['departements']), file=sys.stderr)
print('cities with employment', nc, '/', len(cities), file=sys.stderr)

ny, njobs, ntot = agg(nat)
nation['national'] = ny
nation['jobs'] = njobs
nation['emplois'] = ntot
nation['yields'] = YIELDS
nation['industries'] = {k: lab for k, lab, c, col in GROUPS}
nation['industry_colors'] = {k: col for k, lab, c, col in GROUPS}
nation['emploi_vintage'] = "Recensement de la population 2023, emploi au lieu de travail (INSEE, table EMP2 / API Melodi)"
nation['sources'] = [
  ["Emploi au lieu de travail par secteur (NAF A38)",
   "INSEE, recensement 2023, jeu DS_RP_TD_EMPLOI_LT_EMPFORMACTIVITY_COMP (API Melodi)",
   "Licence ouverte"]
]
json.dump(world, open(OUT + '/world.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(cities, open(OUT + '/cities.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(nation, open(OUT + '/nation.json', 'w'), ensure_ascii=False)
print('national', ntot, ny, file=sys.stderr)
