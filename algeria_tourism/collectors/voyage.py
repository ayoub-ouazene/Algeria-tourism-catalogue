"""Collect factual see/do markers, never images or article text."""
import hashlib
import json
import re
import time

import requests
from bs4 import BeautifulSoup

from ..paths import RAW
from .sources import fetch, query

def listings():
    pages=query('voyages.json','''SELECT DISTINCT ?urlString WHERE { VALUES ?site { <https://en.wikivoyage.org/> <https://fr.wikivoyage.org/> } ?id wdt:P17 wd:Q262 . ?url schema:about ?id; schema:isPartOf ?site . BIND(STR(?url) AS ?urlString) }''')
    rows=[]
    errors=[]
    for page in pages:
        url=page['urlString']
        if not re.match(r'^https://(en|fr)\.wikivoyage\.org/wiki/',url) or re.search('phrasebook|linguistique',url): continue
        name='voyage-'+hashlib.sha256(url.encode()).hexdigest()[:16]+'.html'
        if not (RAW/name).exists(): time.sleep(1)
        try:
            soup=BeautifulSoup(fetch(name,url).read_bytes(),'lxml')
        except requests.RequestException as e:
            errors.append(str(e))
            continue
        for v in soup.select('.vcard'):
            n=v.select_one('.listing-name')
            a=v.select_one('[data-lat][data-lon][data-mw]')
            if n is None or not a: continue
            group=json.loads(a['data-mw']).get('attrs',{}).get('group')
            if group not in ('see','do','voir','faire'): continue
            q=re.search(r'(?:/wiki/(?:d:)?|wikidata.org/entity/)(Q\d+)\b',str(v))
            rows.append(dict(name=n.get_text(' ',strip=True),url=url,lang=url[8:10],group=group,
                             lon=float(a['data-lon']),lat=float(a['data-lat']),qid=q[1] if q else None))
    (RAW/'voyage_errors.json').write_text(json.dumps(errors))
    (RAW/'listings.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print(len(pages),len(rows),len(errors))
    return rows

if __name__=='__main__': listings()
