"""Verify notices in shipping artifacts, independently of the build hooks that copy them."""

from __future__ import annotations

import argparse
import re
import sys
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path

import yaml
from oss_inventory import (
    DOCS,
    ROOT,
    check,
    notice_path,
    read_json,
    sha,
    validate_project,
)

PROJECT_FILES = ("LICENSE", "THIRD_PARTY_NOTICES.md", "REFERENCES.md")


def browser_assets(directory: Path) -> None:
    reviewed = read_json(DOCS / "policy.json")
    policy = reviewed["browser"]
    lock = read_json(ROOT / "frontend/package-lock.json")["packages"]
    catalog = read_json(DOCS / "npm.json")
    generated = (directory / "THIRD_PARTY_LICENSES.md").read_text()
    entries = re.findall(r"^## (.+?) - ([^ ]+) \(", generated, re.MULTILINE)
    included = dict(entries)
    check(
        len(entries) == len(included), "Duplicate package in generated browser notices."
    )
    expected = {
        name: lock["node_modules/" + name]["version"] for name in policy["modules"]
    }
    check(
        included == expected,
        f"Browser bundle changed. Review bundled packages: {included}",
    )
    check(
        (directory / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes(),
        "Browser MIT notice differs.",
    )
    schema_notice = policy["schema_notice"]
    check(
        (directory / schema_notice).read_bytes()
        == notice_path(schema_notice, "tools").read_bytes(),
        "Missing JSON Schema upstream notice in browser distribution.",
    )
    required_files = {"LICENSE", "THIRD_PARTY_LICENSES.md", schema_notice, "index.html"}
    html = (directory / "index.html").read_text()
    for pattern in (
        r'<script[^>]+src="/(assets/[A-Za-z0-9_-]+\.js)"',
        r'<link[^>]+href="/(assets/[A-Za-z0-9_-]+\.css)"',
    ):
        match = re.findall(pattern, html)
        check(
            len(match) == 1
            and (directory / match[0]).is_file()
            and (directory / match[0]).stat().st_size > 0,
            "Missing browser entrypoint or stylesheet.",
        )
        required_files.update(match)
    icons = re.findall(
        r'<link[^>]+rel="icon"[^>]+href="/(assets/brand-[A-Za-z0-9_-]+\.svg)"',
        html,
    )
    check(len(icons) == 1, "Missing or ambiguous RuleBreak browser icon.")
    original_icon = "frontend/src/brand.svg"
    icon = (directory / icons[0]).read_bytes()
    check(
        icon == (ROOT / original_icon).read_bytes()
        and sha(icon) == reviewed["additional_assets"][original_icon]["sha256"],
        "Browser icon differs from the reviewed project artwork.",
    )
    required_files.update(icons)
    for name in policy["modules"] + policy["helpers"]:
        version = lock["node_modules/" + name]["version"]
        record = catalog[name + "@" + version]
        for file in record["texts"]:
            required_files.add(file)
            original = notice_path(file, "npm").read_bytes()
            check(
                (directory / file).read_bytes() == original,
                f"Missing/modified browser attribution: {file}",
            )
    actual_files = {
        p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()
    }
    check(
        actual_files == required_files,
        f"Unexpected or missing browser files: {sorted(actual_files ^ required_files)}",
    )
    print(
        f"Browser: project MIT, {len(included)} bundled package notices, and {len(policy['helpers'])} build-helper notice sets verified."
    )


def check_metadata(raw: bytes) -> None:
    metadata = BytesParser().parsebytes(raw)
    check(
        metadata["License-Expression"] == "MIT",
        "Python metadata lacks License-Expression: MIT",
    )
    check(
        set(metadata.get_all("License-File", [])) == set(PROJECT_FILES),
        "Missing Python License-File declarations.",
    )


def python_distributions(directory: Path) -> None:
    wheels, sdists = list(directory.glob("*.whl")), list(directory.glob("*.tar.gz"))
    check(
        len(wheels) == len(sdists) == 1,
        "Expected exactly one project wheel and one sdist.",
    )
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    tag = "rulebreak-" + version
    modules = {
        p.relative_to(ROOT / "backend").as_posix(): p
        for p in (ROOT / "backend/rulebreak").rglob("*.py")
    }
    fixtures = {
        p.relative_to(ROOT).as_posix(): p
        for p in (ROOT / "examples").glob("*/*")
        if p.name in {"model.yaml", "contract.json"}
    }
    with zipfile.ZipFile(wheels[0]) as wheel:
        meta = tag + ".dist-info/"
        expected = dict(modules)
        expected.update(
            {
                tag + ".data/data/share/rulebreak/" + name: file
                for name, file in fixtures.items()
            }
        )
        expected.update(
            {meta + "licenses/" + name: ROOT / name for name in PROJECT_FILES}
        )
        allowed = set(expected) | {
            meta + n for n in ("METADATA", "WHEEL", "RECORD", "top_level.txt")
        }
        names = wheel.namelist()
        check(
            len(names) == len(allowed) and set(names) == allowed,
            f"Wheel payload differs: {sorted(set(names) ^ allowed)}",
        )
        check_metadata(wheel.read(meta + "METADATA"))
        for name, file in expected.items():
            check(wheel.read(name) == file.read_bytes(), f"Wheel file differs: {name}")
    with tarfile.open(sdists[0], "r:gz") as archive:
        expected = {
            name: ROOT / name
            for name in (*PROJECT_FILES, "README.md", "pyproject.toml")
        }
        expected.update({"backend/" + name: file for name, file in modules.items()})
        expected.update(fixtures)
        expected.update(
            {
                p.relative_to(ROOT).as_posix(): p
                for p in (ROOT / "tests").glob("test*.py")
            }
        )
        generated = {"PKG-INFO", "setup.cfg"} | {
            "backend/rulebreak.egg-info/" + name
            for name in (
                "PKG-INFO",
                "SOURCES.txt",
                "dependency_links.txt",
                "requires.txt",
                "top_level.txt",
            )
        }
        allowed = set(expected) | generated
        members = [m for m in archive.getmembers() if not m.isdir()]
        check(
            all(m.isfile() and m.name.startswith(tag + "/") for m in members),
            "Unsafe or unexpected sdist member.",
        )
        names = {m.name.removeprefix(tag + "/") for m in members}
        check(
            len(members) == len(allowed) and names == allowed,
            f"sdist payload differs: {sorted(names ^ allowed)}",
        )
        for m in members:
            name = m.name.removeprefix(tag + "/")
            stream = archive.extractfile(m)
            assert stream is not None
            data = stream.read()
            if name in expected:
                check(
                    data == expected[name].read_bytes(), f"sdist file differs: {name}"
                )
            elif name.endswith("PKG-INFO"):
                check_metadata(data)
    print(
        "Wheel and sdist: MIT metadata and all declared license files match the originals."
    )


def check_tools() -> None:
    data = read_json(DOCS / "tools.json")
    references = set()
    for workflow_file in (ROOT / ".github/workflows").glob("*"):
        if workflow_file.suffix not in {".yaml", ".yml"}:
            continue
        jobs = yaml.safe_load(workflow_file.read_text())["jobs"]
        references.update(
            row["uses"]
            for job in jobs.values()
            for row in (job, *job.get("steps", []))
            if "uses" in row
        )
    pins = {
        tool["name"] + "@" + tool["source_url"].rstrip("/").split("/")[-1]
        for tool in data["tools"]
        if tool["scope"] == "GitHub Actions workflow reference"
    }
    check(
        references == pins
        and all(re.fullmatch(r"[^@]+@[0-9a-f]{40}", ref) for ref in references),
        f"Unreviewed or stale Actions pin: {sorted(references ^ pins)}",
    )
    for tool in data["tools"]:
        check(
            bool(tool["obligations"])
            and bool(tool["mit_compatibility"])
            and bool(tool["evidence"]),
            f"Incomplete tool review: {tool['id']}",
        )
        for item in tool["license_files"]:
            file = notice_path(item["path"], "tools")
            check(
                sha(file.read_bytes()) == item["sha256"],
                f"Tool license changed: {item['path']}",
            )
    print(
        f"Reviewed tooling entries: {len(data['tools'])}; immutable GitHub Actions: {len(references)}."
    )


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--frontend", type=Path)
    cli.add_argument("--python-dist", type=Path)
    args = cli.parse_args()
    try:
        validate_project()
        check_tools()
        if args.frontend:
            browser_assets(args.frontend)
        if args.python_dist:
            python_distributions(args.python_dist)
    except (
        ValueError,
        KeyError,
        OSError,
        zipfile.BadZipFile,
        tarfile.TarError,
    ) as error:
        print(f"License artifact check failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
