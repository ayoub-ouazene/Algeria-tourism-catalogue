"""Consolidate records without copying contact or policy fields from nearby namesakes."""

import json
from collections import defaultdict

from .collect import HTT
from .common import ROOT
from .screen import data_sources, osm_leads, similarity


# Reviewed equivalences are by source ID, not global substitutions of name text.
def merge(geo, review, refresh=False):
    links = json.loads((ROOT / "config/matches.json").read_bytes())
    groups = defaultdict(list)
    observations = list(data_sources(geo, review, refresh))
    mapped = list(osm_leads(geo, review))
    mapped.sort(
        key=lambda x: (not bool(x.get("htt")), not bool(x["phone"] or x["website"]), x["id"])
    )
    for row in observations + mapped:
        uid = row["id"]
        if uid in links["exclude"]:
            review.append(
                {"id": uid, "name": row["name"], "error": links["exclude"][uid], "url": row["url"]}
            )
            continue
        code = row["wilaya_code"]
        options = groups[code]
        match = None
        if uid in links["same_as"]:
            match = next(
                (g for g in options if links["same_as"][uid] in {r["id"] for r in g}), None
            )
            if not match:
                review.append(
                    {
                        "id": uid,
                        "name": row["name"],
                        "url": row["url"],
                        "error": "manual_target_missing",
                    }
                )
                continue
        elif row["provider"] != "afyech":
            found = []
            for group in options:
                base = group[0]
                if base["provider"] == "afyech":
                    continue
                score = similarity(base, row)
                if score:
                    found.append((score, group))
            found.sort(key=lambda x: -x[0])
            if found and (len(found) == 1 or found[0][0] > found[1][0]):
                match = found[0][1]
        if match:
            match.append(row)
        else:
            options.append([row])
    return [g for options in groups.values() for g in options]


def screened(geo, review, refresh=False):
    for group in merge(geo, review, refresh):
        base = group[0]
        for source in group:
            if source["id"] in ("trip-17508318", "trip-119760356"):
                source["htt"] = {
                    "provider": "htt",
                    "name": "Hôtel Mazafran"
                    if source["id"] == "trip-17508318"
                    else "Centre Touristique Zéralda",
                    "url": HTT + "#page=13",
                }
        providers = {r["provider"] for r in group}
        if any(r.get("htt") for r in group):
            providers.add("htt")
        if providers == {"osm"}:
            tags = base["explicit"] and (
                base.get("phone") or base.get("website") or base.get("listed_stars")
            )
            # Keep these three named, uncorroborated hotels as leads only.
            if not tags and not (
                base["explicit"]
                and base["category"] == "hotel"
                and base["id"] in ("osm-n5646955622", "osm-w309808152", "osm-n4553397989")
            ):
                review.append(
                    {
                        "id": base["id"],
                        "name": base["name"],
                        "url": base["url"],
                        "error": "insufficient_independent_support",
                    }
                )
                continue
        evidence = next(
            k for k in ("htt", "accor", "afyech", "trip", "winnekri", "osm") if k in providers
        )
        protection = {
            "htt": "public_operator_portfolio",
            "accor": "operator_listing",
            "afyech": "hostel_federation",
            "trip": "booking_listing",
            "winnekri": "business_directory",
            "osm": "map_only",
        }[evidence]
        yield group, protection
