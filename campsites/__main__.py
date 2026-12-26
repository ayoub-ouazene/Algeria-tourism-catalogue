"""Keep curated visitor camps distinct from map-only leads and wild camping spots."""

from shared.common import geography
from shared.exports import location, mapped, publish

# Review both the identifier and the label before reusing a feature on a later extract.
REVIEWED = {
    "n3272764274": "Camping Sabaihi",
    "n4200405781": "Camping Bleu Marine",
    "n4977947222": "Camping Moscarda",
    "n5174823924": "Camping Safsaf",
    "n5735763047": "Camping Madrid",
    "n5757222778": "Camping familial Étoile de mer",
    "w318780941": "Camping municipal",
    "w320657148": "Camps des Toiles Aokas",
    "w521448251": "Camping ZAIDI Mohamed",
    "w662844430": "Camp touristique d'Al-Hadar",
    "w695686264": "Camping Sabrinal Tour",
    "w1205050535": "Camping Pacha",
    "n4582335191": "Le jardin des sables",
}
# Facts checked against public operator pages or editorial listings. Never infer coordinates.
CAMPS = [
    (
        "wafi-bivouac",
        "Wafi Bivouac",
        "49",
        "Ksar de Lichta",
        "operator_listing",
        "furnished_tents",
        "https://www.waficompany.com/wafi-bivouac/",
    ),
    (
        "petit-vichy",
        "Camping Petit Vichy",
        "42",
        "Sidi Ghilès",
        "editorial_listing",
        "family_tent_rental",
        "https://kherdja.com/listing/petit-vichy-un-camping-familial-niche-dans-une-baie-naturelle-a-tipaza/",
    ),
    (
        "smahi",
        "Camping SMAHI",
        "47",
        "Sebseb",
        "operator_listing",
        "camping_facility",
        "https://www.camping-smahi.dz/contact.html",
    ),
]


def build():
    geo, _ = geography()
    features, stamp = mapped("camp")
    rows = []
    for key, name, code, locality, evidence, kind, url in CAMPS:
        rows.append(
            dict(
                id="camp-" + key,
                name=name,
                **location(geo, code),
                locality=locality,
                category=kind,
                evidence=evidence,
                license_status="unverified",
                confirm_before_stay=True,
                source_url=url,
                latitude=None,
                longitude=None,
                coordinate_source=None,
                map_date=None,
            )
        )
    for feature in features:
        key = feature["id"].removeprefix("osm-")
        t = feature["tags"]
        name = t.get("name:fr") or t.get("name")
        if key not in REVIEWED or REVIEWED[key] != name:
            continue
        if (
            t.get("access") in ("private", "no")
            or t.get("abandoned") == "yes"
            or t.get("disused") == "yes"
        ):
            continue
        url = feature["source"]
        r = dict(
            id=feature["id"],
            name=name,
            **location(geo, feature["wilaya_code"]),
            locality=feature["commune"],
            category="camp_site",
            evidence="map_candidate",
            license_status="unverified",
            confirm_before_stay=True,
            source_url=url,
            latitude=feature["latitude"],
            longitude=feature["longitude"],
            coordinate_source=url,
            map_date=stamp[:10],
        )
        if key == "n4582335191":
            r.update(
                category="desert_camp_base",
                evidence="operator_and_map",
                source_url="https://www.lejardindessables.net/hebergement-dianet-sahara/",
            )
        rows.append(r)
    publish(__file__, rows, geo)


if __name__ == "__main__":
    build()
