"""Editorial notes and category-based activity ideas, separate from access information."""

ROMAN_GUIDE = "https://algeriatourismguide.com/en/roman-sites-in-algeria/"
ROMAN = {
    "Q459629": "The two main streets cross at right angles. Follow the grid from the forum toward the Arch of Trajan to see how a Roman colony was laid out.",
    "Q457362": "The streets of ancient Cuicul follow a mountain ridge. The contrast between the hillside ruins and the detailed mosaics in the museum is a highlight.",
    "Q3529269": "Pines and olive trees frame the ruins along the Mediterranean shore. The ancient port preserves traces of both Punic trade and Roman settlement.",
    "Q1309744": "The remains of the headquarters building mark the Roman legionary camp of Lambaesis, where Hadrian addressed his troops in AD 128.",
    "Q858024": "The ruins near Annaba mark Hippo Regius, where Augustine served as bishop until his death in 430.",
    "Q1396850": "At Tiddis near Constantine, the hillside setting brings Roman and Berber building traditions together.",
}
HERITAGE = {
    "565": "The Casbah is a living neighbourhood above the Mediterranean. Its lanes link courtyard houses, hammams, mosques and markets.",
    "102": "The mountain ruins mark the first Hammadid capital, founded in 1007. The remains of the great mosque give a sense of the scale of the medieval city.",
    "179": "Paintings and engravings on this sandstone plateau record changes in Saharan wildlife, climate and human life over thousands of years.",
    "188": "Five fortified settlements rise above the valley. Each clusters around a mosque, with houses stepping down the slope toward the palm groves.",
}
ACTIVITIES = {
    "heritage_walk": "archaeology fort palace monument ksar",
    "architectural_observation": "religious lighthouse fort palace ksar",
    "exhibitions": "museum culture",
    "shore_walk": "beach coast",
    "landscape_viewing": "coast mountain cave geology lake waterfall dunes forest oasis viewpoint valley desert wetland nature_reserve national_park",
    "nature_observation": "forest garden park wetland nature_reserve national_park lake",
    "wildlife_observation": "zoo",
    "leisure_visit": "theme_park hot_spring",
    "market_browsing": "market",
}


def add_visit_details(row):
    row["activities_inferred"] = [
        activity
        for activity, categories in ACTIVITIES.items()
        if row["category"] in categories.split()
    ]
    row["visit_note"] = None
    row["suggested_months"] = []
    row["visit_note_source"] = None
    if row["id"] in ROMAN:
        row.update(
            visit_note=ROMAN[row["id"]],
            suggested_months=[3, 4, 5, 9, 10, 11],
            visit_note_source=ROMAN_GUIDE,
        )
    elif str(row["unesco_id"]) in HERITAGE:
        row.update(
            visit_note=HERITAGE[str(row["unesco_id"])],
            visit_note_source=f"https://whc.unesco.org/en/list/{row['unesco_id']}/",
        )
