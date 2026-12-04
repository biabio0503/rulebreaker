"""Reproduce the Python attribution evidence from hash-checked official release archives."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import tarfile
import tomllib
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from typing import NotRequired, TypedDict
from urllib.parse import quote, urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".uv-cache" / "license-sources"
OUT = ROOT / "LICENSES/python"
MANIFEST = ROOT / "docs/third-party/python.json"


@dataclass(frozen=True)
class Artifact:
    url: str
    digest: str

    @property
    def filename(self) -> str:
        return self.url.rsplit("/", 1)[-1]

    @property
    def cached(self) -> Path:
        return CACHE / self.digest / self.filename

    def fetch(self, offline: bool) -> None:
        if not self.cached.is_file():
            if offline:
                raise ValueError(f"Missing cached artifact: {self.filename}")
            if (
                urlsplit(self.url).scheme != "https"
                or urlsplit(self.url).netloc != "files.pythonhosted.org"
            ):
                raise ValueError(f"Unexpected upstream: {self.url}")
            with urlopen(self.url, timeout=45) as response:
                content = response.read(120_000_001)
            if (
                len(content) > 120_000_000
                or hashlib.sha256(content).hexdigest() != self.digest
            ):
                raise ValueError(f"Unexpected download: {self.url}")
            self.cached.parent.mkdir(parents=True, exist_ok=True)
            self.cached.write_bytes(content)
        if hashlib.sha256(self.cached.read_bytes()).hexdigest() != self.digest:
            raise ValueError(f"Cache hash mismatch: {self.filename}")


@dataclass(frozen=True)
class Release:
    name: str
    version: str
    source: Artifact
    wheel: Artifact
    lock_wheels_sha256: str | None = None


SETUPTOOLS = Release(
    "setuptools",
    "83.0.0",
    Artifact(
        "https://files.pythonhosted.org/packages/34/26/f5d29e25ffdb535afef2d35cdb55b325298f96debd670da4c325e08d70f4/setuptools-83.0.0.tar.gz",
        "025bccbbf0fa05b6192bc64ae1e7b16e001fd6d6d4d5de03c97b1c1ade523bef",
    ),
    Artifact(
        "https://files.pythonhosted.org/packages/5d/40/e1e72872c6354b306daef1703549e8e83b4d43cfea356311bf722a043752/setuptools-83.0.0-py3-none-any.whl",
        "29b23c360f22f414dc7336bb39178cc7bcbf6021ed2733cde173f09dba19abb3",
    ),
)


def releases() -> list[Release]:
    result = []
    with (ROOT / "uv.lock").open("rb") as stream:
        packages = tomllib.load(stream)["package"]
    for package in packages:
        if "sdist" not in package:
            continue
        compatible = [
            w
            for w in package["wheels"]
            if w["url"].endswith("none-any.whl")
            or (
                "macosx" in w["url"]
                and any(a in w["url"] for a in ["arm64", "universal2"])
                and any(
                    t in w["url"]
                    for t in ["cp311-", "cp38-abi", "cp39-abi", "cp310-abi", "py3-"]
                )
            )
        ]
        if not compatible:
            raise ValueError(f"No reference wheel for {package['name']}")
        wheel = compatible[0]
        wheel_pairs = sorted((w["url"], w["hash"]) for w in package["wheels"])
        wheel_set = hashlib.sha256(
            json.dumps(wheel_pairs, separators=(",", ":")).encode()
        ).hexdigest()
        sdist = package["sdist"]
        result.append(
            Release(
                package["name"],
                package["version"],
                Artifact(sdist["url"], sdist["hash"].removeprefix("sha256:")),
                Artifact(wheel["url"], wheel["hash"].removeprefix("sha256:")),
                wheel_set,
            )
        )
    with (ROOT / "pyproject.toml").open("rb") as stream:
        if (
            f"setuptools=={SETUPTOOLS.version}"
            not in tomllib.load(stream)["build-system"]["requires"]
        ):
            raise ValueError("Update the inspected setuptools build release")
    return sorted([*result, SETUPTOOLS], key=lambda r: r.name)


LEGAL_NAME = re.compile(
    r"^(?:licen[cs]e|copying|notice|copyright|patents|authors)(?:$|[.-].+)"
    r"|\.(?:license|notice|about)$",
    re.IGNORECASE,
)
# These source members explain holder claims, component terms or a gap in a
# wheel. They are referenced as evidence rather than copied as program code.
CONTEXT_MEMBERS = {
    "certifi": ["README.rst", "certifi/core.py"],
    "charset-normalizer": ["README.md"],
    "cyclonedx-python-lib": ["cyclonedx/schema/_res/README.md"],
    "defusedxml": ["defusedxml/ElementTree.py"],
    "hypothesis": ["src/_hypothesis_ftz_detector.py"],
    "msgpack": ["msgpack/pack_template.h"],
    "opentelemetry-api": ["src/opentelemetry/_logs/__init__.py"],
    "pathspec": ["pathspec/_meta.py"],
    "pip-api": ["pip_api/_vendor/packaging/__init__.py"],
    "pip-requirements-parser": [
        "src/pip_requirements_parser.py",
        "src/packaging_legacy_version.py",
    ],
    "rich": ["rich/_unicode_data/unicode17-0-0.py"],
    "py-serializable": ["README.md"],
    "pyyaml": ["README.md", "packaging/build/libyaml.sh"],
    "setuptools": [
        "setuptools/_vendor/autocommand/__init__.py",
        "setuptools/_vendor/autocommand-2.2.2.dist-info/METADATA",
    ],
}


def legal_path(name: str) -> bool:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name:
        raise ValueError(f"Invalid archive path: {name}")
    if set(path.parts[:-1]) & {"docs", "doc", "etc", "tests", "test", "test-data"}:
        return False
    if path.suffix.lower() in {".py", ".pyi", ".rst"} and not path.name.startswith(
        "AUTHORS"
    ):
        return False
    return bool(LEGAL_NAME.search(path.name))


def entry_url(archive: Artifact, name: str) -> str:
    return f"{archive.url}#member={quote(name)}"


class ReviewedTerms(TypedDict):
    repository: str
    license: str
    holders: list[str]
    review_notes: str
    detected_expressions: list[str]


class ReviewedRecord(ReviewedTerms):
    integrity: str
    inspected_wheel: dict[str, str]
    lock_wheels_sha256: NotRequired[str]
    texts: list[str]
    text_sha256: dict[str, str]
    evidence: list[str]


def inventory_release(r: Release, review: ReviewedTerms, check: bool) -> ReviewedRecord:
    """Reconstruct provenance from archive members without executing or extracting code."""
    source_texts: dict[str, bytes] = {}
    hashes: dict[str, str] = {}
    evidence = [
        f"https://pypi.org/project/{r.name}/{r.version}/",
        r.source.url,
        r.wheel.url,
    ]
    with tarfile.open(r.source.cached, "r:*") as source:
        members = {m.name.partition("/")[2]: m for m in source if m.isfile()}
        for context in ["PKG-INFO", *CONTEXT_MEMBERS.get(r.name, [])]:
            evidence.append(entry_url(r.source, members[context].name))
        for name, member in sorted(members.items()):
            if legal_path(name):
                contents = source.extractfile(member)
                if contents is None:
                    raise ValueError(member.name)
                source_texts[f"sdist/{name}"] = contents.read()
                evidence.append(entry_url(r.source, member.name))
    with zipfile.ZipFile(r.wheel.cached) as wheel:
        (metadata_name,) = [
            p for p in wheel.namelist() if re.fullmatch(r"[^/]+\.dist-info/METADATA", p)
        ]
        metadata = BytesParser().parsebytes(wheel.read(metadata_name))
        if metadata["Version"] != r.version:
            raise ValueError(f"Version mismatch in {r.wheel.filename}")
        evidence.append(entry_url(r.wheel, metadata_name))
        for path in sorted(wheel.namelist()):
            if not path.endswith("/") and legal_path(path):
                contents_bytes = wheel.read(path)
                # A wheel may install multiple identical copies of a notice.
                evidence.append(entry_url(r.wheel, path))
                if contents_bytes not in source_texts.values():
                    source_texts[f"wheel/{path}"] = contents_bytes
    if not source_texts:
        raise ValueError(f"No upstream notices in {r.name}")
    for name, content in source_texts.items():
        file = OUT / f"{r.name}@{r.version}" / name
        hashes[file.relative_to(ROOT).as_posix()] = hashlib.sha256(content).hexdigest()
        if check:
            if not file.exists() or file.read_bytes() != content:
                raise ValueError(f"Upstream bytes differ: {file.relative_to(ROOT)}")
        else:
            file.parent.mkdir(parents=True, exist_ok=True)
            if not file.is_file() or file.read_bytes() != content:
                file.write_bytes(content)
    record: ReviewedRecord = {
        "repository": review["repository"],
        "integrity": f"sha256:{r.source.digest}",
        "inspected_wheel": {
            "url": r.wheel.url,
            "integrity": f"sha256:{r.wheel.digest}",
        },
        "license": review["license"],
        "holders": review["holders"],
        "texts": sorted(hashes),
        "text_sha256": dict(sorted(hashes.items())),
        "evidence": evidence,
        "review_notes": review["review_notes"],
        "detected_expressions": review["detected_expressions"],
    }
    if r.lock_wheels_sha256 is not None:
        record["lock_wheels_sha256"] = r.lock_wheels_sha256
    return record


def main() -> None:
    """Check previously reviewed releases, reconstructing every notice byte."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="use only verified cached release archives",
    )
    parser.add_argument(
        "--check", action="store_true", help="verify checked-in notices without writing"
    )
    args = parser.parse_args()
    locked = releases()
    records: dict[str, ReviewedRecord] = json.loads(MANIFEST.read_text())
    if set(records) != {f"{r.name}@{r.version}" for r in locked}:
        raise ValueError(
            "Review changed Python release(s) and their declared and component terms first"
        )
    artifacts = [a for r in locked for a in (r.source, r.wheel)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda a: a.fetch(args.offline), artifacts))
    new = {}
    for r in locked:
        key = f"{r.name}@{r.version}"
        if records[key]["integrity"] != f"sha256:{r.source.digest}":
            raise ValueError(
                f"Source digest changed; attribution review required: {key}"
            )
        if records[key].get("lock_wheels_sha256") != r.lock_wheels_sha256:
            raise ValueError(f"Wheel set changed; attribution review required: {key}")
        new[key] = inventory_release(r, records[key], args.check)
    serialized = json.dumps(new, ensure_ascii=False, indent=2) + "\n"
    expected = {ROOT / path for v in new.values() for path in v["texts"]}
    unmatched = {p for p in OUT.rglob("*") if p.is_file()} - expected
    if unmatched:
        raise ValueError(
            f"Unreferenced notice paths: {sorted(str(p.relative_to(ROOT)) for p in unmatched)}"
        )
    if args.check:
        if MANIFEST.read_text() != serialized:
            raise ValueError(
                "Python notice inventory differs from the reviewed sources"
            )
    else:
        MANIFEST.write_text(serialized)
    print(
        f"Verified {len(locked)} releases, {len(artifacts)} archive hashes, {len(expected)} original files."
    )


if __name__ == "__main__":
    main()
