# 2015 to 2022 mukhiya seat links

| File | Row |
| --- | --- |
| `gp_2015_2022.parquet` | a 2015 mukhiya seat paired with its 2022 seat |
| [Block crosswalk](../../manual/block_crosswalk_2015_2022.csv) | the hand-coded block crosswalk the links are blocked on |
| [Review](../../manual/linkage_review_2015_2022.csv) | 263 links and 39 near-misses scored by Claude |
| `MANIFEST.json` | input and output hashes, matcher settings, release summaries |

Each side carries its recorded identifiers (`district`, `block_no`, `gp_no`, suffixed
`_2015` / `_2022`), the GP name as printed and folded, and the source page.
`name_score` is the folded-name similarity, `serial_agrees` whether the printed
GP numbers agree, `score` preclink's weighted score, `link_rule`
(`exact_folded_name` or `fuzzy_name`), `qualifiers` (number, letter series,
direction, खुर्द/कलां as read), and `winner_name_shared` (the check below). A
link states that two GP names agree inside crosswalked blocks; it is not an
official identifier or proof of unchanged boundaries.

The use is a comparison of seats with and without a 2015 women's quota on who
wins in 2022. Missing links can change the comparison. Pakur has no links and
Simdega has only 10 of 94 seats in 2022. Doubtful pairs are left unlinked.

## Joining the released tables

```python
from local_elections_jharkhand.linkage.linked_seats import linked_seats

pairs = linked_seats()
print(pairs["reserved_woman_2015"].value_counts(dropna=False))
# 2,036 reserved, 1,870 open on this dimension, 32 unknown
```

Within each year match on district, block number, GP number, the original
`gram_panchayat` and `source_page`. Require exactly one seat per endpoint.
Pandas matches nulls. In SQL use `IS NOT DISTINCT FROM` for the block number
to keep all 23 Deoghar links with unprinted 2015 block numbers.

Using the first three fields alone in pandas gives 3,939 rows. Even adding
the page counts the same 2022 outcome under both 2015 quota statuses in
[Dumka](../../README.md#coverage-and-known-problems). Use `reviewed_gp_no_2015`
for the corrected number and keep `gp_no_2015` for joins within this release.
The original score and serial agreement describe the release as built.

## Block crosswalk

Built from the GP lists of both years, not from block numbers: for every 2015
block, the share of its GP names with a ratio ≥ 90 match in each 2022 block of
the district, beside each block's printed name and where that name came from
(`name_source_*`: the identifier, the gazette's samiti rows, a page heading, or
`not_printed`). Every block whose overlap was weak or whose names disagreed was
read by eye. 266 rows:

| Decision | Rows | Blocks |
| --- | ---: | --- |
| same | 254 | including Latehar's renumbered blocks (2015 4→5, 5→6, 6→9, 7→8, 8→7, 9→10) and Deoghar's 2015 block whose number is not printed (the 23 GPs of 2022 देवघर, in the same order) |
| renamed | 1 | Hazaribagh 9: सदर (Sadar) in 2015, हजारीबाग in 2022 |
| split | 4 | Latehar 2015 बरवाडीह (1) and गारू (2) each gave GPs to 2022's new सरयू (4); the five blocks form one matching group |
| uncertain | 7 | the six Pakur blocks (no 2015 rows: the 2015 PDF prints no GP identifiers) and one garbled 2015 Bokaro row |

Block numbers otherwise agree in every district. (An earlier note here said
Dhanbad renumbered its blocks; it did not. The 2015 table attached Dhanbad's
page headings one block late, which the parser now corrects.)

## Matching

preclink 1.2.0: `block(on="block_key", crosswalk=...)` maps each year's block to
its crosswalk group; `score` with a place-name comparison (weight 0.97) and a
serial comparison (0.03); `filter(min_score, margin=0.05)`; `decide("hungarian")`.

- Names are folded (nukta, chandrabindu → anusvara, nasal + virama →
  anusvara, long/short vowels, श/ष → स, ण → न, व → ब, Kruti Dev residue) and
  scored as the larger of the folded ratio and the skeleton ratio with the
  matras stripped, less 5 points.
- Qualifiers must agree, and one stated on only one side vetoes: numbers
  (-1, -II, (2), नं0 2), letter series (गोबिन्दपुर ए/बी/सी), directions as the
  set of पूर्वी/पश्चिमी/उत्तरी/दक्षिणी/मध्य and their 2015 abbreviations
  (प, पू, उ, द, म, उपू) anywhere in the name, खुर्द/कलां.
- A name that is a short strict prefix of the other is vetoed (truncated 2015
  cells).
- The printed GP serial is a weak tie-breaker: weight 0.03, so it can only
  reorder candidates whose names score within 0.03, ignored inside the split
  group, and unable to lift a name below the threshold. GPs are renumbered
  between elections (Palamu block 15 lost 7 GPs), so the serial cannot be a
  basis on its own.
- Name threshold 0.80, chosen from the review. Not used: reservation, the
  winner's sex, winner names. GPs with a blank name are not linked, and no
  number-only rule is used.

## Results

3,938 links (3,609 identical after folding, 329 fuzzy).

| District | 2015 GPs | 2022 GPs | Linked |
| --- | ---: | ---: | ---: |
| Bokaro | 245 | 249 | 243 |
| Chatra | 154 | 151 | 146 |
| Deoghar | 194 | 194 | 191 |
| Dhanbad | 256 | 256 | 246 |
| Dumka | 206 | 206 | 203 |
| East Singhbhum | 230 | 231 | 213 |
| Garhwa | 187 | 189 | 182 |
| Giridih | 330 | 344 | 312 |
| Godda | 201 | 197 | 194 |
| Gumla | 158 | 159 | 155 |
| Hazaribagh | 253 | 250 | 223 |
| Jamtara | 118 | 118 | 102 |
| Khunti | 86 | 86 | 74 |
| Koderma | 107 | 105 | 95 |
| Latehar | 110 | 115 | 108 |
| Lohardaga | 66 | 66 | 60 |
| Pakur | 0 | 125 | 0 |
| Palamu | 283 | 265 | 263 |
| Ramgarh | 125 | 125 | 123 |
| Ranchi | 305 | 305 | 304 |
| Sahebganj | 166 | 155 | 148 |
| Seraikela Kharsawan | 135 | 132 | 131 |
| Simdega | 10 | 94 | 10 |
| West Singhbhum | 217 | 217 | 212 |

## Review of the links

The review file lists Claude as reviewer. Of 263 sampled pairs, 247 still
match on district and both years' block and GP numbers. The 2015 name text
changed for 34 of those pairs, including all six marked unsure. The table
uses today's score bands and counts unsure as incorrect.

| Band (name score) | Links | Reviewed | Marked correct |
| --- | ---: | ---: | ---: |
| exact after folding | 3,609 | 122 | 117 |
| fuzzy 0.95–1.00 | 242 | 39 | 38 |
| 0.90–0.95 | 17 | 16 | 16 |
| 0.85–0.90 | 26 | 26 | 26 |
| 0.80–0.85 | 44 | 44 | 44 |
| **All** | 3,938 | 247 | 241 |

Weighting each band's share marked correct by its share of the release
gives 96.09%. The manifest also averages the bands' lower Wilson limits
(90.46%). Neither calculation establishes current precision. The review
helped set the threshold and veto rules, and the names have since changed.
A fresh sample of the current links would be needed for independent validation.

What the review changed: one incorrect link (Sahebganj 2015 गंगा प्रसाद प
मध्य to 2022 गंगा प्रसाद पूरष मध्य, where प is पश्चिम) led to reading direction
abbreviations anywhere in a name and the OCR form पूरष; and the 0.75–0.80 band
held five pairs whose 2015 name was cut off (unsure), which set the threshold at
0.80 and added the prefix veto.

The original review also covered 39 near-misses (33 marked correct and
6 unsure). Fifteen of these pairs now link by their recorded numbers.
Those 39 cannot tell us how many more links a lower threshold would add today.

## Winner-name check

Winner names were left out of the matching rule. The check compares names
at a folded ratio of at least 90, then shuffles 2022 partners within block
groups for comparison.

| Links | Winner name shared |
| --- | ---: |
| all 3,938 | 9.73% |
| identical folded GP names (3,609) | 9.89% |
| fuzzy GP names (329) | 7.90% |
| random pairs in the same block group | 0.84% |

Both kinds of links share winner names more often than shuffled pairs.
Names alone cannot establish reelection or unchanged boundaries.

```sh
make links
```
