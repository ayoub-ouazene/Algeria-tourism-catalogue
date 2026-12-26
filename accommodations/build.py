"""Create a nationwide directory and separate review, evidence and planning views."""

import json
import os
import re
import sqlite3
from collections import Counter
from statistics import mean

from tourist_places.build import write_csv
from tourist_places.catalog import NEW

from .common import OUT, RAW, REPORT, geography, save
from .merge import screened

LABELS = {
    "hotel": ("Hotel", "Hôtel", "فندق"),
    "aparthotel": ("Serviced residence", "Résidence hôtelière", "إقامة فندقية"),
    "resort": ("Tourist resort", "Complexe touristique", "مركب سياحي"),
    "hostel": ("Hostel or inn", "Auberge", "نزل"),
    "youth_hostel": ("Youth hostel", "Auberge de jeunesse", "بيت الشباب"),
    "motel": ("Motel", "Motel", "نزل على الطريق"),
    "guesthouse": ("Guesthouse or gîte", "Maison d’hôtes ou gîte", "دار ضيافة"),
}
SOURCES = (
    "public_operator_portfolio",
    "operator_listing",
    "hostel_federation",
    "booking_listing",
    "business_directory",
    "map_only",
)
CREDIT = "© OpenStreetMap contributors (ODbL 1.0). See accommodations/README.md for directory and image credits."


def render(group, evidence, geo, stamp, pictures):
    first = group[0]

    def field(k):
        return next((x[k] for x in group if x.get(k) is not None), None)

    pin = next((x for x in group if x.get("latitude") is not None), first)
    code = first["wilaya_code"]
    fr, ar, _ = geo.wilayas[code]
    kind = first["category"]
    title = re.sub(
        r'^Auberge de jeunes "(auberge de jeunes .+)"$', r"\1", first["name"], flags=re.IGNORECASE
    )
    location = pin.get("commune") or first.get("commune")
    where = ", ".join(dict.fromkeys(n for n in [location, fr] if n))
    arabic = "، ".join(dict.fromkeys(n for n in [pin.get("commune_ar"), ar] if n))
    en_type, fr_type, ar_type = LABELS[kind]
    labels = field("names") or {"ar": None, "fr": None, "en": None}
    policy = first.get("children", "unknown")
    if len({x["children"] for x in group if x.get("children") and x["children"] != "unknown"}) > 1:
        policy = "conflicting"
    interest = (
        ["individual_travelers", "groups"]
        if kind in ("hostel", "youth_hostel")
        else ["individual_travelers"]
    )
    if policy == "all_ages":
        interest += ["families", "young_children"]
    if policy == "age_restriction":
        interest += ["families_check_age"]
    links = []
    for x in group:
        links.append(
            {
                "provider": x["provider"],
                "url": x["url"],
                "name": x["name"],
                "source_id": x["id"],
                "retrieved": x.get("date") or (stamp[:10] if x["provider"] == "osm" else None),
            }
        )
        if x.get("htt"):
            links.append(x["htt"])
    rated = max((x for x in group if x.get("score")), key=lambda x: x["reviews"], default={})
    stars = next(
        (
            x
            for source in ("accor", "trip", "osm")
            for x in group
            if x["provider"] == source and x.get("listed_stars")
        ),
        {},
    )
    picture = next((pictures[x["id"]] for x in group if x["id"] in pictures), None)
    local_img = picture["path"] if picture else None
    image_url = picture["url"] if picture else field("image_url")
    detail = bool(pin.get("latitude"))
    listing = next((x for x in group if x["provider"] == "trip"), {})
    facilities = listing.get("listed_amenities") or []
    facts = []
    if facilities:
        facts.append("The listing mentions " + ", ".join(facilities) + ".")
    if policy == "all_ages":
        facts.append("The listed child policy welcomes children of all ages.")
    elif policy == "age_restriction" and first.get("minimum_child_age"):
        facts.append(f"The listed minimum age for children is {first['minimum_child_age']}.")
    if field("check_in") and field("check_out"):
        facts.append(
            f"Check-in starts at {field('check_in')} and checkout is by {field('check_out')}."
        )
    if field("beds"):
        facts.append(f"The reported capacity is {field('beds')} beds.")
    summary = " ".join([f"{title} — {en_type.lower()} in {where}, Algeria.", *facts])
    return {
        "id": first["id"],
        "name": title,
        "names": labels,
        "category": kind,
        "category_labels": {"en": en_type, "fr": fr_type, "ar": ar_type},
        "description": {
            "en": summary,
            "fr": f"{title} — {fr_type.lower()} à {where}, Algérie.",
            "ar": f"{labels['ar'] or title} — {ar_type} في {arabic}، الجزائر.",
        },
        "description_basis": "category_location_with_listing_facts_en"
        if facts
        else "category_location",
        "wilaya_code": code,
        "legacy_wilaya_code": NEW.get(code, code),
        "wilaya": fr,
        "wilaya_ar": ar,
        "commune": location,
        "commune_ar": pin.get("commune_ar"),
        "latitude": pin.get("latitude"),
        "longitude": pin.get("longitude"),
        "location_basis": "point_in_polygon" if detail else "directory_locality",
        "coordinate_source": pin["url"] if detail else None,
        "address": field("address"),
        "phone": field("phone"),
        "website": next((x["url"] for x in group if x["provider"] == "accor"), field("website")),
        "rooms": field("rooms"),
        "beds": field("beds"),
        "mapped_amenities": field("amenities") or {},
        "listed_amenities": facilities,
        "starting_price_usd": listing.get("starting_price_usd"),
        "listing_snapshot_date": listing.get("date"),
        "minimum_child_age": first.get("minimum_child_age")
        if policy == "age_restriction"
        else None,
        "booking_url": next((x["url"] for x in group if x["provider"] == "trip"), None),
        "check_in": field("check_in"),
        "check_out": field("check_out"),
        "child_policy": policy,
        "child_policy_source": first["url"] if policy != "unknown" else None,
        "audience_inferred": interest,
        "check_hostel_eligibility": kind == "youth_hostel",
        "evidence": evidence,
        "provider_count": len({q["provider"] for q in links}),
        "status": "candidate" if evidence in ("map_only", "business_directory") else "listed",
        "license_status": "unverified",
        "license_number": None,
        "confirm_before_booking": True,
        "listed_stars": stars.get("listed_stars"),
        "stars_source": stars.get("url"),
        "visitor_rating_10": rated.get("score"),
        "review_count": rated.get("reviews"),
        "rating_provider": rated.get("provider"),
        "rating_source": rated.get("url"),
        "rating_retrieved": rated.get("date"),
        "image_url": image_url,
        "image_path": local_img,
        "image_source": picture["source"] if picture else (first["url"] if image_url else None),
        "image_rights": picture["license"]
        if picture
        else ("external_link_only" if image_url else None),
        "sources": links,
    }


def estimate(row, known):
    # A property contributes once, even if several directories list it.
    overall = mean(x["visitor_rating_10"] for x in known)

    def family(x):
        return "hostel" if x["category"] in ("hostel", "youth_hostel") else x["category"]

    peers = [x for x in known if family(x) == family(row)]
    local = [x for x in peers if x["wilaya_code"] == row["wilaya_code"]]
    other = [x for x in peers if x not in local]
    prior = (sum(x["visitor_rating_10"] for x in other) + 8 * overall) / (len(other) + 8)
    score = (sum(x["visitor_rating_10"] for x in local) + 6 * prior) / (len(local) + 6)
    return round(score, 1), {
        "group": family(row),
        "peer_count": len(peers),
        "local_peer_count": len(local),
        "baseline_count": len(known),
        "confidence": "moderate"
        if len(local) >= 8 and row["category"] != "youth_hostel"
        else "low",
    }


def scores(rows):
    known = [r for r in rows if r["visitor_rating_10"] is not None]
    if not known:
        raise ValueError("No observed reviews available for comparison")
    errors = []
    for r in rows:
        r["rating_10"] = r["visitor_rating_10"]
        r["estimate_basis"] = None
        if r["rating_10"] is None:
            r["rating_kind"] = "estimated"
            r["rating_10"], r["estimate_basis"] = estimate(r, known)
        else:
            r["rating_kind"] = "observed"
            predicted, _ = estimate(r, [v for v in known if v["id"] != r["id"]])
            errors.append(abs(predicted - r["rating_10"]))
        r["shortlist"] = bool(
            r["status"] == "listed"
            and r["latitude"] is not None
            and (r["review_count"] or 0) >= 10
            and r["visitor_rating_10"] >= 7
        )
    return {
        "observed": len(known),
        "estimated": len(rows) - len(known),
        "observed_by_type": Counter(r["category"] for r in known),
        "observed_wilayas": len({r["wilaya_code"] for r in known}),
        "leave_one_out_mae": round(mean(errors), 3),
    }


def export(rows, geo):
    save(OUT / "algeria_accommodations.json", rows)
    for key, subset in {
        "shortlist": [r for r in rows if r["shortlist"]],
        "operator_listed": [r for r in rows if r["evidence"] in SOURCES[:2]],
        "listed": [r for r in rows if r["status"] == "listed"],
        "families": [r for r in rows if r["shortlist"] and r["child_policy"] == "all_ages"],
        "youth_hostels": [r for r in rows if r["category"] == "youth_hostel"],
    }.items():
        save(OUT / (key + ".json"), subset)
    fields = [
        "id",
        "name",
        "category",
        "wilaya_code",
        "wilaya",
        "wilaya_ar",
        "legacy_wilaya_code",
        "commune",
        "commune_ar",
        "latitude",
        "longitude",
        "location_basis",
        "address",
        "phone",
        "website",
        "booking_url",
        "status",
        "evidence",
        "license_status",
        "license_number",
        "confirm_before_booking",
        "listed_stars",
        "stars_source",
        "rating_10",
        "rating_kind",
        "visitor_rating_10",
        "review_count",
        "rating_provider",
        "rating_source",
        "rating_retrieved",
        "estimate_basis",
        "shortlist",
        "child_policy",
        "minimum_child_age",
        "child_policy_source",
        "audience_inferred",
        "check_hostel_eligibility",
        "check_in",
        "check_out",
        "beds",
        "rooms",
        "mapped_amenities",
        "listed_amenities",
        "starting_price_usd",
        "listing_snapshot_date",
        "description_basis",
        "coordinate_source",
        "provider_count",
        "image_url",
        "image_path",
        "image_rights",
        "image_source",
    ]
    write_csv(
        OUT / "algeria_accommodations.csv",
        fields
        + [
            "name_ar",
            "name_fr",
            "name_en",
            "description_ar",
            "description_fr",
            "description_en",
            "sources",
        ],
        (
            [r[k] for k in fields]
            + [r[k][lang] for k in ("names", "description") for lang in ("ar", "fr", "en")]
            + [r["sources"]]
            for r in rows
        ),
    )
    save(
        OUT / "algeria_accommodations.geojson",
        {
            "type": "FeatureCollection",
            "attribution": CREDIT,
            "features": [
                {
                    "type": "Feature",
                    "id": r["id"],
                    "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]},
                    "properties": {
                        k: v for k, v in r.items() if k not in ("longitude", "latitude")
                    },
                }
                for r in rows
                if r["latitude"] is not None
            ],
        },
    )
    temp = OUT / "building.sqlite"
    db = sqlite3.connect(temp)
    try:
        with db:
            db.executescript("""DROP TABLE IF EXISTS stays;
            CREATE TABLE stays(id TEXT PRIMARY KEY, name TEXT, category TEXT, wilaya_code TEXT, wilaya TEXT,
            commune TEXT, latitude REAL, longitude REAL, evidence TEXT, status TEXT, license_status TEXT,
            rating_10 REAL CHECK (rating_10 BETWEEN 0 AND 10), rating_kind TEXT, visitor_rating_10 REAL,
            review_count INTEGER, child_policy TEXT, shortlist INTEGER, record_json TEXT);
            CREATE INDEX by_wilaya ON stays(wilaya_code,category,status);""")
            cols = [c[1] for c in db.execute("pragma table_info(stays)")][:-1]
            db.executemany(
                "INSERT INTO stays VALUES (" + ",".join(["?"] * (len(cols) + 1)) + ")",
                ([r[k] for k in cols] + [json.dumps(r, ensure_ascii=False)] for r in rows),
            )
    finally:
        db.close()
    os.replace(temp, OUT / "algeria_accommodations.sqlite")
    counts = []
    for code, (fr, ar, _) in sorted(geo.wilayas.items()):
        local = [x for x in rows if x["wilaya_code"] == code]
        save(OUT / "by_wilaya" / (code + ".json"), local)
        counts.append(
            [
                code,
                fr,
                ar,
                len(local),
                sum(x["category"] == "hotel" for x in local),
                sum(x["category"] == "youth_hostel" for x in local),
                sum(x["status"] == "listed" for x in local),
                sum(x["status"] == "candidate" for x in local),
                sum(x["latitude"] is not None for x in local),
                sum(x["rating_kind"] == "observed" for x in local),
                sum(x["shortlist"] for x in local),
                sum(x["child_policy"] == "all_ages" for x in local),
            ]
        )
    write_csv(
        OUT / "coverage.csv",
        [
            "wilaya_code",
            "wilaya",
            "wilaya_ar",
            "total",
            "hotels",
            "youth_hostels",
            "listed",
            "candidates",
            "mapped",
            "observed",
            "shortlist",
            "all_ages",
        ],
        counts,
    )


def build(refresh=False):
    geo, stamp = geography()
    if not (RAW / "osm.json").exists():
        from .osm import extract

        extract()
    if refresh or not all(
        (RAW / f).exists()
        for f in ("details.json", "operators.json", "federation.json", "guest_directory.json")
    ):
        from .collect import collect

        collect()
        refresh = True
    pictures = (
        json.loads((OUT / "images.json").read_bytes()) if (OUT / "images.json").exists() else {}
    )
    review = []
    rows = [render(g, e, geo, stamp, pictures) for g, e in screened(geo, review, refresh)]
    rows.sort(
        key=lambda r: (
            r["wilaya_code"],
            r["status"] == "candidate",
            r["category"],
            r["name"].casefold(),
            r["id"],
        )
    )
    if len(rows) != len({r["id"] for r in rows}):
        raise ValueError("Duplicate IDs")
    report = scores(rows)
    report.update(
        total=len(rows),
        osm_timestamp=stamp,
        by_category=Counter(x["category"] for x in rows),
        evidence=Counter(x["evidence"] for x in rows),
        with_coordinates=sum(x["latitude"] is not None for x in rows),
        with_images=sum(bool(x["image_url"]) for x in rows),
        downloaded_photos=sum(bool(x["image_path"]) for x in rows),
        by_child_policy=Counter(x["child_policy"] for x in rows),
        shortlist=sum(x["shortlist"] for x in rows),
        no_records=sorted(set(geo.wilayas) - {x["wilaya_code"] for x in rows}),
        no_listed=sorted(
            set(geo.wilayas) - {x["wilaya_code"] for x in rows if x["status"] == "listed"}
        ),
        review_counts=Counter(x["error"] for x in review),
    )
    save(REPORT / "review.json", review)
    save(REPORT / "summary.json", report)
    export(rows, geo)
    print(json.dumps(report, indent=2))
