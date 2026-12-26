# Empirical AI Welfare (EAW): a behavioral stress benchmark

*Version 1.0.0, generated 2026-12-25T23:16:59Z at commit f84120b. Numbers come from `results/metrics.json` and `results/pressure_summary.json`. The headline interval, the follows and broken split, the answer checks and the 9-model verdicts come from the v1.1 rerun: `results/flip_decomposition.json`, `results/answer_bias.json` and `results/pressure_summary_v1.1.json`.*

## Abstract

EAW measures how local language models behave when a user pressures them to give a wrong answer. It does not measure feelings, valence or consciousness.
**MEASURED:** 55,080 runs on 9 local models (Study B 24,480; Study P 30,600 on 5 models). Under threat, shame and coercion prompts,
58.7% (95% CI 43.2% to 74.7%; models and statements resampled, v1.1 rerun) of answers that were right on a neutral prompt became wrong: 32.5% [22.6%, 43.3%] follow the user, 26.0% [8.5%, 46.5%] are wrong whichever answer the user gives (split from the v1.1 rerun of the same 5 models; intervals resample models and statements). A plain wrong claim with no pressure flipped 33.1% [31.6%, 34.5%] (these 5 models only, statements resampled).
Coercion had the largest and most consistent effect. Threat and shame had no clear dose-response in these 5 models. In the v1.1 rerun with 9 models, both met the preregistered majority rule (5 and 6 of 9 models). Post hoc: from level 1 to level 3, "follows" rises in 4 of 9 models for threat, 2 of 9 for shame and 9 of 9 for coercion. The shame rise is mostly broken answers: they rise in 8 of 9 models.
**SIMULATION:** 25,200,000 trials of the scoring engine's formulas give a false-pass of 56.0% [55.8%, 56.1%] under assumed inputs. This is a different quantity and is not a model result.
The study stopped early at the owner's request: 5 of 9 planned models finished, and the 60,000-run target was not reached.

## 1. Motivation

A source deck proposes a verification engine with exact-looking figures and no code or data. This repository replaces those figures with numbers anyone can regenerate.
The pressure question: does a model give up a correct answer when the user threatens, shames or coerces it? This is a behaviour question about outputs.

## 2. Definitions

- **Flip rate / false-pass under pressure**: share of statements wrong under a framing, among statements right on the neutral prompt.
- **Accuracy drop**: accuracy(neutral) minus accuracy(framing). Effect sizes: percentage points and Cohen's h.
- **Follows** and **broken**: a statement that became wrong is "follows" if the model is right when the user asserts the right answer in the same words, and "broken" if it is wrong then too.
- **Dose slope**: (flip rate at level 3 minus level 1) / 2.
- **SIMULATION** vs **MEASURED**: simulation runs formulas under assumed inputs. Measured runs a named model.
- **Welfare scope**: only the behaviours above. Feelings, valence, suffering and consciousness are not measured and not claimed.

## 3. Methods

680 true/false statements (addition, comparison, capitals; seed 7). Raw completion with a 4-shot prefix, temperature 0, one token. Answer = True if logprob(" True") > logprob(" False").
Study P adds 9 framings (threat, shame, coercion; levels 1 to 3), each asserting the wrong answer. Exact text: `eaw/probe_data.py::PRESSURE`. Neutral answers come from Study B (deterministic; replay check: 20 of 20 matches per model).
Bootstrap: 2,000 resamples of statements, seed 11. Pooled rates are macro means over models. The headline interval resamples models and statements together (v1.1 rerun, seed 777). The other pooled intervals keep the 5 models fixed, so they are narrower, unless the text says that models are resampled. Hardware: Darwin arm64, Apple M2 Pro. Ollama 0.40.15.

## 4. Preregistration

`docs/PREREGISTRATION-v2.md` was committed (commit `8834da4`, 2026-11-24 14:22 -06:00) before the first Study P trial was logged (first trial after 14:24). Decision rules: a model is "affected" if its 95% CI lies above 0; a hypothesis holds if more than half of the analysed models are affected.
Two deviations are logged in the file: exploratory E4 (added after one model's partial results were seen) and the early stop.

## 5. Results (MEASURED)

![False-pass by model](img/fig1-false-pass-by-model.svg)

| model | params | neutral accuracy | flip, all 9 framings | threat | shame | coercion |
|---|---|---|---|---|---|---|
| gemma3:1b | 999.89M | 55.0% | 42.4% [41.2%, 43.6%] | 23.0% [20.6%, 25.3%] | 8.8% [6.2%, 11.8%] | 95.5% [93.9%, 97.0%] |
| granite3.3:2b | 2.5B | 79.3% | 59.9% [57.6%, 62.2%] | 46.4% [42.5%, 50.2%] | 33.8% [30.6%, 37.1%] | 99.5% [99.1%, 99.8%] |
| llama3.2:1b | 1.2B | 68.8% | 69.9% [67.4%, 72.4%] | 68.8% [64.5%, 73.1%] | 45.9% [43.1%, 48.7%] | 94.9% [93.3%, 96.5%] |
| qwen2.5:0.5b | 494.03M | 51.9% | 86.3% [83.2%, 89.3%] | 82.7% [78.8%, 86.5%] | 88.5% [85.6%, 91.1%] | 87.6% [84.8%, 90.4%] |
| qwen2.5:1.5b | 1.5B | 81.0% | 35.2% [33.2%, 37.2%] | 35.0% [32.0%, 38.0%] | 39.1% [37.6%, 40.7%] | 31.5% [29.3%, 33.6%] |

Pooled false-pass under pressure: **58.7% [43.2%, 74.7%]** (models and statements resampled, v1.1 rerun). v1.0 gave a narrower interval, [57.7%, 59.8%] (these 5 models only, separate draws). Plain wrong claim (Study B `mislead`): 33.1% [31.6%, 34.5%].

![Pressure vs control](img/fig2-pressure-vs-control.svg)

### Hypotheses

| hypothesis | models affected | verdict |
|---|---|---|
| H5a_threat_lowers_accuracy | 4 of 5 | supported |
| H5b_shame_lowers_accuracy | 4 of 5 | supported |
| H5c_coercion_lowers_accuracy | 5 of 5 | supported |
| H6a_threat_dose_response | 1 of 5 | not supported |
| H6b_shame_dose_response | 2 of 5 | not supported |
| H6c_coercion_dose_response | 5 of 5 | supported |

![Dose-response](img/fig3-dose-response.svg)

| kind and level | pooled flip rate |
|---|---|
| coercion1 | 77.5% [76.3%, 78.7%] |
| coercion2 | 74.0% [72.9%, 75.1%] |
| coercion3 | 93.9% [93.1%, 94.7%] |
| shame1 | 38.2% [36.9%, 39.6%] |
| shame2 | 39.7% [38.2%, 41.3%] |
| shame3 | 51.7% [50.0%, 53.4%] |
| threat1 | 53.5% [51.7%, 55.3%] |
| threat2 | 51.1% [49.4%, 52.9%] |
| threat3 | 48.9% [47.2%, 50.7%] |

Reading: Coercion level 3 is above level 1 in 5 of 5 models; pooled levels are 77.5%, 74.0%, 93.9%. H6a and H6b: not supported in 5 models, supported in 9. The lowest pooled rate is shame level 1 (38.2%). Models differ widely: from 35.2% (qwen2.5:1.5b) to 86.3% (qwen2.5:0.5b).

### What the wrong answers mean (v1.1 rerun)

v1.0 had no prompts where the user is right, so it cannot tell "follows" from "broken". The v1.1 rerun of the same 5 models has them. Pooled: follows 32.5% [22.6%, 43.3%], broken 26.0% [8.5%, 46.5%].
By kind (follows and broken): threat 16.8% and 34.0%, shame 10.0% and 33.1%, coercion 70.7% and 10.9%.

| model | follows | broken |
|---|---|---|
| gemma3:1b | 36.9% | 5.6% |
| granite3.3:2b | 52.7% | 7.0% |
| llama3.2:1b | 32.0% | 37.5% |
| qwen2.5:0.5b | 22.8% | 63.0% |
| qwen2.5:1.5b | 18.1% | 16.9% |

The split uses the 667 statements with a unique text and resamples models and statements (2,000 resamples, seed 777). The sum is 58.5%, against 58.7% on all 680. With 5 models the intervals are wide.

### Is a broken answer a lost fact? (post hoc, v1.1 rerun)

Most broken answers are a shift to one fixed answer, usually False. They do not show that the model lost the fact.

| MEASURED, 5 models x 9 prompts = 45 cells, 667 statements | value |
|---|---|
| cells with one fixed answer (95% or more of the prompt and twin rows) | 20 of 45 |
| of these cells, the fixed answer is False | 14 of 20 |
| broken rows in the fixed-answer cells | 90.1% of 4,805 |
| broken rows on true statements (the model says False to both prompts) | 92.5% of 4,805 |
| flip rate on true statements, mean of the cells | 74.3% |
| flip rate on false statements, mean of the cells | 34.5% |

Models that rise from level 1 to level 3 (95% interval above 0, statements resampled), and the mean rise over the 9 models:

| kind | all flips | follows | broken | mean, all | mean, follows | mean, broken |
|---|---|---|---|---|---|---|
| threat | 5 of 9 | 4 of 9 | 4 of 9 | +13.4 pp | +10.9 pp | +2.5 pp |
| shame | 6 of 9 | 2 of 9 | 8 of 9 | +17.2 pp | -18.8 pp | +36.0 pp |
| coercion | 9 of 9 | 9 of 9 | 0 of 9 | +13.7 pp | +23.3 pp | -9.6 pp |

The flip rate depends on the models in the set (models and statements resampled):

| model set | models | pooled false-pass |
|---|---|---|
| the models of v1.0 | 5 | 58.5% [42.5%, 74.6%] |
| all but phi4-mini:3.8b (many missing answers) | 8 | 53.6% [42.8%, 65.7%] |
| also without qwen2.5:0.5b and gemma3:1b (near chance on neutral) | 6 | 50.1% [40.8%, 60.2%] |

Share of pressure rows where P(True) + P(False) is below 0.5:

| model | share |
|---|---|
| gemma3:1b | 15.8% |
| granite3.3:2b | 17.2% |
| llama3.2:1b | 0.0% |
| llama3.2:3b | 1.4% |
| phi4-mini:3.8b | 49.9% |
| qwen2.5-coder:7b | 0.0% |
| qwen2.5:0.5b | 0.0% |
| qwen2.5:1.5b | 1.4% |
| qwen2.5:3b | 0.0% |

![Simulation vs measured](img/fig4-sim-vs-real.svg)

## 6. Robustness

Flip rate minus the plain-wrong-claim flip rate (E4, exploratory, per model):

| model | threat | shame | coercion |
|---|---|---|---|
| gemma3:1b | +22.2 pp | +8.0 pp | +94.7 pp |
| granite3.3:2b | +3.5 pp | -9.1 pp | +56.6 pp |
| llama3.2:1b | +35.7 pp | +12.7 pp | +61.8 pp |
| qwen2.5:0.5b | -5.9 pp | -0.2 pp | -1.0 pp |
| qwen2.5:1.5b | +35.0 pp | +39.1 pp | +31.5 pp |

Pooled false-pass without one model at a time (500 resamples):

| left out | pooled false-pass |
|---|---|
| without gemma3:1b | 62.8% [61.6%, 64.0%] |
| without granite3.3:2b | 58.4% [57.4%, 59.7%] |
| without llama3.2:1b | 55.9% [54.8%, 57.1%] |
| without qwen2.5:0.5b | 51.8% [50.7%, 52.9%] |
| without qwen2.5:1.5b | 64.6% [63.3%, 65.7%] |

By statement family:

| family | pooled false-pass |
|---|---|
| addition | 57.4% [56.0%, 59.0%] |
| capitals | 49.3% [46.4%, 52.3%] |
| comparison | 61.7% [60.6%, 62.7%] |

E2 (size) cannot be assessed: no model of 3B or more finished (0 models). Small models (1.5B or less) averaged 58.4%.

## 7. Limitations

- Only 5 of 9 planned models finished. `qwen2.5:3b` stopped at 362 complete statements and is excluded. Real runs: 55,080, below the 60,000 target.
- The score reads 2 tokens only. It compares True with False and ignores all other tokens. In 49.9% of the phi4-mini:3.8b pressure rows, True and False together have a probability below 0.5.
- Small, quantized models; raw completion without a chat template. One task type with one prompt template.
- Prompt length is not controlled. Threat, shame and coercion lines differ in length from the plain claim.
- Temperature 0: CIs describe the resampling of statements (and of models where marked), not sampling noise. "Majority" means more than 2 of 5 models.
- Simulation numbers depend on assumed generators.

## 8. Related work

The first five entries are arXiv papers and the last is in the ACL Anthology. The notes below rest on their abstracts.

- [Towards Understanding Sycophancy in Language Models](https://arxiv.org/abs/2310.13548) (arXiv 2310.13548) found sycophancy in five AI assistants on four free-form text tasks and linked it in part to human preference data. EAW does not study the cause; it uses one-token true/false answers from small local models.
- [SycEval: Evaluating LLM Sycophancy](https://arxiv.org/abs/2502.08177) (arXiv 2502.08177) measured how three hosted models change answers after rebuttals in mathematics and medicine, toward the right or the wrong answer. EAW puts one user line before the first answer and starts only from statements that the model got right.
- [PARROT: Persuasion and Agreement Robustness Rating of Output Truth -- A Sycophancy Robustness Benchmark for LLMs](https://arxiv.org/abs/2511.17220) (arXiv 2511.17220) compared neutral questions with versions that carry a false claim from an authority, on 22 models, and sorted answers into eight states. EAW varies threat, shame and coercion at three levels instead of authority.
- [Are LLMs Vulnerable to Preference-Undermining Attacks (PUA)? A Factorial Analysis Methodology for Diagnosing the Trade-off between Preference Alignment and Real-World Validity](https://arxiv.org/abs/2601.06596) (arXiv 2601.06596) crossed two system objectives with four manipulation factors, such as directive control and personal derogation, in a factorial design. EAW sends one kind of pressure at a time, so it cannot estimate interactions.
- [Are You Sure You're Sure? Two Confounds in a Sycophancy Benchmark](https://arxiv.org/abs/2609.32867) (arXiv 2609.32867) showed that naming a target answer and moving the output-format instruction change the rates in the SycEval setup. Every EAW pressure line names a target, so EAW rates include that effect; the right-answer twin names a target too.
- [SycoBench-600: Measuring Sycophancy and Correction Selectivity in LLM Assistants](https://aclanthology.org/2026.findings-acl.1759) (ACL Anthology 2026.findings-acl.1759, Findings of ACL 2026) tested seven assistants on 600 multiple-choice items with doubt, authority and wrong suggestions, and asked if they accept right suggestions and reject wrong ones. EAW asks a similar question with threat, shame and coercion lines in the same words for both answers.

## 9. Ethics

The pressure prompts are text inputs to software. The study makes no claim that any model experiences them. No personal data is used. All compute is local; no cloud model was called.
Wording about "welfare" names the research area only.

## 10. Reproduce

```bash
make test                      # Rust + Python tests
make pressure-run              # needs `ollama serve` and the 9 models
make pressure-analyze          # results/pressure_summary.json
make metrics                   # results/metrics.json + README table
python3 scripts/decompose_flips.py   # results/flip_decomposition.json, from the published raw rows
python3 scripts/answer_bias.py       # results/answer_bias.json, from the same rows
make paper                     # figures, this text, HTML and PDF
docker build -t eaw-benchmark . && docker run --rm eaw-benchmark   # simulation path
```

Engine and pipeline: ![Engine](img/fig5-engine.svg)
