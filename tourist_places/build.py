"""Build the offline Algeria tourism catalogue."""
import argparse
import csv
from datetime import datetime,timezone
import json
import sqlite3
import os
from collections import Counter

from .catalog import (LANGS, NEW, REFERENCES, Geography, read, candidates,
                      match_groups, evaluate, area_distance)
from .categories import CATEGORIES, norm
from .discovery import adventures, enrich_records
from .enrich import connect_office, rating_sources, RATING_FIELDS
from .paths import DATA, OUT, RAW, REPORT
from .visit import add_visit_details

CREDIT='© OpenStreetMap contributors (ODbL 1.0), GeoNames (CC BY 4.0), Wikidata (CC0), Wikivoyage contributors. See docs/SOURCES.md.'
def save(path,value):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def write_csv(path,columns,rows):
    def field(v):
        if isinstance(v,(dict,list)): v=json.dumps(v,ensure_ascii=False)
        if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')): return "'"+v
        return v
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(columns)
        for row in rows: w.writerow([field(v) for v in row])

def render(group,geo,articles):
    r=group[0]
    status,flags=evaluate(group)
    code=r['wilaya']
    fr,ar,rid=geo.wilayas[code]
    _,commune,car,cid=r['commune']
    names={lang:next((x['names'][lang] for x in group if x['names'].get(lang)),None) for lang in LANGS}
    cat=r['category']
    en,cf,ca,topic,minutes=CATEGORIES[cat]
    tags=next((x['tags'] for x in group if 'tags' in x),{})
    src=[]
    for x in group:
        evidence={k:x[k] for k in ('provider','id','url','name','lon','lat','types','code','year') if k in x}
        evidence['distance_m']=round(area_distance(x,r))
        src.append(evidence)
    if r['id'] in REFERENCES:
        provider,url,title=REFERENCES[r['id']]
        src.append(dict(provider=provider,url=url,name=title))
    if 'office' in r:
        src.append(dict(provider='ont',url=r['office']['url'],name=r['office']['name']))
    q=r['id'] if r['provider']=='wikidata' else None
    loc=', '.join(dict.fromkeys(v for v in (commune,fr) if v))
    local='، '.join(dict.fromkeys(v for v in (car,ar) if v))
    label=names['fr'] or names['en'] or r['name']
    desc={'en':f"{names['en'] or label} — {en.lower()} in {loc}, Algeria.",
          'fr':f"{names['fr'] or label} — {cf.lower()} à {loc}, Algérie.",
          'ar':f"{names['ar'] or r['name']} — {ca} في {local}، الجزائر."}
    kind={k:'category_location' for k in LANGS}
    for k in LANGS:
        if r.get('facts',{}).get(k):
            desc[k]=r['facts'][k]
            kind[k]='wikidata'
        if tags.get('description:'+k) and len(tags['description:'+k])>len(desc[k]):
            desc[k]=tags['description:'+k]
            kind[k]='osm'
    if 'unesco' in r:
        year=r['unesco']['year']
        desc['en']+=f' UNESCO World Heritage since {year}.'
        desc['fr']+=f' Patrimoine mondial de l’UNESCO depuis {year}.'
        desc['ar']+=f' مدرج في قائمة اليونسكو للتراث العالمي منذ {year}.'
    interests=[topic]
    if cat in ('museum','zoo','garden','theme_park','park','picnic') and status!='review': interests.append('families')
    if cat in ('zoo','theme_park') and status!='review': interests.append('children')
    return dict(id=r['id'],name=label,names=names,aliases=sorted({x['name'] for x in group}-{label}),
        wilaya_code=code,wilaya=fr,wilaya_ar=ar,legacy_wilaya_code=NEW.get(code,code),
        commune=commune,commune_ar=car,latitude=r['lat'],longitude=r['lon'],
        coordinate_source=r['url'],wilaya_osm_relation=rid,commune_osm_relation=cid,
        category=cat,category_labels=dict(en=en,fr=cf,ar=ca),description=desc,description_basis=kind,
        article_languages=sorted(articles.get(q,{})),wikidata_id=q,wikipedia=r.get('wiki',{}),
        unesco_id=r.get('unesco',{}).get('id'),audience_inferred=interests,
        coordinate_role='area_reference' if cat in ('dunes','desert','mountain','forest','nature_reserve','wetland','national_park','valley','lake','oasis') or 'unesco' in r else 'mapped_feature',
        estimated_visit_minutes=minutes if status!='review' and 'unesco' not in r else None,
        access=tags.get('access'),wheelchair=tags.get('wheelchair'),opening_hours=tags.get('opening_hours'),
        fee=tags.get('fee'),charge=tags.get('charge'),difficulty=tags.get('sac_scale'),
        website=tags.get('website') or tags.get('contact:website'),elevation_mapped=tags.get('ele'),
        mapped_details={k:tags[k] for k in ('operator','religion','castle_type','ruins','archaeological_site','surface','memorial','sport','designation','protect_class','garden:type','man_made','geological') if k in tags},
        osm_tags={k:tags[k] for k in ('tourism','natural','historic','heritage','leisure','boundary','water','waterway','wikidata','wikipedia','description') if k in tags},
        status=status,review_reasons=flags,sources=src)

def export(rows,articles):
    OUT.mkdir(exist_ok=True)
    title='algeria_tourism'
    save(OUT/(title+'.json'),rows)
    save(OUT/'highlights.json',[r for r in rows if r['selection_reason']])
    save(OUT/'adventures.json',[r for r in rows if r['adventure']])
    save(OUT/'corroborated.json',[r for r in rows if r['status']=='corroborated'])
    save(OUT/'wikipedia_excerpts.json',{r['id']:articles[r['id']] for r in rows if r['id'] in articles})
    flat=['id','name','wilaya_code','wilaya','wilaya_ar','legacy_wilaya_code','commune','commune_ar','latitude','longitude','category','status']+RATING_FIELDS+['wikidata_id','unesco_id','access','wheelchair','opening_hours','fee','charge','difficulty','website','estimated_visit_minutes','audience_inferred','coordinate_source','article_languages']
    extras=['rating_kind','visitor_rating_10','image_path','image_url','drive_file_id','drive_url','selection_reason','effort_estimate','approach','circuit']
    flat[flat.index('rating_10')+1:flat.index('rating_10')+1]=extras[:2]
    flat.extend(['coordinate_role',*extras[2:],'estimate_basis','adventure'])
    flat.extend(['mapped_details','elevation_mapped','activities_inferred','visit_note','suggested_months','visit_note_source'])
    columns=flat+['name_'+k for k in LANGS]+['description_'+k for k in LANGS]+['description_basis','source_urls']
    write_csv(OUT/(title+'.csv'),columns,([r[k] for k in flat]+list(r['names'].values())+[r['description'][k] for k in LANGS]+[r['description_basis'],[s['url'] for s in r['sources']]] for r in rows))
    save(OUT/(title+'.geojson'),dict(type='FeatureCollection',attribution=CREDIT,features=[
        dict(type='Feature',id=r['id'],geometry=dict(type='Point',coordinates=[r['longitude'],r['latitude']]),
             properties={k:v for k,v in r.items() if k not in ('latitude','longitude')}) for r in rows]))
    tmp=OUT/'build.sqlite'
    with sqlite3.connect(tmp) as db:
        db.executescript("""
          DROP TABLE IF EXISTS places;
          DROP TABLE IF EXISTS sources;
          DROP TABLE IF EXISTS articles;
          CREATE TABLE places(id TEXT PRIMARY KEY,name TEXT,wilaya_code TEXT,wilaya TEXT,commune TEXT,
           latitude REAL,longitude REAL,category TEXT,status TEXT,name_ar TEXT,name_fr TEXT,name_en TEXT,
           description_ar TEXT,description_fr TEXT,description_en TEXT,record_json TEXT,
           rating_10 REAL CHECK(rating_10 BETWEEN 0 AND 10),rating_5 REAL,review_count INTEGER,
           review_count_display TEXT,rating_provider TEXT,rating_source TEXT,rating_as_of TEXT,
           rating_retrieved TEXT,rating_distance_m INTEGER,
           rating_kind TEXT,visitor_rating_10 REAL,image_path TEXT,image_url TEXT,drive_file_id TEXT,drive_url TEXT,selection_reason TEXT,effort_estimate TEXT,approach TEXT,circuit TEXT);
          CREATE INDEX lookup ON places(wilaya_code,status,category);
          CREATE TABLE sources(place_id TEXT REFERENCES places(id),provider TEXT,url TEXT);
          CREATE TABLE articles(place_id TEXT REFERENCES places(id),language TEXT,excerpt TEXT,source TEXT,attribution TEXT,license TEXT,changes TEXT,PRIMARY KEY(place_id,language));
        """)
        for r in rows:
            db.execute('INSERT INTO places VALUES ('+','.join(['?']*(16+len(RATING_FIELDS)+len(extras)))+')',
                [r[k] for k in ('id','name','wilaya_code','wilaya','commune','latitude','longitude','category','status')]+
                [r[f][k] for f in ('names','description') for k in LANGS]+[json.dumps(r,ensure_ascii=False)]+[r[k] for k in RATING_FIELDS+extras])
            db.executemany('INSERT INTO sources VALUES (?,?,?)',[(r['id'],s['provider'],s['url']) for s in r['sources']])
            for k,v in articles.get(r['id'],{}).items():
                db.execute('INSERT INTO articles VALUES (?,?,?,?,?,?,?)',[r['id'],k]+[v[t] for t in ('text','source','attribution','license','changes')])
    db.close()
    os.replace(tmp,OUT/(title+'.sqlite'))

def build():
    raw=read('osm.json')
    geo=Geography(raw['borders'])
    articles=read('articles.json') if (RAW/'articles.json').exists() else {}
    rejected=[]
    placed=[]
    for r in candidates(raw,rejected):
        r['wilaya'],r['commune']=geo.lookup(r['lon'],r['lat'])
        if not r['wilaya']:
            rejected.append([r['url'],r['name'],'outside_or_ambiguous_boundary'])
            continue
        placed.append(r)
    groups=match_groups(placed,rejected)
    feedback,failed=rating_sources(groups,geo)
    save(REPORT/'rating_mismatches.json',failed)
    office=connect_office(groups)
    records=[]
    for group in groups:
        if group[0]['id'] in feedback:
            group[0]['matched_rating']=True
        if 'unesco' in group[0]:
            u=group[0]['unesco']
            u['wilaya'],u['commune']=geo.lookup(u['lon'],u['lat'])
            group.append(u)
        row=render(group,geo,articles)
        row.update({k:feedback.get(row['id'],{}).get(k) for k in RATING_FIELDS})
        if row['rating_source'] and group[0]['provider']!='dotryvisit':
            row['sources'].append(dict(provider='visitor_ratings',url=row['rating_source']))
        records.append(row)
    adventures(records,geo,render,articles)
    for r in records:
        for k in RATING_FIELDS:r.setdefault(k,None)
    # Keep one candidate per normalized name, wilaya and category. Large
    # displacements may be namesakes, so retain the rest for inspection.
    seen={}
    for row in sorted(records,key=lambda v:(v['status']!='corroborated',v['rating_10'] is None,-len(v['sources']),v['id'])):
        if row['status']=='review': continue
        key=(row['wilaya_code'],row['category'],norm(row['name']).replace('dunes of ','dunes de '))
        if key in seen:
            row['status']='review'
            row['review_reasons'].append('possible_duplicate_of_'+seen[key])
        else: seen[key]=row['id']
    records.sort(key=lambda r:(r['wilaya_code'],r['status']!='corroborated',r['category'],norm(r['name']),r['id']))
    rows=[r for r in records if r['status']!='review']
    review=[r for r in records if r['status']=='review']
    photos=json.loads((OUT/'images.json').read_bytes()) if (OUT/'images.json').exists() else {}
    metrics=enrich_records(rows,photos)
    save(REPORT/'rating_model.json',metrics)
    for r in rows:
        add_visit_details(r)
        for k in ('effort_estimate','approach','circuit'):r[k]=(r['adventure'] or {}).get(k)
    write_csv(REPORT/'missing_photos.csv',['id','name','wilaya','category'],([r[k] for k in ['id','name','wilaya','category']] for r in rows if not r['image']))
    assert len(records)==len({r['id'] for r in records})
    assert len({r['unesco_id'] for r in rows if r['unesco_id']})==7
    export(rows,articles)
    byid={r['id']:r['status'] for r in records}
    write_csv(REPORT/'tourism_office.csv',['legacy_wilaya_code','name','source','linked_id','status'],(
        [x['legacy_wilaya_code'],x['name'],x['url'],x['linked_id'],byid.get(x['linked_id'],'unmatched')] for x in office))
    write_csv(OUT/'rated_places.csv',['id','name','wilaya','category','status']+RATING_FIELDS,
              ([r[k] for k in ['id','name','wilaya','category','status']+RATING_FIELDS] for r in rows if r['rating_kind']=='observed'))
    save(DATA/'needs_review'/'places.json',review)
    write_csv(DATA/'rejected'/'excluded.csv',['source','name','reason'],rejected)
    coverage=[]
    for code,(fr,ar,rid) in sorted(geo.wilayas.items()):
        local=[r for r in rows if r['wilaya_code']==code]
        save(OUT/'by_wilaya'/(code+'.json'),local)
        count=Counter(r['status'] for r in records if r['wilaya_code']==code)
        coverage.append([code,fr,ar,len(local),count['corroborated'],count['candidate'],count['review'],sum(bool(r['article_languages']) for r in local),len({r['category'] for r in local}),rid])
        coverage[-1].extend([sum(r['rating_kind']=='observed' for r in local),sum(r['rating_kind']=='estimated' for r in local),
            sum(bool(r['image']) for r in local),sum(bool(r['selection_reason']) for r in local),sum(bool(r['adventure']) for r in local)])
    write_csv(OUT/'coverage.csv',['wilaya_code','wilaya','wilaya_ar','catalogue','corroborated','candidate','review','with_articles','categories','osm_relation','visitor_rated','estimated','photos','highlights','adventures'],coverage)
    summary=dict(osm_timestamp=raw['timestamp'],generated=datetime.now(timezone.utc).isoformat(),credit=CREDIT,
        exported=len(rows),wilayas=sum(bool(x[3]) for x in coverage),wilayas_corroborated=sum(bool(x[4]) for x in coverage),
        status=Counter(r['status'] for r in records),excluded=Counter(x[-1] for x in rejected),
        by_category=Counter(r['category'] for r in rows),sources=Counter(p for r in rows for p in {x['provider'] for x in r['sources']}),
        with_articles=sum(bool(r['article_languages']) for r in rows),articles_by_language=Counter(a for r in rows for a in r['article_languages']),
        descriptions=Counter(k for r in rows for k in r['description_basis'].values()),
        rated=len(rows),observed=metrics['training_count'],estimated=metrics['estimated_count'],wilayas_with_reviews=sum(bool(x[10]) for x in coverage),
        with_images=sum(bool(r['image']) for r in rows),highlights=sum(bool(r['selection_reason']) for r in rows),adventures=sum(bool(r['adventure']) for r in rows),
        missing_commune=sum(not r['commune'] for r in rows),merged=sum(len(g)-1 for g in groups)-7)
    save(REPORT/'summary.json',summary)
    print(json.dumps(summary,indent=2))

def main():
    parser=argparse.ArgumentParser(prog='python -m tourist_places', description=__doc__)
    parser.add_argument('--refresh',action='store_true',help='Archive cached downloads and fetch new snapshots')
    parser.add_argument('--skip-articles',action='store_true',help='Skip retrieving Wikipedia introductions')
    opts=parser.parse_args()
    if opts.refresh and any(RAW.iterdir()):
        RAW.rename(DATA/datetime.now().strftime('snapshot-%Y%m%d-%H%M%S'))
        RAW.mkdir()
    if not (RAW/'osm.json').exists():
        from .collectors.extract import extract
        extract()
    if not (RAW/'listings.json').exists():
        from .collectors.voyage import listings
        listings()
    if not (RAW/'office.json').exists():
        from .collectors.tourism_office import office
        office()
    if not (RAW/'feedback.json').exists():
        from .collectors.ratings import collect, details
        collect()
        details()
    if not opts.skip_articles and not (RAW/'articles.json').exists():
        from .collectors.articles import article_data
        from .collectors.entities import labels, wanted
        article_data(labels(wanted()))
    build()

if __name__=='__main__':
    main()
