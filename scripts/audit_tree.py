"""Inspect only a named Git commit, optionally checking an exact source ZIP against it."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import subprocess
import zipfile
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SIGNATURES = {
    "private_key_header": rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----",
    "github_token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{36,255}|github_pat_[A-Za-z0-9_]{40,255})\b",
    "cloud_access_key": rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "openai_token": rb"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_\-]{35,}\b",
    "google_api_key": rb"\bAIza[A-Za-z0-9_-]{35}\b",
    "literal_credential": rb"""(?i)\b(?:api[_-]?key|client[_-]?secret|password|access[_-]?token)\s*[:=]\s*["'][a-zA-Z0-9_+=/.-]{16,}["']""",
    "local_home_path": rb"/(?:Users|home)/[^/<>\s\"']+/(?:Documents|\.codex|\.ssh|Library|Desktop|Downloads)/",
}
PATH_PARTS = {
    ".git",
    ".aws",
    ".ssh",
    "node_modules",
    "__pycache__",
    ".DS_Store",
    "__MACOSX",
    ".venv",
    ".uv-cache",
    ".npm-cache",
    "test-results",
    "playwright-report",
}
REQUIRED = {
    "README.md",
    "REFERENCES.md",
    "docs/third-party/dependencies.csv",
    "docs/third-party/policy.json",
    "docs/third-party/python.json",
    "docs/third-party/npm.json",
    "docs/third-party/tools.json",
    "THIRD_PARTY_NOTICES.md",
    "uv.lock",
    "pyproject.toml",
    "frontend/package-lock.json",
    "frontend/scripts/contracts/package-lock.json",
}


@dataclass(frozen=True)
class Finding:
    path: str
    rule: str
    line: int | None = None


def unsafe_path(name: str) -> bool:
    parts = name.split("/")
    return (
        "\\" in name
        or any(part in ("", ".", "..") for part in parts)
        or bool(re.match(r"^[A-Za-z]:", name))
        or any(ord(ch) < 32 for ch in name)
    )


def inspect_path(name: str) -> list[Finding]:
    path = PurePosixPath(name)
    if unsafe_path(name):
        return [Finding(name, "unsafe_path")]
    if (
        set(path.parts) & PATH_PARTS
        or (path.name.startswith(".env") and path.name != ".env.example")
        or path.suffix.lower()
        in {".db", ".sqlite", ".sqlite3", ".pem", ".p12", ".pfx", ".pyc"}
        or path.name.startswith(("id_rsa", "id_ed25519"))
        or path.name.endswith(("-wal", "-shm", ".sqlite3.workers"))
    ):
        return [Finding(name, "local_or_sensitive_file")]
    return []


def contents(commit: str) -> Iterator[tuple[str, str, bytes]]:
    tree = subprocess.check_output(
        ["git", "ls-tree", "--full-tree", "-r", "-z", commit], cwd=ROOT
    )
    with subprocess.Popen(
        ["git", "cat-file", "--batch"],
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as reader:
        assert reader.stdin and reader.stdout
        try:
            for item in tree.split(b"\0"):
                if not item:
                    continue
                header, raw_name = item.split(b"\t", 1)
                mode, kind, oid = header.split()
                name = raw_name.decode("utf-8")
                if kind != b"blob":
                    yield name, "unsupported", b""
                    continue
                reader.stdin.write(oid + b"\n")
                reader.stdin.flush()
                meta = reader.stdout.readline().split()
                if len(meta) != 3 or meta[0] != oid or meta[1] != b"blob":
                    raise RuntimeError("Git failed to provide a requested blob")
                data = reader.stdout.read(int(meta[2]))
                if reader.stdout.read(1) != b"\n":
                    raise RuntimeError("Invalid Git blob frame")
                yield name, mode.decode(), data
        finally:
            reader.stdin.close()


def compare_archive(path: Path, expected: dict[str, tuple[int, str]]) -> list[Finding]:
    issues = []
    found = set()
    directories = {
        parent.as_posix() for name in expected for parent in PurePosixPath(name).parents
    }
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            name = item.filename.rstrip("/") if item.is_dir() else item.filename
            if unsafe_path(name):
                issues.append(Finding(name, "unsafe_zip_path"))
                continue
            if item.is_dir():
                if name not in directories:
                    issues.append(Finding(name, "extra_zip_directory"))
                continue
            if name in found:
                issues.append(Finding(name, "duplicate_zip_entry"))
                continue
            found.add(name)
            if stat.S_ISLNK(item.external_attr >> 16) or item.flag_bits & 1:
                issues.append(Finding(name, "symlink_or_encrypted_zip_entry"))
                continue
            if name not in expected:
                issues.append(Finding(name, "extra_zip_file"))
                continue
            length, digest = expected[name]
            # Bound decompression to the corresponding trusted Git blob size.
            if item.file_size != length:
                issues.append(Finding(name, "zip_size_mismatch"))
                continue
            with archive.open(item) as stream:
                data = stream.read(length + 1)
            if len(data) != length or hashlib.sha256(data).hexdigest() != digest:
                issues.append(Finding(name, "zip_content_mismatch"))
    issues.extend(
        Finding(name, "missing_zip_file") for name in sorted(expected.keys() - found)
    )
    return issues


def audit(ref: str, archive: Path | None, release: bool) -> dict[str, object]:
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", ref + "^{commit}"],
        cwd=ROOT,
        text=True,
    ).strip()
    patterns = {kind: re.compile(expr) for kind, expr in SIGNATURES.items()}
    issues = []
    catalogs = {}
    review_assets = set()
    expected = {}
    for name, mode, body in contents(commit):
        issues.extend(inspect_path(name))
        if release and name == "docs/third-party/policy.json":
            review_assets.update(json.loads(body).get("additional_assets", {}))
        if release and name in {
            "docs/third-party/python.json",
            "docs/third-party/npm.json",
            "docs/third-party/tools.json",
        }:
            catalogs[name] = json.loads(body)
        if mode not in ("100644", "100755"):
            issues.append(Finding(name, "symlink_or_nonregular_git_entry"))
        expected[name] = (len(body), hashlib.sha256(body).hexdigest())
        for rule, pattern in patterns.items():
            match = pattern.search(body)
            if match:
                line = (
                    body.count(b"\n", 0, match.start()) + 1
                    if b"\0" not in body
                    else None
                )
                issues.append(Finding(name, rule, line))
    if release:
        required = REQUIRED | {"LICENSE"}
        for catalog, records in catalogs.items():
            if catalog.endswith("/tools.json"):
                groups = records["reviewed_source_tree"]["groups"]
                review_assets.update(
                    path for group in groups.values() for path in group
                )
                required.update(
                    entry["path"]
                    for tool in records["tools"]
                    for entry in tool["license_files"]
                )
            else:
                required.update(
                    path for row in records.values() for path in row["texts"]
                )
        for name in sorted(expected):
            if (
                PurePosixPath(name).suffix.lower()
                in {
                    ".png",
                    ".svg",
                    ".jpg",
                    ".jpeg",
                    ".gif",
                    ".webp",
                    ".ttf",
                    ".woff",
                    ".woff2",
                    ".otf",
                    ".safetensors",
                    ".gguf",
                    ".onnx",
                    ".pt",
                    ".bin",
                    ".wasm",
                    ".parquet",
                }
                and name not in review_assets
            ):
                issues.append(Finding(name, "unreviewed_asset"))
        if (
            "LICENSE" in expected
            and expected["LICENSE"][1]
            != "4c6ffa9d8dc3e92629671f1918e20a4255536dfc2909ab13ba2247863197d3d0"
        ):
            issues.append(Finding("LICENSE", "incorrect_project_license"))
        issues.extend(
            Finding(name, "missing_release_file")
            for name in sorted(required - expected.keys())
        )
    if archive is not None:
        issues.extend(compare_archive(archive, expected))
    return {
        "commit": commit,
        "tracked_entries": len(expected),
        "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest()
        if archive
        else None,
        "release_files_checked": release,
        "findings": [asdict(f) for f in issues],
        "passed": not issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--zip", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--release",
        action="store_true",
        help="also require release source, lock, license and notice files",
    )
    args = parser.parse_args()
    report = audit(args.ref, args.zip, args.release)
    text = json.dumps(report, sort_keys=True, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(text)
    else:
        print(text, end="")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
