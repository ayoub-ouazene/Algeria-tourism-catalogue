"""Cache public country, province and city directories and hotel detail pages."""

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from bs4 import BeautifulSoup

from .common import RAW, save

TRIP = "https://www.trip.com/hotels/country/algeria.html"
ACCOR = "https://all.accor.com/a/en/destination/country/hotels-algeria-pdz.html"
HTT = "https://groupe-htt.dz/pdf/catalogue_presentation_htt_fr.pdf"
AF = "https://afyech.dz/en/hostels"
WIN = "https://www.winnekri.com/holiday-rentals/guest-houses/"
HEADERS = {"User-Agent": "AlgeriaStayCatalogue/1.0 (tourism research; public directory listings)"}
errors = {}


def cache(url, key=None):
    path = RAW / (key or hashlib.sha256(url.encode()).hexdigest()[:24] + ".html")
    if not path.exists():
        time.sleep(0.75)
        try:
            response = requests.get(url, headers=HEADERS, timeout=(8, 18))
            if response.status_code in (403, 429):
                raise RuntimeError(f"Stopped on {response.status_code} for {url}")
            response.raise_for_status()
            if response.status_code != 200:
                raise ValueError(response.status_code)
            path.write_bytes(response.content)
        except (requests.RequestException, ValueError) as exc:
            errors[url] = str(exc)[:160]
            return None
    return path


def soup(path):
    return BeautifulSoup(path.read_bytes(), "lxml")


def pages():
    cache(HTT, "htt.pdf")
    cache(ACCOR, "accor.html")
    root = cache(TRIP, "trip.html")
    if not root:
        return
    index = {TRIP: root.name}
    links = sorted(
        {
            a["href"]
            for a in soup(root).select("a[href]")
            if re.fullmatch(
                r"https://www\.trip\.com/hotels/(?:province/dz-[\w-]+\.html|[\w-]+-hotels-list-\d+/)",
                a["href"],
            )
        }
    )
    for i, url in enumerate(links, 1):
        file = cache(url)
        if file:
            index[url] = file.name
            save(RAW / "lists.json", index)
        if i % 10 == 0:
            print("Fetched", i, len(links), flush=True)
    save(RAW / "directory_errors.json", errors)


def details():
    listings = json.loads((RAW / "lists.json").read_bytes())
    urls = {}
    for key in listings.values():
        html = (RAW / key).read_text(encoding="utf8")
        for url, ref in re.findall(
            r"(https://www\.trip\.com/hotels/[\w-]+-hotel-detail-(\d+)/[\w%-]+/)", html
        ):
            urls.setdefault(ref, url)
    print("Hotel pages", len(urls), flush=True)
    index = {}
    with ThreadPoolExecutor(2) as pool:
        for n, (url, file) in enumerate(zip(urls.values(), pool.map(cache, urls.values())), 1):
            if file:
                index[url] = file.name
            if n % 10 == 0 or n == len(urls):
                print(n, len(index), len(errors), flush=True)
                save(RAW / "details.json", index)
                save(RAW / "detail_errors.json", errors)


def federation():
    urls = {}
    url = AF
    while url and url not in urls and len(urls) < 30:
        file = cache(url, "afyech.html" if url == AF else None)
        if not file:
            break
        urls[url] = file.name
        s = soup(file)
        url = next(
            (
                "https://afyech.dz" + x["href"]
                for x in s.select('a[href^="/en/hostels?page="]')
                if "https://afyech.dz" + x["href"] not in urls
            ),
            None,
        )
        save(RAW / "federation.json", urls)
    print("Hostel directory pages", len(urls))


def operators():
    path = cache(ACCOR, "accor.html")
    if not path:
        return
    urls = {}
    for a in soup(path).select('a[href^="https://all.accor.com/hotel/"]'):
        url = a["href"]
        if url in urls:
            continue
        file = cache(url)
        if file:
            urls[url] = [file.name, a.get_text(" ", strip=True)]
            save(RAW / "operators.json", urls)
    print("Accor pages", len(urls))


def directory():
    urls = {}
    path = cache(WIN, "win.html")
    if not path:
        return
    count = max(int(m) for m in re.findall(r"agency_page=(\d+)", path.read_text(encoding="utf8")))
    for page in range(1, min(count, 35) + 1):
        url = WIN if page == 1 else WIN + "?agency_page=" + str(page)
        file = path if page == 1 else cache(url)
        if file:
            urls[url] = file.name
            save(RAW / "guest_directory.json", urls)
    print("Guest directory pages", len(urls))


def collect():
    pages()
    federation()
    operators()
    directory()
    details()


if __name__ == "__main__":
    collect()
