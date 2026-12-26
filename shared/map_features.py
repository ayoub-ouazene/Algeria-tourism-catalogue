"""National OSM points used to check agency locations and identify visitor camps."""

from shared.common import geography, save
from tourist_places.collectors.sources import OSM, fetch

from .download import RAW


def extract():
    import osmium as osm
    import shapely as sh

    geo, stamp = geography()
    source = fetch("algeria.osm.pbf", OSM)
    stream = (
        osm.FileProcessor(str(source))
        .with_locations("sparse_mem_array")
        .with_areas()
        .with_filter(osm.filter.KeyFilter("tourism", "office", "shop", "amenity"))
    )
    maker = osm.geom.WKBFactory()
    rows = []
    for f in stream:
        if f.is_relation() or (f.is_area() and f.from_way()):
            continue
        t = f.tags
        if (
            t.get("tourism") in ("camp_site", "caravan_site", "campground", "glamping")
            or t.get("amenity") == "camp_site"
        ):
            kind = "camp"
        elif t.get("shop") in ("travel_agency", "travel_agent") or t.get("office") in (
            "travel_agent",
            "travel_agency",
            "tour_operator",
        ):
            kind = "agency"
        elif t.get("office") == "tour_guide" or t.get("tourism") == "guide":
            kind = "guide"
        else:
            continue
        if not any(t.get(k) for k in ("name", "name:ar", "name:fr", "name:en")):
            continue
        if f.is_node():
            obj, num, x, y = "node", f.id, f.location.lon, f.location.lat
        else:
            try:
                if f.is_area():
                    obj, num = "relation", f.orig_id()
                    geom = sh.from_wkb(maker.create_multipolygon(f))
                else:
                    obj, num = "way", f.id
                    geom = sh.from_wkb(maker.create_linestring(f))
                    if geom.is_ring:
                        geom = sh.Polygon(geom)
                p = geom.representative_point()
                x, y = p.x, p.y
            except (ValueError, RuntimeError, osm.InvalidLocationError, sh.errors.GEOSException):
                continue
        code, commune = geo.lookup(x, y)
        if not code:
            continue
        keys = "name name:fr name:ar name:en addr:street addr:city phone website contact:phone contact:website operator tourism office shop access fee toilets shower tents caravan caravans motorhome drinking_water electricity capacity camp_site check_date disused abandoned".split()
        rows.append(
            dict(
                id=f"osm-{obj[0]}{num}",
                source=f"https://www.openstreetmap.org/{obj}/{num}",
                kind=kind,
                latitude=round(y, 7),
                longitude=round(x, 7),
                wilaya_code=code,
                commune=commune[1],
                tags={k: t[k] for k in keys if k in t},
            )
        )
    save(RAW / "map_features.json", dict(timestamp=stamp, rows=rows))
    print(len(rows), "map features")


if __name__ == "__main__":
    extract()
