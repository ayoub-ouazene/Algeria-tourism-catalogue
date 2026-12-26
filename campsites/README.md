# Campsites and desert camps

[National JSON](exports/algeria_campsites.json) · [CSV](exports/algeria_campsites.csv) · [Coverage](exports/coverage.csv)

Four of the 16 records have an operator or editorial source. These are [Wafi Bivouac](https://www.waficompany.com/wafi-bivouac/), [Camping SMAHI](https://www.camping-smahi.dz/contact.html), [Le Jardin des Sables](https://www.lejardindessables.net/hebergement-dianet-sahara/) and [Petit Vichy](https://kherdja.com/listing/petit-vichy-un-camping-familial-niche-dans-une-baie-naturelle-a-tipaza/). A desert camp base can organize trips without offering an individual tent pitch. Confirm the accommodation type directly.

The 12 `map_candidate` entries have only OpenStreetMap evidence. Keep them out of confirmed overnight recommendations. Public access, permission, season, facilities, licence and availability are unverified for this collection. Coordinates are omitted if a reviewed map feature is unavailable.

Run `python -m campsites` from the repository root. The national map scan yielded 173 named camping leads. The builder accepts only selected IDs with corresponding names, skipping generic wild spots, scout and staff facilities, and entries with restricted access or closure tags. Review new IDs in `__main__.py` before expanding this list. The four external references were reviewed manually and need periodic rechecking.
