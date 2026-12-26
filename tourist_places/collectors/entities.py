"""Get labels and descriptions only for relevant entities."""
import hashlib
import json
import time

from ..paths import RAW
from .sources import fetch, query, wikidata

TYPES = {
    'world_heritage':'',
    'national_park':'Q46169',
    'museum':'Q33506 Q207694 Q3329412 Q17431399 Q2772772 Q1970365',
    'archaeology':'Q839954 Q15661340 Q2202509 Q14752696 Q6581615 Q19757 Q7362268 Q88205 Q918230 Q21752084 Q133444874 Q109607 Q1151014 Q11269813',
    'fort':'Q1785071 Q57821 Q57831 Q23413',
    'palace':'Q16560',
    'ksar':'Q89691',
    'beach':'Q40080 Q567998',
    'lighthouse':'Q39715',
    'cave':'Q35509 Q7558985 Q1435994',
    'waterfall':'Q34038',
    'garden':'Q167346 Q1107656',
    'park':'Q22698 Q22746',
    'nature_reserve':'Q158454 Q473972',
    'theme_park':'Q194195 Q740326',
    'zoo':'Q43501',
    'religious':'Q56242215 Q120560 Q10631691 Q1649060 Q163687 Q2977 Q16970 Q1088552 Q19899465 Q162875',
    'monument':'Q4989906 Q143912 Q82117 Q5003624 Q1081138 Q2319498 Q474 Q1223230',
    'lake':'Q23397 Q188025',
    'dunes':'Q319120 Q25391',
    'oasis':'Q43742 Q16668702',
    'geology':'Q55818 Q519105',
    'culture':'Q1329623 Q24354',
    'mountain':'Q207326'
}
BY_TYPE={q:k for k,v in TYPES.items() for q in v.split()}
def heritage():
    return query('heritage.json','SELECT ?id ?code ?point WHERE { ?id wdt:P17 wd:Q262; wdt:P757 ?code . OPTIONAL { ?id wdt:P625 ?point } }')

def notable():
    return query('notable.json','''SELECT DISTINCT ?id ?type ?point WHERE {
    VALUES ?type { wd:Q32815 wd:Q8502 wd:Q4421 wd:Q39816 wd:Q46831 wd:Q8514 wd:Q23442 wd:Q2001465 }
    ?id wdt:P17 wd:Q262; wdt:P625 ?point; wdt:P31 ?type; wikibase:sitelinks ?n . FILTER(?n >= 3)
    }''')

def wanted():
    ids={x['id'] for x in wikidata() if x['type'] in BY_TYPE}
    ids.update(x['id'] for x in heritage()+notable())
    return ids

def labels(ids):
    result={}
    ids=sorted(ids)
    for i in range(0,len(ids),50):
        group='|'.join(ids[i:i+50])
        name='labels_'+hashlib.sha256(group.encode()).hexdigest()[:16]+'.json'
        if not (RAW/name).exists(): time.sleep(1)
        path=fetch(name,'https://www.wikidata.org/w/api.php',dict(action='wbgetentities',ids=group,props='labels|descriptions|sitelinks/urls',languages='ar|en|fr',sitefilter='enwiki|frwiki|arwiki',format='json',maxlag=5))
        result.update(json.loads(path.read_bytes())['entities'])
    return result

if __name__=='__main__':
    print(len(labels(wanted())))
