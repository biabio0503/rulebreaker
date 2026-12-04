"""Construct exactly the product inputs permitted by each preregistered mode."""

import json
from pathlib import Path

from panels import panel_trials


def payloads(panel, repair, split=None):
    essays = json.loads((Path(__file__).with_name("prose.json")).read_text())
    data = {}
    if panel == "prose":
        for k, entry in essays.items():
            for form in ("base", "paraphrase"):
                if form in entry:
                    data[k + "/" + form] = {"text": entry[form]}
            if "answer" in entry:
                data[k + "/clarified"] = {"text": entry["base"] + " " + entry["answer"]}
    else:
        for case in panel_trials(panel):
            if split is not None and case.split != split:
                continue
            for m in ("rules", "intent", "reference"):
                data[case.key + "/" + m] = case.input(m)
                if repair:
                    data[case.key + "/" + m + "/repair"] = case.input(m, repair=True)
    return data
