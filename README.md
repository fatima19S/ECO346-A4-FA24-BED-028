# ECO346 Assignment 4: Foreign remittances across Pakistan's districts
**Student:** FA24-BED-028 | **Language:** Python (geopandas, mapclassify) | **Focus district:** Swabi (dist_code 128), k = 28

Install dependencies with `pip install -r requirements.txt`. Run `python code/analysis.py` from the repository folder (needs internet; every file is read directly from the course repository). It prints every number below and writes the figures into `figures/`. A household "receives foreign remittances" if `hh_inc_remit_for > 0`; the 19 households with a missing value are left out of every share.

## Q1. District shares and the join
**1.1** Survey-weighted share of households receiving foreign remittances (weight `hhweight`) and household counts are computed for all 126 PSLM districts (`figures/district_shares.csv`).

**1.2** Joined to the district map on `dist_code`: **126** of the 133 map units receive a value (the other 7 are not surveyed). **7** districts have fewer than 50 households. **43** districts have a share of exactly zero.

## Q2. When quantiles break down
**2.1** Five-class quantile break values (upper bounds, % of households): **0, 0.77, 3.62, 9.57, 37.68**. Class sizes are 43, 8, 25, 25, 25 districts.

*What goes wrong and why:*
The first class contains 43 districts rather than the roughly 25 expected in each class. The second contains only eight. This happens because 34.1% of districts have exactly zero recorded receipt, and identical values cannot be split meaningfully across different classes. Five breaks still exist, but the classes are not equally populated.

**2.2** Map: `figures/q2_own_vs_fisher_jenks.svg` (left: my classification; right: Fisher-Jenks; same palette; gray = not surveyed; dot = fewer than 50 households; Albers equal-area conic).

| Classification | Class break values (upper bounds, %) |
|---|---|
| My own: class 1 = exactly zero, classes 2 to 5 = quartiles of the non-zero districts | 0, 1.98, 5.26, 11.80, 37.68 |
| Fisher-Jenks, 5 classes | 2.75, 8.39, 15.84, 25.89, 37.68 |

District counts: own = 43, 21, 21, 20, 21; Fisher-Jenks = 71, 28, 16, 6, 5.

**2.3** *Defend my classification against Fisher-Jenks (max 80 words):*
I separated zero values from positive values because a district with no observed recipients should be distinguishable from one with some recipients. Quartiles then divide the positive districts into roughly equal groups. Fisher–Jenks instead minimizes variation within classes, but its lowest class combines zero and positive shares. My approach makes the distinction clearer, although its positive classes do not necessarily minimize within-class variation.

## Q3. Province against district
**3.1** Weighted provincial shares (Islamabad grouped with Punjab):

| Province | Share (%) |
|---|---|
| Khyber Pakhtunkhwa | 12.7 |
| Punjab (incl. Islamabad) | 5.6 |
| Sindh | 0.3 |
| Balochistan | 0.4 |

**3.2** Map: `figures/q3_province_vs_district.svg` (district map beside province map, one common color scale from 0 to 37.7%).

**3.3** *What the province map hides, naming at least one district (max 80 words):*
Provincial averages hide differences between districts. For example, Punjab has a weighted share of 5.6%, but Gujrat reaches 29.1%. Similarly, Hangu records 37.7% while Lakki Marwat records only 1.8%, despite both belonging to Khyber Pakhtunkhwa, whose average is 12.7%. The province map therefore conceals local concentrations and low-receipt areas.

## Q4. Focus district: Swabi
**4.1** Share = **21.3%**; households in the file = **158**; Fisher-Jenks class = **4** (classes: 1 = 0 to 2.75, 2 = to 8.39, 3 = to 15.84, 4 = to 25.89, 5 = to 37.68).

**4.2** *Does a district share of zero mean no household there receives money from abroad, and what does this mean for my focus district? (max 80 words):*
A zero share means no household with a valid response in the district sample reported receiving foreign remittances. It does not prove that nobody in the entire district receives them. Swabi has a positive weighted estimate of 21.3% based on 158 households, but this is still a survey estimate rather than an exact population percentage.

## Q5. Critique and redesign
**Three weaknesses of my Fisher-Jenks map (Chapter 7 checklist):**
1. The lowest Fisher–Jenks class combines zero and positive shares, obscuring an important distinction.
2. Small-sample districts are marked, but the map does not communicate the uncertainty of their estimates.
3. Large geographic districts attract more visual attention, and the class colors conceal numerical differences between districts within the same class.

**Redesigned figure:** `figures/q5_redesign_intervals.svg` (districts sorted by share, with approximate 95% intervals; districts with fewer than 50 households in red; Swabi circled).

*What the redesign shows that the original hides, and what it gives up (max 150 words):*
The redesigned dot plot shows each district’s estimated share and an approximate 95% uncertainty interval instead of assigning only a color class. Red markers identify districts with fewer than 50 households. Their median interval width is 9.8 percentage points, compared with 7.1 across all districts. Swabi is highlighted, with an approximate interval of 15.5% to 28.6%. This makes it easier to see uncertainty and differences within the original classes. The intervals use the Wilson method with Kish effective sample size and do not fully account for survey clustering or stratification. The trade-off is that the plot loses geographic context and does not label every district individually.


