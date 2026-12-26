"""Reduce the national extract to candidate features and administrative polygons."""
import sys
import json
import re
from sources import ROOT, RAW, OSM, fetch
sys.path.insert(0,str(ROOT/'.deps'))
import osmium as osm
import shapely as shp

KEYS = 'tourism historic heritage natural waterway leisure boundary man_made geological attraction wikidata water garden:type route'.split()
TAGS = set(KEYS + 'name name:ar name:fr name:en alt_name official_name short_name building amenity landuse highway shop office military access religion wheelchair fee charge opening_hours website contact:website description description:fr description:ar description:en ele wikipedia wikipedia:fr wikipedia:ar wikipedia:en memorial archaeological_site ruins castle_type surface sac_scale protect_class designation sport operator abandoned disused demolished construction nudism'.split())

def extract():
    path = fetch('algeria.osm.pbf',OSM)
    fp = osm.FileProcessor(str(path)).with_locations('sparse_mem_array').with_areas().with_filter(osm.filter.KeyFilter(*KEYS))
    factory = osm.geom.WKBFactory()
    borders,places = [],[]
    print('Reading OSM',fp.header.get('osmosis_replication_timestamp'),flush=True)
    for f in fp:
        if f.is_area():
            if f.from_way(): continue
            kind, ident = 'relation', f.orig_id()
        elif f.is_relation():
            continue
        else:
            kind, ident = ('node' if f.is_node() else 'way'), f.id
        t=f.tags
        if not any(k in t for k in ('name','name:ar','name:fr','name:en','official_name')): continue
        if t.get('boundary')=='administrative':
            if kind!='relation' or t.get('admin_level') not in ('4','8'): continue
            level=t['admin_level']
            if level=='4' and not t.get('name:fr','').startswith('Wilaya'): continue
            g=shp.from_wkb(factory.create_multipolygon(f))
            if not g.is_valid: g=shp.make_valid(g)
            borders.append([level,t.get('ref'),t.get('name:fr',t.get('name')),t.get('name:ar',t.get('name')),ident,g.wkb_hex])
            continue
        if not (any(k in t for k in ('tourism','historic','heritage','geological','attraction'))
                or t.get('natural') in ('beach','cave_entrance','peak','hot_spring','arch','dune','volcano','oasis','cape','gorge','sinkhole','crater','waterfall','cliff','rock','bay')
                or t.get('waterway')=='waterfall' or t.get('water')=='lake'
                or t.get('boundary') in ('national_park','protected_area')
                or t.get('leisure') in ('park','garden','nature_reserve','water_park','amusement_arcade','wildlife_hide')
                or t.get('man_made') in ('lighthouse','obelisk','telescope')
                or 'wikidata' in t):
            continue
        try:
            if kind=='node': x,y=f.location.lon,f.location.lat
            else:
                if kind=='way':
                    g=shp.from_wkb(factory.create_linestring(f))
                    if g.is_ring and t.get('area')!='no': g=shp.Polygon(g)
                else: g=shp.from_wkb(factory.create_multipolygon(f))
                p=g.interpolate(.5,normalized=True) if g.geom_type=='LineString' else g.representative_point()
                x,y=p.x,p.y
        except (RuntimeError,osm.InvalidLocationError,shp.errors.GEOSException):
            continue
        places.append([kind,ident,round(x,7),round(y,7),{k:v for k,v in t if k in TAGS}])
    print('Areas and features',len(borders),len(places))
    out={'timestamp':fp.header.get('osmosis_replication_timestamp'),'borders':borders,'features':places}
    (RAW/'osm.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf-8')

if __name__=='__main__':
    extract()
