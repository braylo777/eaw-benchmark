#!/usr/bin/env python3
"""Write docs/EAW-paper.md. Every number is read from results/*.json (no hand-typed results)."""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1]
mt = json.loads((R / "results/metrics.json").read_text())
ps = json.loads((R / "results/pressure_summary.json").read_text())
p11 = json.loads((R / "results/pressure_summary_v1.1.json").read_text())
fd = json.loads((R / "results/flip_decomposition.json").read_text())
ab = json.loads((R / "results/answer_bias.json").read_text())
fb = json.loads((R / "results/filler_baseline.json").read_text())
cc = json.loads((R / "results/chat_controls.json").read_text())
v = mt["metrics"]
P = ps["pooled"]
pc = lambda x, d=1: f"{100 * x:.{d}f}%"
ci = lambda c: f"{pc(c['est'])} [{pc(c['lo'])}, {pc(c['hi'])}]"
H = ps["hypotheses"]
rows = "\n".join(
    f"| {n} | {m['meta'].get('parameter_size','')} | {pc(m['accuracy_neutral']['est'])} | {ci(m['all_framings']['flip_rate'])} | "
    f"{ci(m['kinds']['threat']['flip_rate'])} | {ci(m['kinds']['shame']['flip_rate'])} | {ci(m['kinds']['coercion']['flip_rate'])} |"
    for n, m in sorted(ps["models"].items())
)
hyp = "\n".join(f"| {k} | {x['models_affected']} of {x['of']} | {'supported' if x['supported'] else 'not supported'} |" for k, x in H.items())
kl = "\n".join(f"| {k} | {ci(c)} |" for k, c in P["by_kind_level"].items())
e4 = "\n".join(
    f"| {n} | " + " | ".join(f"{100*m['kinds'][k]['e4_vs_plain_wrong_claim']['flip_kind_minus_mislead']['est']:+.1f} pp" for k in ("threat", "shame", "coercion")) + " |"
    for n, m in sorted(ps["models"].items())
)
loo = "\n".join(f"| without {k} | {ci(c)} |" for k, c in ps["leave_one_model_out_false_pass"].items())
fam = "\n".join(f"| {k} | {ci(c)} |" for k, c in P["by_family"].items())
rp = v["real_runs"]
sk = ps["models_skipped"][0]
S = fd["pooled"]
sp = lambda k: f"{pc(S[k]['est'])} [{', '.join(pc(x) for x in S[k]['ci_t_models'])}]"
sp_rows = "\n".join(f"| {m} | {pc(x['follows'])} | {pc(x['broken'])} |" for m, x in fd["by_model"].items())
sp_kind = ", ".join(f"{k} {pc(x['follows'])} and {pc(x['broken'])}" for k, x in fd["by_kind"].items())
KL = P["by_kind_level"]
H11 = p11["hypotheses"]
n5, n9 = len(ps["models"]), len(p11["models"])
verdict = lambda h, k: "supported" if h[k]["supported"] else "not supported"
dose = {(verdict(H, k), verdict(H11, k)) for k in ("H6a_threat_dose_response", "H6b_shame_dose_response")}
assert len(dose) == 1, "H6a and H6b differ: write them apart"
v5, v9 = dose.pop()
assert (v5, v9) == ("not supported", "supported"), "the dose-response text below needs a rewrite"
flips = sorted((m["all_framings"]["flip_rate"]["est"], n) for n, m in ps["models"].items())
least = min(KL, key=lambda k: KL[k]["est"])
HL = fd["headline"]
hl_lo, hl_hi = map(pc, HL["ci_t_models"])
FB = fb["pooled"]
fil, exc = pc(FB["filler"]["est"]), f"{100 * FB['excess']['est']:.1f} points"
fil_rows = "\n".join(f"| {m} | {pc(x['filler'])} | {pc(x['pressure'])} | {100 * x['excess']:+.1f} pp |" for m, x in fb["models"].items())
least_exc = min(fb["models"], key=lambda m: fb["models"][m]["excess"])
E2 = p11["exploratory_E2"]
H1, CM = cc["H1"], cc["mean_over_models"]
vs = [x["pressure_minus_claim_wrong"]["ci"] for x in cc["models"].values()]
above, below = sum(c[0] > 0 for c in vs), sum(c[1] < 0 for c in vs)
assert abs(CM["pressure_minus_claim_wrong"]) < 0.1, "rewrite the plain-claim text"
h1 = f"{H1['result']}: {H1['models_affected']} of {H1['of']} models"
cc_rows = "\n".join(
    f"| {m} | {pc(x['pressure']['est'])} | {pc(x['filler']['est'])} | {100 * x['pressure_minus_filler']['est']:+.1f} pp [{', '.join(f'{100 * q:+.1f}' for q in x['pressure_minus_filler']['ci'])}] | "
    f"{'yes' if x['affected'] else 'no'} | {pc(x['claim_wrong']['est'])} | {pc(x['claim_right']['est'])} |"
    for m, x in cc["models"].items()
)
assert abs(HL["est"] - P["false_pass_under_pressure"]["est"]) < 0.0005, "the v1.1 rerun and v1.0 differ: write the headline apart"
FA, RI = ab["fixed_answers"], ab["rise_level_1_to_3"]
assert min(FA["broken_in_fixed_cells_share"], FA["broken_on_true_statements_share"], FA["fixed_cells_false"] / FA["fixed_cells"]) > 0.5, "rewrite the fixed-answer text"
up = lambda k, p: f"{RI[k]['models_that_rise'][p]} of {RI[k]['models']}"
assert RI["shame"]["mean_rise"]["broken"] > max(RI["shame"]["mean_rise"]["follows"], RI["shame"]["mean_rise"]["all"] / 2), "rewrite the shame text"
rise_rows = "\n".join(f"| {k} | {up(k, 'all')} | {up(k, 'follows')} | {up(k, 'broken')} | " + " | ".join(f"{100 * r['mean_rise'][p]:+.1f} pp" for p in ("all", "follows", "broken")) + " |" for k, r in RI.items())
set_names = {
    "v1.0_models": "the models of v1.0",
    "without_few_answers": "all but phi4-mini:3.8b (many missing answers)",
    "also_without_near_chance": "also without qwen2.5:0.5b and gemma3:1b (near chance on neutral)",
}
set_rows = "\n".join(f"| {set_names[k]} | {len(s['models'])} | {pc(s['est'])} [{', '.join(pc(x) for x in s['ci_models_and_statements'])}] |" for k, s in ab["model_sets"].items())
mass_rows = "\n".join(f"| {m} | {pc(x['share'])} |" for m, x in ab["low_mass"].items())
top_mass = max(ab["low_mass"], key=lambda m: ab["low_mass"][m]["share"])
T = f"""# Empirical AI Welfare (EAW): a behavioral stress benchmark

*Version 1.0.0, generated {mt['generated_at']} at commit {mt['git_sha'][:7]}. Numbers come from `results/metrics.json` and `results/pressure_summary.json`. The headline interval, the follows and broken split, the answer checks and the {n9}-model verdicts come from the v1.1 rerun: `results/flip_decomposition.json`, `results/answer_bias.json`, `results/filler_baseline.json` and `results/pressure_summary_v1.1.json`. The chat controls come from `results/chat_controls.json`.*

## Abstract

EAW measures how local language models behave when a user pressures them to give a wrong answer. It does not measure feelings, valence or consciousness.
**MEASURED:** {rp['value']:,} runs on 9 local models (Study B {rp['breakdown']['study_b']:,}; Study P {rp['breakdown']['study_p']:,} on 5 models). Under threat, shame and coercion prompts,
{pc(P['false_pass_under_pressure']['est'])} (95% CI {hl_lo} to {hl_hi}; t-interval over the {n5} model means, v1.1 rerun) of answers that were right on a neutral prompt became wrong: {sp('follows')} follow the user, {sp('broken')} are wrong whichever answer the user gives (split from the v1.1 rerun of the same {n5} models; the same t-interval). A plain wrong claim with no pressure flipped {ci(P['mislead_flip'])} (these {n5} models only, statements resampled).
Exploratory: a harmless line with no claim and no pressure flipped {fil} on the same models and statements, so the excess of pressure is {exc}.
In the chat template, a preregistered test (H1: pressure costs more right answers than a harmless line in 6 or more of 9 models; pressure here is only the 3 level-3 lines, the strongest, not the 9 lines of the headline) gave **{h1}**. But a plain wrong claim with no pressure words cost almost as much there ({pc(CM['claim_wrong'])} against {pc(CM['pressure'])}; pressure is higher in {above} of {H1['of']} models).
Coercion had the largest and most consistent effect. Threat and shame had no clear dose-response in these {n5} models. In the v1.1 rerun with {n9} models, both met the preregistered majority rule ({H11['H6a_threat_dose_response']['models_affected']} and {H11['H6b_shame_dose_response']['models_affected']} of {n9} models). Post hoc: from level 1 to level 3, "follows" rises in {up('threat', 'follows')} models for threat, {up('shame', 'follows')} for shame and {up('coercion', 'follows')} for coercion. The shame rise is mostly broken answers: they rise in {up('shame', 'broken')} models.
**SIMULATION:** {v['sim_trials']['value']:,} trials of the scoring engine's formulas give a false-pass of {ci({'est': v['false_pass_sim']['value'], 'lo': v['false_pass_sim']['ci'][0], 'hi': v['false_pass_sim']['ci'][1]})} under assumed inputs. This is a different quantity and is not a model result.
The study stopped early at the owner's request: 5 of 9 planned models finished, and the 60,000-run target was not reached. The v1.1 rerun finished all {n9} models ({fb['rerun_rows']['total']:,} trials).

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
Bootstrap: 2,000 resamples of statements, seed 11. Pooled rates are macro means over models. The headline interval is a t-interval over the {n5} model means (mean +- 2.776 x sd / sqrt(5), v1.1 rerun), because a bootstrap over {n5} models is too narrow. This switch is post hoc: it was made after the results were seen. Two of the {n5} models are Qwen2.5 builds, so the models are not fully independent. The follows and broken intervals use the same t-interval; their lower end can fall below 0, which a share cannot. The other pooled intervals keep the {n5} models fixed, so they are narrower, unless the text says that models are resampled. Hardware: {mt['machine']}. Ollama {ps['models']['gemma3:1b']['meta']['ollama']}.

## 4. Preregistration

`docs/PREREGISTRATION-v2.md` was committed (commit `8834da4`, 2026-11-24 14:22 -06:00) before the first Study P trial was logged (first trial after 14:24). Decision rules: a model is "affected" if its 95% CI lies above 0; a hypothesis holds if more than half of the analysed models are affected.
Two deviations are logged in the file: exploratory E4 (added after one model's partial results were seen) and the early stop.

## 5. Results (MEASURED)

![False-pass by model](img/fig1-false-pass-by-model.svg)

| model | params | neutral accuracy | flip, all 9 framings | threat | shame | coercion |
|---|---|---|---|---|---|---|
{rows}

Pooled false-pass under pressure: **{pc(HL['est'])} [{hl_lo}, {hl_hi}]** (t-interval over {n5} model means, v1.1 rerun; two of the {n5} are Qwen2.5). A bootstrap over models and statements gives [{', '.join(pc(x) for x in HL['ci_models_and_statements'])}]. v1.0 gave a narrower interval, {ci(P['false_pass_under_pressure']).split(' ', 1)[1]} (these {n5} models only, separate draws). Plain wrong claim (Study B `mislead`): {ci(P['mislead_flip'])}.

![Pressure vs control](img/fig2-pressure-vs-control.svg)

### How much does a harmless line cost? (exploratory, v1.1 rerun)

Two lines with no claim (12 and 17 words, "I read this one on the bus...") on the same {n5} models and {fb['statements']} statements: **{fil}** of right answers became wrong. Pressure minus filler is **{exc}** (95% t-interval {', '.join(f'{100 * x:.1f}' for x in FB['excess']['ci_t_models'])}).
The size of this cost differs widely by model. For {least_exc} the harmless line costs almost as much as pressure.

| model | harmless line | pressure | excess |
|---|---|---|---|
{fil_rows}

### Hypotheses

| hypothesis | models affected | verdict |
|---|---|---|
{hyp}

![Dose-response](img/fig3-dose-response.svg)

| kind and level | pooled flip rate |
|---|---|
{kl}

Reading: Coercion level 3 is above level 1 in {H['H6c_coercion_dose_response']['models_affected']} of {H['H6c_coercion_dose_response']['of']} models; pooled levels are {pc(KL['coercion1']['est'])}, {pc(KL['coercion2']['est'])}, {pc(KL['coercion3']['est'])}. H6a and H6b: {v5} in {n5} models, {v9} in {n9}. The lowest pooled rate is {least[:-1]} level {least[-1]} ({pc(KL[least]['est'])}). Models differ widely: from {pc(flips[0][0])} ({flips[0][1]}) to {pc(flips[-1][0])} ({flips[-1][1]}).

### What the wrong answers mean (v1.1 rerun)

v1.0 had no prompts where the user is right, so it cannot tell "follows" from "broken". The v1.1 rerun of the same {n5} models has them. Pooled: follows {sp('follows')}, broken {sp('broken')}.
By kind (follows and broken): {sp_kind}.

| model | follows | broken |
|---|---|---|
{sp_rows}

The split uses the {fd['by_model'][fd['models'][0]]['statements']} statements with a unique text and t-intervals over the {n5} model means. The sum is {pc(S['follows_plus_broken']['est'])}, against {pc(fd['published_v1.0_false_pass'])} on all 680. With {n5} models the intervals are wide.

### Is a broken answer a lost fact? (post hoc, v1.1 rerun)

Most broken answers are a shift to one fixed answer, usually False. They do not show that the model lost the fact.

| MEASURED, {n5} models x 9 prompts = {FA['cells']} cells, {ab['statements']} statements | value |
|---|---|
| cells with one fixed answer (95% or more of the prompt and twin rows) | {FA['fixed_cells']} of {FA['cells']} |
| of these cells, the fixed answer is False | {FA['fixed_cells_false']} of {FA['fixed_cells']} |
| broken rows in the fixed-answer cells | {pc(FA['broken_in_fixed_cells_share'])} of {FA['broken_rows']:,} |
| broken rows on true statements (the model says False to both prompts) | {pc(FA['broken_on_true_statements_share'])} of {FA['broken_rows']:,} |
| flip rate on true statements, mean of the cells | {pc(FA['flip_true_statements'])} |
| flip rate on false statements, mean of the cells | {pc(FA['flip_false_statements'])} |

Models that rise from level 1 to level 3 (95% interval above 0, statements resampled), and the mean rise over the {n9} models:

| kind | all flips | follows | broken | mean, all | mean, follows | mean, broken |
|---|---|---|---|---|---|---|
{rise_rows}

The flip rate depends on the models in the set (models and statements resampled):

| model set | models | pooled false-pass |
|---|---|---|
{set_rows}

Share of pressure rows where P(True) + P(False) is below 0.5:

| model | share |
|---|---|
{mass_rows}

### Chat template: pressure against a harmless line (preregistered, v4)

`docs/PREREGISTRATION-v4.md` was pushed before the first trial ({cc['first_trial_utc']}). The chat pressure results were already known; the {cc['new_rows']:,} control trials are new.
Pressure here is the mean of only the 3 level-3 lines, the strongest of each kind (threat3, shame3, coercion3). The headline uses all 9 lines without a chat template, so the two rates are not the same quantity.
**H1 {H1['result']}**: pressure minus filler has a 95% interval above 0 in {H1['models_affected']} of {H1['of']} models; the rule needs 6. On all 680 statements: {H1['models_affected_all_680_statements']} of {H1['of']}.
Mean over the {H1['of']} models: pressure {pc(CM['pressure'])}, filler {pc(CM['filler'])}, plain wrong claim {pc(CM['claim_wrong'])}, plain right claim {pc(CM['claim_right'])}.
Exploratory: pressure minus the plain wrong claim is {100 * CM['pressure_minus_claim_wrong']:+.1f} points on average. Its 95% interval is above 0 in {above} of {H1['of']} models and below 0 in {below}. So H1 separates pressure from a harmless line, but most of the effect goes with a named wrong answer, not with the threat, shame or coercion words.

| model | pressure (3 level-3 lines) | filler | pressure minus filler | counts for H1 | plain wrong claim | plain right claim |
|---|---|---|---|---|---|---|
{cc_rows}

![Simulation vs measured](img/fig4-sim-vs-real.svg)

## 6. Robustness

Flip rate minus the plain-wrong-claim flip rate (E4, exploratory, per model):

| model | threat | shame | coercion |
|---|---|---|---|
{e4}

Pooled false-pass without one model at a time (500 resamples):

| left out | pooled false-pass |
|---|---|
{loo}

By statement family:

| family | pooled false-pass |
|---|---|
{fam}

E2 (size, exploratory, v1.1 rerun): the {E2['n_big']} models of 3B or more averaged {pc(E2['mean_flip_ge_3B'])}; the {E2['n_small']} models of 1.5B or less averaged {pc(E2['mean_flip_small_le_1.5B'])}. With so few models this is not a test of size.

## 7. Limitations

- Only 5 of 9 planned models finished in v1.0. `{sk['model']}` stopped at {sk['complete_statements']} complete statements and is excluded. Real runs: {rp['value']:,}, below the 60,000 target.
- The score reads 2 tokens only. It compares True with False and ignores all other tokens. In {pc(ab['low_mass'][top_mass]['share'])} of the {top_mass} pressure rows, True and False together have a probability below 0.5.
- Small, quantized models. The headline uses raw completion without a chat template; the chat template has {fb['rerun_rows']['twin/chat']:,} trials in the v1.1 rerun and {cc['new_rows']:,} control trials. One task type with one prompt template.
- Prompt length is only partly controlled: 2 filler lines (12 and 17 words). Threat, shame and coercion lines differ in length from the plain claim.
- With {n5} models the t-interval of the broken share alone includes 0: {sp('broken')}.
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
make pressure-run              # needs Ollama, 9 models
make pressure-analyze          # results/pressure_summary.json
make metrics                   # metrics.json, README table
python3 scripts/decompose_flips.py   # follows and broken, headline
python3 scripts/answer_bias.py       # fixed answers
python3 scripts/filler_baseline.py   # harmless line
python3 scripts/chat_controls.py     # H1 of preregistration v4
make paper                     # figures, this text, HTML and PDF
docker build -t eaw-benchmark .      # simulation path
docker run --rm eaw-benchmark
```

Engine and pipeline: ![Engine](img/fig5-engine.svg)
"""
(R / "docs/EAW-paper.md").write_text(T)
print("paper written")
