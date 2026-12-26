# Travel agencies

[National JSON](exports/algeria_travel_agencies.json) · [CSV](exports/algeria_travel_agencies.csv) · [Coverage](exports/coverage.csv)

The snapshot has 4,017 listings in 61 wilayas. Prefer the 34 branches on [ONAT's website](https://www.onat.dz/Agencies) and 53 businesses listed by the [Tlemcen tourism directorate](https://www.dta-tlemcen.dz/catalogue_detail.php?id=104&lg=fr&r=agences_de_tourisme_et_de_voyage) when official publication matters. Ten of those 53 also matched a directory entry. A listing does not establish current licence status.

| Evidence | Meaning |
|---|---|
| `operator_branch` | ONAT branch and public business contacts. Branch names were matched to wilayas manually. |
| `tourism_directorate` | Listed by the Tlemcen tourism directorate. |
| `directory_and_directorate` | Same normalized business name and wilaya in both directories. Follow `tourism_directorate_url` for the second source. |
| `directory_and_map` | One exact normalized name and wilaya match with a named OpenStreetMap travel office. Coordinates are provisional. |
| `directory_candidate` | Travel-related listing with no independent match in these data. |

Run `python -m travel_agencies` from the repository root. The collector reads all numbered pages of [Dalil](https://www.dalil.travel/agences), checks for travel-related names or advertised services, excludes unrelated businesses and unknown locations, and removes repeated profile URLs. It groups normalized names within a wilaya after stripping a common French agency prefix. It prefers a directory badge, then a larger review count. This may combine branches or leave spelling variants. ONAT entries come from the operator directly.

For 2,805 entries, `visitor_rating_10` doubles a five-star average attributed to Google by Dalil. The source is the directory card, with no direct Google review retrieval. Badges are copied as displayed. Other scores remain empty. The wilaya describes the listing's office location. Destinations served are unknown.
