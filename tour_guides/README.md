# Tour guides

[National JSON](exports/algeria_tour_guides.json) · [CSV](exports/algeria_tour_guides.csv) · [Coverage](exports/coverage.csv)

This sample includes 41 public guide profiles with advertised service areas in 24 wilayas. Sources include [PG.WORLD](https://pg.world/countries/algeria/guides), [tourHQ](https://www.tourhq.com/algeria/tour-guides), [ToursByLocals](https://www.toursbylocals.com/tour-guides/algeria) and [Algeria Tourism Guide](https://algeriatourismguide.com/en/guides/). Only the first public result pages were used. PG.WORLD returned HTTP 403 for the second page.

Run `python -m tour_guides` from the repository root. Public profile titles, selected listings and service-area labels supply the locations. The importer keeps only areas that can be assigned to a wilaya. Broad geographic regions and foreign destinations are omitted. Languages are listed when parsed. An empty list indicates missing data. Use the profile link to check availability, credentials and actual service areas.

`wilaya_codes` indexes advertised coverage. A guide can appear in multiple wilaya files, so summing their counts will overstate national profile counts. IDs refer to profiles. Two platforms may represent the same person. No residential coordinates or personal contact details are exported.
