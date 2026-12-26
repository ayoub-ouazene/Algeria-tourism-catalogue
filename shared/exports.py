"""Consistent files and coverage for directories with one or many wilayas per record."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from shared.common import save
from tourist_places.build import write_csv

from .download import RAW


def mapped(kind):
    path = RAW / "map_features.json"
    if not path.exists():
        from .map_features import extract

        extract()
    data = json.loads(path.read_bytes())
    return [item for item in data["rows"] if item["kind"] == kind], data["timestamp"]


def location(geo, code):
    fr, ar, _ = geo.wilayas[code]
    return dict(wilaya_code=code, wilaya=fr, wilaya_ar=ar)


def publish(module, rows, geo):
    root = Path(module).resolve().parent
    out = root / "exports"
    title = "algeria_" + root.name

    def codes(row):
        return row.get("wilaya_codes") or [row["wilaya_code"]]

    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Empty dataset or duplicate IDs")
    fields = list(rows[0])
    groups = {code: [] for code in sorted(geo.wilayas)}
    rows.sort(key=lambda r: (min(codes(r)), r["name"].casefold(), r["id"]))
    for row in rows:
        if (
            set(row) != set(fields)
            or not row["name"].strip()
            or not row["source_url"].startswith("https://")
        ):
            raise ValueError(row["id"])
        for code in set(codes(row)):
            groups[code].append(row)
    save(out / (title + ".json"), rows)
    write_csv(out / (title + ".csv"), fields, ([row[f] for f in fields] for row in rows))
    write_csv(
        out / "coverage.csv",
        ["wilaya_code", "wilaya", "wilaya_ar", "records"],
        ([code, *geo.wilayas[code][:2], len(items)] for code, items in groups.items()),
    )
    with ZipFile(out / "by_wilaya.zip", "w", compression=ZIP_DEFLATED) as archive:
        for code, items in groups.items():
            path = out / "by_wilaya" / (code + ".json")
            save(path, items)
            archive.write(path, path.name)
    print(title, len(rows), "records in", sum(bool(items) for items in groups.values()), "wilayas")
