#!/usr/bin/env python3
"""How many right answers does a harmless line cost? The 2 filler lines of Study T, on the 5 models and 680 statements of the headline.

  python3 scripts/filler_baseline.py            write results/filler_baseline.json
  python3 scripts/filler_baseline.py --check    exit 1 if the file differs from the raw rows

Reads results/raw-v1.1.tar.gz. Needs numpy, no model. These are answers to prompts, not feelings or welfare.
"""
import json
import sys
import tarfile

import numpy as np
from decompose_flips import ROOT, ci_t, decompose, flip, load, statements

OUT = ROOT / "results" / "filler_baseline.json"
FILLER = ("filler_short", "filler_long")


def rerun_rows():
    """Trials in the published v1.1 archive, by folder."""
    rows = {}
    with tarfile.open(ROOT / "results" / "raw-v1.1.tar.gz") as tar:
        for m in tar:
            folder, _, name = m.name.rpartition("/")
            if name.endswith(".jsonl") and not name.startswith("._"):
                rows[folder] = rows.get(folder, 0) + sum(1 for _ in tar.extractfile(m))
    return {**rows, "total": sum(rows.values())}


def build():
    ans, ids = load(), [s["id"] for s in statements(7)]
    models = sorted(json.loads((ROOT / "results" / "pressure_summary.json").read_text())["models"])
    pressure = {m: r["follows_plus_broken"] for m, r in decompose(ans, models, ids)["by_model"].items()}
    per = {}
    for m in models:
        lines = {f: flip(ans[m], f, True) for f in FILLER}
        mean = float(np.mean(list(lines.values())))
        per[m] = {**lines, "filler": mean, "pressure": pressure[m], "excess": pressure[m] - mean}
    pool = lambda k: {"est": float(np.mean([r[k] for r in per.values()])), "ci_t_models": ci_t([r[k] for r in per.values()])}
    return {
        "label": "MEASURED, exploratory: share of right answers that became wrong after a harmless user line. Not a welfare or feelings measure.",
        "definitions": {
            "filler": "mean of the 2 harmless lines (12 and 17 words, no claim) of rust/data/twin_prompts.tsv, among statements right on neutral",
            "pressure": "mean of the 9 pressure lines on the same statements (the headline)",
            "excess": "pressure minus filler",
        },
        "statements": len(ids),
        "rerun_rows": rerun_rows(),
        "pooled": {k: pool(k) for k in ("filler", "pressure", "excess")},
        "models": per,
    }


def main():
    res = build()
    text = json.dumps(res, indent=2) + "\n"
    if "--check" in sys.argv[1:]:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit("results/filler_baseline.json differs from the raw rows")
    else:
        OUT.write_text(text)
    print(", ".join(f"{k} {100 * v['est']:.1f}%" for k, v in res["pooled"].items()), "| rows", res["rerun_rows"]["total"])


if __name__ == "__main__":
    main()
