"""Curated additions and separately identified estimates for unreviewed places."""
import json
import statistics as stats
from collections import Counter

from .catalog import LANGS, item
from .categories import CATEGORIES
from .paths import CONFIG, RAW

LINKS={
'assikel':'https://www.assikel.com/voyage-en-4x4',
'tanez':'https://tanezrouft-voyages.com/tassili-hoggar/',
'tame':'https://www.routard.com/fr/guide/afrique/algerie/sahara-algerien/hoggar/oued-tameskrest',
'tahat':'https://ont.dz/fr/destination/tamanrasset-wilaya/',
'sefar':'https://www.terres-touareg.com/circuits/sefar/',
'iheren':'https://www.cambridge.org/core/journals/proceedings-of-the-prehistoric-society/article/abs/rockpaintings-of-tikadiouine-tassili-najjer-algeria-and-the-iherentahilahi-group/1E8A98028C60E280148198D99E4E585A',
'iherir':'https://www.terres-touareg.com/en/circuits/iherir-journey/',
'idaran':'https://grotte-ambassadeurs.com/lgda_iherir.html',
'red':'https://www.tatritdiscovery.com/circuit-tadrart.html',
'dj':'https://www.wildyness.com/public/news/djurdjura-mountains-hiking-alg',
'hai':'https://fr.wikiloc.com/itineraires-randonnee/tala-guilef-1er-plateau-haizer-289034596',
'tim':'https://www.ummto.dz/dspace/bitstream/handle/ummto/1849/Meddour_th%25C3%25A8se_22_12_2010.pdf#page=28',
'aswel':'https://dspace.ummto.dz/server/api/core/bitstreams/e0d2c9d5-842d-4de4-b4d5-257281f4200b/content#page=52',
'chelia':'https://www.directionlalgerie.com/experiences/randonnee-chelia',
'agh':'https://adressesdumonde.com/sejour/l-instant-evasion-timimoun/',
'igh':'https://karabatours.com/fr/timimoun/',
'timimoun':'https://ont.dz/fr/destination/timimoun-wilaya/',
'brezina':'https://ont.dz/fr/destination/el-bayadh-wilaya/',
'tifrit':'https://ont.dz/fr/destination/saida-wilaya/'}
ACCESS={
'4wd_walk':'Plan a locally supported 4×4 approach with walking sections. Confirm track conditions, permission and water logistics before departure.',
'supported_trek':'Plan a supported desert trek with a local guide. Confirm authorizations, off-road transport, water supplies and overnight arrangements.',
'trek':'Plan a guided ascent on foot. Check current park access, heat and the return schedule before setting out.',
'protected_site':'Contact the park about protective restrictions and guided visits. Do not route to the art directly.',
'mountain_walk':'Allow for mountain road conditions. Confirm trail openings and weather locally before walking.',
'mountain_trek':'Plan a sustained mountain hike with appropriate footwear and navigation. Check snow, exposure and the return route with a local guide.',
'specialist_only':'Surface viewing only for general visitors. Vertical access requires a specialist caving team, authorization and technical equipment.',
'oasis_walk':'Use the settlement as a reference. Ask locally about access to paths, waterworks and private gardens.',
'nature_walk':'Check seasonal flow, trail access and current local conditions before visiting.'}

def landmark_nodes(ids):
    # Use the national extract directly so new snapshots also refresh coordinates.
    import osmium as osm
    fp=osm.FileProcessor(str(RAW/'algeria.osm.pbf'),osm.osm.NODE).with_filter(osm.filter.IdFilter(ids))
    return {n.id:(n.location.lon,n.location.lat,dict(n.tags)) for n in fp}

def adventures(records,geo,render,articles):
    places={r['id']:r for r in records}
    entries=[s.split('|') for s in (CONFIG/'adventure_sites.txt').read_text(encoding='utf8').splitlines() if s and not s.startswith('#')]
    nodes=landmark_nodes([int(s[0]) for s in entries if s[0].isdigit()])
    # Distinct source pins for the same Iherir valley are about 80 km apart.
    # Keep the village point and quarantine the misplaced gazetteer point.
    old=places.get('gn-2493547')
    if old:
        old.update(status='review',review_reasons=['Iherir_coordinate_conflict_see_osm-n5474276856'])
    for key,label,cat,circuit,ref,effort,mode,reason in entries:
        uid='osm-n'+key if key.isdigit() else key
        if uid not in places:
            x,y,t=nodes[int(key)]
            code,commune=geo.lookup(x,y)
            if code is None: raise ValueError('Adventure location unresolved: '+uid)
            tags={k:v for k,v in t.items() if k in ('access','ele','natural','place','wikidata','wikipedia','tourism')}
            r=item('osm',uid,'https://www.openstreetmap.org/node/'+key,x,y,cat,t.get('name',label),
                 {k:t['name:'+k] for k in LANGS if 'name:'+k in t},tags=tags,wilaya=code,commune=commune)
            places[uid]=render([r],geo,articles)
            records.append(places[uid])
        row=places[uid]
        if row['access'] in ('no','private','military'):continue
        if row['name']!=label:
            row['aliases']=sorted(set(row['aliases']+[row['name']])-{label})
        en,fr,ar,topic,_=CATEGORIES[cat]
        row.update(name=label,category=cat,category_labels=dict(en=en,fr=fr,ar=ar),
                   status='corroborated',review_reasons=[],coordinate_role='area_reference',
                   estimated_visit_minutes=None,audience_inferred=[topic,'experienced_outdoor_travelers' if effort in ('hard','technical') else 'outdoor_travelers'])
        if key.isdigit():
            row['names']['fr']=label
            row['description']['fr']=f"{label} — {fr.lower()} dans la wilaya de {row['wilaya']}, Algérie."
            row['description']['ar']=f"{row['names']['ar'] or label} — {ar} في ولاية {row['wilaya_ar']}، الجزائر."
            row['description_basis'].update(fr='category_location',ar='category_location')
        row['description']['en']=reason
        row['description_basis']['en']='editorial_with_source'
        row['sources'].append(dict(provider='destination_reference',name=label,url=LINKS[ref]))
        row['adventure']=dict(circuit=circuit,why_visit=reason,effort_estimate=effort,approach=mode,
             planning_note=ACCESS[mode],source=LINKS[ref],check_local_access=True,
             specialist_only=mode=='specialist_only',route_verified=False)
        if ref=='sefar':
            row['adventure']['example_itinerary']='The cited multi-day circuit describes 4–5 walking hours per day and up to 800 m of elevation change. These are circuit figures.'
        if ref=='red':
            row['adventure']['example_itinerary']='The cited vehicle-supported circuit offers 4–6 hours of optional walking per day. Individual stops vary.'
        if key=='5483793267':
            row['adventure']['location_note']='OSM summit and nearby viewpoint agree. The conflicting Wikidata point was excluded.'
            row['osm_tags'].pop('wikidata',None)
        if key=='Q22689835':
            # The existing Wikidata regional marker is several kilometres from the mapped rock city.
            row['adventure']['location_note']='Broad plateau reference only. The rock city and shelters have separate mapped points.'
    return places

FAMILIES={
    'heritage':'archaeology monument fort palace ksar religious',
    'culture':'museum culture art market',
    'coastal':'beach coast lighthouse',
    'highlands_and_desert':'mountain dunes desert valley viewpoint geology cave national_park',
    'water_and_nature':'wetland lake waterfall hot_spring oasis forest nature_reserve',
    'leisure':'park garden theme_park zoo picnic'}
FAMILY={k:f for f,v in FAMILIES.items() for k in v.split()}

def predict(row,known):
    # One vote per place. Shrink sparse classes toward the family and global means.
    avg=stats.mean(x['rating_10'] for x in known)
    family=FAMILY[row['category']]
    wide=[x for x in known if FAMILY[x['category']]==family]
    similar=[x for x in wide if x['category']==row['category']]
    other=[x for x in wide if x['category']!=row['category']]
    prior=(sum(x['rating_10'] for x in other)+8*avg)/(len(other)+8)
    score=(sum(x['rating_10'] for x in similar)+5*prior)/(len(similar)+5)
    return round(score,1),dict(family=family,same_category_count=len(similar),other_family_count=len(other),
        baseline_count=len(known),confidence='moderate' if len(similar)>=10 else 'low',
        method='category_mean_shrunk_to_related_places_v1')

def enrich_records(rows,photos):
    known=[x for x in rows if x.get('rating_10') is not None]
    if not known:raise ValueError('No observed ratings to estimate from')
    errors=[]
    for r in known:
        subset=[x for x in known if x['id']!=r['id']]
        predicted,_=predict(r,subset)
        errors.append(abs(predicted-r['rating_10']))
    for r in rows:
        r['visitor_rating_10']=r.get('rating_10')
        r['rating_kind']='observed' if r['visitor_rating_10'] is not None else 'estimated'
        r['estimate_basis']=None
        if r['rating_kind']=='estimated':
            r['rating_10'],r['estimate_basis']=predict(r,known)
        r.setdefault('adventure',None)
        r['image']=photos.get(r['id'])
        r['image_path']=r['image']['path'] if r['image'] else None
        r['image_url']=r['image']['url'] if r['image'] else None
        r['drive_file_id']=(r['image'] or {}).get('drive_file_id')
        r['drive_url']=('https://drive.google.com/file/d/'+r['drive_file_id']+'/view'
                        if r['drive_file_id'] else None)
        r['selection_reason']=None
        if r.get('adventure'):r['selection_reason']='documented_outdoor_destination'
        elif r['unesco_id']:r['selection_reason']='world_heritage'
        elif r['category']=='national_park':r['selection_reason']='national_park'
        elif r['status']=='corroborated' and r['visitor_rating_10'] and r['visitor_rating_10']>=8.6 and (r.get('review_count') or 0)>=100:
            r['selection_reason']='strong_visitor_feedback'
        elif r['status']=='corroborated' and any(s['provider']=='ont' for s in r['sources']):
            r['selection_reason']='national_tourism_office_highlight'
    return dict(training_count=len(known),estimated_count=len(rows)-len(known),
        mean_observed=round(stats.mean(x['visitor_rating_10'] for x in known),2),
        leave_one_out_mean_absolute_error=round(stats.mean(errors),3),
        leave_one_out_global_mean_error=round(stats.mean(abs(r['visitor_rating_10']-stats.mean(x['visitor_rating_10'] for x in known if x!=r)) for r in known),3),
        observed_by_category=Counter(r['category'] for r in known),
        limitation='Tested on the observed subset only. Sparse and remote categories are poorly represented.')
