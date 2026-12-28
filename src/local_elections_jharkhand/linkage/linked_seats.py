"""Attach each released link to exactly one seat in each year."""

import pandas as pd

from local_elections_jharkhand.paths import MANUAL, RELEASE

KEY = ["district", "block_no", "gp_no", "gram_panchayat", "source_page"]


def linked_seats():
    """Return both years' seat fields with year suffixes and the link scores.

    Keep the release keys for joins to the inferred tables. Report the reviewed
    2015 number separately so the same code works before and after a rebuild.
    """
    links = pd.read_parquet(RELEASE / "linkage/gp_2015_2022.parquet")
    for year in (2015, 2022):
        seats = pd.read_parquet(RELEASE / str(year) / "mukhiya_results.parquet")
        # Deoghar's missing block number matches its null counterpart in pandas.
        links = links.merge(
            seats.add_suffix(f"_{year}"),
            on=[f"{name}_{year}" for name in KEY],
            how="left",
            validate="one_to_one",
            indicator=True,
        )
        if not links.pop("_merge").eq("both").all():
            raise ValueError(f"Unmatched {year} link endpoint")

    fixes = pd.read_csv(MANUAL / "2015/identifier_corrections.csv")
    source = ["source_path", "source_page", "seat_id_raw"]
    fixes = fixes[[*source, "gp_no"]].rename(columns={"gp_no": "reviewed_gp_no"})
    links = links.merge(
        fixes.add_suffix("_2015"),
        on=[f"{name}_2015" for name in source],
        how="left",
        validate="many_to_one",
    )
    links["reviewed_gp_no_2015"] = (
        links["reviewed_gp_no_2015"].astype("Int16").fillna(links["gp_no_2015"])
    )
    return links
