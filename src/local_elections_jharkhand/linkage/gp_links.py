"""Link 2015 mukhiya seats to 2022 mukhiya seats, precision first.

The later analysis compares seats with and without a 2015 women's quota on
who wins in 2022. A wrong link adds noise and can bias that comparison; a
missing link only costs sample. So a doubtful pair is left unlinked.

The gp_match package decides which names match. This module supplies what is
Jharkhand's.

Blocking. A pair is a candidate only inside a block the hand-coded crosswalk
(data/manual/block_crosswalk_2015_2022.csv) says is the same in both years.
Its edges are joined into connected components, so a split (Latehar 2015
blocks 1 and 2 gave GPs to 2022's new block 4) forms one group. Blocks the
crosswalk does not cover match nothing.

Names. The Kruti Dev residue left in some 2015 names is mended (":" for रू,
¡ for ं, Latin O for 0). Qualifiers are read off and compared exactly:
  number      -1, -II, (2), नं0 2, Devanagari digits, Roman numerals
  series      गोबिन्दपुर ए / बी / सी, सिलठा-ए (Bokaro, Dumka)
  direction   the set of पूर्वी/पूरब/पू, पश्चिमी/प, उत्तरी/उ, दक्षिणी/द, मध्य/म
              stated anywhere in the name as whole tokens (उपू = north-east)
  twin        खुर्द / कलां
A qualifier stated on one side only holds the pair back unless the GP number
agrees: आसनबनी against आसनबनी-1 is a GP against a part of it.

GP number. The printed number within the block is the second fact. Some blocks
renumber their GPs, so a different number only counts against a pair. Inside a
split group it says nothing.

Not used: reservation and the winner's sex (the analysis variables) and the
winners' names (they would favor re-elected incumbents). Winners are used
only by the check.

    python -m local_elections_jharkhand.linkage.gp_links
"""

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from importlib.metadata import version

import gp_match
import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from local_elections_jharkhand.paths import CHECKS, MANUAL, RELEASE, ROOT

CROSSWALK = MANUAL / "block_crosswalk_2015_2022.csv"
REVIEW = MANUAL / "linkage_review_2015_2022.csv"
TO_REVIEW = CHECKS / "gp_links_to_review.csv"
OUT = RELEASE / "linkage"
SOURCES = {
    2015: RELEASE / "2015/mukhiya_results.parquet",
    2022: RELEASE / "2022/mukhiya_results.parquet",
}
# 96% of GPs linked by name keep their number, and 5% of other pairs in a block
# share one.
GP_NO = gp_match.Fact.from_rates("gp_no", same=0.96, other=0.05)

RESIDUE = [
    (r"ग्राम\s*पंचायत", " "),
    (r"[•|]", " "),
    (r"^\s*\d+\s*[-.]\s*(?=\D)", ""),  # list serials "01-सुण्डी"
    (r":", "रू"),
    (r"¡", "ं"),
    (r"ª", "्र"),
    (r"ाे", "ो"),
    (r"ाै", "ौ"),
    (r"(?<=[पूउदम])[Oo](?![A-Za-z])", "0"),
    (r"^30(?=\s)", "उ0"),
]
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}
NUMBER = re.compile(r"(?:नं?0?\s*-?\s*|[-\s(]|^)(\d{1,2}|I{1,3}|IV|V)\s*\)?\s*$")
# Bokaro and Dumka split GPs into lettered parts: गोबिन्दपुर ए, बी, सी; सिलठा-ए
SERIES = re.compile(r"(?:[-\s(])(ए|बी|सी|डी|ई|एफ|जी)\s*\)?\s*$")
# Direction words and the abbreviations 2015 prints (प, पू, उ, द, म; उपू is
# north-east), anywhere in the name as whole tokens. OCR forms included.
DIRECTION_TOKENS = {
    "E": "पूर्वी पूर्व पूरब पुर्व पुर्वी पूरष पू पू0 पु पु0",
    "W": "पश्चिमी पश्चिम पश्चमी पश्चम पश्‍चिमी प प0",
    "N": "उत्तरी उत्तर उ उ0",
    "S": "दक्षिणी दक्षिण द द0",
    "M": "मध्य म म0",
}
DIRECTION = {t: k for k, words in DIRECTION_TOKENS.items() for t in words.split()}
COMBINED = {"उपू": "EN", "उप": "NW", "दपू": "ES", "दप": "SW"}
TWINS = {"khurd": r"खुर्द|खूर्द|खु0$", "kalan": r"कलां|कलाँ|कला$|क0$"}
FOLDS = [
    (r"[‌‍़]", ""),
    (r"ँ", "ं"),
    (r"[ङञणनम]्", "ं"),
    (r"ी", "ि"),
    (r"ू", "ु"),
    (r"ै", "े"),
    (r"ौ", "ो"),
    (r"[शष]", "स"),
    (r"ण", "न"),
    (r"व", "ब"),
    (r"[^ऀ-ॿ]", ""),
]
MATRAS = re.compile(r"[ा-्ंः]")


def clean(name):
    text = unicodedata.normalize("NFC", name if isinstance(name, str) else "")
    for pattern, replacement in RESIDUE:
        text = re.sub(pattern, replacement, text)
    return re.sub(r"\s+", " ", text.translate(DIGITS)).strip(" -")


def tokens(name):
    return [t for t in re.split(r"[\s\-()]+", name) if t]


def qualifiers(name):
    """Number, letter series, direction and twin qualifiers in a cleaned name."""
    found = {}
    number = NUMBER.search(name)
    if number:
        token = number.group(1)
        found["number"] = ROMAN.get(token, int(token) if token.isdigit() else token)
    series = SERIES.search(name)
    if series:
        found["series"] = series.group(1)
    directions = set()
    for token in tokens(name):
        if token in COMBINED:
            directions.update(COMBINED[token])
        elif token in DIRECTION:
            directions.add(DIRECTION[token])
    if directions:
        found["direction"] = "".join(sorted(directions))
    twins = {m for m, p in TWINS.items() if re.search(p, name.replace(" ", ""))}
    if twins:
        found["twin"] = "+".join(sorted(twins))
    return found


def read(name, gp_no):
    """A printed name as a `gp_match.Name`. `gp_no` is None inside a split group."""
    text = clean(name)
    found = qualifiers(text)
    number = found.pop("number", None)
    rest = SERIES.sub(" ", NUMBER.sub(" ", text))
    words = [t for t in tokens(rest) if t not in DIRECTION and t not in COMBINED]
    return gp_match.Name(
        words=tuple(w for w in map(gp_match.letters, map(gp_match.clean, words)) if w),
        whole=gp_match.letters(gp_match.clean(text)),
        numbers=(number,) if number else (),
        qualifiers=frozenset(found.items()),
        facts={"gp_no": gp_no},
    )


def components(crosswalk):
    """Union the crosswalk's block pairs into groups; returns node -> group and
    the set of groups that join more than one block on a side (splits)."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    usable = crosswalk[~crosswalk["decision"].isin(["uncertain"])]
    usable = usable[(usable["block_no_2015"] != "") & (usable["block_no_2022"] != "")]
    for row in usable.itertuples():
        a = f"2015|{row.district}|{row.block_no_2015}"
        b = f"2022|{row.district}|{row.block_no_2022}"
        parent[find(a)] = find(b)
    nodes = list(parent)
    groups = {n: find(n) for n in nodes}
    sizes = pd.Series(list(groups.values())).value_counts()
    split = {g for g, n in sizes.items() if n > 2}
    names = {g: f"G{i:03d}" for i, g in enumerate(sorted(set(groups.values())))}
    return {n: names[g] for n, g in groups.items()}, {names[g] for g in split}


def seats(year, mapping, split):
    """Every seat, and the `Name` of each one in a crosswalked block."""
    frame = pd.read_parquet(SOURCES[year])
    frame.index = frame.index.astype(str)
    frame["group"] = [
        mapping.get(f"{year}|{d}|{'unprinted' if pd.isna(b) else int(b)}")
        for d, b in zip(frame["district"], frame["block_no"], strict=True)
    ]
    names = {
        r.Index: read(
            r.gram_panchayat,
            None if r.group in split or pd.isna(r.gp_no) else int(r.gp_no),
        )
        for r in frame[frame["group"].notna()].itertuples()
    }
    return frame, {k: n for k, n in names.items() if n.words}


def seat_keys(frame, columns):
    """District and `columns` of each row, with every missing value the same."""
    values = frame[["district", *columns]].astype(object)
    return list(values.where(values.notna(), None).itertuples(index=False, name=None))


def reviewed(seats_2015, seats_2022):
    """Pairs the hand review decided: (same, different, checked). Near misses judged
    to be one GP and links judged wrong override the names. Links sampled and judged
    right only check the matcher. A decision lapses if either printed name has been
    corrected since, because it was about the old name."""
    table = pd.read_csv(REVIEW)
    pairs = []
    for year, frame in ((2015, seats_2015), (2022, seats_2022)):
        columns = ["block_no", "gp_no", "gram_panchayat"]
        keys = dict(zip(seat_keys(frame, columns), frame.index, strict=True))
        printed = seat_keys(table, [f"{c}_{year}" for c in columns])
        pairs.append([keys.get(seat) for seat in printed])
    decided = {"same": {}, "different": {}, "checked": {}}
    for a, b, kind, decision in zip(
        *pairs, table["kind"], table["decision"], strict=True
    ):
        if a is None or b is None or decision == "unsure":
            continue
        if decision == "incorrect":
            decided["different"][a, b] = None
        else:
            decided["same" if kind == "near_miss" else "checked"][a, b] = None
    decided["checked"] = decided["checked"].keys() - decided["same"].keys()
    return tuple(list(found) for found in decided.values())


def folded(name):
    """A person's name with the spellings Hindi varies on made alike."""
    text = clean(name)
    for pattern, replacement in FOLDS:
        text = re.sub(pattern, replacement, text)
    return text


def winners_share(a, b):
    return np.array(
        [
            bool(x) and bool(y) and fuzz.ratio(x, y) >= 90
            for x, y in zip(a.map(folded), b.map(folded), strict=True)
        ]
    )


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


KEY = ["district", "block_no", "gp_no"]


def build():
    crosswalk = pd.read_csv(CROSSWALK, dtype=str).fillna("")
    mapping, split = components(crosswalk)
    (all15, left), (all22, right) = (seats(y, mapping, split) for y in (2015, 2022))
    pairs = gp_match.candidates(
        *(
            {k: {frame["group"][k]} for k in names}
            for frame, names in ((all15, left), (all22, right))
        )
    )
    same, different, checked = reviewed(all15, all22)
    links, review = gp_match.link(
        pairs, left, right, "hindi_hindi", facts=[GP_NO], same=same, different=different
    )
    by_name = gp_match.score_pairs(pairs, left, right, "hindi_hindi")
    held_out = gp_match.hold_out(by_name)

    def side_by_side(found):
        sides = []
        for side, year, frame in (("left", 2015, all15), ("right", 2022, all22)):
            columns = [*KEY, "gram_panchayat", "source_page"]
            part = frame.loc[found[side].to_list(), columns].reset_index(drop=True)
            part = part.astype({"block_no": "Int16", "gp_no": "Int16"})
            sides.append(part.add_suffix(f"_{year}"))
        rest = found.drop("left", "right").to_pandas()
        rest[["name_log_odds", "name_share"]] = rest[
            ["name_log_odds", "name_share"]
        ].round(3)
        return pd.concat([*sides, rest], axis=1)

    linked = set(links.select("left", "right").iter_rows())
    order = ["district_2015", "block_no_2015", "gp_no_2015", "gram_panchayat_2015"]
    table = side_by_side(links)
    table.insert(10, "block_group", all15.loc[links["left"].to_list(), "group"].values)
    lw = all15.loc[links["left"].to_list(), "winner"].reset_index(drop=True)
    rw = all22.loc[links["right"].to_list(), "winner"].reset_index(drop=True)
    table["winner_name_shared"] = winners_share(lw, rw)
    # benchmark: random 2022 partners within the same block group
    rng = np.random.default_rng(20151022)
    shuffled = rw.groupby(table["block_group"]).transform(
        lambda s: s.iloc[rng.permutation(len(s))].to_numpy()
    )
    shared_at_random = float(winners_share(lw, shuffled).mean())
    same_number = float(
        (table["gp_no_2015"] == table["gp_no_2022"])[
            table["link_basis"] == "name"
        ].mean()
    )
    table = table.sort_values(order).reset_index(drop=True)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "gp_2015_2022.parquet"
    table.to_parquet(path, index=False)
    side_by_side(review).sort_values(order).to_csv(TO_REVIEW, index=False)
    return {
        "linked": len(table),
        **{
            f"linked_by_{basis}": int(n)
            for basis, n in table["link_basis"].value_counts().items()
        },
        "to_review": review.height,
        "name_links_with_same_gp_no": round(same_number, 4),
        "winner_name_shared": {
            "linked": round(float(table["winner_name_shared"].mean()), 4),
            "random_in_group": round(shared_at_random, 4),
        },
        "reviewed_right": len(checked),
        "reviewed_right_and_linked": len(set(checked) & linked),
        "half_hidden_by_name_alone": held_out,
        "by_district": [
            {
                "district": district,
                "gps_2015": int((all15["district"] == district).sum()),
                "gps_2022": int((all22["district"] == district).sum()),
                "linked": int((table["district_2015"] == district).sum()),
            }
            for district in sorted(set(all15["district"]) | set(all22["district"]))
        ],
        "file": {"path": path.name, "rows": len(table), "sha256": sha(path)},
    }


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    summary = build()
    manifest = {
        "purpose": "2015 to 2022 mukhiya seat links, precision first. A link "
        "states that two GP names agree inside crosswalked blocks, not that "
        "boundaries are unchanged.",
        "matcher": {
            "gp_match": version("gp-match"),
            "preclink": version("preclink"),
            "name_share": gp_match.NAME_SHARE,
            "gp_no": {"agree": round(GP_NO.agree, 3), "differ": round(GP_NO.differ, 3)},
        },
        "inputs": {
            str(p.relative_to(ROOT)): sha(p)
            for p in [*SOURCES.values(), CROSSWALK, REVIEW]
        },
        "code_sha256": sha(__import__("pathlib").Path(__file__)),
        "summary": summary,
    }
    (OUT / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    )
    shown = {k: v for k, v in summary.items() if k != "by_district"}
    print(json.dumps(shown, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
