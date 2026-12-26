"""Read only property facts and aggregate scores from cached public directory pages."""

import json
import re
from datetime import UTC, datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from tourist_places.categories import norm

from .collect import AF, soup
from .common import RAW, save


def read(filename):
    return json.loads((RAW / filename).read_bytes())


def date(file):
    return datetime.fromtimestamp(file.stat().st_mtime, UTC).date().isoformat()


def facts(s):
    for script in s.select('script[type="application/ld+json"]'):
        try:
            block = json.loads(script.get_text())
        except ValueError:
            continue
        if isinstance(block, dict) and block.get("@type") == "Hotel":
            return block
    return {}


def rating(obj):
    a = obj.get("aggregateRating") or {}
    try:
        count = int(a["reviewCount"])
        score = float(a["ratingValue"])
        scale = float(a["bestRating"])
        if count > 0 and scale in (5, 10) and 0 < score <= scale:
            return round(score * 10 / scale, 1), count
    except (ValueError, KeyError, TypeError):
        pass
    return None, None


def parsed_trip(url, file):
    doc = file.read_text(encoding="utf8")
    s = BeautifulSoup(doc, "lxml")
    item = facts(s)
    if not item or item.get("address", {}).get("addressCountry") not in ("Algeria", "DZ"):
        return {"error": "unconfirmed Algeria listing", "url": url}
    coord = re.search(
        r'"hotelCoordinateInfoList":\[\{"coordinateType":"GOOGLE","latitude":"(-?[\d.]+)","longitude":"(-?[\d.]+)"\}\].{0,90}?"preciseCoordinatesVisible":true',
        doc.replace('\\"', '"'),
    )
    if not coord:
        return {"error": "no published map pin", "url": url}
    text = " ".join(s.stripped_strings)
    policy = re.search(r"Child policies (.{0,145})", text, re.IGNORECASE)
    policy = policy[1].lower() if policy else ""
    age = re.match(r"children aged (\d+) and above are welcome", policy)
    children = (
        "all_ages"
        if policy.startswith("children of all ages are welcome")
        else "not_permitted"
        if policy.startswith(("children are not permitted", "children are not allowed"))
        else "age_restriction"
        if age
        else "unknown"
    )
    star = s.select_one('[class*="hotelStarLevel"][aria-label]')
    stars = star.get("aria-label", "") if star else ""
    score, count = rating(item)
    price = re.fullmatch(r"From US\$([\d,]+(?:\.\d+)?)", item.get("priceRange") or "")
    features = set()
    # Read the amenities block only. Free text and nearby businesses are excluded.
    allowed = {
        "private parking",
        "public parking",
        "parking",
        "indoor swimming pool",
        "outdoor swimming pool",
        "children's pool",
        "children's playground",
        "kids' club",
        "family rooms",
        "cribs",
        "gym",
        "fitness room",
        "laundry service",
        "24-hour front desk",
        "elevator",
        "luggage storage",
        "wi-fi in public areas",
        "wheelchair accessible",
        "air conditioning",
        "rooms for disabled guests",
        "accessible rooms available",
    }
    for element in s.select('[class*="components_itemDescTag"],[class*="hotelFacilityNew_"]'):
        label = element.get_text(" ", strip=True).lower()
        if label in allowed:
            features.add(label)
    stay = re.search(
        r"Check-in time at .{1,140}? starts at (\d{1,2}:\d\d), and check-out time is by (\d{1,2}:\d\d)",
        text,
    )
    return {
        "id": "trip-" + re.search(r"-hotel-detail-(\d+)", url)[1],
        "name": item["name"].strip(),
        "url": url,
        "provider": "trip",
        "date": date(file),
        "latitude": float(coord[1]),
        "longitude": float(coord[2]),
        "address": item["address"].get("streetAddress"),
        "score": score,
        "listed_amenities": sorted(features),
        "starting_price_usd": float(price[1].replace(",", "")) if price else None,
        "reviews": count,
        "listed_stars": int(stars) if stars in ("1", "2", "3", "4", "5") else None,
        "children": children,
        "minimum_child_age": int(age[1]) if age else None,
        "check_in": stay[1] if stay else None,
        "check_out": stay[2] if stay else None,
        "image_url": item.get("image"),
    }


def trip():
    index = read("details.json")
    cache = read("trip_facts.json") if (RAW / "trip_facts.json").exists() else {}
    result = {}
    for url, key in index.items():
        file = RAW / key
        mtime = file.stat().st_mtime_ns
        previous = cache.get(url, [None, {}])[1]
        if (
            url not in cache
            or ("error" not in previous and "listed_amenities" not in previous)
            or cache[url][0] != mtime
            or (
                previous.get("children") == "age_restriction"
                and "minimum_child_age" not in previous
            )
        ):
            cache[url] = [mtime, parsed_trip(url, file)]
        result[url] = cache[url][1]
        if len(result) % 50 == 0:
            save(RAW / "trip_facts.json", cache)
    save(RAW / "trip_facts.json", cache)
    return list(result.values())


def operators():
    for url, (key, name) in read("operators.json").items():
        file = RAW / key
        item = facts(soup(file))
        if (
            "opening soon" in name.lower()
            or not item
            or item.get("address", {}).get("addressCountry") != "DZ"
        ):
            yield {"error": "upcoming or unconfirmed operator listing", "url": url}
            continue
        lat = item.get("geo", {}).get("latitude")
        lon = item.get("geo", {}).get("longitude")
        if not lat or not lon:
            continue
        stars = (item.get("starRating") or {}).get("ratingValue")
        yield {
            "id": "accor-" + url.split("/")[-2],
            "name": name,
            "provider": "accor",
            "url": url,
            "date": date(file),
            "latitude": float(lat),
            "longitude": float(lon),
            "address": item["address"].get("streetAddress"),
            "phone": item.get("telephone"),
            "listed_stars": int(stars) if stars else None,
        }


def hostels():
    seen = set()
    for key in read("federation.json").values():
        file = RAW / key
        page = soup(file)
        names = {
            norm(opt.get_text(" ", strip=True).split("·")[-1].split("(")[0]): opt["value"].zfill(2)
            for opt in page.select('select[name="wilaya"] option[value]')
            if opt["value"]
        }
        for a in page.select("article.hostel-card"):
            link = a.select_one("h3 a")
            uid = link["href"].split("/")[-1]
            if uid in seen:
                continue
            seen.add(uid)
            text = a.get_text(" ", strip=True)
            source = urljoin(AF, link["href"])
            pin = a.select_one('a[href*="maps/search"]')
            if "Closed" in text or not pin:
                yield {
                    "error": "closed or missing GPS",
                    "url": source,
                    "name": link.get_text(strip=True),
                }
                continue
            lat, lon = map(float, pin["href"].split("query=")[1].split(","))
            state = norm(a.select_one("a.hostel-cover").get_text(" ", strip=True).split("📍")[-1])
            addr = a.select_one("p.line-clamp-2")
            tel = a.select_one('a[href^="tel:"]')
            beds = re.search(r"(\d+) beds", text)
            yield {
                "id": "af-" + uid,
                "name": link.get_text(" ", strip=True),
                "provider": "afyech",
                "url": source,
                "date": date(file),
                "latitude": lat,
                "longitude": lon,
                "source_code": names.get(state),
                "source_locality": a.select_one("p")
                .get_text(" ", strip=True)
                .split("🛏")[0]
                .strip(),
                "address": addr.get_text(" ", strip=True) if addr else None,
                "phone": tel["href"][4:] if tel else None,
                "beds": int(beds[1]) if beds and 0 < int(beds[1]) <= 500 else None,
            }


def secondary():
    for key in read("guest_directory.json").values():
        page = soup(RAW / key)
        for a in page.select("a.agency-card[href]"):
            title = a.select_one("h3")
            city = a.select_one("bdi")
            if title and city:
                yield {
                    "name": title.get_text(" ", strip=True),
                    "locality": city.get_text(" ", strip=True),
                    "provider": "winnekri",
                    "url": a["href"],
                    "date": date(RAW / key),
                }


if __name__ == "__main__":
    print("Trip records", len(trip()))
    for fn in (operators, hostels, secondary):
        rows = list(fn())
        print(fn.__name__, len(rows))
        save(RAW / (fn.__name__ + "_facts.json"), rows)
