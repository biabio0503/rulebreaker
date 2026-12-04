# Benchmark V2 public panels

The contract was committed at `5f7b752`. An evaluator outside product implementation fixed case definitions, mode-specific inputs, prose and A eligibility at `717a163`, before collecting V2 outputs. Workers receive anonymized documents through stdin in isolated interpreters. The worker copies only a frozen Python backend and restricts filesystem/network access before product imports. The score process uses the separately implemented interpreter in `benchmarks/oracle.py`. The new final cohort is kept out of the public product checkout.

## Positions and limits

Chess (development) tests the four legal outcomes of a non-capturing promotion, color/role fixed to a white pawn on a7 with a8 clear, kings on c3 and h6. The projection ends after the move and does not model future checks. A separately labeled training edition restricts promotions to rooks. One executable document is legal in this variant and defective under orthodox rules. [FIDE Laws of Chess (2023), articles 3.7.3.3–5](https://handbook.fide.com/chapter/e012023)

English draughts (validation) tests a man on d6 capturing over c7 or e7 and being crowned at b8 or f8. The other g7 enemy would offer a king capture from f8 on a later turn. The slice ends at the turn handoff. Both capturing routes must remain legal, with no continuation on the crowning turn. This panel addresses the end-of-turn and crowning rules in a single jump. [WCDF English rules (2012), sections 1.16 and 1.19](https://wcdf.net/rules/rules_of_checkers_english.pdf)

A hand-coded game function and the independent scalar interpreter agree on all 34 reachable move attempts in three reference editions. There are four faulty and three normal development positions, three faulty and two normal validation positions. The public suite includes multiple simultaneous defects and a non-gameplay notation variation. C requires identical behavior except for the explicitly exempt notation field. B receives the same full game-wide move permissions and resulting promotion/crowning obligations across mutants and controls of an edition. No whole-game or strategic claims follow from these small positions.

The legacy crosswalk reads the unchanged V1 100 positive/50 negative public cases. B gets separately written edition-level obligations from the public source mappings. These cover a subset of each game. In C the evaluator supplies an edition replay policy requiring permissions, terminal outcomes and reward to agree for identical opening states. Other field differences remain reviewable. Alternative starting states lack this equivalence requirement. Original historical control labels supersede any product claim for case scoring. The legacy V1 reference-difference and reference-repair measurements keep their original contracts.

A eligibility is based on independently replayed witnesses for declared assertions and the original target phenotype, including a concrete difference on a shared semantic state field. Mere shared words in predicates do not supply a certificate. Certificates and unsuccessful classifications are in `eligibility.json`. Three legacy cases remain unadjudicated. Eligible-subset ratios on the other cases are provisional. No revision of the subset can retroactively qualify this run for release. The two small new panels each include one certified A positive.

The independent V2 natural-language sample contains two English and two Korean fully specified free prose seeds, one paraphrase per seed and one missing-information case per language. Source mapping and complete reachable behavior of the offered model must agree with the expected track/action/terminal observations. Clarification requires an appropriate question, no fabricated initial model and correct behavior after supplying the independently frozen answer. The original 20 public clauses and historical 24 free prose items retain their separate panels. These new samples do not establish broad natural-language coverage.

## Reproduction

Run from the repository root, choosing fresh output directories for each capture.

```sh
.venv/bin/python benchmarks/v2/new_oracle.py
.venv/bin/python benchmarks/v2/eligibility.py /tmp/rb-v2-eligibility.json
.venv/bin/python benchmarks/v2/run.py collect --revision e8d7f19 --panel new --repair --jobs 2 --out /tmp/rb-v2-new
.venv/bin/python benchmarks/v2/run.py grade --out /tmp/rb-v2-new
.venv/bin/python benchmarks/v2/run.py collect --revision e8d7f19 --panel legacy --repair --jobs 4 --out /tmp/rb-v2-legacy
.venv/bin/python benchmarks/v2/run.py grade --out /tmp/rb-v2-legacy
.venv/bin/python benchmarks/v2/run.py collect --revision 895d8c5 --panel prose --out /tmp/rb-v2-prose
.venv/bin/python benchmarks/v2/run.py grade --out /tmp/rb-v2-prose
```

Each output directory has a product and input fingerprint, immutable compressed predictions, scored rows and split-specific metrics. A capture without `--revision` fingerprints a private copy of the working tree's backend. P95 time and RSS depend on the host and process concurrency. The comparison checks the top repair, including every proper edit subset, all legal and denied reachable moves, terminal state and protected scenarios. For V1 the five historical control configurations are reapplied to each proposed repair. A cutoff or missing evidence earns zero repair credit.

## Adjudication review

Round 1 files retain the first adjudication. A subsequent cross-review identified missing checks for complete reported scalar evidence and source provenance, exact edit scripts, original witness resolution, and relevant protected behavior. The correction is stricter. It leaves prior predictions and metrics in place. `review1-*` and `review2-*` contain separately generated adjudications of the same immutable captures. `round3-*` was captured against a later committed product and explicitly records proposed versus product-accepted repairs. A proposed candidate requiring more protection is not accepted.

```sh
.venv/bin/python -m pytest -q benchmarks/v2/test_scoring.py
.venv/bin/python benchmarks/v2/run.py grade --out benchmarks/v2/results/round1-new --grades /tmp/rb-v2-reviewed-new
.venv/bin/python benchmarks/v2/opportunities.py --out /tmp/rb-v2-opportunities
```

The scored semantic panels exercise invariants, scalar transitions, permissions, resource balances and required edition observations. The public adjudicator rejects unsupported witness semantics. Tests of other engine property families are reported in the product regression suite. They do not count as independent panel-level claims about every listed family. The private final preparation record has its own fingerprint. [Final cohort](sealed-final.md)
