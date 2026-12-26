"""Spatial assignment, evidence matching, and conservative tourism filters."""
from collections import Counter, defaultdict
import hashlib
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile
import shapely as sh
from quality import adjust,combine,concerns
from sources import RAW,ROOT,UNESCO,GEO,fetch
from entities import BY_TYPE,notable,wikidata,heritage,labels,wanted
from categories import CATEGORIES,norm,guess,category,exclusion
sys.path.insert(0,str(ROOT/'.deps'))
from rapidfuzz.fuzz import ratio

LANGS=('ar','fr','en')
NEW={'59':'03','60':'05','61':'07','62':'12','63':'13','64':'14','65':'17','66':'17','67':'26','68':'28','69':'32'}
NOTABLE=dict(Q32815='religious',Q2001465='religious',Q8502='mountain',Q46831='mountain',Q4421='forest',
             Q39816='valley',Q8514='desert',Q23442='coast')
GEO_TYPES=dict(BCH='beach',CAVE='cave',MUS='museum',MNMT='monument',HSTS='monument',GDN='garden',
    LTHSE='lighthouse',FLLS='waterfall',PAL='palace',OAS='oasis',RUIN='archaeology',GRGE='geology',
    CNYN='geology',ARCH='geology',LK='lake',ERG='dunes',PRK='park',FT='fort')
def read(name):
    return json.loads((RAW/name).read_bytes())

class Geography:
    def __init__(self, borders):
        self.index={}
        self.wilayas={}
        for l in ['4','8']:
            rows=[v for v in borders if v[0]==l]
            shapes=sh.from_wkb([bytes.fromhex(v[-1]) for v in rows])
            sh.prepare(shapes)
            self.index[l]=(sh.STRtree(shapes),shapes,rows)
            if l=='4':
                for _,code,fr,ar,rid,_ in rows:
                    self.wilayas[code]=(re.sub("^Wilaya d(?:e |') *",'',fr),ar.removeprefix('ولاية '),rid)
        if set(self.wilayas)!={f'{i:02}' for i in range(1,70)}:
            raise ValueError('Expected 69 complete wilaya polygons, inspect OSM extract')
    def lookup(self,x,y):
        p=sh.Point(x,y)
        result=[]
        for level in ('4','8'):
            tree,geo,rows=self.index[level]
            found=[rows[i] for i in tree.query(p) if geo[i].covers(p)]
            # JORADP 58/2026 p.22. Some OSM snapshots still include El Aricha in Tlemcen.
            if level=='4' and {v[1] for v in found}=={'13','63'}:
                found=[v for v in found if v[1]=='63']
            result.append(found[0][1:5] if len(found)==1 else [None]*4)
        return result[0][0],result[1]

def area_distance(a,b):
    return math.hypot((a['lon']-b['lon'])*math.cos(math.radians(a['lat'])),a['lat']-b['lat'])*111195

def item(source,uid,url,x,y,cat,name,names,qid=None,**extra):
    return dict(provider=source,id=uid,url=url,lon=round(float(x),7),lat=round(float(y),7),
                category=cat,name=name,names=names,qid=qid,**extra)

def get_wd():
    data=labels(wanted())
    classes=defaultdict(list)
    points=defaultdict(list)
    for row in wikidata()+notable():
        q=row['id']
        if q not in data: continue
        classes[q].append(row['type'])
        if row['point'].startswith('Point('): points[q].append(row['point'][6:-1].split())
    wh={x['id']:x['code'] for x in heritage() if '-' not in x['code']}
    sites={x.findtext('id_number'):x for x in ET.parse(fetch('unesco.xml',UNESCO)).getroot() if x.findtext('iso_code')=='dz'}
    if set(wh.values())!=set(sites): raise ValueError('Recheck UNESCO identifiers')
    for q,v in data.items():
        if not points[q]: continue
        names={k:m['value'] for k,m in v.get('labels',{}).items() if k in LANGS}
        name=names.get('fr') or names.get('en') or names.get('ar')
        if not name: continue
        cat=next((c for t,c in BY_TYPE.items() if t in classes[q]),None)
        cat=cat or next((c for t,c in NOTABLE.items() if t in classes[q]),None)
        if q in wh: cat={'565':'ksar','179':'desert','188':'ksar'}.get(wh[q],'archaeology')
        if not cat: continue
        x,y=points[q][0]
        r=item('wikidata',q,'https://www.wikidata.org/wiki/'+q,x,y,cat,name,names,q,
               facts={k:m['value'] for k,m in v.get('descriptions',{}).items()},
               types=sorted(set(classes[q])),wiki={k[:2]:s['url'] for k,s in v.get('sitelinks',{}).items() if 'url' in s})
        if q in wh:
            site=sites[wh[q]]
            locs=[(float(p.findtext('longitude')),float(p.findtext('latitude'))) for p in site.findall('geolocations/poi')]
            sx,sy=min(locs,key=lambda a:area_distance(r,dict(lon=a[0],lat=a[1])))
            r['unesco']=item('unesco',wh[q],site.findtext('http_url'),sx,sy,cat,site.findtext('site'),{},q,year=site.findtext('date_inscribed'))
        yield r

def candidates(raw,rejected):
    wd=list(get_wd())
    byq={e['qid']:e for e in wd}
    yield from wd
    for kind,oid,x,y,t in raw['features']:
        names={k:t['name:'+k] for k in LANGS if t.get('name:'+k)}
        name=t.get('name') or t.get('official_name') or next(iter(names.values()),'')
        if re.fullmatch(r'[\u0600-\u06ff\s\d\-()]+',name): names.setdefault('ar',name)
        q=t.get('wikidata')
        cat=category(t,name)
        if kind=='way' and oid==745689500: cat='archaeology'
        if kind=='way' and oid==419591635: cat='wetland'
        if not cat and q in byq and not any(k in t for k in ('highway','shop','office','tourism')):
            cat=byq[q]['category']
        if not cat: continue
        url=f'https://www.openstreetmap.org/{kind}/{oid}'
        reason=exclusion(t,name)
        if reason:
            rejected.append([url,name,reason])
            continue
        yield item('osm',f'osm-{kind[0]}{oid}',url,x,y,cat,name,names,q if q in byq else None,tags=t)
    for r in read('listings.json'):
        name=r['name']
        key=f"{r['url']}|{name}|{r['lon']}|{r['lat']}"
        cat=guess(name)
        if re.search('festival|stadium',name,re.I):
            rejected.append([r['url'],name,'event_or_stadium'])
            continue
        yield item('wikivoyage','wv-'+hashlib.sha256(key.encode()).hexdigest()[:16],r['url'],r['lon'],r['lat'],cat,name,{r['lang']:name},r['qid'])
    with ZipFile(fetch('DZ.zip',GEO)) as z:
        for line in z.open('DZ.txt'):
            f=line.decode('utf8').split('\t')
            cat='wetland' if f[0] in ('2474946','2487877') else GEO_TYPES.get(f[7])
            if cat:
                yield item('geonames','gn-'+f[0],'https://www.geonames.org/'+f[0],f[5],f[4],cat,f[1],{},code=f[7])

# Additional published references checked manually. They establish identity,
# not the accessibility of any particular point within these large features.
REFERENCES={
    'osm-w419591635':('ramsar','https://rsis.ramsar.org/ris/1419','Dayet El Ferd'),
    'gn-2474946':('ramsar','https://rsis.ramsar.org/ris/1294','Chott de Zehrez Chergui'),
    'gn-2487877':('ramsar','https://rsis.ramsar.org/ris/1054','Chott Merouane et Oued Khrouf'),
    'osm-w745689500':('horizons','https://www.horizons.dz/wp-content/uploads/2024/07/21-07-2024.pdf#page=10','Site archéologique de Tobna')
    ,'osm-w437156353':('university','https://dspace.univ-batna.dz/bitstreams/93eb34c7-af34-4836-9360-d01d1fc5e01c/download#page=4','Ksar de Bent Al-Khass')
}

def aliases(r):
    return {norm(n) for n in [r['name'],*r['names'].values()] if n and len(norm(n))>=4}

def compatible(a,b):
    if a==b or 'attraction' in (a,b): return True
    return any({a,b}<=s for s in [{'archaeology','fort','ksar','monument','palace','religious'},
        {'garden','park','nature_reserve','national_park'},{'culture','museum'},{'geology','mountain','viewpoint'}])

def match_groups(rows,rejected):
    groups=[]
    byq=defaultdict(list)
    grid=defaultdict(list)
    for r in rows:
        adjust(r)
        q=r['qid']
        cell=(math.floor(r['lon']*100),math.floor(r['lat']*100))
        options=set(byq.get(q,[]))
        for i in range(-1,2):
            for j in range(-1,2): options.update(grid.get((cell[0]+i,cell[1]+j),[]))
        best=None
        for idx in sorted(options):
            g=groups[idx]
            head=g[0]
            d=area_distance(head,r)
            same=bool(q and any(z['qid']==q for z in g))
            if same:
                radius=35000 if head['category'] in ('national_park','desert','mountain','nature_reserve') else 1500
                if d>radius:
                    r['conflict']='identifier_far_from_source'
                    continue
                strength=3
            else:
                if d>1100 or not compatible(head['category'],r['category']): continue
                if q and head['qid'] and q!=head['qid']: continue
                sim=max((ratio(n,m) for n in aliases(r) for m in aliases(head)),default=0)
                if sim==100 and d<=(1100 if head['category'] in ('beach','cave','dunes') else 600 if head['category'] in ('mountain','archaeology','fort') else 230): strength=2
                elif d<=100 and sim>=90: strength=1
                else: continue
            key=(strength,-d,idx)
            if best is None or key>best: best=key
        if best:
            idx=best[-1]
            groups[idx].append(r)
            if q: byq[q].append(idx)
        else:
            idx=len(groups)
            groups.append([r])
            if q: byq[q].append(idx)
            grid[cell].append(idx)
    return combine(groups,area_distance)

def evaluate(g):
    h=g[0]
    t=next((r['tags'] for r in g if 'tags' in r),{})
    providers={r['provider'] for r in g}
    c=h['category']
    text=' '.join([h['name'],*h['names'].values()])
    n=norm(h['name'])
    flags=[]
    if problem:=concerns(h): flags.append(problem)
    if any(r.get('conflict') for r in g): flags.append('identifier_conflict')
    if len({r['wilaya'] for r in g})>1 and c not in ('national_park','desert'): flags.append('wilaya_conflict')
    if len(n)<3 or n.isnumeric() or n in GENERIC: flags.append('generic_name')
    if 'unesco' in providers: return 'corroborated',flags
    if h['id'] in REFERENCES and not flags:
        return ('candidate' if c=='wetland' and not h.get('office') else 'corroborated'),[]
    if (h.get('office') or h.get('matched_rating')) and not flags and h['provider']!='dotryvisit':
        return 'corroborated',[]
    if h['provider']=='dotryvisit' and not flags: return 'candidate',[]
    if c=='attraction' and 'wikivoyage' not in providers: flags.append('unknown_attraction_type')
    if c=='museum' and guess(text)=='religious': flags.append('inconsistent_museum_tag')
    if any(k in t for k in ('military','construction')) or t.get('access') in ('permit','restricted','destination'): flags.append('check_access')
    if 'wikidata' in providers and re.search(r'\b(demolished|destroyed|former village|titular see|extinct|fictional)\b',h.get('facts',{}).get('en','').lower()): flags.append('check_existence')
    if providers=={'geonames'}: flags.append('gazetteer_only')
    if len(providers)==1 and 'wikivoyage' not in providers:
        explicit=guess(text)==c
        linked=bool(h.get('wiki')) or bool(t.get('wikipedia'))
        if c in ('mountain','forest','geology','valley','desert','lake','coast','oasis','dunes','lighthouse','cave','nature_reserve'):
            if not linked and not (t.get('tourism')=='attraction' and explicit) and not (c=='cave' and explicit and t.get('natural')=='cave_entrance'): flags.append('tourism_relevance_unclear')
        elif c in ('park','garden','religious','art','monument','culture','picnic','ksar'):
            if not linked and not (c=='garden' and t.get('garden:type')=='botanical') and not (explicit and t.get('tourism')=='attraction'): flags.append('local_feature')
        elif c in ('museum','beach','theme_park','waterfall','hot_spring','zoo','fort','archaeology','viewpoint'):
            if c=='zoo': explicit=bool(re.search('zoo|aquarium|حيوان|parc animalier',norm(text)))
            if not (explicit or linked or h.get('thermal_name') or t.get('heritage')): flags.append('name_does_not_confirm_category')
        if c in ('archaeology','fort') and 'wikidata' in providers and not linked: flags.append('check_surviving_remains')
    if flags: return 'review',flags
    if len(providers-{'geonames'})>=2:
        return 'corroborated',[]
    return 'candidate',[]

GENERIC={norm(s) for s in ('plage','beach','شاطئ','المتحف','متحف','Musée','حديقة','حديقة عمومية','parc','parc d’attraction','parc de loisirs','jardin','grotte','cave','île','îlot','ruines','ruines romaines','roman ruins','rock paintings','neolithic painting','point de vue','belvedere','cascade','عين','المنزل','حديقة التسلية','متحف المجاهد','musée du moudjahid','المجاهد','مقام الشهداء','شاطئ البحر','zoo','station thermale','متحف الشهيد','شاطىء','شاطئ رملي','قلعة','شلال','musée du martyr')}
