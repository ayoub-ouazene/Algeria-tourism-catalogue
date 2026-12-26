# Algeria tourism catalogue

The 26 December 2026 snapshot covers all 69 wilayas. The project uses public sources and requires no paid API or key. Coverage varies by wilaya. The collection is incomplete and has not been field verified.

All paths in this guide are relative to `tourist_places/` except Python commands, which run from the repository root.

## Project layout

| Folder | Contents |
| --- | --- |
| `./` | Catalogue builder, matching, quality checks, ratings, photo handling and packaging |
| `collectors/` | Download and parsing code for individual sources |
| `config/` | Curated adventure sites, rating matches, supplementary ratings and photo selections |
| `exports/` | Published datasets, photo archive and locally generated formats |
| `docs/` | Source credits and reuse terms |
| `tests/` | Regression and integration tests |
| `data/` and `reports/` | Local downloads, review queues and build reports |

The builder resolves paths in `paths.py`.

## Choose an export

For 228 places, `mapped_details` includes extra OpenStreetMap facts such as the operator, type of ruins, religion or surface. Values preserve the source tags. The `activities_inferred` list suggests interests from a category. It cannot establish access, accessibility, trip difficulty or permission to visit.

Ten places have an editorial `visit_note` and a direct `visit_note_source` from [UNESCO](https://whc.unesco.org/en/statesparties/dz) or the [Algeria Tourism Guide](https://algeriatourismguide.com/en/roman-sites-in-algeria/). For six Roman sites, `suggested_months` gives seasonal suggestions from the guide as month numbers. An empty array means there is no sourced recommendation. Opening dates can differ.

Git includes the main JSON and CSV, the photo ZIP and index, and the Wikipedia excerpts. Use `exports/algeria_tourism.json` directly after cloning. Filter by `wilaya_code`, `selection_reason` or `adventure` for smaller selections. See [Rebuild](#rebuild) for the remaining exports.

Extract `exports/algeria_photos.zip` into `exports/` to use the indexed JPEGs offline. The ZIP includes a copy of `images.json`. The loose photos stay local. After installing dependencies, `python -m tourist_places.photos --restore` can download any missing JPEGs from the indexed sources.

| File | Use |
| --- | --- |
| exports/highlights.json | Start here for trip suggestions. Each of the 139 entries has a selection reason. |
| exports/adventures.json | 43 destinations with a reason to visit, estimated effort, approach, circuit, planning notes and a source. |
| exports/corroborated.json | 307 places in 51 wilayas with evidence from multiple publishers. |
| exports/algeria_tourism.json | All 1,088 records, including 781 candidates with weaker evidence. Nested language and provenance fields. |
| exports/images.json | Photo credits, sources and checksums by place ID. Corresponding files are in exports/images/. |
| reports/missing_photos.csv | Places without a selected photo. |
| reports/rating_model.json | Review counts by category and validation scores. |
| exports/algeria_tourism.csv | UTF-8 with BOM for spreadsheet import. Import wilaya codes as text to preserve leading zeros. |
| exports/algeria_tourism.sqlite | Query places, sources and articles. The record_json field retains the full nested record. |
| exports/algeria_tourism.geojson | WGS84 points as longitude followed by latitude. |
| exports/rated_places.csv | 131 places with attributable visitor review averages in 14 wilayas. |
| exports/wikipedia_excerpts.json | Longer article excerpts for 409 places. Join on id, then language. Preserve credits and licenses. |
| exports/by_wilaya/01.json through 69.json | Same screened records grouped by the 69-wilaya layout. |
| exports/coverage.csv and reports/summary.json | Counts, ratings coverage and publication status. |
| reports/tourism_office.csv | 350 directory mentions with their source and match status. Some cover whole regions or several places. |
| reports/rating_mismatches.json | Withheld rating matches and reasons. |
| data/needs_review/places.json | 4,726 unpublished leads with weak, conflicting, generic or potentially duplicated entries. Local workspace only. |
| data/rejected/excluded.csv | Explicit exclusions and geographic failures after initial feature filtering. Local workspace only. |

Read [source credits and licenses](docs/SOURCES.md) before reuse. The complete package is `exports/algeria_tourism.zip`. The smaller `exports/algeria_photos.zip` contains the photo directory and credit index.

## Selecting destinations

Use `selection_reason` for a shortlist. It covers documented outdoor destinations, World Heritage sites, national parks, corroborated tourism office selections and corroborated places with a visitor rating of at least 8.6 from at least 100 recorded reviews. A high estimate alone cannot qualify a place. The shortlist and adventure files overlap. Deduplicate by `id`.

Treat `adventure` entries separately when building an itinerary. The effort and access notes are editorial estimates for the wider visit. An area marker may be far from the trailhead. A circuit's time and elevation figures apply to that circuit as a whole. Check current access, permits, seasonal conditions, transport and guide requirements locally before suggesting a route. Exclude specialist activities from general trips. No route was verified. See [current regional travel advice](https://www.gov.uk/foreign-travel-advice/algeria/safety-and-security).

## Ratings

Every published place has a `rating_10`. Always display `rating_kind` alongside it.

- **Observed** covers 131 places in 14 wilayas. The score equals twice the original five-star average. `visitor_rating_10` holds this value. `review_count` is the exact count when available. `review_count_display` preserves rounded counts.
- **Estimated** covers 957 places. `visitor_rating_10`, original stars, review counts and rating sources stay null. The model averages observed scores for the same category, adding five votes at the related-category average. That average uses other categories in the same family plus eight votes at the global average. Each observed place counts once. The result is rounded to one decimal. Sites in the same category receive the same estimate. Avoid ranking them against one another by that value.
- `estimate_basis` gives sample sizes and family. Confidence is marked moderate for 10 or more direct peers and low otherwise. These labels describe evidence volume. Holding out each observed site in turn gave a mean absolute error of 0.332 points versus 0.391 for the global mean. Only one mountain had a measured score. The test gives limited evidence for remote destinations.

## Photos

Join each record's `id` to the matching key in `images.json`. Resolve `image_path` relative to the exports directory. The filename follows `images/<id>.jpg`. The `image` object carries the source page, credit, license, dimensions, SHA-256 and match method. Missing photos remain null. The Drive fields stay null until a verified upload is recorded.

Images come from Wikimedia Commons. The matches use Wikidata, a place listing or a curated filename. Some are historic views or show a feature within a larger area. The files passed decoding and duplicate checks. Each subject still needs visual review before public release. Keep credits with the photos.

## Interpreting the fields

- `rating_provider`, `rating_source`, `rating_as_of`, `rating_retrieved` and `rating_distance_m` describe evidence and timing. The distance is to the nearest source point in the matched group. A zero can also indicate that the rating publisher supplied the only point. Some ratings lack a publisher date. Figures are snapshots and can change.
- `status` measures evidence for the place identity. A corroborated place has support from multiple publishers, which may share underlying data. This does not guarantee the location, tourism suitability, safety, public access or current opening. Candidates are useful for discovery and require further checks. Review records stay out of the trip exports.
- `wilaya_code` follows the new national layout. `legacy_wilaya_code` maps each new wilaya to its previous parent in the 58-wilaya layout. A cross-border feature is assigned by one representative point. Eight places have no unique commune polygon match.
- `coordinate_role` indicates a broad area or mapped feature. Points can be inside a polygon, offshore or in a remote area. They are unsuitable as routing entrances without a separate check. Distinct features inside a park or archaeological site can have separate records. Group these before scheduling a visit.
- `name` is the display fallback. `names` contains supplied Arabic, French and English labels where available. Missing labels remain null. `description_basis` identifies sourced descriptions and short localized summaries generated from place type and location. Wikipedia excerpts are stored separately.
- `audience_inferred` lists interests, experience and potential family audiences. It does not establish age limits or accessibility. No gender restrictions are inferred. Visit durations are category estimates. Access, price, mapped difficulty and hours are left empty without evidence. Use `effort_estimate` for editorial difficulty.
- IDs come from the primary source and can change if stronger evidence becomes available. Use the source links and aliases to reconcile refreshes. A missing site may be unlabelled, absent from the sources, outside a selected category or awaiting review.

## Rebuild

Python 3.13 was used on Windows. Dependencies are already available in this workspace. On another computer install them in a virtual environment. Run these commands in the project directory.

```powershell
python -m pip install -r requirements.txt
python -m tourist_places
python -m tourist_places.photos
python -m tourist_places
python -m unittest -v
python -m tourist_places.package_exports
```

For an offline rebuild with existing inputs, run `python -m tourist_places` once. The optional photo step reads the first export, downloads missing photos and updates the index. Run the builder again to include new credits and paths. The ZIP builder verifies both archives. For a data-only build, skip the photo step and second build. Tests and packaging require all indexed JPEGs locally.

The default run reuses local data in `data/raw/` and downloads missing inputs. `python -m tourist_places --refresh` archives the previous cache under `data/` and downloads new snapshots. Each archived version uses additional disk space. A refresh needs internet access and may take several minutes. `--skip-articles` skips downloading the optional excerpt collection if absent.

For a targeted retry, run `python -m tourist_places.collectors.articles`, `python -m tourist_places.collectors.voyage` or `python -m tourist_places.collectors.ratings`, then rebuild the catalogue. Check `data/raw/*errors.json` after a refresh. Review changed place IDs against the photo index before packaging.

The OSM reader handles named nodes, ways and multipolygon areas. It applies a tourism feature filter, intersects points with administrative polygons, matches sources by identifier and distance or compatible names and distance, then checks categories and access. `quality.py` contains audited duplicates and exceptions. Review `config/supplementary_ratings.json`, `config/rating_matches.json` and `catalog.py` when a publisher changes an identifier. The ratings collector fetches public list and detail pages for those mapped slugs. Unmapped ratings stay out of the catalogue.

Example query for the highest visitor averages among corroborated places in Algiers with at least 100 reviews.

```sql
SELECT name, category, rating_10, review_count, rating_source
FROM places
WHERE wilaya_code = '16' AND status = 'corroborated'
  AND review_count >= 100
ORDER BY rating_10 DESC, review_count DESC;
```
