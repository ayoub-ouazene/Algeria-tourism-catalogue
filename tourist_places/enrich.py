"""Join the official destination directory and traceable public review averages."""
from collections import defaultdict
import json

from .catalog import NEW, read, area_distance, item
from .categories import CATEGORIES, norm
from .paths import CONFIG
from .quality import concerns

# Distinctive official listing names that differ from local names. Match only
# in the original reference directory's wilaya, using the original source ids.
OFFICE_ALIAS={
'Q459629':'Ruines de Timgad','Q960102':'Gorges de Ghoufi','Q62624':'Monts Aurès',
'Q21511925':'Casbah de Béjaïa et Bab El Bahr','Q124425851':'Tour Moussa',
'wv-e46ed2eed64f7407':'Hammam Melouane','Q26399':'Monts du Hoggar','Q822326':'Mont Tahat',
'Q3531165':'Abalessa et le tombeau de Tin Hinan','Q3360854':'Palais de Mechouar',
'Q3324878':'Mosquée et mausolée de Sidi Boumediene','Q16640177':'Grottes de Beni Add',
'Q3361082':'Palais des Raïs (Bastion 23)','Q2471799':'Grande Mosquée et mosquée Ketchaoua',
'wv-b65fa0a50b8af88f':'La Grande Poste','Q3330730':'Musée du Bardo et musée des Antiquités',
'Q23802378':'Les Grottes Merveilleuses','Q457362':'Vestiges de Djemila',
'osm-n4637947041':'Aïn El Fouara','Q106834544':'Musée de Sétif','Q858024':"Vestiges d'Hippone",
'Q1015167':'Basilique Saint-Augustin','osm-w316743940':'Cascade de Hammam Debagh',
'osm-w312325317':"Le palais d'Ahmed Bey",'Q3846204':"La mosquée de l'Émir Abdelkader",
'Q500367':"Qal'a des Beni Hammad",'Q524667':'Fort de Santa Cruz et sa chapelle',
'Q687029':'Mont Murdjadjo','gn-2493547':"Oasis d'Iherir",'Q650992':"Parc national d'El Kala",
'Q11936307':'Madaure archéologique','Q3529269':'Ruines romaines de Tipaza',
'Q3301866':'Mausolée royal maurétanien','Q817274':'Beni Isguen','Q724484':"Vallée du M'zab",
'Q136723083':'Ksar Eddraâ','osm-n5483793267':'Assekrem'}
def connect_office(groups):
    lookup=defaultdict(list)
    for g in groups:
        h=g[0]
        code=NEW.get(h['wilaya'],h['wilaya'])
        names={norm(x['names'].get('fr') or x['name']) for x in g}
        if h['id'] in OFFICE_ALIAS: names.add(norm(OFFICE_ALIAS[h['id']]))
        for name in names:
            if len(name)>=6 and not concerns(h) and name not in ('gravures rupestres','oasis de palmiers','grande mosquee'):
                lookup[code,name].append(h)
    result=[]
    for row in read('office.json'):
        options=lookup[row['legacy_wilaya_code'],norm(row['name'])]
        match=options[0] if len(options)==1 else None
        if match:
            match['office']=row
        result.append({**row,'linked_id':match['id'] if match else None})
    return result

def rating_sources(groups,geo):
    lookup={r['id']:g for g in groups for r in g}
    feedback={}
    failed=[]
    mappings=json.loads((CONFIG/'rating_matches.json').read_bytes())
    for slug,info in read('feedback.json').items():
        code,commune=geo.lookup(info['lon'],info['lat'])
        target=mappings.get(slug)
        if not target: continue
        # A beach pin offshore can be matched to a named onshore map feature.
        if code is None and target in lookup:
            head=lookup[target][0]
            if head['category']=='beach' and area_distance(head,info)<150:
                code=head['wilaya']
        if code!=info['wilaya'] or not 0<info['stars']<=5:
            failed.append([slug,target,'location_or_scale',code])
            continue
        if target in CATEGORIES:
            r=item('dotryvisit','dtv-'+slug,info['url'],info['lon'],info['lat'],target,
                   info['name'],{},wilaya=code,commune=commune)
            if any(area_distance(g[0],r)<200 and g[0]['category']==target and
                   norm(g[0]['name'])==norm(r['name']) for g in groups):
                failed.append([slug,target,'possible_duplicate',code])
                continue
            groups.append([r])
            delta=0
        elif target in lookup:
            group=lookup[target]
            delta=min(round(area_distance(p,info)) for p in group)
            r=group[0]
            if r['wilaya']!=code or delta>(12000 if r['category']=='national_park' else 650):
                failed.append([slug,target,'distance_or_wilaya',delta])
                continue
        else:
            failed.append([slug,target,'missing_id',None])
            continue
        feedback[r['id']]=dict(rating_10=round(info['stars']*2,2),rating_5=info['stars'],
            review_count=info['count'],review_count_display=info['count_label'],rating_source=info['url'],
            rating_provider='Google Maps via Do Try Visit',rating_as_of=info.get('as_of'),
            rating_retrieved=info['fetched'],rating_distance_m=delta)
    for uid,(name,stars,n,url) in json.loads((CONFIG/'supplementary_ratings.json').read_bytes()).items():
        if uid in lookup:
            feedback.setdefault(lookup[uid][0]['id'],dict(rating_10=round(stars*2,2),rating_5=stars,
                review_count=n,review_count_display=str(n),rating_source=url,rating_provider='Top-Rated.Online',
                rating_as_of=None,rating_retrieved='2026-12-26',rating_distance_m=None))
    return feedback,failed

RATING_FIELDS='rating_10 rating_5 review_count review_count_display rating_provider rating_source rating_as_of rating_retrieved rating_distance_m'.split()
