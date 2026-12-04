# Independent review of search, repair and verification

The reviewing agent authored storage, worker and drafting code. This review concerns the search, replay, patch, verification and frontend implementations written by other agents. It compares behavior using small synthetic point models and repository fixture oracles. The local adapter gates are reported separately as self-tests.

## Reproduced findings and regression

| Finding | Before | Fixed behavior |
| --- | --- | --- |
| I14-01, High, FR-008/ALG-004 | A reward path with an altered contribution remained allowed and profitable. Patch synthesis counted it as blocked because the comparison signatures no longer matched. Verification correctly reported NO_LONGER_COMPARABLE. | Synthesis credits a blocked alternative or comparable replay with no positive gap. An incomparable prior alternative now contributes zero blocked witnesses. |
| I14-02, High, FR-008/ALG-004 | Both revisions violated the same invariant on an existing short path. The candidate also introduced a violation on an independent path. The first stored witness masked it and the candidate appeared in the frontier. | Where invariant IDs overlap, paired-state exploration checks both revisions on the same action sequences. A new violation excludes the candidate. A retained violation on exactly the old path remains eligible for comparison and is still rejected by final verification. |

Both failures were observed before the implementing agent changed production code. [Before output](independent-before.log) · [Independent regressions](../../../tests/test_quality_review.py) · [After output](independent-after.log)

The post-fix command was `.venv/bin/python -m pytest -q tests/test_quality_review.py tests/test_{patch,pareto,verify}.py`. It exited 0 with 23 passes and one Starlette test-client deprecation warning. The added control distinguished a retained invariant violation from a new one. Review of paired-state expansion confirmed depth/state/time bounds and fail-closed behavior for exhausted comparison capacity.

## Timing and scope

`.venv/bin/python scripts/benchmark.py --output docs/evidence/round-14/independent-benchmark.json` ran each fixture five times on the recorded Apple M4/16 GB machine, Python 3.11.18. Each run started with a freshly compiled model. Timed search excludes compilation. Separate timers measured candidate synthesis and verification, including the fresh bounded scan. Expected maxima and candidate edits came from the versioned fixture contract rather than the production search. The final run used engine 0.1.1 on commit 5235ee5d95f8, with exact working-source digest 68bedf8406c1b8b8cfa7001085b6d03a4e809066535d2c1395236c5b651b42f1. The [pre-update run](independent-benchmark-before-engine-update.json) is retained. The 95th percentile uses nearest rank; with five repetitions it is the maximum. Result signatures, model and contract file hashes, working source digest, OS and search bounds are in the [raw benchmark](independent-benchmark.json).

| Case | Max gap | Unique states | Pairs | Search p95 ms | Synthesis p95 ms | Verification p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Club attendance | 40 | 42 | 4 | 1.122 | 12.433 | 1.539 |
| Quest receipt | 90 | 9 | 1 | 0.175 | 6.427 | 0.339 |
| Volunteer points | 0 | 65 | 0 | 1.654 | 0.184 | 1.784 |

All 15 hunts completed at depth 8 with one stable result hash per case. The fixed fixtures' specified edits, and the original safe fixture, received a bounded PASS. Separate state-limit and time-limit runs returned PARTIAL on all three fixtures. Cancellation targeted a genuine spawned four-actor hunt after it reached RUNNING. Its slot was released and the terminal status was CANCELLED in 3.044 ms. These measurements use small finite workloads; the configured limits continue to apply to larger models.

## Source and interface review

- Search memoization includes the full state, normal policy prefix and actor schedule. Hashes connect results to immutable compiled revisions. The conservative normal/exploit grouping and actual pair replay are separately cross-checked by the unpruned oracle suite and the independent example oracles.
- Rule Blame credits are grouped by rule and actor. The reducer rechecks each single deletion and limits its certificate to the recorded contribution class and normal reward. Search, reduction and golden/verification responsibilities are separated into modules; the invariant comparison fix has a dedicated module.
- Studio checks that the validated source matches the current editor, and project selection uses cancellation/identity checks to avoid mixing data from different projects. Patch application requires a stored PASS, matching candidate hash and a current parent. Incomplete jobs and patch evidence are labeled separately from verification. Actual browser results are maintained by the UI team and remain necessary for full rubric scoring.
- `.venv/bin/python scripts/audit_tree.py --ref HEAD --zip <git-archive.zip>` reads only immutable Git blobs and exact ZIP members. It checks path safety, credentials/local-file markers and content equality. The recorded development commit had 187 tracked files with zero findings. The release variant failed solely on the missing project LICENSE. The tool prints the rule, filename and line instead of sensitive matched bytes. [Tree/ZIP result](independent-tree-check.json) · [Release-file check](independent-release-check.json)
- This scan is pattern-based, and the current archive is an intermediate commit. Final-commit and submission ZIP verification, complete UI evaluation, and the owner's license decision are still required for release.

## I14-03 cross-actor beneficiary, Critical, FR-005/FR-006/FR-009

A member earned 5 or 10 points for the same contribution, then a clerk closed the same period in both traces. The endpoint was eligible only after the clerk's action. Searching only the last mover hid the member's gap and produced a bounded PASS. Both paths were legal, had identical role schedules and final context, and the fixed hand oracle for the member was 5 versus 10. [Original false PASS](independent-beneficiary-before.log)

The implementation now observes each beneficiary at eligible endpoints and retains the identities of actors who actually moved in the signature. Independent regression checks the original normal/alternative action words, observed +5 blame, two-step 1-minimality on both sides and fresh verification FAIL. The unpruned oracle was also adjusted to enumerate beneficiaries. The first broader run caught an older blame test that selected the first pair having schedule (a,b), an assumption from the old last-mover behavior. Its forged baseline lowers actor b's reward only. The test now asserts both named beneficiaries exist, selects b explicitly, verifies both schedules and the exact (2,4,+2) rewards, and still requires rejection specifically for not using the highest normal baseline. [Intermediate failure](independent-beneficiary-transition.log) · [Final targeted regressions](independent-beneficiary-after.log)

`.venv/bin/python -m pytest -q tests/test_quality_review.py tests/test_{search,search_oracle,blame,patch,pareto,verify}.py` exited 0 with 50 passed and zero skipped. The suite additionally exercises the source scanner CLI using an isolated temporary Git history, known test-only credential marker, and changed ZIP. All three previously reproduced substantive findings passed their original regression predicates.
