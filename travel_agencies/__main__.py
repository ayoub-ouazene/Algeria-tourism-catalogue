"""Conservative travel directory and operator branch import."""

import json
import re
from collections import defaultdict
from hashlib import sha256
from urllib.parse import urljoin

from shared.common import geography
from shared.download import page
from shared.exports import location, mapped, publish
from tourist_places.categories import norm

from .collect import BASE, pages

OFFICE = "https://www.onat.dz/Agencies"
TLEMCEN = "https://www.dta-tlemcen.dz/catalogue_detail.php?id=104&lg=fr&r=agences_de_tourisme_et_de_voyage"
BRANCHES = """Adrar;Annaba;Arzew;Batna;Bechar;Bejaia;Benboulaid;Biskra;Blida 1;Blida 2;Constantine;Constantine 2;Didouche mourad;Djanet;el oued;Ghardaia;Khelifa Boukhlfa;khenchela;mostaganem;Oran 1;Oran 2;Raidh El fath;Relizane;Saida;Sidi Belabbas;Skikda;Soukahras;tamanrasset;Tiaret;Timimoune;Tipasa;Tissemsilt;Tizi Ouzou;Tlemcen"""
CODES = "01 23 31 05 08 06 16 07 09 09 25 25 16 56 39 47 16 40 27 31 31 16 48 20 22 21 41 11 14 49 42 38 15 13"
BY_NAME = {
    norm("Agence " + k): code for k, code in zip(BRANCHES.split(";"), CODES.split(), strict=True)
}


def row(geo, code, key, name, url, evidence):
    return dict(
        id=key,
        name=name,
        **location(geo, code),
        evidence=evidence,
        license_status="unverified",
        source_url=url,
        address_as_listed=None,
        business_phone=None,
        business_email=None,
        directions_url=None,
        tourism_directorate_url=None,
        services=[],
        directory_badge=None,
        visitor_rating_10=None,
        review_count=None,
        rating_provider=None,
        latitude=None,
        longitude=None,
        commune=None,
        coordinate_source=None,
    )


def branches(geo):
    s = page("onat", OFFICE)
    js = max((i.text for i in s.select("script")), key=len).replace('\\"', '"')
    idx = js.index('"agencies":[{"id":') + len('"agencies":')
    for entry in json.JSONDecoder().raw_decode(js[idx:])[0]:
        name = " ".join(entry["name"].split())
        code = BY_NAME[norm(name)]
        r = row(geo, code, "onat-" + str(entry["id"]), "ONAT " + name, OFFICE, "operator_branch")
        r.update(
            address_as_listed=entry["location"],
            business_phone=entry.get("phoneNumber"),
            business_email=entry.get("email"),
            directions_url=entry.get("directions"),
        )
        yield r


def business_name(name):
    return re.sub(r"^agence de voya(?:g)?es? ", "", norm(name))


def provincial_listings(geo):
    entries = {}
    for a in page("tlemcen", TLEMCEN).select('a[href*="r=agence_de_voy"]'):
        name = " ".join(a.get_text(" ", strip=True).split())
        url = urljoin(TLEMCEN, a["href"])
        key = "dta-13-" + re.search(r"id=(\d+)", url)[1]
        entry = row(geo, "13", key, name, url, "tourism_directorate")
        entry["tourism_directorate_url"] = url
        entries.setdefault(business_name(name), entry)
    if not entries:
        raise ValueError("Empty Tlemcen directory")
    return entries


def relevant(name, labels):
    text = norm(name)
    if re.search(
        r"\bonat\b|restaurant|hotel|transport|assainissement|universit|immobili|location de voiture|cyber|air algerie|banque|gare routiere|assurance|poste algerie|rent a car|agence de location|البريد|النقل|محطة|التأمين|العقارية|مطار|مطعم|فندق|نقل المسافرين|كراء السيارات",
        text,
    ):
        return False
    if text in {
        "agence de voyage",
        "agence de voyages",
        "agence de tourisme et de voyage",
        "travel agency",
        "وكالة سياحية",
        "وكالة سياحة و اسفار",
        "وكالة سياحة وأسفار",
        "وكالة سفر",
        "وكالة اسفار",
        "tourisme et voyages",
        "voyage",
        "travel",
        "tourisme",
    }:
        return False
    return len(text) > 3 and (
        any(
            t in labels
            for t in ("Séjours", "Circuits", "Hajj & Omra", "Tourisme Saharien", "Excursions")
        )
        or re.search(
            r"voyag|travel|\btour(?:s|ism|ing|\b)|asfar|holidays?|omra|oumra|hajj|pelerinage|expedition|aventure|سياح|اسفار|أسفار|سفر|عمرة|رحلات|للحج|ترافل|تورز|فواياج",
            text,
        )
    )


def directory(geo):
    lookup = {name: code for code, (name, _, _) in geo.wilayas.items()}
    lookup.update({"Bordj Bou Arréridj": "34", "El M'Ghaier": "57", "Aïn Ouessara": "65"})
    cards = {}
    for _, s in pages():
        for a in s.select('a[aria-label][href^="/agences/"]'):
            name = " ".join(a["aria-label"].split())
            info = [i.get_text(" ", strip=True) for i in a.parent.select("span.flex")]
            labels = list(
                dict.fromkeys(
                    i.get_text(" ", strip=True) for i in a.parent.select("span.inline-flex")
                )
            )
            if not info or info[0] not in lookup or not relevant(name, labels):
                continue
            code = lookup[info[0]]
            url = urljoin(BASE, a["href"])
            key = "dalil-" + sha256(url.encode()).hexdigest()[:16]
            r = row(geo, code, key, name, url, "directory_candidate")
            for label in labels:
                if label in ("Approuvée MTA", "Référencée", "Amana"):
                    r["directory_badge"] = label
                elif label != "Agence de voyages":
                    r["services"].append(label)
            score = re.search(r"(\d(?:[.,]\d)?) sur Google \(\s*([\d\s]+)\s*\)", " ".join(info))
            if score:
                count = int("".join(score[2].split()))
                value = float(score[1].replace(",", "."))
                if count and 0 < value <= 5:
                    r.update(
                        visitor_rating_10=round(value * 2, 1),
                        review_count=count,
                        rating_provider="Google via Dalil",
                    )
            cards[url] = r
    return list(cards.values())


def build():
    geo, _ = geography()
    rows = list(branches(geo))
    regional = provincial_listings(geo)
    features, _ = mapped("agency")
    pins = defaultdict(dict)
    for f in features:
        for k in ("name", "name:fr", "name:ar", "name:en"):
            if k in f["tags"]:
                pins[f["wilaya_code"], norm(f["tags"][k])][f["id"]] = f
    groups = defaultdict(list)
    for r in directory(geo):
        groups[r["wilaya_code"], business_name(r["name"])].append(r)
    for key, matches in groups.items():
        r = max(
            matches, key=lambda x: (bool(x["directory_badge"]), x["review_count"] or 0, x["id"])
        )
        exact = (key[0], norm(r["name"]))
        if len(matches) == 1 and len(pins[exact]) == 1 and len(exact[1]) >= 8:
            pin = next(iter(pins[exact].values()))
            r.update(
                latitude=pin["latitude"],
                longitude=pin["longitude"],
                commune=pin["commune"],
                coordinate_source=pin["source"],
                evidence="directory_and_map",
            )
        if key[0] == "13" and key[1] in regional:
            r.update(
                tourism_directorate_url=regional.pop(key[1])["source_url"],
                evidence="directory_and_directorate",
            )
        rows.append(r)
    rows.extend(regional.values())
    publish(__file__, rows, geo)


if __name__ == "__main__":
    build()
