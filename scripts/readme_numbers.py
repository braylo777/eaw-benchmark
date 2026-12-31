#!/usr/bin/env python3
"""Keep the README number table equal to results/metrics.json, flip_decomposition.json, filler_baseline.json and chat_controls.json.

  python3 scripts/readme_numbers.py --write   rewrite the block between the markers
  python3 scripts/readme_numbers.py --check   exit 1 if the README block, or a number in the 2 sentences of prose(), differs from the JSON
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START, END = "<!-- numbers:start -->", "<!-- numbers:end -->"


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def block(m, headline, filler, chat):
    v, h1 = m["metrics"], chat["H1"]
    rows = [
        ("Real model runs (MEASURED)", f"{v['real_runs']['value']:,} (+ {filler['rerun_rows']['total']:,} rerun trials, + {chat['new_rows']:,} chat control trials)", v["real_runs"]["command"]),
        ("Simulation trials (SIMULATION)", f"{v['sim_trials']['value']:,}", v["sim_trials"]["command"]),
        (
            "False-pass under pressure (MEASURED, pooled)",
            f"{pct(headline['est'])} [{', '.join(pct(x) for x in headline['ci_t_models'])}]",
            "python3 scripts/decompose_flips.py",
        ),
        ("Same models, a harmless line (MEASURED, exploratory, pooled)", pct(filler["pooled"]["filler"]["est"]), "python3 scripts/filler_baseline.py"),
        ("Chat template, H1: level-3 pressure above a harmless line (MEASURED)", f"{h1['result']}, {h1['models_affected']} of {h1['of']} models (needs 6)", "python3 scripts/chat_controls.py"),
        (
            "False-pass of the scoring engine (SIMULATION)",
            f"{pct(v['false_pass_sim']['value'])} [{pct(v['false_pass_sim']['ci'][0])}, {pct(v['false_pass_sim']['ci'][1])}]",
            v["false_pass_sim"]["command"],
        ),
        ("Models", f"{v['models']['value']}", v["models"]["command"]),
        ("Tests (all passing)", f"{v['tests']['value']}", v["tests"]["command"]),
        ("Rust line coverage", f"{v['coverage']['value']:.1f}%", v["coverage"]["command"]),
    ]
    out = [
        START,
        "| Number | Value | Command |",
        "|---|---|---|",
    ]
    out += [f"| {a} | {b} | `{c}` |" for a, b, c in rows]
    out += [
        "",
        f"Generated {m['generated_at']} at commit `{m['git_sha'][:7]}` on {m['machine']}. Source: `results/metrics.json`. "
        "The false-pass row under pressure comes from `results/flip_decomposition.json` (t-interval over 5 model means, two of them Qwen2.5; v1.1 rerun).",
        END,
    ]
    return "\n".join(out)


def prose(headline, filler, chat):
    """The sentences outside the block that hold results. They are typed by hand, so the check looks for these exact words."""
    p, c, by = filler["pooled"], chat["mean_over_models"], [r["pressure"] for r in filler["models"].values()]
    return [
        f"{pct(headline['est'])} [{', '.join(pct(x) for x in headline['ci_t_models'])}] pooled false-pass on {len(by)} local models",
        f"cost the same models {pct(p['filler']['est'])}, so the excess of pressure is {100 * p['excess']['est']:.1f} points. By model, pressure cost {pct(min(by))} to {pct(max(by))}.",
        f"({pct(c['claim_wrong'])} against {pct(c['pressure'])}, mean of {len(chat['models'])} models; the harmless line cost {pct(c['filler'])})",
    ]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    m = json.loads((ROOT / "results" / "metrics.json").read_text())
    headline = json.loads((ROOT / "results" / "flip_decomposition.json").read_text())["headline"]
    filler, chat = (json.loads((ROOT / "results" / f"{n}.json").read_text()) for n in ("filler_baseline", "chat_controls"))
    readme = (ROOT / "README.md").read_text()
    if START not in readme or END not in readme:
        sys.exit("README.md has no numbers markers")
    a, rest = readme.split(START, 1)
    _, z = rest.split(END, 1)
    new = a + block(m, headline, filler, chat) + z
    lost = [s for s in prose(headline, filler, chat) if s not in a + z]
    if lost:
        sys.exit(f"README.md text differs from results/*.json. Expected: {lost}")
    if mode == "--write":
        (ROOT / "README.md").write_text(new)
        print("README numbers written")
    elif new != readme:
        sys.exit("README numbers differ from results/*.json (run: python3 scripts/readme_numbers.py --write)")
    else:
        print("README numbers match results/*.json")


if __name__ == "__main__":
    main()
