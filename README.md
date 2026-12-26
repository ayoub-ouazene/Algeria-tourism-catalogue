# Algeria tourism catalogues

Start with the [wilaya coverage table](shared/coverage.csv). It compares the five collections for each of the 69 wilaya codes used in this snapshot. A zero means the collection has no qualifying record for that wilaya. Coverage is incomplete.

| Collection | Records | Wilayas covered | National files | Coverage |
|---|---:|---:|---|---|
| [Tourist places](tourist_places/) | 1,088 | 69 | [JSON](tourist_places/exports/algeria_tourism.json) · [CSV](tourist_places/exports/algeria_tourism.csv) | [By wilaya](tourist_places/exports/coverage.csv) |
| [Accommodations](accommodations/) | 679 | 68 | [JSON](accommodations/exports/algeria_accommodations.json) · [CSV](accommodations/exports/algeria_accommodations.csv) | [By wilaya](accommodations/exports/coverage.csv) |
| [Travel agencies](travel_agencies/) | 4,017 | 61 | [JSON](travel_agencies/exports/algeria_travel_agencies.json) · [CSV](travel_agencies/exports/algeria_travel_agencies.csv) | [By wilaya](travel_agencies/exports/coverage.csv) |
| [Tour guides](tour_guides/) | 41 profiles | 24 | [JSON](tour_guides/exports/algeria_tour_guides.json) · [CSV](tour_guides/exports/algeria_tour_guides.csv) | [By service area](tour_guides/exports/coverage.csv) |
| [Campsites](campsites/) | 16 | 9 | [JSON](campsites/exports/algeria_campsites.json) · [CSV](campsites/exports/algeria_campsites.csv) | [By wilaya](campsites/exports/coverage.csv) |

## How to use the files

The 26 December 2026 snapshot is ready to read without running the scrapers. Each topic has a README, Python code and an `exports/` directory. The [attraction photos](tourist_places/exports/algeria_photos.zip) and [lodging photos](accommodations/exports/algeria_accommodation_photos.zip) include credit indexes. Follow each source's reuse terms. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL 1.0.

- Import `wilaya_code` as text to preserve `01` through `09`. Guides can list multiple `wilaya_codes`. Count distinct profile IDs nationally.
- Inspect `status` or `evidence` before presenting a result. Directory entries and map candidates can be stale or misclassified. Check licence, opening and access directly.
- Read `rating_kind` for places and accommodations. An estimate compares similar records. Only `visitor_rating_10` represents a reported review average.
- Campsites have a separate folder because a map marker alone cannot establish overnight access.

## Rebuild from the repository root

Use Python 3.13. These public sources require no paid key. The first run downloads substantial map data. The shared map extraction runs automatically if needed.

```powershell
python -m pip install -r requirements.txt
python -m tourist_places
python -m accommodations
python -m travel_agencies
python -m tour_guides
python -m campsites
python -m shared.coverage
python -m unittest shared.test_exports -q
```

The builders create `exports/by_wilaya/01.json` through `69.json` within each topic. Raw pages, local partitions, working reports and loose images stay out of Git. Each folder documents its sources and limitations. To run all integration tests, first restore the two photo archives into their respective `exports/` directories and build all topics, then run `python -m unittest -q`.

## How geographic links could work later

Keep the catalogues independent. A future file could link a place ID to an accommodation ID, record the distance and describe how each location was determined. For example, a place near a wilaya boundary could have a closer stay across that boundary. Search nearby coordinates on both sides. A shared wilaya is useful for browsing and does not establish proximity.

Straight-line distance would only shortlist candidates. A mountain summit or desert plateau could be close on a map and hours away by road. Use a confirmed trailhead or meeting point before checking route distance. Leave travel times unknown until a route is verified. For guides, use advertised service areas. An agency office address alone says nothing about destinations served. No such links or routes are generated here.
