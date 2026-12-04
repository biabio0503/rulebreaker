# V2 adjudication and scope

The separate evaluator validated output from an isolated product process. Cases and A certificates were fixed before measuring the first product. B and C used the input policies specified for their respective panels. V1 retains its separate fixed 33/100 result and four-warning ceiling.

## Published 150-case crosswalk

Product `d33cf65` and the reviewed scorer produced the following all-case results. Precision penalizes unrelated confirmations on positive cases as well as false alarms on normal cases.

| Mode | All recall | Eligible recall | Precision | Normal FPR | Exact cause | Top repair | Confirmed witnesses replayed | Product-accepted patches with verified same-feature protection |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 25/100 | 25/28 (three unresolved) | 25/36 | 0/50 | 1/100 | 3/100 | 44/44 | 3/5 |
| B | 21/100 | — | 21/28 | 0/50 | 3/100 | 6/100 | 30/30 | 6/10 |
| C | 30/100 | — | 30/78 | 0/50 | 15/100 | 10/100 | 199/199 | 12/15 |

A second experiment enumerated property-violating transitions with the independent scalar interpreter, without reading any product output. In B, 22 labels had a matching witness, 33 had no intersecting obligation, and 39 had no matching witness in the complete reachable graph. Five depth cutoffs and one state cutoff leave an upper bound of 28/100. In C, 32 had witnesses, 62 targeted observations outside the required comparison and six had no reachable match. Thus C's maximum on this crosswalk is 32/100. The bound is specific to the actual preregistered partial game-wide properties and edition policy *and* the registered phenotype attribution rule. It is not an impossibility result for a game supplied with richer design intent. Evidence, unresolved reasons and oracle witnesses are recorded per case. [Opportunity audit](legacy-opportunities/opportunities.json)

## Two new real-game panels

| Split and mode | Recall | Cause | Repair |
|---|---:|---:|---:|
| Development A | 1/4 (eligible 1/1) | 0/4 | 0/4 |
| Validation A | 1/3 (eligible 1/1) | 0/3 | 0/3 |
| Development B | 4/4 | 4/4 | 4/4 |
| Validation B | 3/3 | 2/3 | 1/3 |
| Development C | 4/4 | 4/4 | 4/4 |
| Validation C | 3/3 | 3/3 | 3/3 |

New-panel A, B and C precision was 2/2, 7/7 and 7/9 respectively. Each mode had zero normal false alarms out of five. Independent replay was 3/3, 10/10 and 13/13. These small public panels include two actual games. The three-game final remains unopened. [Frozen output and split metrics](round3-new/summary.json)

## Review history

The first adjudicator checked independent model equivalence but could credit a fix without showing that the original submitted defect had been identified and resolved. It did not verify the complete edit script against the original source. The strengthened scorer verifies script reconstruction, registered protected behavior, original witness/label and proper edit subsets, and checks exact observed scalars, declared conditions, input provenance and frame reasons. Source metadata is independently checked against the pre-edit candidate or public intent. On identical round-one predictions, legacy C repairs changed from 15/100 to 9/100 and new C repairs changed from 7/7 to 6/7. No original observations were removed. Three adversarial tests exercise tampering, absent counterexamples and insufficient protection. [Original](round1-legacy/summary.json) · [Reviewed](review1-legacy/summary.json)

The `895d8c5` and `ee57784` offline products supplied no candidates and no concrete questions on the 12 independent V2 prose submissions. Each language scored 0/2 automatic, 0/2 on metamorphic variants, and 0/1 after required clarification. The denominators are separate from the historical language corpus. [Free prose](round3-prose/summary.json)
