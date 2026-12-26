"""Public professional profile links only. No private contact details."""

import re
from concurrent.futures import ThreadPoolExecutor

from shared.common import save
from shared.download import RAW, page

PG = "https://pg.world/countries/algeria/guides"
HQ = "https://www.tourhq.com/algeria/tour-guides"
TBL = "https://www.toursbylocals.com/tour-guides/algeria"
ATG = "https://algeriatourismguide.com/en/guides/"


def pg():
    rows = {}
    # Only the landing page is consistently public.
    s = page("pg", PG)
    for card in s.select(".guide-list-item-right"):
        a = card.select_one(".guide-list-item-name a[href]")
        if not a or not re.fullmatch(r"https://pg.world/user\?user_id=[a-f0-9]+", a["href"]):
            continue
        url = a["href"]
        languages = card.select_one(".pgw-guide-card-language-values")
        rows[url] = dict(
            name=a.get_text(" ", strip=True),
            languages=[i.strip() for i in languages.get_text(" ", strip=True).split("●")]
            if languages
            else [],
        )
    save(RAW / "pg_links.json", rows)
    for url in rows:
        try:
            page("guide_" + url.split("=")[-1], url)
        except OSError as error:
            print(str(error)[:150])
            if getattr(getattr(error, "response", None), "status_code", None) in (403, 429):
                break
    print("PG", len(rows), flush=True)


def hq():
    s = page("tourhq", HQ)
    for a in s.select('a[href^="https://www.tourhq.com/guide/dz"]'):
        u = a["href"]
        page("guide_" + u.split("/")[-2], u)
    page("guides", TBL)
    page("atg", ATG)
    print("HQ done", flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        for job in [pool.submit(pg), pool.submit(hq)]:
            job.result()
