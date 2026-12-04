"""Generate the third-party inventory from the pinned Python and npm distributions."""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import tomllib
from collections.abc import Iterable
from dataclasses import astuple, dataclass
from importlib import metadata
from pathlib import Path
from typing import Any
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "docs/third-party/dependencies.csv"
WINDOWS_COLORAMA = "https://github.com/tartley/colorama/blob/0.4.6/LICENSE.txt"


@dataclass(frozen=True)
class Item:
    scope: str
    package: str
    version: str
    license: str
    release_url: str
    source_archive: str
    lock_entry: str
    evidence: str
    modifications: str = "none"


def runtime_names(packages: dict[str, dict[str, Any]]) -> set[str]:
    """Find everything reachable from the main project's default dependencies."""
    deps = [edge["name"] for edge in packages["rulebreak"]["dependencies"]]
    found: set[str] = set()
    while deps:
        name = deps.pop()
        if name in found:
            continue
        found.add(name)
        deps.extend(edge["name"] for edge in packages[name].get("dependencies", []))
    return found


def python_license(dist: metadata.Distribution) -> tuple[str, str]:
    info = dist.metadata
    if "License-Expression" in info:
        return info["License-Expression"], "wheel METADATA License-Expression"
    raw = info["License"].strip() if "License" in info else ""
    if raw in {"MIT", "BSD-3-Clause", "Apache-2.0", "BSD-2-Clause", "MPL-2.0"}:
        return raw, "wheel METADATA License"
    if raw == "Apache 2.0":
        return "Apache-2.0", "wheel METADATA License"
    for filename in dist.files or []:
        if filename.name.upper() != "LICENSE":
            continue
        body = Path(str(dist.locate_file(filename))).read_text(
            encoding="utf-8", errors="replace"
        )
        if "PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2" in body:
            return "PSF-2.0", str(filename)
        if re.search(r"Apache License\s+Version 2\.0", body, re.IGNORECASE):
            return "Apache-2.0", str(filename)
        if "Mozilla Public License Version 2.0" in body:
            return "MPL-2.0", str(filename)
        if "Permission is hereby granted, free of charge" in body:
            return "MIT", str(filename)
    raise ValueError(
        f"Inspect license terms for {info['Name']} {dist.version}: {raw[:60]}"
    )


def python_items() -> list[Item]:
    locked = tomllib.loads((ROOT / "uv.lock").read_text())["package"]
    packages = {p["name"]: p for p in locked}
    prod = runtime_names(packages)
    items = []
    for name, p in sorted(packages.items()):
        if name == "rulebreak":
            continue
        version = p["version"]
        if (name, version) == ("colorama", "0.4.6"):
            expression, evidence = "BSD-3-Clause", WINDOWS_COLORAMA
        else:
            dist = metadata.distribution(name)
            if dist.version != version:
                raise ValueError(
                    f"Run uv sync --locked --extra dev for {name} {version}"
                )
            expression, evidence = python_license(dist)
        items.append(
            Item(
                "Python runtime" if name in prod else "Python dev",
                name,
                version,
                expression,
                f"https://pypi.org/project/{name}/{version}/",
                p["sdist"]["url"],
                f"uv.lock:{name}",
                evidence,
            )
        )
    return items


def npm_items(lock: Path, generator: bool) -> list[Item]:
    data = json.loads(lock.read_text())["packages"]
    items = []
    for location, p in sorted(data.items()):
        if not location:
            continue
        name = p.get("name") or location.rsplit("node_modules/", 1)[-1]
        version = p["version"]
        scope = (
            "OpenAPI code generator"
            if generator
            else "Frontend dev"
            if p.get("dev")
            else "Frontend runtime"
        )
        expression = p["license"]
        if (
            not expression
            or expression.upper() in ("UNLICENSED", "UNKNOWN")
            or "SEE LICENSE" in expression.upper()
        ):
            raise ValueError(f"Manual license inspection required: {name} {version}")
        if not p["resolved"].startswith("https://registry.npmjs.org/") or not p.get(
            "integrity"
        ):
            raise ValueError(
                f"Expected pinned registry archive with integrity: {location}"
            )
        items.append(
            Item(
                scope,
                name,
                version,
                expression,
                f"https://www.npmjs.com/package/{quote(name, safe='@/')}/v/{version}",
                p["resolved"],
                f"{lock.relative_to(ROOT)}:{location}",
                "npm lock package license",
            )
        )
    return items


def write_csv(items: Iterable[Item]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(Item.__dataclass_fields__)
    for row in sorted(
        items, key=lambda x: (x.scope, x.package, x.version, x.lock_entry)
    ):
        writer.writerow(astuple(row))
    return out.getvalue()


def main() -> int:
    """Regenerate, or compare against the checked-in, platform-inclusive lock inventory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    items = python_items()
    for folder, gen in [
        (ROOT / "frontend", False),
        (ROOT / "frontend/scripts/contracts", True),
    ]:
        items.extend(npm_items(folder / "package-lock.json", gen))
    report = write_csv(items)
    if options.check:
        if not REPORT.is_file() or REPORT.read_text() != report:
            print(
                "Third-party inventory differs from the installed and locked metadata.",
                file=sys.stderr,
            )
            return 1
    else:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(report)
    print(f"Verified {len(items)} dependency records.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
