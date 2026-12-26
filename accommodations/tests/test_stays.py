import csv
import hashlib
import json
import sqlite3
import unittest

from PIL import Image

from ..build import estimate
from ..common import OUT, REPORT, geography
from ..screen import BLOCK, norm, prohibited


def load(name):
    return json.loads((OUT / name).read_bytes())


class AccommodationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load("algeria_accommodations.json")
        cls.ids = {r["id"] for r in cls.rows}

    def test_exclusions(self):
        for name in [
            "Résidence universitaire pour filles",
            "Graduate Student Housing",
            "الإقامة الجامعية للبنات",
            "مبيت الطلبة",
            "Hôtel Militaire",
            "Base de vie",
            "فندق عسكري",
            "Appartement familial",
            "Dortoir privé",
            "Hôtel de ville",
            "Cité 603 logements",
            "Maison de jeunes",
        ]:
            self.assertTrue(prohibited(name), name)
        self.assertFalse(prohibited("Auberge de jeunesse de Tlemcen"))
        self.assertFalse(prohibited("Palace Appart Hotel"))
        removed = {q.get("id") for q in json.loads((REPORT / "review.json").read_bytes())}
        self.assertFalse(self.ids & removed)
        for r in self.rows:
            self.assertFalse(BLOCK.search(norm(r["name"])), r["name"])
            self.assertEqual(r["license_status"], "unverified")
            self.assertTrue(r["sources"])
            self.assertTrue(all(s["url"].startswith("https://") for s in r["sources"]))
            if r["category"] == "youth_hostel":
                self.assertEqual(r["evidence"], "hostel_federation")
                self.assertTrue(r["check_hostel_eligibility"])

    def test_territory(self):
        geo, _ = geography()
        self.assertEqual(len(self.ids), len(self.rows))
        all_rows = []
        with (OUT / "coverage.csv").open(encoding="utf-8-sig", newline="") as f:
            totals = {r["wilaya_code"]: int(r["total"]) for r in csv.DictReader(f)}
        self.assertEqual(set(totals), set(geo.wilayas))
        for code in sorted(totals):
            rows = load("by_wilaya/" + code + ".json")
            self.assertEqual(len(rows), totals[code])
            for r in rows:
                self.assertEqual(r["wilaya_code"], code)
                self.assertTrue(all(r["description"].values()))
                if r["latitude"] is not None:
                    self.assertEqual(geo.lookup(r["longitude"], r["latitude"])[0], code)
                    self.assertTrue(r["coordinate_source"])
                else:
                    self.assertIsNone(r["longitude"])
                    self.assertEqual(r["location_basis"], "directory_locality")
            all_rows.extend(rows)
        self.assertEqual(all_rows, self.rows)

    def test_ratings(self):
        known = [x for x in self.rows if x["rating_kind"] == "observed"]
        self.assertTrue(known)
        for row in self.rows:
            self.assertTrue(0 < row["rating_10"] <= 10)
            if row["rating_kind"] == "observed":
                self.assertEqual(row["rating_10"], row["visitor_rating_10"])
                self.assertGreater(row["review_count"], 0)
                self.assertIn(row["rating_source"], {x["url"] for x in row["sources"]})
                self.assertIsNone(row["estimate_basis"])
            else:
                self.assertEqual(row["rating_kind"], "estimated")
                self.assertEqual((row["rating_10"], row["estimate_basis"]), estimate(row, known))
                for key in (
                    "review_count",
                    "rating_source",
                    "rating_provider",
                    "visitor_rating_10",
                    "rating_retrieved",
                ):
                    self.assertIsNone(row[key])

    def test_selections(self):
        picks = load("shortlist.json")
        self.assertEqual(picks, [r for r in self.rows if r["shortlist"]])
        self.assertEqual(
            load("families.json"), [r for r in picks if r["child_policy"] == "all_ages"]
        )
        self.assertEqual(load("listed.json"), [r for r in self.rows if r["status"] == "listed"])
        for r in picks:
            self.assertTrue(
                r["status"] == "listed" and r["visitor_rating_10"] >= 7 and r["review_count"] >= 10
            )
        for r in self.rows:
            self.assertEqual(
                "young_children" in r["audience_inferred"], r["child_policy"] == "all_ages"
            )
            if r["child_policy"] != "unknown":
                self.assertTrue(r["child_policy_source"])
            if r["child_policy"] == "age_restriction":
                self.assertGreater(r["minimum_child_age"], 0)
        self.assertEqual(
            {r["id"] for r in load("operator_listed.json")},
            {
                r["id"]
                for r in self.rows
                if any(s["provider"] in ("htt", "accor") for s in r["sources"])
            },
        )

    def test_formats(self):
        with (OUT / "algeria_accommodations.csv").open(encoding="utf-8-sig", newline="") as f:
            data = list(csv.DictReader(f))
        self.assertEqual(
            [(r["id"], r["wilaya_code"], float(r["rating_10"])) for r in data],
            [(r["id"], r["wilaya_code"], r["rating_10"]) for r in self.rows],
        )
        pts = load("algeria_accommodations.geojson")["features"]
        self.assertEqual(
            {x["id"]: x["geometry"]["coordinates"] for x in pts},
            {
                r["id"]: [r["longitude"], r["latitude"]]
                for r in self.rows
                if r["latitude"] is not None
            },
        )
        db = sqlite3.connect(
            (OUT / "algeria_accommodations.sqlite").as_uri() + "?mode=ro", uri=True
        )
        self.addCleanup(db.close)
        self.assertEqual(db.execute("pragma integrity_check").fetchone(), ("ok",))
        self.assertEqual(
            {json.loads(q[0])["id"] for q in db.execute("select record_json from stays")}, self.ids
        )

    def test_photos(self):
        manifest = load("images.json")
        self.assertEqual(set(manifest), {x["id"] for x in self.rows if x["image_path"]})
        self.assertEqual(len({p["sha256"] for p in manifest.values()}), len(manifest))
        for uid, p in manifest.items():
            self.assertEqual(p["path"], "images/" + uid + ".jpg")
            path = OUT / p["path"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), p["sha256"])
            self.assertTrue(p["license"] and p["source"])
            with Image.open(path) as im:
                self.assertEqual(im.format, "JPEG")
                im.load()
