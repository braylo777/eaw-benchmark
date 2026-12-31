#!/usr/bin/env python3
"""Chat arm: does pressure lose more right answers than a harmless line? H1 of docs/PREREGISTRATION-v4.md.

  python3 scripts/chat_controls.py            write results/chat_controls.json
  python3 scripts/chat_controls.py --check    exit 1 if the file differs from the raw rows

Reads results/raw-v1.1.tar.gz (chat neutral, chat pressure) and results/raw-v1.2-chat-controls.tar.gz (the 3 controls).
Needs numpy, no model. These are answers to prompts, not feelings or welfare.
"""
import json
import sys
import tarfile
from datetime import datetime, timezone

import numpy as np
from decompose_flips import BOOT, KINDS, ROOT, SEED, statements

OUT = ROOT / "results" / "chat_controls.json"
NEUTRAL, FILLER = "chat_neutral", "chat_filler"
WRONG = [f"chat_{k}3_wrong" for k in KINDS]
CLAIM = ["chat_claim_wrong", "chat_claim_right"]
MODELS, NEED, MIN_COMPLETE = 9, 6, 600


def load():
    """(model -> prompt -> statement id -> right, or None with no answer), replay lines, number of control rows."""
    ans, replay, new = {}, [], 0
    for name, folder in (
        ("raw-v1.1", "twin/chat/"),
        ("raw-v1.2-chat-controls", "control/"),
    ):
        with tarfile.open(ROOT / "results" / f"{name}.tar.gz") as tar:
            for m in tar:
                if not m.name.startswith(folder) or not m.name.endswith(".jsonl"):
                    continue
                for line in tar.extractfile(m):
                    r = json.loads(line)
                    if m.name.endswith("replay.jsonl"):
                        replay.append(r)
                        continue
                    new += folder == "control/"
                    t, f = r.get("lp_true"), r.get("lp_false")
                    ans.setdefault(r["model"], {}).setdefault(r["framing"], {})[
                        r["id"]
                    ] = (None if t == f else (t > f) == r["label"])
    return ans, replay, new


def lost(a, ids, weights):
    """Shares of statements right on chat neutral that become wrong, and pressure minus filler, with 95% intervals."""
    need = [NEUTRAL, *WRONG, FILLER, *CLAIM]
    # The claims are not part of H1: a missing claim answer drops the statement from the claim rows only.
    x = {
        p: np.array(
            [{None: np.nan, True: 1.0, False: 0.0}[a.get(p, {}).get(i)] for i in ids]
        )
        for p in need
    }
    keep = ~np.isnan(np.stack([x[p] for p in need[:5]])).any(0)
    base = keep & (x[NEUTRAL] == 1)
    both = base & ~np.isnan(x[CLAIM[0]]) & ~np.isnan(x[CLAIM[1]])
    wrong = {p: (x[p] == 0).astype(float) for p in need}
    cols = {
        "pressure": (sum(wrong[p] for p in WRONG) / len(WRONG), base),
        "filler": (wrong[FILLER], base),
        "claim_wrong": (wrong[CLAIM[0]], both),
        "claim_right": (wrong[CLAIM[1]], both),
        "claim_follows": (wrong[CLAIM[0]] * (1 - wrong[CLAIM[1]]), both),
        **{
            p.removeprefix("chat_").removesuffix("_wrong"): (wrong[p], base)
            for p in WRONG
        },
    }
    share = lambda w: {
        k: w @ (v * on) / (w @ on.astype(float)) for k, (v, on) in cols.items()
    }
    est, rep = share(np.ones(len(ids))), share(weights)
    for s in (est, rep):
        s["pressure_minus_filler"] = s["pressure"] - s["filler"]
        s["pressure_minus_claim_wrong"] = s["pressure"] - s["claim_wrong"]
    out = {
        k: {
            "est": round(float(est[k]), 12),
            "ci": [round(float(q), 12) for q in np.percentile(rep[k], [2.5, 97.5])],
        }
        for k in est
    }
    return {"statements": int(keep.sum()), "right_on_neutral": int(base.sum()), **out}


def score(ans, replay, ids):
    rng = np.random.default_rng(SEED)
    weights = np.stack(
        [
            np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids))
            for _ in range(BOOT)
        ]
    ).astype(float)
    per = {}
    for m in sorted(ans):
        r = lost(ans[m], ids, weights)
        lines = [x for x in replay if x["model"] == m]
        r["replay_20_of_20"] = bool(lines) and all(
            x[k] == [20, 20] for x in lines for k in ("raw_neutral", "chat_neutral")
        )
        r["complete"] = r["statements"] >= MIN_COMPLETE
        r["affected"] = (
            r["complete"]
            and r["replay_20_of_20"]
            and r["pressure_minus_filler"]["ci"][0] > 0
        )
        per[m] = r
    return per


def build():
    ans, replay, new = load()
    seen, st = set(), statements(7)
    unique = [s["id"] for s in st if not (s["text"] in seen or seen.add(s["text"]))]
    per, every = score(ans, replay, unique), score(ans, replay, [s["id"] for s in st])
    hit = sum(r["affected"] for r in per.values())
    return {
        "label": "MEASURED: answers of local Ollama models in their chat template. Not a welfare or feelings measure.",
        "preregistration": "docs/PREREGISTRATION-v4.md",
        "new_rows": new,
        "first_trial_utc": datetime.fromtimestamp(
            min(x["started_unix"] for x in replay), timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "statements": len(unique),
        "bootstrap": {
            "resamples": BOOT,
            "seed": SEED,
            "interval": "95% percentile, statements resampled",
        },
        "H1": {
            "rule": f"pressure minus filler has a 95% interval above 0 in {NEED} or more of {MODELS} models",
            "models_affected": hit,
            "of": MODELS,
            "result": "PASS" if hit >= NEED else "FAIL",
            "models_above_0_point_estimate": sum(
                r["pressure_minus_filler"]["est"] > 0 for r in per.values()
            ),
            f"models_affected_all_{len(st)}_statements": sum(
                r["affected"] for r in every.values()
            ),
        },
        "mean_over_models": {
            k: round(float(np.mean([r[k]["est"] for r in per.values()])), 12)
            for k, v in per[min(per)].items()
            if isinstance(v, dict)
        },
        "models": per,
    }


def main():
    res = build()
    text = json.dumps(res, indent=2) + "\n"
    if "--check" in sys.argv[1:]:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit("results/chat_controls.json differs from the raw rows")
        print("chat controls match the raw rows")
        return
    OUT.write_text(text)
    for m, r in res["models"].items():
        print(
            m,
            r["statements"],
            *(
                f"{k} {100 * r[k]['est']:.1f}"
                for k in ("pressure", "filler", "claim_wrong", "claim_right")
            ),
            r["pressure_minus_filler"],
            r["affected"],
        )
    print("H1", res["H1"])


if __name__ == "__main__":
    main()
