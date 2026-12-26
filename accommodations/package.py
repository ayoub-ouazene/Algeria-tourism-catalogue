"""Write the offline archive and the smaller photo archive with credits."""

import hashlib
import json
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from .common import OUT, REPORT, ROOT


def archive(target, files, base):
    temp = target.with_suffix(".zip.part")
    with ZipFile(temp, "w") as z:
        for path in files:
            z.write(
                path,
                path.relative_to(base).as_posix(),
                compress_type=ZIP_STORED if path.suffix == ".jpg" else ZIP_DEFLATED,
            )
    with ZipFile(temp) as z:
        if z.testzip() is not None or len(set(z.namelist())) != len(files):
            raise ValueError("Archive integrity failure")
    temp.replace(target)
    print(target.name, len(files), "files", target.stat().st_size, "bytes, CRC OK")


def package():
    index = OUT / "images.json"
    media = [index]
    pictures = json.loads(index.read_bytes())
    rows = json.loads((OUT / "algeria_accommodations.json").read_bytes())
    if {r["id"]: r["image_path"] for r in rows if r["image_path"]} != {
        k: v["path"] for k, v in pictures.items()
    }:
        raise ValueError("Rebuild the directory after changing photos")
    for uid, meta in pictures.items():
        path = OUT / meta["path"]
        if (
            path.parent != OUT / "images"
            or path.name != uid + ".jpg"
            or hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]
        ):
            raise ValueError("Unexpected photo " + uid)
        media.append(path)
    archive(OUT / "algeria_accommodation_photos.zip", media, OUT)
    published = [
        "algeria_accommodations.json",
        "algeria_accommodations.csv",
        "algeria_accommodations.sqlite",
        "algeria_accommodations.geojson",
        "shortlist.json",
        "operator_listed.json",
        "families.json",
        "listed.json",
        "youth_hostels.json",
        "coverage.csv",
    ]
    files = [ROOT / "README.md", REPORT / "summary.json"] + [OUT / x for x in published]
    files.extend(OUT / "by_wilaya" / f"{i:02}.json" for i in range(1, 70))
    archive(OUT / "algeria_accommodations.zip", files + media, ROOT)


if __name__ == "__main__":
    package()
