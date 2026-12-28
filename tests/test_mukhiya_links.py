"""A gazette row and its linked outcome each count once."""

import pandas as pd

from local_elections_jharkhand.parse.form23 import review
from local_elections_jharkhand.paths import RELEASE


def test_dumka_number_from_page_12():
    heads = pd.read_parquet(RELEASE / "2015/mukhiya_results.parquet")
    page = heads.query("district == 'Dumka' and source_page == 12 and block_no == 9")
    corrected = review(page, "2015").sort_values("row_y0")
    assert corrected["gp_no"].tolist() == list(range(1, 18))
    assert corrected.iloc[[2, 7]]["reserved_woman"].tolist() == [0, 1]


def test_linked_seat_coverage():
    from local_elections_jharkhand.linkage.linked_seats import linked_seats

    pairs = linked_seats()
    assert len(pairs) == 3938
    assert pairs["block_no_2015"].isna().sum() == 23
    quota = pairs["reserved_woman_2015"]
    assert (quota.eq(1).sum(), quota.eq(0).sum(), quota.isna().sum()) == (
        2036,
        1870,
        32,
    )
    row = pairs.query(
        "district_2022 == 'Dumka' and block_no_2022 == 9 and gp_no_2022 == 8"
    )
    assert row["reserved_woman_2015"].tolist() == [1]
    assert row["reviewed_gp_no_2015"].tolist() == [8]
