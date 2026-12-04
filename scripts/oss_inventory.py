"""Match every locked installation and build dependency to reviewed upstream evidence."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import tomllib
from pathlib import Path
from typing import Any
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/third-party"
REPORT = DOCS / "dependencies.csv"
PY_PROJECT = ROOT / "pyproject.toml"
NPM_FOLDERS = ("frontend", "frontend/scripts/contracts")
MIT_HASH = "4c6ffa9d8dc3e92629671f1918e20a4255536dfc2909ab13ba2247863197d3d0"

USES = {
    "Python runtime": "Python API, validation, server and local model adapter",
    "Python dev": "Python testing, static checks, audit and their dependencies",
    "Python build": "PEP 517 build backend and distribution metadata",
    "Frontend runtime": "Browser application, rendering and API response validation",
    "Frontend dev": "Frontend compilation, linting, tests and optional platform binaries",
    "OpenAPI code generator": "Development-only generation of frontend API contracts",
}
DUTIES = {
    "MIT": "Retain copyright and permission notices, including the warranty disclaimer.",
    "BSD-2-Clause": "Retain notices, conditions and disclaimer in source and binary documentation.",
    "BSD-3-Clause": "Retain notices, conditions and disclaimer; observe the non-endorsement condition.",
    "Apache-2.0": "Provide the license, preserve attribution and relevant NOTICE, mark changed files and respect patent terms.",
    "ISC": "Preserve the original copyright and permission notices.",
    "0BSD": "Retain the supplied notice and disclaimer as distributed.",
    "Apache-2.0 OR BSD-2-Clause": "Use the BSD-2-Clause option for this distribution; retain both original texts and notices.",
    "MIT OR CC0-1.0": "Use the MIT option and retain the supplied license and attribution.",
}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def license_expression(expression: str) -> str:
    # Only explicitly reviewed expressions are accepted, with their full operator structure.
    stripped = expression.strip()
    if stripped in {"(MIT OR CC0-1.0)", "(Apache-2.0 OR BSD-2-Clause)"}:
        return stripped[1:-1]
    return stripped


def policy_decision(policy: dict, key: str, expression: str, scope: str) -> str:
    if expression in policy["permitted_expressions"] and expression in DUTIES:
        return DUTIES[expression]
    for review in policy["reviewed_uses"]:
        if (review["license"], review["scope"]) == (
            expression,
            scope,
        ) and key in review["components"]:
            return review["reason"]
    raise ValueError(
        f"Unreviewed or restricted license: {key} ({expression}, {scope})."
    )


def supplemental_duties(
    policy: dict, key: str, record: dict, scope: str, shipped: bool
) -> str:
    allowed = set(policy["permitted_expressions"]) | {
        "CC0-1.0",
        "MIT OR Apache-2.0",
        license_expression(record["license"]),
    }
    extra = set(record.get("detected_expressions", [])) - allowed
    if not extra:
        return ""
    review = policy.get("supplemental_review", {}).get(key, {})
    check(
        not shipped
        and scope in review.get("scopes", [])
        and extra == set(review.get("terms", []))
        and record["integrity"] == review.get("integrity"),
        f"Unreviewed embedded terms or distribution scope: {key}, {sorted(extra)}",
    )
    return " " + review["reason"]


def notice_path(path: str, family: str) -> Path:
    file = ROOT / path
    allowed = ROOT / "LICENSES" / family
    check(
        file.is_file() and file.resolve().is_relative_to(allowed.resolve()),
        f"Missing or unsafe upstream notice: {path}",
    )
    return file


def validate_record(key: str, record: dict, family: str, integrity: str) -> None:
    check(
        bool(integrity) and record.get("integrity") == integrity,
        f"Upstream archive changed: {key}",
    )
    check(
        bool(record.get("evidence")) and bool(record.get("texts")),
        f"Upstream evidence missing: {key}",
    )
    texts = record["texts"]
    digests = record.get("text_sha256", {})
    check(set(texts) == set(digests), f"Incomplete notice fingerprints: {key}")
    for relative in texts:
        data = notice_path(relative, family).read_bytes()
        check(
            bool(data.strip()) and sha(data) == digests[relative],
            f"Upstream notice changed: {key} {relative}",
        )


def python_graph() -> list[dict]:
    locked = tomllib.loads((ROOT / "uv.lock").read_text())["package"]
    packages = {p["name"]: p for p in locked}
    check(
        len(packages) == len(locked),
        "Split or duplicate uv package names require a separate version/marker review.",
    )
    app = packages["rulebreak"]
    direct = {d["name"] for d in app["dependencies"]}
    runtime: set[str] = set()
    pending = list(direct)
    while pending:
        name = pending.pop()
        if name not in runtime:
            runtime.add(name)
            pending.extend(d["name"] for d in packages[name].get("dependencies", []))
    direct.update(
        d["name"]
        for group in app.get("optional-dependencies", {}).values()
        for d in group
    )
    rows = []
    for name, p in packages.items():
        if name != "rulebreak":
            rows.append(
                {
                    "package": name,
                    "version": p["version"],
                    "scope": "Python runtime" if name in runtime else "Python dev",
                    "direct": name in direct,
                    "integrity": p["sdist"]["hash"],
                    "source_archive": p["sdist"]["url"],
                    "wheel_set": sha(
                        json.dumps(
                            sorted((w["url"], w["hash"]) for w in p.get("wheels", [])),
                            separators=(",", ":"),
                        ).encode()
                    ),
                    "lock_entry": "uv.lock:" + name,
                    "release_url": f"https://pypi.org/project/{name}/{p['version']}/",
                }
            )
    return rows


def npm_graph(folder: str) -> list[dict]:
    lockfile = folder + "/package-lock.json"
    packages = read_json(ROOT / lockfile)["packages"]
    manifest = read_json(ROOT / folder / "package.json")
    direct = {}
    for field in (
        "dependencies",
        "devDependencies",
        "optionalDependencies",
        "peerDependencies",
    ):
        check(
            manifest.get(field, {}) == packages[""].get(field, {}),
            f"Stale {lockfile}: {field}",
        )
        direct.update(manifest.get(field, {}))
    rows = []
    for location, p in packages.items():
        if not location:
            continue
        name = p.get("name") or location.rsplit("node_modules/", 1)[-1]
        scope = (
            "OpenAPI code generator"
            if folder != "frontend"
            else ("Frontend dev" if p.get("dev") else "Frontend runtime")
        )
        key = location.removeprefix("node_modules/")
        check(
            p["resolved"].startswith("https://registry.npmjs.org/"),
            f"Unreviewed package location: {location}",
        )
        rows.append(
            {
                "package": name,
                "version": p["version"],
                "scope": scope,
                "direct": key in direct,
                "integrity": p["integrity"],
                "source_archive": p["resolved"],
                "lock_entry": lockfile + ":" + location,
                "declared": p["license"],
                "release_url": f"https://www.npmjs.com/package/{quote(name, safe='@/')}/v/{p['version']}",
            }
        )
    return rows


def validate_project() -> None:
    own = (ROOT / "LICENSE").read_bytes()
    check(
        sha(own) == MIT_HASH, "The project's approved 2026 Junsuk Lee MIT text changed."
    )
    project = tomllib.loads(PY_PROJECT.read_text())["project"]
    check(
        project.get("license") == "MIT"
        and "LICENSE" in project.get("license-files", []),
        "Python MIT metadata missing.",
    )
    for folder in NPM_FOLDERS:
        root = ROOT / folder
        check(
            read_json(root / "package.json").get("license")
            == read_json(root / "package-lock.json")["packages"][""].get("license")
            == "MIT",
            f"{folder}: missing MIT metadata.",
        )
        check(
            (root / "LICENSE").read_bytes() == own, f"{folder}: own MIT notice differs."
        )


def inventory() -> list[dict]:
    validate_project()
    policy = read_json(DOCS / "policy.json")
    catalogs = {
        family: read_json(DOCS / (family + ".json")) for family in ("python", "npm")
    }
    rows = python_graph()
    for requirement in tomllib.loads(PY_PROJECT.read_text())["build-system"][
        "requires"
    ]:
        name, version = requirement.split("==")
        key = name + "@" + version
        source = catalogs["python"][key]
        urls = [
            url
            for url in source["evidence"]
            if isinstance(url, str)
            and url.startswith("https://files.pythonhosted.org/")
            and url.endswith(".tar.gz")
        ]
        rows.append(
            {
                "package": name,
                "version": version,
                "scope": "Python build",
                "direct": True,
                "integrity": source["integrity"],
                "source_archive": urls[0]
                if urls
                else f"https://pypi.org/pypi/{name}/{version}/json",
                "lock_entry": "pyproject.toml:build-system.requires",
                "release_url": f"https://pypi.org/project/{name}/{version}/",
            }
        )
    for folder in NPM_FOLDERS:
        rows.extend(npm_graph(folder))
    seen: dict[str, set[str]] = {"python": set(), "npm": set()}
    browser = policy["browser"]
    for row in rows:
        name, version, scope = row["package"], row["version"], row["scope"]
        family = "python" if scope.startswith("Python") else "npm"
        key = f"{name}@{version}"
        check(key in catalogs[family], f"Missing reviewed {family} source: {key}")
        source = catalogs[family][key]
        validate_record(key, source, family, row["integrity"])
        if "wheel_set" in row:
            check(
                source.get("lock_wheels_sha256") == row.pop("wheel_set"),
                f"Unreviewed wheel set: {key}",
            )
        seen[family].add(key)
        expression = license_expression(source["license"])
        if "declared" in row:
            check(
                license_expression(row.pop("declared")) == expression,
                f"{key}: lock and reviewed license disagree",
            )
        duty = policy_decision(policy, key, expression, scope)
        shipped = (
            scope.startswith("Frontend")
            and name in browser["modules"] + browser["helpers"]
        )
        duty += supplemental_duties(policy, key, source, scope, shipped)
        row.update(
            license=expression,
            bundled_terms=" | ".join(source.get("detected_expressions", [])),
            repository=source.get("repository")
            or "Not identified by upstream; see evidence",
            holders=" | ".join(source["holders"])
            or "No named copyright holder established; see upstream text",
            use=USES[scope],
            upstream_evidence=f"docs/third-party/{family}.json#{key}",
            original_texts=" | ".join(source["texts"]),
            modifications="No local patch to dependency source",
            redistribution="Original notices in source ZIP; compiled code or generated helper in browser build"
            if shipped
            else "Original notices in source ZIP; package code installed separately",
            compatibility="Reviewed within documented artifact scope; dependency retains its own terms",
            obligations=duty
            + " Preserve accompanying component-specific notices and terms.",
        )
    for family, keys in seen.items():
        check(
            keys == set(catalogs[family]),
            f"Stale {family} evidence keys: {sorted(set(catalogs[family]) - keys)}",
        )
    return sorted(
        rows, key=lambda r: (r["scope"], r["package"], r["version"], r["lock_entry"])
    )


def csv_bytes(rows: list[dict]) -> bytes:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="fail if the tracked inventory differs"
    )
    args = parser.parse_args()
    try:
        rows = inventory()
        data = csv_bytes(rows)
        if args.check:
            check(
                REPORT.read_bytes() == data,
                "Stale dependencies.csv: review upstream evidence, then run scripts/oss_inventory.py.",
            )
        else:
            REPORT.write_bytes(data)
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(f"License check failed: {error}", file=sys.stderr)
        return 1
    print(
        f"Verified {len(rows)} dependency records and reviewed upstream notice hashes."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
