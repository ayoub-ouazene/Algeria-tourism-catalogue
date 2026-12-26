"""Optional separately licensed Wikipedia introduction excerpts by language."""
import hashlib
import json
import re
import time

import requests

from ..paths import RAW
from .entities import labels, wanted
from .sources import fetch

def article_data(entities):
    result={}
    errors=[]
    for lang in ('fr','ar','en'):
        base=f'https://{lang}.wikipedia.org'
        keys={v['sitelinks'][lang+'wiki']['title']:k for k,v in entities.items() if lang+'wiki' in v.get('sitelinks',{})}
        titles=sorted(keys)
        for i in range(0,len(titles),15):
            group='|'.join(titles[i:i+15])
            name='intro_'+lang+'_'+hashlib.sha256(group.encode()).hexdigest()[:16]+'.json'
            if not (RAW/name).exists(): time.sleep(1)
            try:
                path=fetch(name,base+'/w/api.php',dict(action='query',prop='extracts|info|pageprops',exintro=1,explaintext=1,exchars=850,exlimit=15,titles=group,format='json',maxlag=5,ppprop='wikibase_item|disambiguation'))
                pages=json.loads(path.read_bytes())['query']['pages']
            except (KeyError,requests.RequestException,ValueError) as exc:
                errors.append([name,str(exc)])
                continue
            for p in pages.values():
                q=keys.get(p['title'])
                props=p.get('pageprops',{})
                if not q or props.get('wikibase_item')!=q or 'disambiguation' in props: continue
                text=' '.join(p.get('extract','').split())
                end=re.search(r'^(.{45,650}[.!?؟])(?:\s|$)',text)
                if not end: continue
                result.setdefault(q,{})[lang]={'text':end[1],'source':base+'/w/index.php?oldid='+str(p['lastrevid']),
                    'attribution':p['title']+' — Wikipedia contributors ('+lang+')','license':'https://creativecommons.org/licenses/by-sa/4.0/',
                    'changes':'Plain text introductory excerpt, trimmed and whitespace normalized'}
    (RAW/'intro_errors.json').write_text(json.dumps(errors))
    (RAW/'articles.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
    print('Pages',sum(map(len,result.values())), 'failed batches',len(errors))
    return result

if __name__=='__main__':
    article_data(labels(wanted()))
