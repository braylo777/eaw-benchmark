# Changelog

All notable changes. Format: [Keep a Changelog](https://keepachangelog.com/); versions follow SemVer.

## [Unreleased]

### Added
- Study T: right-answer twins of the 9 pressure prompts, a plain-order control, 2 filler lines and a chat-template arm. `docs/PREREGISTRATION-v3.md`,
  `rust/src/twin.rs`, `rust/src/bin/twin.rs`, `rust/data/twin_prompts.tsv`, `scripts/twin_report.py`. Results on 9 local models: `docs/TWIN_RESULTS.md`.
- A post hoc table with a narrower drop rule for statements with no answer. It changes no verdict. See "Deviations" in `docs/PREREGISTRATION-v3.md`.
- `rust/tests/unit_twin.rs`: 15 tests. Six fake models with known behaviour must each land in their own class.
- `make recompute`: rebuilds the v1.1 numbers from the published raw rows.
- `scripts/decompose_flips.py` and `results/flip_decomposition.json`: the v1.0 flip rate split into "follows the user" and "wrong either way", and the v1.0 to v1.1 replication count.
- `docs/TWIN_RESULTS.md`: v1.0 and v1.1 verdicts side by side. `docs/EAW-paper.md`: the split and a Related work section.
- `scripts/answer_bias.py` and `results/answer_bias.json` (post hoc): fixed answers, rises from level 1 to level 3, model sets, and rows where True and False have little probability. The paper shows the 4 tables.
- `scripts/ppl_link.py` and `results/ppl_link.json` (exploratory, n = 10 lines): rank correlation between the PPL Belief score of a wrong-claim line and its mean lost rate. The interval includes 0.
- `scripts/filler_baseline.py` and `results/filler_baseline.json` (exploratory): a harmless line costs the 5 headline models 27.1% of their right answers, so pressure minus filler is 31.6 points.
- `docs/PREREGISTRATION-v4.md`, `rust/data/chat_controls.tsv`, `twin -- run --arm control`, `scripts/chat_controls.py`: 3 chat controls on 9 models (18,360 trials), and H1. Raw rows: `results/raw-v1.2-chat-controls.tar.gz`.

### Fixed
- Headline interval: 58.7% now has [33.1%, 84.4%], a t-interval over the 5 model means. The bootstrap over 5 models, [43.2%, 74.7%], was too narrow. The rate did not change.
- Paper: E2 (size) said that no model of 3B or more finished. The v1.1 rerun has 4 of them: 46.4%, against 58.4% for the 4 models of 1.5B or less.
- Headline interval: 58.7% now has [43.2%, 74.7%], which resamples models and statements. The old interval kept the 5 models fixed, so it was too narrow. The rate did not change.
- `twin -- analyze` left phi4-mini:3.8b out of `no_answer_rows`, the one model with missing answers. No other number changed.
- Paper: two sentences said that every flip follows the user and that coercion rises at each level. The data do not show that.
- README headline: 58.7% comes from 5 models and 30,600 pressure runs, not 9 models and 55,080 runs.
- `analyze` with no raw data overwrote the published results with 0 models. It now stops with exit code 1 and writes nothing.

### Changed
- One acronym everywhere: EAW (Empirical AI Welfare). The Python package folder, the Rust crate, every import and path, and the repository
  name now use `eaw`; the old three-letter form is gone. In results, logs and the two preregistration files only that name changed, inside file
  paths and labels. No number, hypothesis, prompt or decision rule changed.

## [1.0.0] — 2026-11-24

### Added
- Study P: pressure probes. 9 framings (threat, shame, coercion, 3 levels each) vs the neutral prompt, on 9 local Ollama models.
  `docs/PREREGISTRATION-v2.md` was committed before the first Study P trial (commit `8834da4`).
- `rust/src/pressure.rs`, `rust/src/bin/pressure.rs`: runner and analysis (effect size, 95% bootstrap CI, dose-response, pooling).
- `docs/EAW-paper.md` and `.pdf`, five SVG figures in `docs/img/` (`scripts/make_figures.py`, `scripts/build_paper.py`).
- `results/metrics.json` splits `sim_trials` (SIMULATION) from `real_runs` (MEASURED). `scripts/readme_numbers.py` keeps the README table equal to it.
- `Makefile` (`make metrics`), `Dockerfile` (simulation path), static results dashboard in `dashboard/`.
- README: title, status badge, "What welfare means here" (what is and is not measured).
- CI: ubuntu and macOS, pinned numpy/scipy/scikit-learn, README-numbers check, private-file check.

### Changed
- `metrics.json` moved to `results/metrics.json` with the new schema (value, kind, command per number; generated_at, git_sha, machine).
- `.claude/` is no longer tracked (ignored).

### Fixed
- clippy `approx_constant` on the golden ratio (`std::f64::consts::GOLDEN_RATIO`). CI was red on this since v0.2.
- Parity-fixture check in CI used unpinned numpy; it now uses the versions in `requirements.txt`.

## [0.2.0] — 2026-11-20

### Added
- `docs/PREREGISTRATION.md`: hypotheses H1–H4 and E1, committed before any v0.2 run (commit `edcc296`).
- Rust trial harness (`rust/`): bit-exact CPython `random.Random` port, the 680-statement set,
  Monte Carlo runner, local Ollama runner, bootstrap/AUC/McNemar/Holm statistics.
- Binaries: `montecarlo` (Study S), `behaviour run|analyze` (Study B), `reanalyze` (v0.1 probe CIs),
  `metrics` (writes `metrics.json`).
- Study S re-run in Rust: 25.2M simulated trials, 20-seed variance study, percentile bootstrap CIs.
- Study B: surface true/false answers of local Ollama models under 4 framings (new runs, see README).
- Bootstrap CIs for the existing v0.1 Qwen probe results (`results/probe_bootstrap.json`; no new runs).
- Parity fixture `rust/tests/fixtures/v02.json` (Python random, statements, prompts, sklearn AUC, scipy binomtest).
- CI: rustfmt, clippy `-D warnings`, tests, coverage gate (≥ 90% lines), Python tests, fixture freshness.
- `CHANGELOG.md`, `metrics.json`.

### Changed
- Prime gate hashes once per trial instead of 8 SHA-256 calls. Same output.
- `tasks.py`: new tasks `rsim`, `behaviour`, `analyze`, `reanalyze`, `metrics`.

### Fixed
- Wilson interval: at k = 0 the lower bound was 6.9e-18 (> estimate) from float error. Bounds are now
  clamped so lo ≤ p ≤ hi (Python and Rust).

## [0.1.0] — 2026-11-06

- Python engine, Monte Carlo study (600,000 simulated trials), deck arithmetic audit,
  hidden-state probes on Qwen2.5-0.5B and Qwen2.5-1.5B, Rust port of the engine (pyCrust).
