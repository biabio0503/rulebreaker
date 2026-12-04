# Independent repair rerun at bb58f63

Fresh captures of the public new and legacy panels used the previous run's inputs, eligibility, worker, V2.0 contract and process budgets. The new public development panel's mode B strict repair improved from 0/4 to 4/4, with four verified preserved repairs. In validation, B remained 0/3 with one partially verified candidate and two cases with no verified candidate. New public B combined is 4/7. Every measured A/B/C numerator and denominator on the legacy crosswalk is unchanged. The final cohort remains sealed. A's legacy eligibility audit has three unadjudicated cases, so the eligible gate is open.

All 16 accepted legacy C proposals maintained independently checked full reference equivalence and minimality. All 80 registered control traces passed, but only 12 of the 16 proposals had same-feature coverage. This is why the preservation gate remains 12/16. Original and revised row-level captures and full command logs are archived. The comparison script reads only freeze certificates and aggregate summaries. It rejects changed inputs, contracts, worker or eligibility manifests. Each ratio is encoded as [numerator, denominator]. [New panel](new-diff.json) · [Legacy panel](legacy-diff.json)

To repeat, use the two V2 collect and grade commands from the baseline README with revision bb58f63 and fresh output directories, then run the following for each matched pair.

```sh
.venv/bin/python benchmarks/v2/compare_runs.py PREVIOUS_CAPTURE NEW_CAPTURE --out diff.json
```
