# Benchmark V2 public panels

The contract was committed at `5f7b752`. An evaluator outside product implementation fixed case definitions, mode-specific inputs, prose and A eligibility at `717a163`, before collecting V2 outputs. Workers receive anonymized documents through stdin in isolated interpreters. The worker copies only a frozen Python backend and restricts filesystem/network access before product imports. The score process uses the separately implemented interpreter in `benchmarks/oracle.py`. The new final cohort is kept out of the public product checkout.

## Positions and limits

Chess (development) tests the four legal outcomes of a non-capturing promotion, color/role fixed to a white pawn on a7 with a8 clear, kings on c3 and h6. The projection ends after the move and does not model future checks. A separately labeled training edition restricts promotions to rooks. One executable document is legal in this variant and defective under orthodox rules. [FIDE Laws of Chess (2023), articles 3.7.3.3–5](https://handbook.fide.com/chapter/e012023)

English draughts (validation) tests a man on d6 capturing over c7 or e7 and being crowned at b8 or f8. The other g7 enemy would offer a king capture from f8 on a later turn. The slice ends at the turn handoff. Both capturing routes must remain legal, with no continuation on the crowning turn. This panel addresses the end-of-turn and crowning rules in a single jump. [WCDF English rules (2012), sections 1.16 and 1.19](https://wcdf.net/rules/rules_of_checkers_english.pdf)

The independent game oracle checks 34 reachable move attempts across three editions. Development includes four positive and three normal chess positions. Validation includes three positive and two normal draughts positions. B receives the same promotion or crowning obligations across every case of the same edition. A receives the executable rules.

The legacy crosswalk has 100 positive cases and 50 controls. B receives separately authored obligations for each game. The independent scorer privately uses the original public models and registered phenotype predicates to determine whether a submitted witness actually establishes the registered defect. A complete detection requires every registered defect in that case.

## Frozen rules-only eligibility

The pre-prediction certificates in `eligibility.json` retain SHA-256 `588ffba7908e959ebc0043ee55f1bff1c0d7108e7adbeaffe2aa37bf4e1cb2ac`. The original evaluator requires a trace (or justified structural proof) for the registered condition and an independently verifiable breach of a rule in the supplied document. All components of compound cases must qualify. A convention or unstated progress requirement needs external intent. Incomplete adjudications stay in all-positive recall and keep the affected eligible-recall gate unverified. Membership is identical to the preregistered table.

## Reproduction and accumulated evidence

Run the complete capture and summary with the commands in [the benchmark guide](../README.md). Prediction workers receive only the mode-allowed input. A separate interpreter independently grades observations, witnesses, registered targets and source paths after capture. The source normal models, registration and certificates are evaluator inputs. The historical final public split contains 6 nimmt! and Lost Cities. Three new sealed games remain under independent custody.

The `results/` directory contains frozen historical evaluations under their original scopes. The original workers, scorers, captures and development history can also be recovered from the immutable submission commit `f8d8d4e`. [Public cohort contract](../../BENCHMARK_V2.md) · [Sealed cohort record](sealed-final.md)
