"""Run against published files, including after a clean checkout."""

import csv
import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(folder, title=None):
    path = ROOT / folder / "exports" / ("algeria_" + (title or folder) + ".json")
    return json.loads(path.read_bytes())


class DirectoryTests(unittest.TestCase):
    def test_national_coverage_summary(self):
        with (ROOT / "shared/coverage.csv").open(encoding="utf-8-sig", newline="") as file:
            overview = list(csv.DictReader(file))
        self.assertEqual([r["wilaya_code"] for r in overview], [f"{n:02}" for n in range(1, 70)])
        for folder, column in (
            ("tourist_places", "catalogue"),
            ("accommodations", "total"),
            ("travel_agencies", "records"),
            ("tour_guides", "records"),
            ("campsites", "records"),
        ):
            with (ROOT / folder / "exports/coverage.csv").open(
                encoding="utf-8-sig", newline=""
            ) as file:
                counts = {r["wilaya_code"]: r[column] for r in csv.DictReader(file)}
            self.assertEqual(counts, {r["wilaya_code"]: r[folder] for r in overview})

    def test_by_wilaya(self):
        for folder in ("travel_agencies", "tour_guides", "campsites"):
            with self.subTest(folder=folder):
                base = ROOT / folder / "exports"
                rows = read(folder)
                index = {r["id"]: r for r in rows}
                self.assertEqual(len(rows), len(index))
                self.assertTrue(rows)
                counts = Counter()
                for r in rows:
                    self.assertTrue(r["source_url"].startswith("https://"))
                    self.assertEqual(r["license_status"], "unverified")
                    codes = r.get("wilaya_codes") or [r["wilaya_code"]]
                    self.assertEqual(codes, sorted(set(codes)))
                    counts.update(codes)
                with (base / ("algeria_" + folder + ".csv")).open(
                    encoding="utf-8-sig", newline=""
                ) as file:
                    self.assertEqual([r["id"] for r in csv.DictReader(file)], list(index))
                with (base / "coverage.csv").open(encoding="utf-8-sig", newline="") as file:
                    coverage = {r["wilaya_code"]: int(r["records"]) for r in csv.DictReader(file)}
                self.assertEqual(set(coverage), {f"{n:02}" for n in range(1, 70)})
                self.assertTrue(counts.keys() <= coverage.keys())
                for code, count in coverage.items():
                    self.assertEqual(count, counts[code])
                    if (base / "by_wilaya").exists():
                        local = json.loads((base / "by_wilaya" / (code + ".json")).read_bytes())
                        self.assertEqual(
                            local,
                            [
                                r
                                for r in rows
                                if code in r.get("wilaya_codes", [r.get("wilaya_code")])
                            ],
                        )

    def test_agency_evidence(self):
        rows = read("travel_agencies")
        self.assertTrue(any(r["tourism_directorate_url"] for r in rows))
        for r in rows:
            if r["visitor_rating_10"] is not None:
                self.assertTrue(0 < r["visitor_rating_10"] <= 10)
                self.assertGreater(r["review_count"], 0)
                self.assertTrue(r["rating_provider"])
            self.assertEqual(
                bool(r["coordinate_source"]),
                r["latitude"] is not None and r["longitude"] is not None,
            )

    def test_guide_profiles(self):
        for r in read("tour_guides"):
            self.assertTrue(r["service_areas"])
            self.assertEqual(len(r["wilaya_codes"]), len(r["wilayas"]))
            for lang in r["languages"]:
                self.assertTrue(lang.isalpha(), lang)

    def test_camp_evidence(self):
        for r in read("campsites"):
            self.assertTrue(r["confirm_before_stay"])
            if r["evidence"] == "map_candidate":
                self.assertEqual(r["source_url"], r["coordinate_source"])

    def test_prices_and_facilities(self):
        for r in read("accommodations"):
            if r["starting_price_usd"] is not None:
                self.assertGreater(r["starting_price_usd"], 0)
            if r["starting_price_usd"] or r["listed_amenities"]:
                self.assertTrue(r["booking_url"] and r["listing_snapshot_date"])
            self.assertNotIn("restaurant", r["listed_amenities"])

    def test_visit_details(self):
        for r in read("tourist_places", "tourism"):
            self.assertTrue(r["activities_inferred"], r["category"])
            if r["visit_note"] or r["suggested_months"]:
                self.assertTrue(r["visit_note_source"].startswith("https://"))
            self.assertTrue(all(1 <= m <= 12 for m in r["suggested_months"]))
