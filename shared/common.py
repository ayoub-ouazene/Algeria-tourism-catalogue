"""Shared national boundaries and atomic JSON writes."""

import json

from tourist_places.catalog import Geography
from tourist_places.paths import RAW as SHARED


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    tmp.replace(path)


def geography():
    if not (SHARED / "osm.json").is_file():
        from tourist_places.collectors.extract import extract

        extract()
    world = json.loads((SHARED / "osm.json").read_bytes())
    return Geography(world["borders"]), world["timestamp"]
