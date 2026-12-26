import re
import unicodedata

# English, French, Arabic, interest group, rough planning duration in minutes.
CATEGORIES = {
 'market': ('Traditional market','Marché traditionnel','سوق تقليدية','culture',45),
'wetland': ('Wetland','Zone humide','منطقة رطبة','nature',None),
'world_heritage': ('World Heritage site','Site du patrimoine mondial','موقع تراث عالمي','heritage',None),
'museum': ('Museum','Musée','متحف','culture',90),
'archaeology': ('Archaeological site','Site archéologique','موقع أثري','history',90),
'fort': ('Fortification','Fortification','حصن','history',60),
'palace': ('Palace','Palais','قصر','history',60),
'ksar': ('Historic settlement','Habitat historique','تجمع عمراني تاريخي','heritage',90),
'monument': ('Historic landmark','Monument historique','معلم تاريخي','history',30),
'religious': ('Religious heritage','Patrimoine religieux','معلم ديني','heritage',None),
'culture': ('Cultural venue','Lieu culturel','فضاء ثقافي','culture',None),
'beach': ('Beach','Plage','شاطئ','coast',120),
'coast': ('Coastal landscape','Paysage côtier','منظر ساحلي','coast',None),
'cave': ('Cave','Grotte','كهف','geology',None),
'geology': ('Geological feature','Formation géologique','تكوين جيولوجي','geology',None),
'waterfall': ('Waterfall','Cascade','شلال','nature',None),
'lake': ('Lake','Lac','بحيرة','nature',None),
'viewpoint': ('Viewpoint','Point de vue','نقطة إطلالة','photography',20),
'park': ('Park','Parc','منتزه','outdoors',60),
'garden': ('Garden','Jardin','حديقة','nature',60),
'lighthouse': ('Lighthouse','Phare','منارة بحرية','coast',None),
'national_park': ('National park','Parc national','حظيرة وطنية','nature',None),
'nature_reserve': ('Protected landscape','Espace protégé','منطقة محمية','nature',None),
'mountain': ('Mountain landscape','Paysage de montagne','منطقة جبلية','outdoors',None),
'forest': ('Forest','Forêt','غابة','nature',None),
'valley': ('Valley','Vallée','واد','nature',None),
'desert': ('Desert landscape','Paysage désertique','منظر صحراوي','desert',None),
'dunes': ('Sand dunes','Dunes de sable','كثبان رملية','desert',None),
'oasis': ('Oasis or palm grove','Oasis ou palmeraie','واحة أو بستان نخيل','desert',None),
'hot_spring': ('Hot spring','Source thermale','منبع حار','wellness',None),
'zoo': ('Wildlife park or aquarium','Parc animalier ou aquarium','حديقة حيوانات أو أكواريوم','wildlife',120),
'theme_park': ('Amusement park','Parc de loisirs','حديقة ترفيهية','leisure',180),
'picnic': ('Picnic site','Aire de pique-nique','مكان للنزهات','outdoors',60),
'art': ('Public art','Art public','عمل فني في فضاء عام','culture',15),
'attraction': ('Point of interest','Lieu d’intérêt','نقطة اهتمام','sightseeing',None),
}

def norm(s):
    s=unicodedata.normalize('NFKD',s.casefold().replace('ـ',''))
    s=''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[_\W]+',' ',s).strip()

def guess(name):
    value=norm(name)
    for cat,pattern in [
        ('museum',r'\b(musee|museum|museo)\b|متحف'),
        ('archaeology',r'ruines|ruins|archeolog|archaeolog|petrogly|gravure|peintures? rupestres?|rock (art|paintings?)|fels(malereien|gravuren)|roman theatre|اثار|اثرية|نقوش|رسوم صخرية'),
        ('fort',r'\b(fort|fortress|citadelle|castle|chateau|forteresse)\b|حصن|قلعة'),
        ('religious',r'mosquee|mosque\b|cathedra|church|basilic|basilique|eglise|mausole|مسجد|جامع |ضريح|كنيسة'),
        ('beach',r'\b(plage|beach|playa)\b|شاط[ئي]'),
        ('ksar',r'\b(ksar|kasbah|casbah)\b|قصبة'),
        ('palace',r'\b(palais|palace)\b'),
        ('monument',r'monument|memorial|tombeau|mausol|نصب تذكاري|مقام الشهيد'),
        ('theme_park',r'parc d attraction|parc de loisir|theme park|aqua ?par[ck]|حديقة التسلية'),
        ('garden',r'jardin|garden|حديقة'),
        ('waterfall',r'cascade|waterfall|chutes? d eau|شلال'),
        ('cave',r'\b(grotte|cave|grottes)\b|كهف|مغارة'),
        ('dunes',r'\b(erg|dunes?)\b|كثبان|عرق '),
        ('viewpoint',r'point de vue|panorama|viewpoint|belvedere|اطلالة'),
        ('geology',r'\b(arches|canyon|gorges|arch|gorge)\b|صخرة'),
        ('hot_spring',r'source (chaude|thermale)|hot spring|حمام معدني'),
        ('lighthouse',r'phare|lighthouse|منارة بحرية'),
        ('lake',r'\b(lac|lake)\b|بحيرة'),
        ('culture',r'theatre|opera|centre culturel|مسرح'),
    ]:
        if re.search(pattern,value): return cat
    return 'attraction'

def category(t,name):
    for key,values in [
        ('tourism',dict(museum='museum',gallery='culture',zoo='zoo',aquarium='zoo',theme_park='theme_park')),
        ('boundary',dict(national_park='national_park',protected_area='nature_reserve')),
        ('leisure',dict(nature_reserve='nature_reserve',water_park='theme_park')),
        ('waterway',dict(waterfall='waterfall')),
        ('natural',dict(beach='beach',cave_entrance='cave',hot_spring='hot_spring',waterfall='waterfall',arch='geology',crater='geology',volcano='geology',gorge='geology',canyon='geology',dune='dunes',oasis='oasis',cape='coast',bay='coast')),
        ('man_made',dict(lighthouse='lighthouse')),
        ('historic',dict(archaeological_site='archaeology',ruins='archaeology',castle='fort',fort='fort',mosque='religious')),
        ('water',dict(lake='lake')),
        ('tourism',dict(viewpoint='viewpoint',picnic_site='picnic')),
    ]:
        if t.get(key) in values: return values[t[key]]
    if t.get('historic') or t.get('heritage') or t.get('tourism') in ('artwork','attraction','yes'):
        match=guess(name)
        if match!='attraction': return match
        if t.get('historic') or t.get('heritage'): return 'monument'
        return 'art' if t.get('tourism')=='artwork' else 'attraction'
    if t.get('leisure') in ('garden','park'): return t['leisure']
    if t.get('natural')=='peak': return 'mountain'
    if t.get('natural') in ('rock','cliff','sinkhole'): return 'geology'

def exclusion(t,name):
    if re.search(r'قاعة حفلات|قاعة افراح|salle des fetes|\bvol \d+|مغلق نهائيا',norm(name)): return 'unrelated_or_inactive'
    if t.get('access') in ('no','private','military','customers','employees','residents') or t.get('military'): return 'restricted_access'
    if any(t.get(k) not in (None,'no') for k in ('abandoned','disused','demolished','construction')): return 'inactive'
    if t.get('shop') or t.get('office') or t.get('amenity') in ('fast_food','school','hospital','parking','restaurant','cafe','bank','fuel','pharmacy','police','post_office') or t.get('building') in ('house','apartments','residential','construction'): return 'other_land_use'
    if t.get('tourism') in ('hotel','information','guest_house','hostel','apartment','motel','camp_site','chalet','caravan_site'): return 'visitor_service'
    if t.get('attraction') in ('animal','roller_coaster','big_wheel','amusement_ride','ride','carousel') or re.match(r'^\d+\s*[-–]',name): return 'component'
    if re.search(r'\b(en construction|under construction|darna|maison de jeunes|garage|restaurant|pharmacie|pizza|residence|fast food|game \d+|trampoline|bumper cars|roller coaster|man[eè]ge|grande roue|feris wheel|air planes|pendulum swing ride|dragon track)\b|مقهى|داري|منزلي|موقعي|قيد الانشاء|مطعم|مزرعة|مركز البريد|الحماية المدنية',norm(name)): return 'unrelated_or_inactive'
    return None
