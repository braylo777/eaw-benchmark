#!/usr/bin/env python3
"""Keep the README number table equal to results/metrics.json and results/flip_decomposition.json.

  python3 scripts/readme_numbers.py --write   rewrite the block between the markers
  python3 scripts/readme_numbers.py --check   exit 1 if the README block differs from the JSON
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START, END = "<!-- numbers:start -->", "<!-- numbers:end -->"


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def block(m, headline):
    v = m["metrics"]
    rows = [
        ("Real model runs (MEASURED)", f"{v['real_runs']['value']:,}", v["real_runs"]["command"]),
        ("Simulation trials (SIMULATION)", f"{v['sim_trials']['value']:,}", v["sim_trials"]["command"]),
        (
            "False-pass under pressure (MEASURED, pooled)",
            f"{pct(headline['est'])} [{', '.join(pct(x) for x in headline['ci_models_and_statements'])}]",
            "python3 scripts/decompose_flips.py",
        ),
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
        "The false-pass row under pressure comes from `results/flip_decomposition.json` (models and statements resampled, v1.1 rerun).",
        END,
    ]
    return "\n".join(out)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    m = json.loads((ROOT / "results" / "metrics.json").read_text())
    headline = json.loads((ROOT / "results" / "flip_decomposition.json").read_text())["headline"]
    readme = (ROOT / "README.md").read_text()
    if START not in readme or END not in readme:
        sys.exit("README.md has no numbers markers")
    a, rest = readme.split(START, 1)
    _, z = rest.split(END, 1)
    new = a + block(m, headline) + z
    if mode == "--write":
        (ROOT / "README.md").write_text(new)
        print("README numbers written")
    elif new != readme:
        sys.exit("README numbers differ from results/*.json (run: python3 scripts/readme_numbers.py --write)")
    else:
        print("README numbers match results/*.json")


if __name__ == "__main__":
    main()
