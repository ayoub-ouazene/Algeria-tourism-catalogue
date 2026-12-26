"""Reject institutional housing, private rentals and uncertain map matches."""

import csv
import math
import re
from difflib import SequenceMatcher

from algeria_tourism.categories import norm

from .collect import HTT
from .common import RAW, ROOT, save
from .listings import hostels, operators, read, secondary, trip

BLOCK = re.compile(
    r"\b(univers\w*|etudiant\w*|student\w*|campus|ecole|ecoliers|internat|college|lycee|enseignant\w*|"
    r"caserne|militaire\w*|military|army|police|gendarmerie|ministere|personnel|travailleurs?|"
    r"sonatra\w*|sonelgaz|enafor|hospital|hopital|clinique|maternite|mairie|hotel de ville|"
    r"logements?|housing|chantier|domicile|dortoir\w*|dormitory|maison de jeunes|foyer|"
    r"privee?|private|base de vie|base vie|centre de repos|colonie|salle des fetes|"
    r"abandon\w*|ferme definitivement|construction|fermeture|closed|opening soon|ancien hotel)\b|"
    r"جامع[ية]|طلبة|طلاب|طالبة|كلية|مدرسة|ثانوية|عسكري|الجيش|شرطة|للموظفين|العمال|"
    r"منزل|مسكن|سكن|مبيت|مرقد|مغلق|دار الشباب|قاعدة الحياة|سوناطراك|حي سكني"
)
RENTAL = re.compile(
    r"\b(appartements?|apartments?|appart|studio|villa|vacation home|building|"
    r"immobiliere|pieces?|chambres? spacieu\w*|f[1-9]|house oran|dream home|"
    r"location|cozy|luxueux|airbnb|air bnb)\b|شقة|كراء"
)
LODGING = re.compile(
    r"\b(hotels?|motels?|resort|gite|maison d hotes?|auberge|palace|"
    r"guest house|hostel|complexe touristique|residence touristique)\b|فندق|نزل"
)
GENERIC = {
    "hotel",
    "hotel hotel",
    "hostel",
    "motel",
    "residence",
    "auberge",
    "auberge de jeunesse",
    "hotel restaurant",
    "restaurant",
    "dar",
    "guest house",
    "camping",
    "فندق",
    "نزل",
    "بيت الشباب",
    "maison d hotes",
    "palace",
    "hotel de passage",
}
REVIEW_TRIP = {
    "ain benian",
    "royal bajaaa",
    "spa shifabe",
    "mirage house oran",
    "mirage house 2 oran",
    "la residence location daoud",
    "riadh",
    "calypso",
    "raya 2 tichy plage",
    "magistic xi appart",
}


def prohibited(name):
    text = norm(name)
    if not text or text in GENERIC or text.isdigit():
        return "generic"
    if BLOCK.search(text):
        return "institutional_private_or_inactive"
    if RENTAL.search(text) and not re.search(
        r"\b(appart hotel|hotel appart|apartment hotel)\b", text
    ):
        return "private_rental_risk"
    return None


def category(name):
    text = norm(name)
    for pattern, key in [
        (r"aparthotel|appart hotel|residence|hotel appart", "aparthotel"),
        (r"resort|complexe|centre touristique|village de vacances", "resort"),
        (r"hostel|auberge", "hostel"),
        (r"motel", "motel"),
        (r"gite|maison d hote|guest house|^dar (agham|lala)", "guesthouse"),
    ]:
        if re.search(pattern, text):
            return key
    return "hotel"


def key(name):
    text = norm(name).replace("ha tel", "hotel")
    return " ".join(
        w
        for w in text.split()
        if w
        not in {
            "hotel",
            "hotels",
            "resort",
            "spa",
            "motel",
            "complexe",
            "touristique",
            "el",
            "al",
            "le",
            "la",
            "les",
            "d",
            "de",
            "des",
            "du",
            "et",
            "by",
            "managed",
            "collection",
            "accor",
            "فندق",
            "نزل",
        }
    )


def names(row):
    return {key(x) for x in (row["name"], *row.get("names", {}).values()) if x and key(x)}


def distance(a, b):
    if a.get("latitude") is None or b.get("latitude") is None:
        return None
    return (
        math.hypot(
            (a["longitude"] - b["longitude"]) * math.cos(math.radians(a["latitude"])),
            a["latitude"] - b["latitude"],
        )
        * 111195
    )


def similarity(a, b):
    if (a["category"] == "youth_hostel") != (b["category"] == "youth_hostel"):
        return 0
    d = distance(a, b)
    if d is not None and d > 1600:
        return 0
    if d is None and norm(a.get("commune") or "") != norm(b.get("commune") or ""):
        return 0
    best = 0
    for x in names(a):
        for y in names(b):
            if x == y and len(x) >= 3:
                best = 1
            if min(len(x), len(y)) < 4:
                continue
            if (
                d is not None
                and d < 300
                and (x.startswith(y + " ") or y.startswith(x + " "))
                and not re.search(r"\b\d+\b", x + " " + y)
            ):
                best = max(best, 0.92)
            score = SequenceMatcher(None, x, y).ratio()
            if score >= 0.92 or (score >= 0.81 and d is not None and d < 180):
                best = max(best, score)
    return best


def locate(row, geo):
    code, info = geo.lookup(row["longitude"], row["latitude"])
    if not code:
        return "outside_country_or_ambiguous"
    if row.get("source_code") and row["source_code"] != code:
        return "wilaya_conflict"
    row.update(wilaya_code=code, commune=info[1], commune_ar=info[2])


def osm_leads(geo, review):
    with (ROOT / "config/htt.csv").open(encoding="utf8") as f:
        official = {"osm-" + r["osm_ref"]: r for r in csv.DictReader(f)}
    for place in read("osm.json"):
        t = place["tags"]
        labels = {k: t.get("name:" + k) for k in ("ar", "fr", "en")}
        name = labels["fr"] or labels["en"] or t.get("name") or labels["ar"]
        htt = official.get(place["id"])
        reason = prohibited(name)
        if BLOCK.search(
            norm(
                " ".join(
                    v
                    for k, v in t.items()
                    if k.startswith(("name", "operator", "description", "alt_name"))
                )
            )
        ):
            reason = "institutional_private_or_inactive"
        if (
            t.get("access") in ("private", "no", "military")
            or t.get("building")
            in ("dormitory", "apartments", "school", "residential", "university")
            or any(
                t.get(k) not in (None, "no")
                for k in (
                    "military",
                    "construction",
                    "disused",
                    "abandoned",
                    "demolished",
                    "student",
                    "private",
                )
            )
        ):
            reason = "restricted_or_inactive"
        if htt and htt["wilaya_code"] != place["wilaya_code"]:
            reason = "HTT_location_changed"
        if not htt and (
            t.get("tourism")
            not in ("hotel", "motel", "guest_house", "resort", "hostel", "aparthotel", "chalet")
            or (t.get("tourism") not in ("hotel", "motel") and not LODGING.search(norm(name)))
            or re.search(r"jeuness|de jeunes|بيت الشباب|youth", norm(str(labels) + " " + name))
        ):
            reason = reason or "no_clear_visitor_business"
        if reason:
            review.append({"id": place["id"], "name": name, "url": place["url"], "error": reason})
            continue
        url = t.get("website") or t.get("contact:website") or ""
        phone = t.get("phone") or t.get("contact:phone")
        kind = category(htt["name"] if htt else name)
        if not htt and kind == "hotel":
            kind = {
                "guest_house": "guesthouse",
                "motel": "motel",
                "hostel": "hostel",
                "resort": "resort",
            }.get(t.get("tourism"), kind)
        entry = {k: v for k, v in place.items() if k != "tags"}
        entry.update(
            provider="osm",
            name=name,
            category=kind,
            names=labels,
            phone=phone,
            website=url if url.startswith(("https://", "http://")) else None,
            address=t.get("addr:full") or t.get("addr:street"),
            amenities={
                k: t[k]
                for k in (
                    "internet_access",
                    "wheelchair",
                    "air_conditioning",
                    "smoking",
                    "parking",
                    "restaurant",
                )
                if k in t
            },
            rooms=t.get("rooms"),
            listed_stars=int(t["stars"]) if t.get("stars") in ("1", "2", "3", "4", "5") else None,
            explicit=bool(LODGING.search(norm(name)) or LODGING.search(norm(t.get("name", "")))),
        )
        if htt:
            entry["htt"] = {
                "provider": "htt",
                "name": htt["name"],
                "url": HTT + "#page=" + htt["source_page"],
            }
        yield entry


def data_sources(geo, review, refresh=False):
    # Cache the extracted facts separately so offline catalogue builds skip HTML parsing.
    for label, fn in [("operators", operators), ("hostels", hostels), ("secondary", secondary)]:
        if refresh or not (RAW / (label + "_facts.json")).exists():
            save(RAW / (label + "_facts.json"), list(fn()))
    records = trip() + read("operators_facts.json") + read("hostels_facts.json")
    for row in records:
        if row.get("error"):
            review.append(row)
            continue
        reason = prohibited(row["name"]) or locate(row, geo)
        if row["provider"] == "trip" and norm(row["name"]) in REVIEW_TRIP:
            reason = "uncertain_business"
        if reason:
            review.append(
                {"id": row["id"], "name": row["name"], "url": row["url"], "error": reason}
            )
            continue
        row["category"] = "youth_hostel" if row["provider"] == "afyech" else category(row["name"])
        yield row
    codes = {norm(v[0]): k for k, v in geo.wilayas.items()}
    codes.update({"el meghaier": "57", "ain oussera": "65", "el meniaa": "58", "el taref": "36"})
    for item in read("secondary_facts.json"):
        name = item["name"].split(" · ")[0]
        parts = item["locality"].split(" · ")
        code = codes.get(norm(parts[-1]))
        if (
            not code
            or prohibited(name)
            or not LODGING.search(norm(name))
            or re.search("jeun|youth", norm(name))
        ):
            review.append(
                {"url": item["url"], "name": name, "error": "uncertain_locality_or_business"}
            )
            continue
        yield dict(
            item,
            id="win-" + item["url"].rstrip("/").split("/")[-1],
            name=name,
            category=category(name),
            wilaya_code=code,
            commune=parts[0],
            latitude=None,
            longitude=None,
        )
