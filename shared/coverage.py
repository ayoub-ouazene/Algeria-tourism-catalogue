"""Show gaps in all five national exports without creating geographic links."""

import json
from pathlib import Path

from tourist_places.build import write_csv

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("tourist_places", "accommodations", "travel_agencies", "tour_guides", "campsites")


def summary():
    counts = {f"{n:02}": dict.fromkeys(FOLDERS, 0) for n in range(1, 70)}
    labels = {}
    for folder in FOLDERS:
        title = "tourism" if folder == "tourist_places" else folder
        path = ROOT / folder / "exports" / f"algeria_{title}.json"
        for row in json.loads(path.read_bytes()):
            if folder == "tour_guides":
                for code in set(row["wilaya_codes"]):
                    counts[code][folder] += 1
                continue
            code = row["wilaya_code"]
            pair = (row["wilaya"], row["wilaya_ar"])
            if labels.setdefault(code, pair) != pair:
                raise ValueError(f"Conflicting wilaya labels for {code}")
            counts[code][folder] += 1
    return [[code, *labels[code], *values.values()] for code, values in counts.items()]


if __name__ == "__main__":
    write_csv(
        ROOT / "shared" / "coverage.csv",
        ["wilaya_code", "wilaya", "wilaya_ar", *FOLDERS],
        summary(),
    )
