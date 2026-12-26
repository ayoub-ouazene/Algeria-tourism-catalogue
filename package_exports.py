"""Package only the published files and verify both archives before replacing them."""
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "exports"


def archive(filename, files, base):
    target = OUT / filename
    temporary = target.with_suffix(".zip.part")
    with ZipFile(temporary, "w", compression=ZIP_DEFLATED, compresslevel=6) as package:
        for path in files:
            method = ZIP_STORED if path.suffix == ".jpg" else ZIP_DEFLATED
            package.write(path, path.relative_to(base).as_posix(), compress_type=method)
    with ZipFile(temporary, "r") as package:
        if len(set(package.namelist())) != len(files) or package.testzip() is not None:
            raise ValueError("Archive verification failed")
    temporary.replace(target)
    print(f"{filename}  {len(files)} files  {target.stat().st_size:,} bytes  CRC OK")


def package():
    manifest = OUT / "images.json"
    photos = json.loads(manifest.read_bytes()) if manifest.exists() else {}
    rows = json.loads((OUT / "algeria_tourism.json").read_bytes())
    if {r["id"]: r["image"] for r in rows if r["image"]} != photos:
        raise ValueError("Rebuild the catalogue to include the current photos first")
    media = [manifest] if manifest.exists() else []
    for place_id, image in sorted(photos.items()):
        if image["path"] != f"images/{place_id}.jpg" or Path(place_id).name != place_id:
            raise ValueError("Unexpected filename")
        media.append(OUT / image["path"])
    if photos:
        archive("algeria_photos.zip", media, OUT)
    files = [ROOT / "README.md", ROOT / "SOURCES.md"]
    files.extend(OUT / name for name in (
        "algeria_tourism.json", "algeria_tourism.csv", "algeria_tourism.sqlite",
        "algeria_tourism.geojson", "adventures.json", "highlights.json",
        "corroborated.json", "rated_places.csv", "wikipedia_excerpts.json"))
    files.extend(ROOT / "reports" / name for name in (
        "coverage.csv", "summary.json", "tourism_office.csv", "rating_mismatches.json",
        "rating_model.json", "missing_photos.csv"))
    files.extend(ROOT / "data" / "by_wilaya" / f"{i:02}.json" for i in range(1,70))
    archive("algeria_tourism.zip", files + media, ROOT)


if __name__ == "__main__":
    package()
