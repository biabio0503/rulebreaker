"""Compare the two frozen independent scorings, excluding measured runtime and memory."""

import gzip
import json

from independent import BASE, key


def main():
    def load(tag):
        return json.loads(
            gzip.decompress((BASE / ("grades/" + tag + ".json.gz")).read_bytes())
        )

    left, right = load("first"), load("repeat")
    fields = {"rss_bytes", "elapsed_ms", "wall_ms"}
    changes = []
    for a, b in zip(left, right, strict=True):
        assert (a["id"], a["mode"]) == (b["id"], b["mode"])
        delta = [k for k in a if k not in fields and key(a[k]) != key(b[k])]
        if delta:
            changes.append(
                {"id": a["id"], "mode": a["mode"], "different_fields": delta}
            )
    result = {
        "cases": len(left),
        "matching": len(left) - len(changes),
        "differences": changes,
    }
    (BASE / "grades/repeat.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )
    print(result)


if __name__ == "__main__":
    main()
