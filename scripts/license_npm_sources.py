"""Compare the notice catalog with its locked npm archives and upstream originals.

Use --fetch to populate a separate download cache, then omit it for an offline rerun.
Existing npm caches are read without modification. No package is extracted or executed.
"""

import argparse
import base64
import hashlib
import json
import re
import tarfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
LOCKS = ("frontend/package-lock.json", "frontend/scripts/contracts/package-lock.json")
MAX_DOWNLOAD = 128 * 1024 * 1024


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def download(url: str, cache_file: Path, algorithm: str, expected: str) -> Path:
    parsed = urlparse(url)
    require(
        parsed.scheme == "https"
        and parsed.netloc
        in {"registry.npmjs.org", "raw.githubusercontent.com", "lauri.rooden.ee"},
        f"Unexpected source URL: {url}",
    )
    with urlopen(url, timeout=90) as response:
        data = response.read(MAX_DOWNLOAD + 1)
    require(len(data) <= MAX_DOWNLOAD, f"Source exceeds download limit: {url}")
    require(
        hashlib.new(algorithm, data).hexdigest() == expected, f"Digest mismatch: {url}"
    )
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_bytes(data)
    return cache_file


def archive_path(
    url: str, integrity: str, cache: Path, npm_caches: list[Path], fetch: bool
) -> Path:
    algorithm, encoded = integrity.split("-", 1)
    require(algorithm == "sha512", f"Unexpected lock integrity algorithm: {algorithm}")
    digest = base64.b64decode(encoded, validate=True).hex()
    relative = (
        Path("_cacache/content-v2") / algorithm / digest[:2] / digest[2:4] / digest[4:]
    )
    local = cache / digest
    for file in [local, *(directory / relative for directory in npm_caches)]:
        if file.is_file():
            with file.open("rb") as handle:
                actual = hashlib.file_digest(handle, algorithm).hexdigest()
            require(actual == digest, f"Bad cached archive: {url}")
            return file
    require(fetch, f"Cache miss for {url}. Use --fetch or supply --npm-cache.")
    return download(url, local, algorithm, digest)


def read_member(archive: tarfile.TarFile, name: str) -> bytes:
    member = archive.getmember(name)
    require(
        member.isfile() and member.size <= MAX_DOWNLOAD,
        f"Invalid archive member {name}",
    )
    stream = archive.extractfile(member)
    if stream is None:
        raise ValueError(f"Unreadable archive member {name}")
    return stream.read()


def verify(cache: Path, npm_caches: list[Path], fetch: bool) -> None:
    catalog = json.loads((ROOT / "docs/third-party/npm.json").read_bytes())
    locks = {}
    placements = 0
    for lock in LOCKS:
        for path, meta in json.loads((ROOT / lock).read_bytes())["packages"].items():
            if not path:
                continue
            placements += 1
            name = path.rsplit("node_modules/", 1)[-1]
            key = f"{name}@{meta['version']}"
            previous = locks.setdefault(key, meta)
            require(previous["integrity"] == meta["integrity"], f"Lock conflict: {key}")
    require(set(catalog) == set(locks), "Catalog keys differ from the two npm locks")

    members: dict[str, dict[str, set[tuple[str, str]]]] = defaultdict(
        lambda: defaultdict(set)
    )
    external: dict[str, str] = {}
    local_paths = set()
    references = 0
    for key, record in catalog.items():
        meta = locks[key]
        require(record["integrity"] == meta["integrity"], f"Incorrect SRI: {key}")
        require(record["license"] == meta["license"], f"Incorrect lock license: {key}")
        paths = set(record["texts"])
        require(paths == set(record["text_sha256"]) == set(record["text_sources"]), key)
        for path in paths:
            local = ROOT / path
            require(
                local.resolve().is_relative_to(ROOT / "LICENSES/npm"),
                f"Unsafe path: {path}",
            )
            local_paths.add(local)
            digest = record["text_sha256"][path]
            require(
                hashlib.sha256(local.read_bytes()).hexdigest() == digest,
                f"Altered notice: {path}",
            )
            sources = record["text_sources"][path]
            require(
                bool(sources) and set(sources) <= set(record["evidence"]),
                f"Missing source: {path}",
            )
            for source in sources:
                references += 1
                url, sep, entry = source.partition("!/")
                if sep:
                    name, _, fragment = entry.partition("#")
                    members[url][name].add((fragment, digest))
                else:
                    require(
                        external.setdefault(url, digest) == digest,
                        f"Conflicting text for {url}",
                    )
    require(
        local_paths == set((ROOT / "LICENSES/npm").glob("*")),
        "Unlisted or missing notices",
    )

    for key, meta in locks.items():
        url = meta["resolved"]
        path = archive_path(url, meta["integrity"], cache, npm_caches, fetch)
        with tarfile.open(path, mode="r:gz") as archive:
            manifests = [
                m.name
                for m in archive
                if m.isfile() and Path(m.name).name == "package.json"
            ]
            manifest = json.loads(
                read_member(
                    archive, min(manifests, key=lambda p: (p.count("/"), len(p)))
                )
            )
            require(
                f"{manifest['name']}@{manifest['version']}" == key,
                f"Unexpected manifest: {key}",
            )
            require(
                manifest["license"] == meta["license"],
                f"Unexpected upstream license: {key}",
            )
            for name, slices in members.pop(url, {}).items():
                raw = read_member(archive, name)
                for fragment, digest in slices:
                    if fragment:
                        match = re.fullmatch(r"bytes=(\d+)-(\d+)", fragment)
                        require(match is not None, f"Unexpected fragment: {fragment}")
                        assert match is not None
                        start, end = map(int, match.groups())
                        require(
                            0 <= start <= end < len(raw), f"Bad source range: {name}"
                        )
                        content = raw[start : end + 1]
                    else:
                        content = raw
                    require(
                        hashlib.sha256(content).hexdigest() == digest,
                        f"Original differs: {url}!/{name}",
                    )
    require(not members, "A notice source uses an archive missing from the locks")
    for url, digest in external.items():
        target = cache / "originals" / digest
        if not target.is_file():
            require(
                fetch, f"Original text is absent from the cache: {url}. Use --fetch."
            )
            download(url, target, "sha256", digest)
        require(
            hashlib.sha256(target.read_bytes()).hexdigest() == digest,
            f"Changed original: {url}",
        )
    print(
        f"{placements} locked locations, {len(locks)} verified archives, {len(local_paths)} text files"
    )
    print(
        f"{references} source references verified, including {len(external)} external original text URLs"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cache", type=Path, default=ROOT / ".npm-cache" / "rulebreak-notices"
    )
    parser.add_argument("--npm-cache", type=Path, action="append", default=[])
    parser.add_argument(
        "--fetch", action="store_true", help="Download missing upstream artifacts"
    )
    args = parser.parse_args()
    try:
        verify(
            args.cache,
            [*args.npm_cache, ROOT / ".npm-cache", Path.home() / ".npm"],
            args.fetch,
        )
    except (ValueError, OSError, KeyError, tarfile.TarError) as exc:
        parser.exit(1, f"License verification failed: {exc}\n")
