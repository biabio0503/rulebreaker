"""Installation smoke check for the locally built distribution."""

from importlib.metadata import packages_distributions


def test_local_distribution_exposes_rulebreak() -> None:
    assert "rulebreak" in packages_distributions()["rulebreak"]
