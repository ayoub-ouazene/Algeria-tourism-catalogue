"""Read public city sight lists, keeping the original rating scale and URL."""
import json
import re
import time
from datetime import datetime,timezone

import requests
from bs4 import BeautifulSoup

from ..paths import CONFIG, RAW
from .sources import fetch

CITIES={'algiers':'16','oran':'31','constantine':'25','tlemcen':'13','annaba':'23','bejaia':'06','ghardaia':'47'}
BASE='https://dotryvisit.com'
def collect():
    rows={}
    for city,code in CITIES.items():
        pages=['visit']
        for page in pages:
            path='dtv-'+city+'-'+page.replace('/','-')+'.html'
            if not (RAW/path).exists(): time.sleep(1)
            doc=BeautifulSoup(fetch(path,f'{BASE}/{city}/{page}').read_bytes(),'lxml')
            if page=='visit':
                for a in doc.select('a[href^="/'+city+'/visit/"]'):
                    topic=a['href'].split('/')[-1]
                    if topic in ('landmarks','museums','outdoors','religious','hidden-gems') and 'visit/'+topic not in pages:
                        pages.append('visit/'+topic)
            for a in doc.select('a[href^="/'+city+'/p/"]'):
                label=a.select_one('.line-clamp-2')
                match=re.search(r'([1-5]\.\d)\s*\(\s*([0-9.,]+K?)\s*\)',a.get_text(' ',strip=True))
                if not label or not match: continue
                slug=a['href'].split('/')[-1]
                count=match[2]
                rows[slug]=dict(name=label.get_text(strip=True),wilaya=code,url=BASE+a['href'],
                    list_url=f'{BASE}/{city}/{page}',stars=float(match[1]),count_label=count,
                    count=int(count.replace(',','')) if not count.endswith('K') else None,
                    fetched=datetime.fromtimestamp((RAW/path).stat().st_mtime,timezone.utc).date().isoformat())
    (RAW/'ratings.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print(len(rows))
def details():
    from hashlib import sha256
    rows=json.loads((RAW/'ratings.json').read_bytes())
    errors=[]
    result={}
    for slug,target in json.loads((CONFIG/'rating_matches.json').read_bytes()).items():
        if slug not in rows:
            errors.append(slug)
            continue
        info=rows[slug]
        path='feedback-'+sha256(slug.encode()).hexdigest()[:16]+'.html'
        if not (RAW/path).exists(): time.sleep(1)
        try:
            doc=BeautifulSoup(fetch(path,info['url']).read_bytes(),'lxml')
            data=next(x for x in (json.loads(s.text) for s in doc.select('script[type="application/ld+json"]')) if 'geo' in x)
            m=re.search(r'([1-5]\.\d) rating from ([\d,]+) Google Maps reviews? as of (\w+ \d{4})',doc.get_text(' ',strip=True))
            if m:
                info.update(stars=float(m[1]),count=int(m[2].replace(',','')),count_label=m[2],as_of=m[3])
            info.update(lon=data['geo']['longitude'],lat=data['geo']['latitude'],target=target)
            result[slug]=info
        except (requests.RequestException,ValueError,KeyError,StopIteration) as e:
            errors.append([slug,str(e)])
    (RAW/'feedback.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
    (RAW/'feedback_errors.json').write_text(json.dumps(errors))
    print(len(result),len(errors))

if __name__=='__main__':
    collect()
    details()
