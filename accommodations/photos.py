"""Cache specifically matched Commons photographs, with their credits."""

import json

from algeria_tourism import photos as commons

from .common import OUT, REPORT, ROOT, save


def download():
    choices = json.loads((ROOT / "config/commons.json").read_bytes())
    errors = {}
    details = commons.commons(list(choices.values()), errors)
    small = [x["title"][5:] for x in details.values() if "upload.wikimedia.org" in x["url"]]
    if small:
        details.update(commons.commons(small, errors, 330))
    media = OUT / "images"
    media.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for uid, name in choices.items():
        meta = details.get(commons.norm(name))
        if not meta:
            errors[uid] = "No usable licensed thumbnail"
            continue
        _, pic, error = commons.getphoto((uid, dict(meta, match="curated_commons")), media=media)
        if error:
            errors[uid] = error
        else:
            manifest[uid] = pic
    save(OUT / "images.json", manifest)
    save(REPORT / "photo_errors.json", errors)
    print(len(manifest), "photos", len(errors), "issues")


if __name__ == "__main__":
    download()
