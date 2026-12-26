"""Collect named lodging features, leaving institutional filters to the screening step."""

import shapely as sh

from algeria_tourism.collectors.sources import OSM, fetch

from .common import RAW, geography, save

TYPES = {
    "hotel",
    "hostel",
    "motel",
    "guest_house",
    "apartment",
    "chalet",
    "resort",
    "camp_site",
    "caravan_site",
    "alpine_hut",
    "holiday_village",
    "camp_pitch",
    "aparthotel",
    "bungalow",
    "gite",
}
FIELDS = {
    "name",
    "name:ar",
    "name:fr",
    "name:en",
    "alt_name",
    "brand",
    "operator",
    "tourism",
    "amenity",
    "leisure",
    "building",
    "access",
    "private",
    "rooms",
    "beds",
    "capacity",
    "stars",
    "stars:system",
    "phone",
    "contact:phone",
    "website",
    "contact:website",
    "internet_access",
    "internet_access:fee",
    "air_conditioning",
    "wheelchair",
    "parking",
    "swimming_pool",
    "pool",
    "restaurant",
    "breakfast",
    "family_friendly",
    "kids",
    "children",
    "playground",
    "smoking",
    "addr:street",
    "addr:housenumber",
    "addr:city",
    "addr:postcode",
    "addr:full",
    "wikidata",
    "wikipedia",
    "image",
    "wikimedia_commons",
    "check_date",
    "start_date",
    "opening_hours",
    "hotel",
    "fee",
    "reservation",
    "group_only",
    "military",
    "social_facility",
    "description",
    "description:fr",
    "description:en",
    "description:ar",
    "student",
    "gender",
    "male",
    "female",
    "operator:type",
    "construction",
    "disused",
    "abandoned",
    "demolished",
    "historic",
    "ruined",
    "opening_date",
}


def extract():
    import osmium as osm

    geo, _ = geography()
    pbf = fetch("algeria.osm.pbf", OSM)
    reader = (
        osm.FileProcessor(str(pbf))
        .with_locations("sparse_mem_array")
        .with_areas()
        .with_filter(osm.filter.KeyFilter("tourism", "building", "leisure", "amenity"))
    )
    wkb = osm.geom.WKBFactory()
    rows = []
    for f in reader:
        if f.is_relation() or (f.is_area() and f.from_way()):
            continue
        t = f.tags
        if not (
            t.get("tourism") in TYPES
            or t.get("building") == "hotel"
            or t.get("leisure") == "resort"
            or t.get("amenity") in ("hotel", "guest_house", "hostel")
        ):
            continue
        tags = {k: v for k, v in t if k in FIELDS}
        if not any(tags.get(k) for k in ("name", "name:ar", "name:fr", "name:en")):
            continue
        try:
            if f.is_node():
                kind, ref, x, y = "node", f.id, f.location.lon, f.location.lat
            else:
                if f.is_area():
                    kind, ref = "relation", f.orig_id()
                    g = sh.from_wkb(wkb.create_multipolygon(f))
                else:
                    kind, ref = "way", f.id
                    g = sh.from_wkb(wkb.create_linestring(f))
                    if g.is_ring:
                        g = sh.Polygon(g)
                p = g.representative_point()
                x, y = p.x, p.y
            code, commune = geo.lookup(x, y)
        except (osm.InvalidLocationError, RuntimeError, ValueError, sh.errors.GEOSException):
            continue
        if code:
            rows.append(
                {
                    "id": f"osm-{kind[0]}{ref}",
                    "url": f"https://www.openstreetmap.org/{kind}/{ref}",
                    "latitude": round(y, 7),
                    "longitude": round(x, 7),
                    "wilaya_code": code,
                    "commune": commune[1],
                    "commune_ar": commune[2],
                    "tags": tags,
                }
            )
    save(RAW / "osm.json", rows)
    print(len(rows), "mapped lodging leads")


if __name__ == "__main__":
    extract()
