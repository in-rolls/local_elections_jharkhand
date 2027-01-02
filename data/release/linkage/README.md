# 2015 to 2022 mukhiya seat links

| File | Row |
| --- | --- |
| `gp_2015_2022.parquet` | a 2015 mukhiya seat paired with its 2022 seat |
| [`block_crosswalk_2015_2022.csv`](../../manual/block_crosswalk_2015_2022.csv) | the hand-coded block crosswalk the links stay inside |
| [`linkage_review_2015_2022.csv`](../../manual/linkage_review_2015_2022.csv) | links and near misses judged by hand |
| [`gp_links_to_review.csv`](../../checks/gp_links_to_review.csv) | pairs that win on both sides without enough evidence |
| `MANIFEST.json` | input and output hashes, matcher settings, every number below |

Each side carries its seat key (`district`, `block_no`, `gp_no`, suffixed
`_2015` / `_2022`), the GP name as printed, and the source page.
`name_log_odds` is the log of how much likelier the two spellings are for one
name than for two unrelated names. `name_share` divides it by the best score
the shorter name could reach. `winner_name_shared` is the check below. A link
states that two GP names agree inside crosswalked blocks; it is not an official
identifier or proof of unchanged boundaries.

`link_basis` says what a link rests on:

| `link_basis` | Links | Meaning |
| --- | ---: | --- |
| `name` | 3,947 | `name_share` is at least 0.5, and neither name has a word, number or direction the other lacks |
| `name_and_gp_no` | 72 | the name alone falls short, and both gazettes print the same GP number in the block |
| `reviewed` | 22 | a near miss that the hand review judged to be one GP |

The use is a comparison of seats with and without a 2015 women's quota on who
wins in 2022. A wrong link adds noise and can bias it; a missing link only costs
sample. Doubtful pairs are left unlinked.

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

[gp_match](https://github.com/in-rolls/gp_match) decides, with the rules every
state can share: numbers and directions must be equal, the other letters are
scored by how often Hindi spellings swap them, and each GP must be the other's
best candidate. Jharkhand adds:

- **Mended text.** Kruti Dev residue (":" for रू), and OCR's 30 for उ0.
- **Qualifiers.** Numbers (-1, -II, (2), नं0 2), letter series (गोबिन्दपुर
  ए/बी/सी), directions and their abbreviations (प, पू, उ, द, म, उपू), and
  खुर्द/कलां.
- **The printed GP number as a second fact.** 96% of GPs linked by name
  keep their number, and about 5% of other pairs in a block share one. It counts
  for or against a pair but never links two different names by itself. It is
  ignored inside the split group.
- **Reviewed pairs.** A decision lapses if either printed name has been
  corrected since, because it was about the old name.

Not used: reservation, the winner's sex, winner names.

## Results

4,041 links. The earlier matcher made 3,938. The new one adds 105 and drops 2
(नगंवा/नगवां and बैहरी/बहेरी in Hazaribagh 9, now listed for review). Of the added
pairs, 34 have a list number after the name in 2015 (चापुड़िया-02), 12 have उत्तर
damaged by the 2015 font (उÙार), and 22 are near misses the hand review had
already judged right.

| District | 2015 GPs | 2022 GPs | Linked |
| --- | ---: | ---: | ---: |
| Bokaro | 245 | 249 | 244 |
| Chatra | 154 | 151 | 151 |
| Deoghar | 194 | 194 | 194 |
| Dhanbad | 256 | 256 | 256 |
| Dumka | 206 | 206 | 206 |
| East Singhbhum | 230 | 231 | 228 |
| Garhwa | 187 | 189 | 184 |
| Giridih | 330 | 344 | 314 |
| Godda | 201 | 197 | 196 |
| Gumla | 158 | 159 | 158 |
| Hazaribagh | 253 | 250 | 243 |
| Jamtara | 118 | 118 | 118 |
| Khunti | 86 | 86 | 74 |
| Koderma | 107 | 105 | 99 |
| Latehar | 110 | 115 | 110 |
| Lohardaga | 66 | 66 | 66 |
| Pakur | 0 | 125 | 0 |
| Palamu | 283 | 265 | 263 |
| Ramgarh | 125 | 125 | 125 |
| Ranchi | 305 | 305 | 305 |
| Sahebganj | 166 | 155 | 154 |
| Seraikela Kharsawan | 135 | 132 | 131 |
| Simdega | 10 | 94 | 10 |
| West Singhbhum | 217 | 217 | 212 |

## Checks

**Hand review.** Of 215 links that the review sampled and judged right (names
unchanged since), 214 are linked. The one link it judged wrong is not.

**Hidden GPs.** With half the GPs on each side hidden, many have no true partner
left to find. By name alone, 7 of 2,928 links (0.2%) were ones the full lists
don't make.

**Winners.** Whether the 2015 and 2022 winners share a name (re-election or a
namesake) uses nothing from the GP names: 9.7% of links do, against 0.8% of
random pairs in the same block group.

```sh
make links
```
