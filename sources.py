"""Public data downloads. Files are reusable for offline builds."""
import json
import time
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'data' / 'raw'
RAW.mkdir(exist_ok=True, parents=True)
HTTP = requests.Session()
HTTP.headers['User-Agent'] = 'DzTripCatalog/1.0 (tourism database, Python requests; personal research)'
HTTP.mount('https://', HTTPAdapter(max_retries=Retry(total=3, backoff_factor=2, status_forcelist=[429,502,503,504])))
OSM = 'https://download.geofabrik.de/africa/algeria-latest.osm.pbf'
SPARQL = 'https://query.wikidata.org/sparql'
UNESCO = 'https://whc.unesco.org/en/list/xml/'
GEO = 'https://download.geonames.org/export/dump/DZ.zip'

def fetch(filename, url, params=None):
    path = RAW / filename
    if not path.exists():
        print('Downloading', filename, flush=True)
        tmp = path.with_suffix(path.suffix + '.part')
        with HTTP.get(url, params=params, timeout=(15,120), stream=True) as r:
            r.raise_for_status()
            with tmp.open('wb') as f:
                for part in r.iter_content(1024*512):
                    f.write(part)
        if filename.endswith('.json'):
            json.loads(tmp.read_bytes())
        tmp.replace(path)
    return path

def query(filename, sparql):
    path = fetch(filename, SPARQL, {'query':sparql, 'format':'json'})
    return [{k:v['value'].rsplit('/',1)[-1] if v['type']=='uri' else v['value']
             for k,v in row.items()} for row in json.loads(path.read_bytes())['results']['bindings']]

def wikidata():
    return query('dz.json', '''SELECT DISTINCT ?id ?type ?point WHERE {
      ?id wdt:P17 wd:Q262; wdt:P625 ?point; wdt:P31 ?type .
    }''')

def class_names():
    classes = sorted({x['type'] for x in wikidata()})
    result = {}
    for i in range(0,len(classes),180):
        items=' '.join('wd:'+x for x in classes[i:i+180])
        for row in query('type_'+classes[i]+'.json','SELECT ?type ?label WHERE { VALUES ?type { '+items+' } ?type rdfs:label ?label . FILTER(lang(?label)="en") }'):
            result[row['type']] = row['label']
    return result

if __name__ == '__main__':
    fetch('algeria.osm.pbf',OSM)
    fetch('DZ.zip',GEO)
    fetch('unesco.xml',UNESCO)
    print(len(wikidata()),len(class_names()))
