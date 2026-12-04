"""Regression checks for license enforcement on changed locks and shipping outputs."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_license_artifacts as artifacts
import oss_inventory as inventory


@pytest.mark.parametrize(
    "expression",
    [
        "",
        "UNKNOWN",
        "LicenseRef-Private",
        "GPL-3.0-only",
        "AGPL-3.0-only",
        "LGPL-2.1-only",
        "MPL-2.0",
        "SSPL-1.0",
        "CC-BY-NC-4.0",
        "MIT AND GPL-3.0-only",
        "MIT OR LicenseRef-Unknown",
    ],
)
def test_new_unreviewed_terms_are_blocked(expression):
    policy = inventory.read_json(inventory.DOCS / "policy.json")
    with pytest.raises(ValueError, match="Unreviewed or restricted"):
        inventory.policy_decision(
            policy, "new-dependency@1", expression, "Python runtime"
        )


def test_existing_mpl_review_is_bound_to_version_and_scope():
    policy = inventory.read_json(inventory.DOCS / "policy.json")
    assert inventory.policy_decision(
        policy, "certifi@2026.11.20", "MPL-2.0", "Python dev"
    )
    for key, scope in [
        ("certifi@2027.1", "Python dev"),
        ("certifi@2026.11.20", "Python runtime"),
        ("certifi@2026.11.20", "Frontend runtime"),
    ]:
        with pytest.raises(ValueError, match="restricted"):
            inventory.policy_decision(policy, key, "MPL-2.0", scope)


def test_reviewed_bytes_and_archive_integrity_are_both_required(tmp_path, monkeypatch):
    monkeypatch.setattr(inventory, "ROOT", tmp_path)
    relative = "LICENSES/npm/original.txt"
    f = tmp_path / relative
    f.parent.mkdir(parents=True)
    f.write_bytes(b"Upstream permission and attribution\n")
    record = {
        "integrity": "sha512-example",
        "evidence": ["upstream"],
        "texts": [relative],
        "text_sha256": {relative: inventory.sha(f.read_bytes())},
    }
    inventory.validate_record("a@1", record, "npm", "sha512-example")
    with pytest.raises(ValueError, match="archive changed"):
        inventory.validate_record("a@1", record, "npm", "sha512-other")
    f.write_bytes(b"Altered notice")
    with pytest.raises(ValueError, match="notice changed"):
        inventory.validate_record("a@1", record, "npm", "sha512-example")
    f.unlink()
    with pytest.raises(ValueError, match="Missing"):
        inventory.validate_record("a@1", record, "npm", "sha512-example")


def test_new_lock_entry_requires_an_upstream_receipt(monkeypatch):
    graph = inventory.npm_graph

    def add_one(folder):
        rows = graph(folder)
        if folder == "frontend":
            new = copy.copy(rows[0])
            new.update(package="uncatalogued-example", version="1.0.0")
            rows.append(new)
        return rows

    monkeypatch.setattr(inventory, "npm_graph", add_one)
    with pytest.raises(
        ValueError, match="Missing reviewed npm source: uncatalogued-example"
    ):
        inventory.inventory()


def test_missing_browser_package_fails_before_copy_validation(tmp_path):
    (tmp_path / "THIRD_PARTY_LICENSES.md").write_text("## react - 19.3.1 (MIT)\n")
    with pytest.raises(ValueError, match="Browser bundle changed"):
        artifacts.browser_assets(tmp_path)


def test_source_zip_without_attribution_is_rejected(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    for args in [
        ["init", "-q"],
        [
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "--allow-empty",
            "-qm",
            "fixture",
        ],
    ]:
        subprocess.run(["git", *args], cwd=root, check=True)
    (root / "unreviewed.woff2").write_bytes(b"font placeholder")
    (root / "unreviewed.gguf").write_bytes(b"model placeholder")
    subprocess.run(
        ["git", "add", "unreviewed.woff2", "unreviewed.gguf"], cwd=root, check=True
    )
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            "unknown assets",
        ],
        cwd=root,
        check=True,
    )
    args = [sys.executable, str(SCRIPTS / "audit_tree.py"), "--release"]
    # Use an isolated copy because the scanner audits the Git root containing its script.
    target = root / "scripts" / "audit_tree.py"
    target.parent.mkdir()
    target.write_bytes((SCRIPTS / "audit_tree.py").read_bytes())
    args[1] = str(target)
    result = subprocess.run(args, cwd=root, capture_output=True, text=True, check=False)
    assert result.returncode == 1
    findings = json.loads(result.stdout)["findings"]
    assert {row["path"] for row in findings if row["rule"] == "unreviewed_asset"} == {
        "unreviewed.woff2",
        "unreviewed.gguf",
    }
    missing = {row["path"] for row in findings}
    assert {
        "LICENSE",
        "REFERENCES.md",
        "THIRD_PARTY_NOTICES.md",
        "docs/third-party/npm.json",
    } <= missing


def test_wheel_variant_change_affects_review_fingerprint(monkeypatch, tmp_path):
    from_root = inventory.ROOT
    lock = (from_root / "uv.lock").read_text()
    (tmp_path / "uv.lock").write_text(lock)
    monkeypatch.setattr(inventory, "ROOT", tmp_path)
    before = inventory.python_graph()
    # Mutate only a wheel digest, leaving the package's source archive untouched.
    import re

    changed, count = re.subn(
        r'(\.whl", hash = "sha256:)[0-9a-f]{64}', r"\g<1>" + "f" * 64, lock, count=1
    )
    assert count == 1
    (tmp_path / "uv.lock").write_text(changed)
    after = inventory.python_graph()
    pairs = list(zip(before, after, strict=True))
    assert sum(a["wheel_set"] != b["wheel_set"] for a, b in pairs) == 1
    assert all(a["integrity"] == b["integrity"] for a, b in pairs)


def test_unreviewed_second_workflow_fails(tmp_path, monkeypatch):
    directory = tmp_path / ".github/workflows"
    directory.mkdir(parents=True)
    (directory / "primary.yml").write_bytes(
        (inventory.ROOT / ".github/workflows/ci.yml").read_bytes()
    )
    (directory / "additional.yaml").write_text(
        "jobs:\n  added:\n    steps:\n      - name: extra\n        uses: example/unreviewed@main\n"
    )
    monkeypatch.setattr(artifacts, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="Unreviewed or stale Actions pin"):
        artifacts.check_tools()


def test_published_bundle_requires_entry_assets_even_with_notices(tmp_path):
    policy = inventory.read_json(inventory.DOCS / "policy.json")["browser"]
    lock = inventory.read_json(inventory.ROOT / "frontend/package-lock.json")[
        "packages"
    ]
    (tmp_path / "THIRD_PARTY_LICENSES.md").write_text(
        "".join(
            f"## {name} - {lock['node_modules/' + name]['version']} (MIT)\n"
            for name in policy["modules"]
        )
    )
    (tmp_path / "LICENSE").write_bytes((inventory.ROOT / "LICENSE").read_bytes())
    schema = policy["schema_notice"]
    (tmp_path / schema).parent.mkdir(parents=True)
    (tmp_path / schema).write_bytes((inventory.ROOT / schema).read_bytes())
    (tmp_path / "index.html").write_text("<html></html>")
    with pytest.raises(ValueError, match="Missing browser entrypoint"):
        artifacts.browser_assets(tmp_path)


def test_empty_python_wheel_is_rejected(tmp_path):
    import zipfile

    with zipfile.ZipFile(tmp_path / "rulebreak.whl", "w") as wheel:
        wheel.writestr("other-module.py", "")
    (tmp_path / "rulebreak.tar.gz").write_bytes(b"")
    with pytest.raises(ValueError, match="Wheel payload differs"):
        artifacts.python_distributions(tmp_path)


def test_hidden_restricted_component_is_not_accepted_under_top_level_mit():
    policy = inventory.read_json(inventory.DOCS / "policy.json")
    record = {
        "license": "MIT",
        "detected_expressions": ["MIT", "AGPL-3.0-only"],
        "integrity": "sha256:example",
    }
    with pytest.raises(ValueError, match="Unreviewed embedded terms"):
        inventory.supplemental_duties(
            policy, "example@1", record, "Frontend runtime", True
        )
