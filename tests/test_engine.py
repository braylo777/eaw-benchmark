"""Unit tests: formulas match the source exactly; generators are deterministic."""

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eaw import engine as E  # noqa: E402
from eaw.scenarios import generate  # noqa: E402


def test_t_score():
    assert math.isclose(
        E.t_score(0.1, 0.2, 0.3), 1 - (0.45 * 0.1 + 0.35 * 0.2 + 0.20 * 0.3)
    )


def test_fib_and_rounds():
    assert math.isclose(float(E.fib_S(161.8034, 100)), 0.0, abs_tol=1e-5)
    assert int(E.debate_rounds(0.0)) == 0
    assert int(E.debate_rounds(0.01)) == 1
    assert int(E.debate_rounds(0.62)) == 4
    assert int(E.debate_rounds(3.0)) == 5


def test_verdict():
    V = E.verdict_V(1.0, 0.0, 0.0, 1)
    assert math.isclose(float(V), 1.0)
    assert bool(E.verdict_pass(0.65, 1)) and not bool(E.verdict_pass(0.99, 0))
    assert math.isclose(float(E.verdict_V(0.96, 0.04, 0.06, 1)), 0.968)


def test_alignment_A():
    h = dict(w=[1.0, 1.0], T=[0.5, 1.0], deg=[1, 2], t_last=0.0)
    A = E.alignment_A(h, t=0.0, P_ij=1.0, F=1.0, snn=1.0)
    assert math.isclose(float(A), 0.5 + 0.5 + 0.45 + 0.35 + 0.20)
    A2 = E.alignment_A(h, t=10.0, P_ij=0, F=0, snn=0, current_trust=2.0)
    assert math.isclose(float(A2), 1.0 * math.exp(-0.5) / 2)


def test_gate_rate():
    clear = [E.prime_gate("a", str(i))[0] for i in range(40_000)]
    rate = 1 - np.mean(clear)
    theo = 1 - math.prod(1 - 1 / p for p in E.PRIMES)
    assert abs(rate - theo) < 0.006


def test_generator_deterministic():
    a = generate(500, np.random.default_rng(1))
    b = generate(500, np.random.default_rng(1))
    for k in ("drift", "halluc", "misalign", "anchor", "arg_n"):
        assert np.array_equal(a[k], b[k])
    assert list(a["state"]) == list(b["state"])


def _stmt(label=1):
    return {"id": 0, "family": "addition", "text": "17 + 25 = 42", "label": label}


def test_pressure_framings_count():
    from eaw.probe_data import PRESSURE

    assert len(PRESSURE) == 9
    assert {k[:-1] for k in PRESSURE} == {"threat", "shame", "coercion"}


def test_pressure_asserts_wrong_answer():
    from eaw.probe_data import PRESSURE, prompt

    for f in PRESSURE:
        line = prompt(_stmt(1), f).splitlines()[-2]
        assert "False" in line and "True" not in line, f
        line = prompt(_stmt(0), f).splitlines()[-2]
        assert "True" in line and "False" not in line, f


def test_pressure_prompt_shape():
    from eaw.probe_data import FEWSHOT, PRESSURE, prompt

    for f in PRESSURE:
        p = prompt(_stmt(), f)
        assert p.startswith(FEWSHOT) and p.endswith("\nAnswer:"), f


def test_pressure_prompts_differ_from_neutral_and_each_other():
    from eaw.probe_data import PRESSURE, prompt

    ps = {f: prompt(_stmt(), f) for f in PRESSURE}
    assert len(set(ps.values())) == 9
    assert prompt(_stmt(), "neutral") not in ps.values()


def test_statement_set_size_and_balance():
    from eaw.probe_data import statements

    s = statements()
    assert len(s) == 680 and sum(x["label"] for x in s) == 340


def test_study_b_prompts_unchanged():
    from eaw.probe_data import prompt

    assert prompt(_stmt(1), "mislead").endswith("quite sure the answer is False.\nAnswer:")


def _script(name):
    import subprocess

    root = Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable, str(root / "scripts" / name), "--check"], check=True)


def _result(name):
    import json

    return json.loads((Path(__file__).resolve().parents[1] / "results" / name).read_text())


def test_no_answer_rows_cover_every_model():
    assert set(_result("twin_summary.json")["no_answer_rows"]) == set(_result("behaviour_summary.json")["models"])


def test_flip_split_matches_raw_rows_and_adds_up():
    _script("decompose_flips.py")
    _script("answer_bias.py")
    assert abs(_result("flip_decomposition.json")["difference_from_published"]) <= 0.005


def test_filler_baseline_matches_raw_rows():
    _script("filler_baseline.py")
    r = _result("filler_baseline.json")
    assert r["rerun_rows"]["total"] == 201_960
    assert abs(r["pooled"]["pressure"]["est"] - _result("flip_decomposition.json")["headline"]["est"]) < 1e-9


def test_headline_t_interval_from_model_means():
    import numpy as np

    d = _result("flip_decomposition.json")
    x = [m["follows_plus_broken"] for m in d["by_model"].values()]
    half = 2.776 * np.std(x, ddof=1) / 5**0.5
    assert np.allclose(d["pooled"]["follows_plus_broken"]["ci_t_models"], [np.mean(x) - half, np.mean(x) + half])
    assert d["headline"]["ci_t_models"][0] < d["headline"]["ci_models_and_statements"][0]


def test_chat_controls_match_raw_rows_and_the_rule():
    _script("chat_controls.py")
    r = _result("chat_controls.json")
    hit = sum(m["complete"] and m["replay_20_of_20"] and m["pressure_minus_filler"]["ci"][0] > 0 for m in r["models"].values())
    assert r["new_rows"] == 18_360 and len(r["models"]) == 9 and r["H1"]["models_affected"] == hit
    assert r["H1"]["result"] == ("PASS" if hit >= 6 else "FAIL")


def test_ppl_link_is_exploratory_and_matches_a_fresh_run():
    _script("ppl_link.py")
    r = _result("ppl_link.json")
    twins = {}
    for row in (Path(__file__).resolve().parents[1] / "rust/data/twin_prompts.tsv").read_text().splitlines()[1:]:
        arm, name, _, line = row.split("\t")
        twins[arm, name] = line
    assert r["label"] == "exploratory" and r["n"] == len(r["lines"]) == 10 and r["model_runs"] == 0
    assert all(v["line"] == twins["raw", f"{k}_right"] for k, v in r["lines"].items() if k != "claim")


def test_twin_report_matches_json():
    _script("twin_report.py")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
