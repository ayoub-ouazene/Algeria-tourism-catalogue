# Shared collection and coverage tools

[Coverage by wilaya](coverage.csv) is rebuilt from the five national JSON files using `python -m shared.coverage`. Counts include candidates. Each guide profile counts once in every wilaya it lists.

- `download.py` caches public directory pages under `shared/data/raw/`. To collect a new snapshot, archive the cached pages first. The cache is excluded from Git.
- `python -m shared.map_features` extracts camping and agency leads from the national OpenStreetMap file. It reuses boundaries from `tourist_places` via `shared.common.geography`. After updating the national extract, rerun this command before rebuilding agencies and campsites. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0.
- `exports.py` writes national files, coverage and 69 local JSON partitions for agencies, guides and campsites. The local `by_wilaya.zip` contains those partitions.
- `python -m unittest shared.test_exports -q` checks the published data, including locally generated partitions when present.
