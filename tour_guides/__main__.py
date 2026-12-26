"""Public guide profiles indexed by their advertised service areas."""

import json
import re
from urllib.parse import urljoin

from shared.common import geography
from shared.download import RAW, page
from shared.exports import publish
from tourist_places.categories import norm

from .collect import ATG, HQ, TBL, pg


def guides(geo):
    codes = {norm(name): code for code, (name, _, _) in geo.wilayas.items()}
    codes.update(
        {
            "algiers": "16",
            "staoueli": "16",
            "taghit": "08",
            "wilaya de tipaza": "42",
            "tipasa": "42",
        }
    )

    def profile(uid, name, areas, languages, url, provider):
        locations = list(dict.fromkeys(place for place in areas if norm(place) in codes))
        areas = sorted(set(codes[norm(place)] for place in locations))
        return dict(
            id=uid,
            name=name,
            wilaya_codes=areas,
            wilayas=[geo.wilayas[c][0] for c in areas],
            service_areas=locations,
            languages=languages,
            license_status="unverified",
            provider=provider,
            source_url=url,
        )

    pg()
    for url, card in json.loads((RAW / "pg_links.json").read_bytes()).items():
        uid = url.split("=")[-1]
        if not (RAW / ("guide_" + uid + ".html")).exists():
            continue
        title = page("guide_" + uid, url).title.get_text(strip=True)
        match = re.search(r"Private Local Tour Guide in (.+?) \(Algeria\)", title)
        if match:
            yield profile(
                "pg-" + uid, card["name"], match[1].split(", "), card["languages"], url, "PG.WORLD"
            )
    for a in page("tourhq", HQ).select('a[href^="https://www.tourhq.com/guide/dz"]'):
        url = a["href"]
        uid = url.split("/")[-2]
        s = page("guide_" + uid, url)
        title = re.fullmatch(
            r"(.+?) Private Tour Guide in ([^,]+), Algeria - tourHQ", s.title.text.strip()
        )
        if not title or norm(title[1]) == "desert akakus":
            continue
        m = re.search(
            r"DZ\d+ (?:Since \d+ )?(.+?) Private Tour Guide In (.+?)(?: Licensed)? Request A Trip",
            s.get_text(" ", strip=True),
        )
        if not m:
            continue
        places = m[2].replace(" Other Guiding Areas ", ", ").split(", ")
        yield profile("hq-" + uid, title[1], places, m[1].split(", "), url, "tourHQ")
    for a in page("guides", TBL).select('a[href*="guide-profile/"]'):
        url = a["href"]
        name = a.get_text(" ", strip=True).removeprefix("View details for guide ")
        city = url.split("/")[-3].title()
        yield profile("tbl-" + url.split("-")[-1], name, [city], [], url, "ToursByLocals")
    selected = {
        "taghit-safari": ("Mohammed", ["Taghit"]),
        "mustapha-guide-casbah-algiers": ("Mustapha", ["Algiers", "Tipasa"]),
        "maher-guide-tipaza": ("Maher", ["Tipaza"]),
        "nassim-guide-oran": ("Nassim", ["Oran"]),
    }
    for a in page("atg", ATG).select('a[href^="/en/places/"]'):
        slug = a["href"].strip("/").split("/")[-1]
        if slug in selected:
            name, cities = selected[slug]
            yield profile(
                "atg-" + slug, name, cities, [], urljoin(ATG, a["href"]), "Algeria Tourism Guide"
            )


def build():
    geo, _ = geography()
    rows = {r["id"]: r for r in guides(geo) if r["wilaya_codes"]}
    publish(__file__, list(rows.values()), geo)


if __name__ == "__main__":
    build()
