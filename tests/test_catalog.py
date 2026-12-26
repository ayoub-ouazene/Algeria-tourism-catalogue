"""Offline integration checks. Run after python -m algeria_tourism."""
import csv
import hashlib
from PIL import Image
import json
import sqlite3
import unittest
from collections import Counter

from algeria_tourism.catalog import LANGS, read, Geography, match_groups, item, evaluate
from algeria_tourism.categories import CATEGORIES, exclusion, norm
from algeria_tourism.discovery import predict
from algeria_tourism.paths import DATA, OUT, REPORT

class CatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=json.loads((OUT/'algeria_tourism.json').read_bytes())
        cls.byid={x['id']:x for x in cls.rows}

    def test_boundaries(self):
        geo=Geography(read('osm.json')['borders'])
        for x,y,code in [(-1.24422,34.49527,'63'),(-1.32,34.88,'13'),(3.06,36.78,'16'),
                          (6.46872,35.48483,'05'),(5.35384,35.3546,'60'),(0,0,None)]:
            self.assertEqual(geo.lookup(x,y)[0],code)
        for r in self.rows:
            self.assertEqual(geo.lookup(r['longitude'],r['latitude'])[0],r['wilaya_code'])

    def test_coverage_and_quality(self):
        self.assertEqual(len(self.rows),len(self.byid))
        self.assertEqual({x['wilaya_code'] for x in self.rows},{f'{i:02}' for i in range(1,70)})
        self.assertEqual({x['unesco_id'] for x in self.rows if x['unesco_id']},{'102','179','188','191','193','194','565'})
        keys=set()
        for r in self.rows:
            self.assertIn(r['category'],CATEGORIES)
            self.assertIn(r['status'],('corroborated','candidate'))
            self.assertFalse(r['review_reasons'])
            self.assertTrue(r['name'].strip())
            self.assertTrue(all(r['description'][k] for k in LANGS))
            self.assertNotIn(r['access'],('private','no','military'))
            self.assertNotIn('images',r)
            self.assertTrue(all(s['url'].startswith('https://') for s in r['sources']))
            if r['status']=='corroborated':
                self.assertGreaterEqual(len({s['provider'] for s in r['sources']}),2)
            key=(r['wilaya_code'],r['category'],norm(r['name']))
            self.assertNotIn(key,keys)
            keys.add(key)
        review=json.loads((DATA/'needs_review'/'places.json').read_bytes())
        self.assertFalse(self.byid.keys() & {x['id'] for x in review})

    def test_ratings(self):
        detail=read('feedback.json')
        evidence={x['url']:x for x in detail.values()}
        known=[r for r in self.rows if r['rating_kind']=='observed']
        self.assertTrue(any(r['rating_10'] for r in self.rows))
        for r in self.rows:
            self.assertTrue(0<r['rating_10']<=10)
            if r['rating_kind']=='estimated':
                for field in ('rating_source','rating_provider','review_count','review_count_display','visitor_rating_10','rating_5'):
                    self.assertIsNone(r[field])
                self.assertEqual(r['estimate_basis']['baseline_count'],len(known))
                self.assertEqual((r['rating_10'],r['estimate_basis']),predict(r,known))
                continue
            self.assertEqual(r['rating_kind'],'observed')
            self.assertIsNone(r['estimate_basis'])
            self.assertEqual(r['visitor_rating_10'],r['rating_10'])
            self.assertAlmostEqual(r['rating_10'],2*r['rating_5'])
            self.assertTrue(r['rating_source'] and r['rating_provider'] and r['review_count_display'])
            if r['rating_source'] in evidence:
                info=evidence[r['rating_source']]
                self.assertEqual(info['wilaya'],r['wilaya_code'])
                self.assertEqual(info['stars'],r['rating_5'])
                self.assertEqual(info['count'],r['review_count'])

    def test_highlights(self):
        for path,key in [('highlights','selection_reason'),('adventures','adventure')]:
            subset=json.loads((OUT/(path+'.json')).read_bytes())
            self.assertEqual(subset,[r for r in self.rows if r[key]])
            self.assertTrue(subset)
        for r in subset:
            a=r['adventure']
            self.assertEqual(r['status'],'corroborated')
            self.assertEqual(r['effort_estimate'],a['effort_estimate'])
            self.assertTrue(r['selection_reason'] and a['planning_note'] and a['check_local_access'])
            self.assertFalse(a['route_verified'])
            self.assertIn(a['source'],[s['url'] for s in r['sources']])

    def test_photos(self):
        manifest=OUT/'images.json'
        photos=json.loads(manifest.read_bytes()) if manifest.exists() else {}
        self.assertEqual(set(photos),{x.stem for x in (OUT/'images').glob('*.jpg')})
        self.assertEqual(len(photos),len({x['sha256'] for x in photos.values()}))
        self.assertTrue(set(photos)<=self.byid.keys())
        with (REPORT/'missing_photos.csv').open(encoding='utf-8-sig',newline='') as f:
            self.assertEqual({x['id'] for x in csv.DictReader(f)},self.byid.keys()-photos.keys())
        for r in self.rows:
            uid=r['id']
            pic=photos.get(uid)
            self.assertEqual(pic,r['image'])
            self.assertEqual(r['image_path'],pic and 'images/'+uid+'.jpg')
            self.assertEqual(r['image_url'],pic and pic['url'])
            drive_id=(pic or {}).get('drive_file_id')
            self.assertEqual(r['drive_file_id'],drive_id)
            self.assertEqual(r['drive_url'],f'https://drive.google.com/file/d/{drive_id}/view' if drive_id else None)
            if pic:
                self.assertEqual(pic['path'],r['image_path'])
                self.assertTrue(pic['license'] and pic['source'].startswith('https://commons.wikimedia.org/'))
                path=OUT/pic['path']
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),pic['sha256'])
                with Image.open(path) as im:
                    self.assertEqual(im.format,'JPEG')
                    self.assertEqual(im.size,(pic['width'],pic['height']))
                    im.load()

    def test_exports(self):
        with (OUT/'algeria_tourism.csv').open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),len(self.rows))
            for x in rows:
                v=self.byid[x['id']]
                self.assertEqual(x['wilaya_code'],v['wilaya_code'])
                self.assertEqual(float(x['rating_10']) if x['rating_10'] else None,v['rating_10'])
        features=json.loads((OUT/'algeria_tourism.geojson').read_bytes())['features']
        self.assertEqual(len(features),len(self.rows))
        for f in features:
            r=self.byid[f['id']]
            self.assertEqual(f['geometry']['coordinates'],[r['longitude'],r['latitude']])
            self.assertEqual(f['properties']['rating_10'],r['rating_10'])
        db=sqlite3.connect((OUT/'algeria_tourism.sqlite').as_uri()+'?mode=ro',uri=True)
        self.addCleanup(db.close)
        self.assertEqual(db.execute('pragma integrity_check').fetchone(),('ok',))
        self.assertEqual(db.execute('pragma foreign_key_check').fetchall(),[])
        self.assertEqual(dict(db.execute('select id,rating_10 from places')),{k:x['rating_10'] for k,x in self.byid.items()})
        self.assertEqual(json.loads((OUT/'corroborated.json').read_bytes()),[r for r in self.rows if r['status']=='corroborated'])
        by_wilaya=[]
        for file in sorted((DATA/'by_wilaya').glob('*.json')):
            group=json.loads(file.read_bytes())
            self.assertTrue(all(x['wilaya_code']==file.stem for x in group))
            by_wilaya.extend(group)
        self.assertEqual(by_wilaya,self.rows)
        summary=json.loads((REPORT/'summary.json').read_bytes())
        self.assertEqual(summary['rated'],sum(bool(r['rating_10']) for r in self.rows))
        self.assertEqual(summary['by_category'],Counter(r['category'] for r in self.rows))

    def test_attribution(self):
        excerpts=json.loads((OUT/'wikipedia_excerpts.json').read_bytes())
        for r in self.rows:
            self.assertEqual(sorted(excerpts.get(r['id'],{})),r['article_languages'])
        for values in excerpts.values():
            for a in values.values():
                self.assertTrue(a['attribution'] and a['text'] and 'oldid=' in a['source'] and a['license'])

    def test_filter_and_identity(self):
        self.assertTrue(exclusion({'access':'private'},'Private beach'))
        self.assertTrue(exclusion({'historic':'castle'},'قاعة حفلات الزفاف'))
        base=item('wikidata','Q123','',3,36,'museum','Bardo',{},'Q123',wilaya='16')
        nearby=item('osm','osm-n1','',3.0002,36,'museum','Bardo',{},'Q123',wilaya='16')
        far=item('osm','osm-n2','',4,36,'museum','Other museum',{},'Q123',wilaya='16')
        groups=match_groups([base,nearby,far],[])
        self.assertEqual(list(map(len,groups)),[2,1])
        self.assertEqual(evaluate(groups[1])[0],'review')

if __name__=='__main__': unittest.main()
