"""One substantiated and one unrelated claim in one case must count in both V2 terms."""

import unittest

from metrics import counts


def row(positive, claims, *, detected=False):
    return {
        "positive": positive,
        "claims": [
            {"matched": m, "replayed": True, "explanation": True} for m in claims
        ],
        "risks": [],
        "risk_detected": False,
        "coverage": [],
        "cause_analysis": [],
        "detected": detected,
        "cause": False,
        "a_eligible": positive,
        "mode": "A",
        "rss_bytes": 1,
        "elapsed_ms": 1,
        "wall_ms": 1,
        "status": "CONFIRMED",
        "search_extent": "exhaustive",
        "reason": "test",
    }


class Aggregation(unittest.TestCase):
    def test_mixed_claim_case_and_alarm_classification(self):
        out = counts(
            [
                row(True, [True, False], detected=True),
                row(True, [False]),
                row(True, []),
                row(False, [False]),
                row(False, []),
            ]
        )
        for metric, expected in {
            "precision": (1, 4),
            "warning_precision": (1, 4),
            "recall": (1, 3),
            "f1": (2, 7),
            "replay": (4, 4),
            "normal_fpr": (1, 2),
            "incomplete": (0, 5),
        }.items():
            self.assertEqual((out[metric]["n"], out[metric]["d"]), expected)
        self.assertEqual(out["binary"]["accuracy"]["rate"], 3 / 5)
        self.assertAlmostEqual(
            out["binary"]["balanced_accuracy"]["rate"], (2 / 3 + 1 / 2) / 2
        )
        self.assertIsNone(out["risk_precision"]["rate"])

    def test_silent_positive_and_empty_cells(self):
        out = counts([row(True, [])])
        self.assertIsNone(out["f1"]["rate"])
        self.assertIsNone(out["normal_fpr"]["rate"])
        self.assertEqual(out["recall"]["rate"], 0)


if __name__ == "__main__":
    unittest.main()
