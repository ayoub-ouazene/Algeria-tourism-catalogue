# Algeria visitor accommodation

The 26 December 2026 snapshot contains **679 lodging records in 68 wilayas**. It includes 399 hotels, 214 federation youth hostels, 22 guesthouses or gîtes, 16 resorts, 13 serviced residences, 12 other hostels or inns and 3 motels. The source lists are incomplete and may contain outdated entries.

## Where to start

The English summaries use published details where available, including capacity, check-in times, facilities and child policies. In this snapshot 181 properties have `listed_amenities` and 166 have a `starting_price_usd` from Trip.com. Check `listing_snapshot_date` and `booking_url` for context. The starting price is a dated reference and can change with dates, occupancy, room type or taxes. Check availability and extra charges with the property. The separate `mapped_amenities` field preserves map tags. Missing values indicate unknown information.

Use [coverage by wilaya](exports/coverage.csv) to find records. Codes are two-character strings from `01` to `69`. Keep the leading zero when importing the [national CSV](exports/algeria_accommodations.csv). The [national JSON](exports/algeria_accommodations.json) contains the complete records and links to their sources.

| View in exports/ | Contents | How to select from the national JSON |
| --- | --- | --- |
| `operator_listed.json` | 57 properties in a public operator portfolio or directly listed by a hotel operator | `evidence` is `public_operator_portfolio` or `operator_listing` |
| `shortlist.json` | 83 mapped properties with observed scores of at least 7/10 and at least 10 reviews | `shortlist` is true |
| `families.json` | 80 shortlisted properties whose booking page explicitly welcomes children of all ages | `shortlist` is true and `child_policy` is `all_ages` |
| `listed.json` | 440 properties in an operator, federation or booking source | `status` is `listed` |
| `youth_hostels.json` | 214 youth hostels from the federation | `category` is `youth_hostel` |
| `by_wilaya/01.json` through `69.json` | One array per wilaya, including empty results | Filter by `wilaya_code` |
| `algeria_accommodations.geojson` | 601 mapped points | Filter for non-null latitude and longitude |
| `algeria_accommodations.sqlite` | All records in the `stays` table | Use `record_json` for nested fields |

These views overlap. Join by `id` within the snapshot. The derived views, reports and complete ZIP are generated locally. Git tracks the national JSON and CSV, coverage, photo index and photo ZIP.

**No current operating licence was independently verified.** A portfolio entry, federation page or booking listing is evidence of a property. It cannot establish a current licence, operating status or availability. Every row has `license_status=unverified` and a null licence number. There is no verified-licence subset. Confirm eligibility, prices, dates and actual operating status before booking.

The 239 additional candidates come from a business directory or OpenStreetMap alone. Keep them out of automated suggestions pending verification. In Bordj Badji Mokhtar (50), Ouled Djellal (51), Barika (60), Bir El Ater (62) and Ksar Chellala (64) only candidates were found. El Aricha (63) has an empty array. These are gaps in the sources.

## How the records were selected

- The scraper collected 1,910 named map leads and read public listings from booking, operator, business and youth-hostel directories. It checks names and mapped tags for dormitories, university housing, staff and military quarters, private housing, apartment rentals, inactive facilities and generic names. Closed federation entries are excluded. Ambiguous and rejected leads stay in the local review file.
- Coordinates are assigned using the same national and commune polygons as the attractions project. `legacy_wilaya_code` gives the former parent wilaya where applicable. The remaining 78 records have locality labels only. No city-centre coordinates were substituted. Map points can be approximate, especially for youth hostels. Check the property entrance separately.
- Matching uses source IDs, multilingual name similarity, distance and wilaya. Directory records without coordinates require compatible locality and name evidence for automatic merging. The manual decisions are in `config/`. Two hostels with the same name in Bordj Omar Driss have separate federation entries, addresses and points. IDs may change on refresh if preferred sources change.
- English, French and Arabic descriptions are short generated type and locality summaries. Translated names are kept where supplied. Contact details and mapped amenities can change. Blank fields mean unknown. CSV values that could be interpreted as spreadsheet formulas may carry a leading apostrophe. Use JSON for machine-readable phone numbers.
- `audience_inferred` suggests possible traveler groups. Eligibility is never inferred from gender. Youth hostels are visitor facilities distinct from student residences. Check membership, age rules and arrangements for minors directly. The child policy may be `all_ages`, `age_restriction`, `not_permitted`, `unknown` or `conflicting`. `minimum_child_age` is supplied where posted. An all-ages policy does not establish room capacity, supervision, crib availability or free accommodation.

## Scores

The **169 observed scores** in 18 wilayas come from public Trip.com aggregate ratings. The score with the largest review count is used when several pages match. Individual reviews are not exported. `listed_stars` is separate from the visitor average and reflects the source's classification.

For the **510 estimated scores**, display `rating_kind` next to `rating_10`. All review counts, observed scores and rating sources remain null. Each observed property has one vote. The estimate averages same-group, same-wilaya scores with six votes at an outside-wilaya group mean. That mean includes eight votes at the national observed mean. Youth hostels use the broader hostel group. There were only five rated hostels or inns and no direct federation scores in the model. Use these estimates only as rough comparisons. No estimate can qualify a property for the shortlist.

The leave-one-out mean absolute error was 1.136 points on the observed subset. This does not validate predictions for sparsely represented regions or property types. See `estimate_basis` and `reports/summary.json`.

## Sources and image rights

- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), via [Geofabrik Algeria](https://download.geofabrik.de/africa/algeria/). Preserve attribution and comply with applicable database share-alike terms.
- [Groupe HTT portfolio, pp. 12–15](https://groupe-htt.dz/pdf/catalogue_presentation_htt_fr.pdf#page=12) and [Accor Algeria](https://all.accor.com/a/en/destination/country/hotels-algeria-pdz.html) provide operator evidence. Portfolio matches were curated from the publication. An old listing may remain after closure or rebranding.
- [AFYECH](https://afyech.dz/en/hostels) provides hostel names, locations, capacity and public contacts. The directory had 241 entries. Closed, unclear and duplicate entries were filtered. Only plausible capacity values up to 500 were retained.
- [Trip.com Algeria](https://www.trip.com/hotels/country/algeria.html) supplied property facts, public map pins, review aggregates and child policies. [WinNekri](https://www.winnekri.com/holiday-rentals/guest-houses/) contributed named business listings. Per-property links are preserved. Check source terms before redistributing or using records commercially.
- [Photo credits](exports/images.json) identify 11 Wikimedia Commons JPEGs by hotel ID, with their authors, source links, licences and SHA-256 digests. Extract `exports/algeria_accommodation_photos.zip` into `accommodations/exports/`. For 185 other properties the catalogue keeps only third-party image links. These links may expire and do not grant redistribution rights. The remaining 483 properties have no image. Confirm the subject and preserve attribution before use.

## Rebuild

Run from the repository root with Python 3.13. Dependencies are shared with the attractions project. No paid API or key is required.

```powershell
python -m pip install -r requirements.txt
python -m accommodations
python -m accommodations.photos
python -m accommodations
python -m unittest accommodations.tests.test_stays -v
python -m accommodations.package
```

The first run reuses national OSM inputs in the repository's `tourist_places/data/raw/` or downloads them if absent. The lodging scraper keeps its own pages and extracted facts in `accommodations/data/raw/`. The photo collector reuses the shared Commons metadata cache. Running the builder after the photo step embeds credit links and local paths. The packager verifies both ZIPs. To rebuild from an existing cache run `python -m accommodations`. To resume downloads and reparse the directories run `python -m accommodations --collect`. Cached pages are reused. For a fresh snapshot archive the lodging cache first and recheck the manual ID links against the new sources.
