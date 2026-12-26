"""Local output paths and the shared national administrative boundaries."""

import json
from pathlib import Path

from algeria_tourism.catalog import Geography
from algeria_tourism.paths import RAW as SHARED

ROOT = Path(__file__).resolve().parent
RAW, OUT, REPORT = ROOT / "data/raw", ROOT / "exports", ROOT / "reports"
RAW.mkdir(parents=True, exist_ok=True)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    tmp.replace(path)


def geography():
    if not (SHARED / "osm.json").is_file():
        from algeria_tourism.collectors.extract import extract

        extract()
    world = json.loads((SHARED / "osm.json").read_bytes())
    return Geography(world["borders"]), world["timestamp"]
