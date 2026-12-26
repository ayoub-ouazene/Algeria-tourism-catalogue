"""Follow the public directory's numbered pages, including operator duplicates only once at export."""

import re

from shared.download import page

BASE = "https://www.dalil.travel"
START = BASE + "/agences"


def pages():
    first = page("dalil", START)
    total = max(int(n) for n in re.findall(r"/agences\?page=(\d+)", str(first)))
    for i in range(1, total + 1):
        url = START if i == 1 else START + "?page=" + str(i)
        current = first if i == 1 else page(f"dalil_{i}", url)
        if not current.select('a[aria-label][href^="/agences/"]'):
            raise ValueError("No agency cards on " + url)
        if i % 10 == 0:
            print(i, "of", total, flush=True)
        yield url, current


if __name__ == "__main__":
    print(sum(1 for _ in pages()), "pages")
