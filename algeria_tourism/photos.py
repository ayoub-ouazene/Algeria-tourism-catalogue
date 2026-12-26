"""Find and cache place-specific Wikimedia Commons photographs and credits."""
import argparse, json, hashlib, re, io, time
import requests
from collections import defaultdict
from urllib.parse import unquote,urlsplit
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
from PIL import Image
from .collectors.sources import HTTP, fetch, query
from .paths import CONFIG, OUT, RAW, REPORT

MEDIA=OUT/'images'
MANIFEST=OUT/'images.json'
ERRORS=REPORT/'image_errors.json'

def groups(items,n):
    for i in range(0,len(items),n):
        group=items[i:i+n]
        yield group,hashlib.sha256(json.dumps(group,sort_keys=True).encode()).hexdigest()[:16]

def clean(value):
    if '<' not in value and '&' not in value:return ' '.join(value.split())
    return ' '.join(BeautifulSoup(value,'html.parser').get_text(' ',strip=True).split())

def norm(title):
    return title.removeprefix('File:').strip().replace('_',' ').casefold()

def images(rows):
    options=defaultdict(list)
    qmap=defaultdict(list)
    for row in rows:
        q=row.get('wikidata_id') or row['osm_tags'].get('wikidata')
        if q and re.fullmatch('Q[0-9]+',q): qmap[q].append(row['id'])
    for batch,key in groups(sorted(qmap),100):
        qs=' '.join('wd:'+q for q in batch)
        for rec in query('photos_'+key+'.json','SELECT ?id ?img WHERE { VALUES ?id { '+qs+' } ?id wdt:P18 ?img } ORDER BY ?id ?img'):
            if len(qmap[rec['id']])==1:
                options[qmap[rec['id']][0]].append((unquote(rec['img']),'wikidata_P18'))
    for row in rows:
        for source in row['sources']:
            if source['provider'] not in ('dotryvisit','visitor_ratings') or 'dotryvisit.com/' not in source['url']: continue
            slug=source['url'].split('/')[-1]
            path=RAW/('feedback-'+hashlib.sha256(slug.encode()).hexdigest()[:16]+'.html')
            if not path.exists(): continue
            for script in BeautifulSoup(path.read_bytes(),'lxml').select('script[type="application/ld+json"]'):
                info=json.loads(script.text)
                link=info.get('image',{}).get('contentUrl','')
                if link.startswith('https://upload.wikimedia.org/wikipedia/commons/'):
                    options[row['id']].append((unquote(urlsplit(link).path.split('/')[-1]),'matched_place_listing'))
    manual=CONFIG/'photo_links.json'
    if manual.exists():
        for uid,title in json.loads(manual.read_bytes()).items():
            options[uid].insert(0,(title,'curated_commons'))
    return options

def commons(titles,errors,width=960):
    details={}
    for batch,key in groups(sorted(set(titles)),18):
        path=('commons_' if width==960 else 'commons_small_')+key+'.json'
        if not (RAW/path).exists():time.sleep(.6)
        try:
            data=json.loads(fetch(path,'https://commons.wikimedia.org/w/api.php',dict(action='query',titles='|'.join('File:'+t for t in batch),prop='imageinfo',iiprop='url|extmetadata|mime|size',iiurlwidth=width,iiextmetadatafilter='LicenseShortName|LicenseUrl|Artist|Attribution|ImageDescription',format='json',redirects=1)).read_bytes())['query']
            for p in data['pages'].values():
                if not p.get('imageinfo'):continue
                info=p['imageinfo'][0]
                tags={k:clean(v['value']) for k,v in info.get('extmetadata',{}).items()}
                lic=tags.get('LicenseShortName','')
                if not re.fullmatch(r'CC BY(?:-SA)? [1-4]\.\d|CC0|Public domain',lic) or info['mime']!='image/jpeg':continue
                artist=tags.get('Attribution') or tags.get('Artist')
                if not artist and lic not in ('CC0','Public domain'):continue
                if info['width']<360 or info['height']<220:continue
                details[norm(p['title'])]=dict(title=p['title'],source=info['descriptionurl'],url=info.get('thumburl',info['url']),author=artist,license=lic,license_url=tags.get('LicenseUrl'),original=info['url'])
            for d in data.get('redirects',[]):
                if norm(d['to']) in details:details[norm(d['from'])]=details[norm(d['to'])]
        except Exception as e:errors[key]=str(e)[:180]
    return details

def getphoto(pair, *, media=None):
    uid,meta=pair
    try:
        if not re.fullmatch('[A-Za-z0-9_-]+',uid):raise ValueError('Unexpected place ID')
        if urlsplit(meta['url']).hostname not in ('thumb.wikimedia.org','upload.wikimedia.org'):raise ValueError('Unexpected host')
        path=(MEDIA if media is None else media)/(uid+'.jpg')
        if urlsplit(meta['url']).hostname!='thumb.wikimedia.org' and not path.exists():
            return uid,None,'No usable thumbnail'
        time.sleep(.6)
        if path.exists():
            content=path.read_bytes()
        else:
            resp=requests.get(meta['url'],headers=HTTP.headers,timeout=(10,25))
            resp.raise_for_status()
            content=resp.content
        digest=hashlib.sha256(content).hexdigest()
        if meta.get('sha256') and digest!=meta['sha256']:
            raise ValueError('Downloaded photo differs from the indexed version')
        with Image.open(io.BytesIO(content)) as im:
            if im.format!='JPEG': raise ValueError('Expected JPEG')
            im.load()
            w,h=im.size
        tmp=path.with_suffix('.part')
        tmp.write_bytes(content)
        tmp.replace(path)
        return uid,dict(meta,sha256=digest,width=w,height=h,path='images/'+path.name),None
    except Exception as e: return uid,None,str(e)[:190]

def restore(existing):
    """Recover missing JPEGs on a fresh clone without changing the tracked index."""
    missing=[(uid,meta) for uid,meta in existing.items() if not (MEDIA/(uid+'.jpg')).is_file()]
    errors={}
    with ThreadPoolExecutor(2) as pool:
        for uid,_,error in pool.map(getphoto,missing):
            if error:errors[uid]=error
    print('Restored',len(missing)-len(errors),'of',len(missing),'missing photos')
    if errors:
        ERRORS.write_text(json.dumps(errors,ensure_ascii=False,indent=2),encoding='utf8')
        raise SystemExit('Some photos could not be restored. See reports/image_errors.json')

def collect(supplement=False,restore_only=False):
    MEDIA.mkdir(exist_ok=True,parents=True)
    ERRORS.parent.mkdir(exist_ok=True,parents=True)
    if restore_only and not MANIFEST.exists():raise SystemExit('Missing exports/images.json')
    existing=json.loads(MANIFEST.read_bytes()) if MANIFEST.exists() else {}
    restore(existing)
    if restore_only:return
    rows=json.loads((OUT/'algeria_tourism.json').read_bytes())
    rejected=set(json.loads((CONFIG/'photo_exclusions.json').read_bytes()))
    ids={r['id'] for r in rows}
    options=images([r for r in rows if r['adventure'] and r['id'] not in existing] if supplement else rows)
    errors={}
    todo={k:[(t,m) for t,m in v if k not in rejected or m=='curated_commons']
          for k,v in options.items() if k in ids and k not in existing}
    files=[t for choices in todo.values() for t,_ in choices if re.search(r'\.jpe?g$',t,re.I) and not re.search(r'locator|\bmap\b|portrait|satellite|blason|coat of arms|carte |logo',t,re.I)]
    print(len(todo),'places',len(files),'files')
    details=commons(files,errors)
    small=[m['title'][5:] for m in details.values() if urlsplit(m['url']).hostname=='upload.wikimedia.org']
    details.update(commons(small,errors,330))
    tasks={}
    used={v['source'] for v in existing.values()}
    for uid,choices in todo.items():
        if uid in existing:continue
        for t,method in choices:
            info=details.get(norm(t))
            if not info or info['source'] in used:continue
            tasks[uid]=dict(info,match=method)
            used.add(info['source'])
            break
    print('Downloading',len(tasks),'photos')
    with ThreadPoolExecutor(2) as pool:
        for i,(uid,meta,error) in enumerate(pool.map(getphoto,tasks.items())):
            if error: errors[uid]=error
            else: existing[uid]=meta
            if i%15==0 or i==len(tasks)-1:
                print(i+1,len(existing),len(errors),flush=True)
                MANIFEST.write_text(json.dumps(existing,ensure_ascii=False,indent=2),encoding='utf8')
                ERRORS.write_text(json.dumps(errors,ensure_ascii=False,indent=2),encoding='utf8')
    print('Saved',len(existing))
if __name__=='__main__':
    parser=argparse.ArgumentParser(prog='python -m algeria_tourism.photos', description=__doc__)
    parser.add_argument('--restore',action='store_true',help='Download missing indexed photos only')
    collect(restore_only=parser.parse_args().restore)
