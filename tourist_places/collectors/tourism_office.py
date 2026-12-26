"""Discover published place names from Algeria's national tourism office."""
import json
import re
import time

from bs4 import BeautifulSoup

from ..paths import RAW
from .sources import fetch

CODES='''adrar chlef laghouat oum-el-bouaghi batna bejaia biskra bechar blida bouira
tamanrasset tebessa tlemcen tiaret tizi-ouzou algiers djelfa jijel setif saida
skikda sidi-bel-abbes annaba guelma constantine medea mostaganem msila mascara ouargla
oran el-bayadh illizi bordj-bou-arreridj boumerdes el-tarf tindouf tissemsilt el-oued khenchela
souk-ahras tipasa mila ain-defla naama ain-temouchent ghardaia relizane timimoun bordj-badji-mokhtar
ouled-djellal beni-abbes in-salah in-guezzam touggourt djanet el-mghair el-meniaa'''.split()
def office():
    index=BeautifulSoup(fetch("ont_index.html","https://ont.dz/fr/destination/").read_bytes(),'lxml')
    pages={a['href'].split('/')[-2].removesuffix('-wilaya') for a in index.select('a[href$="-wilaya/"]')}
    if not set(CODES)<=pages: raise ValueError('Check national tourism office directory links')
    rows=[]
    for code,slug in enumerate(CODES,1):
        url=f'https://ont.dz/fr/destination/{slug}-wilaya/'
        file=f'ont-{code:02}.html'
        if not (RAW/file).exists(): time.sleep(1)
        doc=BeautifulSoup(fetch(file,url).read_bytes(),'lxml')
        for node in doc.select('.prose ul:first-of-type > li'):
            text=(node.strong or node).get_text(' ',strip=True).split(':')[0].strip()
            if text: rows.append(dict(legacy_wilaya_code=f'{code:02}',name=text,url=url))
    (RAW/'office.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print(len(rows))
if __name__=='__main__': office()
