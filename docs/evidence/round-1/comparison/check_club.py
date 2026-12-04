"""Standalone regression checks for the reference calculation, without RuleBreak."""

import unittest

from club_oracle import classify, enumerate_club


class ClubReferenceChecks(unittest.TestCase):
    def test_paths_and_endpoints(self):
        self.assertEqual(classify((), "membership"), (True, None))
        self.assertEqual(classify(("join", "leave"), "membership"), (True, None))
        for word in [
            ("attend",),
            ("leave",),
            ("join", "join"),
            ("join", "leave", "attend"),
        ]:
            self.assertEqual(classify(word, "membership"), (False, None))

    def test_all_contribution_signatures(self):
        result = enumerate_club("membership")
        self.assertEqual(
            (result["words"], result["legal"], result["joined_endpoints"]),
            (9841, 88, 54),
        )
        pairs = [r for r in result["rows"] if r["normal"] and r["alternative"]]
        self.assertEqual(len(pairs), 6)
        gaps = {
            r["attended"]: r["alternative"]["reward"] - r["normal"]["reward"]
            for r in pairs
        }
        self.assertEqual(gaps, {0: 0, 1: 0, 2: 20, 3: 40, 4: 20, 5: 20})
        top = pairs[3]
        self.assertEqual(top["normal"]["path"], ("join", "attend", "attend", "attend"))
        self.assertEqual(
            top["alternative"]["path"],
            ("join", "attend", "leave", "join", "attend", "leave", "join", "attend"),
        )

    def test_lifetime_ledger(self):
        for row in enumerate_club("lifetime")["rows"]:
            for key in ("normal", "alternative"):
                if row[key]:
                    n = row["attended"]
                    self.assertEqual(row[key]["reward"], 10 * n + 20 * int(n > 0))

    def test_depth_bound(self):
        shorter = enumerate_club("membership", 7)
        pairs = [r for r in shorter["rows"] if r["normal"] and r["alternative"]]
        self.assertEqual(
            max(r["alternative"]["reward"] - r["normal"]["reward"] for r in pairs), 20
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
