"""Audited cross-language duplicates, location conflicts and category exceptions.
Keys are source identifiers. Local overrides cannot silently join distant places.
"""
import re
from .categories import norm

# First ID is retained. Evidence for every contributing point is preserved.
EQUIVALENTS = """
Q23013089 osm-n1033177889
osm-n4241765423 osm-w360692905
osm-r17865775 wv-0bcbce50b060c55e
Q17354602 wv-fd875c305d9f86f9
Q3360974 Q119025676
osm-w42693125 wv-d324e7ede81c2cb4
Q87745332 osm-n7948650860
Q86724639 wv-f84ccfd187b809a7
Q1393557 wv-b0370dd230ed31a2
Q140070128 wv-fc9aca74706b2cff
Q94995286 wv-6ee53c7ac740d99f
Q87745203 wv-86ac1dfaddba39de
Q16640177 osm-w296560052
Q23805261 osm-n3832451091
Q54900632 osm-n4639655289
Q29513893 Q60544469
Q608638 wv-944c3b331e4f2ae7
Q28714426 wv-a815b9e0f7ce4c9f wv-976044cd7f41519c
Q12192229 osm-w247622281
Q124098286 osm-n11809517579
osm-w299069052 osm-n3233869369
osm-n4919173621 osm-w209386378
Q23805268 osm-n4323702185
Q23802378 osm-n3649038607
Q1952148 wv-cd510199b0b9608b
osm-n4637947041 wv-938fe043e4e15bee
osm-w1296445991 wv-0bea9ce41a0adca2
Q86724218 Q30315035
Q858024 osm-w341070034
Q16665606 wv-3915aa563bd07766
Q85829801 wv-91d7d7b1a66e3e21
Q3846204 wv-3b6f63bb7ad7b5c8
osm-w312325317 wv-c9780354994a76e0 wv-849a24db80cf4291
Q500367 osm-n4109388756
osm-w375391066 wv-5235ca65f00603d1
Q84794333 osm-n11407518387
Q3426859 osm-n1540360908
Q4785393 osm-w172032743
Q12238638 osm-w295797151
Q116984506 Q131916047 osm-n5899354185
""".strip().splitlines()

def combine(groups,distance):
    index={r['id']:i for i,g in enumerate(groups) for r in g}
    for line in EQUIVALENTS:
        primary,*others=line.split()
        dest=index.get(primary)
        if dest is None: continue
        for oid in others:
            i=index.get(oid)
            if i is None or i==dest: continue
            a,b=groups[dest][0],groups[i][0]
            if a['wilaya']!=b['wilaya'] or distance(a,b)>1500: continue
            for r in groups[i]: index[r['id']]=dest
            groups[dest].extend(groups[i])
            groups[i]=[]
    return [g for g in groups if g]

def adjust(r):
    uid=r['id']
    n=norm(r['names'].get('fr') or r['name'])
    if uid in ('osm-w437156353','osm-n5856731885'): r['category']='ksar'
    if uid in ('Q3360974','osm-w312325317'): r['category']='palace'
    if uid in ('Q3846204','Q131375558','wv-0bcbce50b060c55e'): r['category']='religious'
    if uid in ('osm-n4241765423','wv-33786d7071648c30','wv-3eb9de901af5d81a'): r['category']='coast'
    if uid in ('osm-n7305459193','osm-n7305459192'): r['category']='geology'
    if uid=='Q14629434': r['category']='nature_reserve'
    if uid=='osm-n1159638056': r['category']='geology'
    if uid in ('Q960102','Q23790303'): r['category']='geology'
    if uid=='osm-w273321488': r['category']='culture'
    if uid=='osm-n5089539019': r['qid']=None  # Fort Lemercier is not Fort Gouraya
    if r['category']=='attraction':
        if re.search('pas(s)?erelle|bridge|viaduct|grande poste',n): r['category']='monument'
        elif n=='maison de la culture': r['category']='culture'
        elif r['wilaya'] in ('05','19') and r['provider']=='wikivoyage': r['category']='archaeology'
    if r['category']=='hot_spring' and n.startswith('hammam '): r['thermal_name']=True

def concerns(r):
    n=norm(r['names'].get('fr') or r['name'])
    if n in ('plage','beach','important archeological site','archeological site','plage familiale','ruins of an ancient village','cimetiere archeologique','site archeologique','plage du complexe touristique','canyon and cave','cave of a baby','rock painting','fish petroglyphs','neolithic petroglyphs','neolithic petroglyph'):
        return 'generic_name'
    if r['category']=='beach' and re.search(r'militair|hotel|mdn|prive|gendarme|عسكري',n):
        return 'check_access'
    if r['id'] in {'Q3528281','Q109258706','Q84710269','Q23805142','Q60544469'}:
        return 'check_coordinates_or_duplicate'
    if re.search(r'\b(nuclear|test site|taourirt tan afella|chateau d eau|sultanate of|sultunate of|syrian arab republic|state of|animalerie|siege de|bataille de|some where here|palais d el mouradia|ecoregion|zones boisees et forets|verfallen)\b',n):
        return 'unsuitable_or_unrelated'
    if re.fullmatch(r'(important )?archae?ological site|site archeologique romain|chateau( fort)?|mus[eé]e?|museo|la citadelle|grottes?|canyon|arch|arc|arc naturel|rock arch|arc rocheuse|high dune|petit jardin|gravures? rupestres?|les ruines|ruines( romaines)?|sahara( algerien)?|neol[oi]thic petroglyphs?|rock painting|canyon and cave|parc d attraction|parc de loisirs|zoo|parc zoologique|jardin zoologique|parc animalier|mini zoo|maison de la culture|djanet|chrea|point de vue de la vallee|parc d attraction et de loisir|aquapark',n):
        return 'generic_name'
    if set(r.get('types',[])) & {'Q2989398','Q515','Q486972','Q532'} and 'unesco' not in r and r['id']!='Q1309744':
        return 'settlement_not_specific_site'
    return None
