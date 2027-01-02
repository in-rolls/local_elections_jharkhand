"""Jharkhand's reading of names, on names from the data."""

import gp_match
import pandas as pd
import pytest

from local_elections_jharkhand.linkage import gp_links


def basis(a, b, numbers=(None, None)):
    """What a link between two lone names rests on, or why it waits for review."""
    left, right = (
        {"a": gp_links.read(a, numbers[0])},
        {"b": gp_links.read(b, numbers[1])},
    )
    links, review = gp_match.link(
        [("a", "b")], left, right, "hindi_hindi", facts=[gp_links.GP_NO]
    )
    found = links["link_basis"].to_list() + review["review_reason"].to_list()
    return found[0] if found else None


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("गंगा प्रसाद प मध्य", "गंगा प्रसाद पश्चिम मध्य"),  # प abbreviates पश्चिम
        ("बड़कागाव प", "बड़कागाँव पश्चिमी"),
        ("गुवा पू", "गुवा पूर्वी"),
        ("हल्दीपोखर (पO)", "हल्दीपोखर पश्चिमी"),  # Latin O for 0
        ("गाड़खुर्द", "गाड़ा खूर्द"),
        ("चराई 2", "चरांई 2"),
        ("झिलुआचांदडीह", "झिलुवाचांदाडीह"),
        ("खैरा ग्राम पंचायत", "खैरा"),  # 2015 Hazaribagh suffix
        (":गुडीह", "रूगुडीह"),  # Kruti Dev residue
    ],
)
def test_same_gp_links(a, b):
    assert basis(a, b) == "name"


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("गंगा प्रसाद प मध्य", "गंगा प्रसाद पूरष मध्य"),  # west against east
        ("गोबिन्दपुर ए", "गोबिन्दपुर बी"),  # letter series
        ("आसनबनी-1", "आसनबनी-2"),
        ("कुम्बाखुर्द", "कुम्बाकलां"),
        ("मखमलपुर उत्तर", "मखमलपुर दक्षिण"),
    ],
)
def test_different_gps_never_link_even_with_one_number(a, b):
    assert basis(a, b, (4, 4)) is None


def test_a_gp_and_a_part_of_it_need_the_same_number():
    assert basis("आसनबनी", "आसनबनी-1") == "one_sided_qualifier"
    assert basis("आसनबनी", "आसनबनी-1", (4, 5)) == "one_sided_qualifier"
    assert basis("आसनबनी", "आसनबनी-1", (4, 4)) == "name_and_gp_no"


def test_a_weak_spelling_needs_the_same_number():
    assert basis("चिरुत", "चिरूवा", (73, 21)) != "name"
    assert basis("उडिक़", "उड़िकेल") == "weak_name"
    assert basis("उडिक़", "उड़िकेल", (4, 4)) == "name_and_gp_no"


def test_a_review_decision_lapses_when_the_name_is_corrected():
    review = pd.read_csv(gp_links.REVIEW)
    seats = []
    for year in (2015, 2022):
        columns = {f"{c}_{year}": c for c in ("block_no", "gp_no", "gram_panchayat")}
        frame = review[["district", *columns]].rename(columns=columns)
        seats.append(frame.set_index(frame.index.astype(str)))
    same, different, checked = gp_links.reviewed(*seats)
    assert len(different) == 1
    assert same
    assert checked
    wrong = review.index[review["decision"] == "incorrect"][0]
    seats[0].iloc[wrong, seats[0].columns.get_loc("gram_panchayat")] = "another name"
    assert gp_links.reviewed(*seats)[1] == []
