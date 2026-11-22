# RT-J on item-response tables

Predicts a person's held-out responses to test items with the Relational Transformer (RT-J), compares it with simple
psychometric baselines, and shows how accuracy changes with the number of responses observed for that person. The data
are three tables from the Item Response Warehouse.

## What is here

- `src/irw_rt/`: the experiment.
  - `data.py` reads an IRW CSV, keeps only person, item and response, drops NA, and checks the counts.
  - `split.py` is the one place where responses are held out: 70% calibration persons; for each other person, 20
    held-out responses and a shuffled pool from which rung `k` shows the first `k`.
  - `rt_folder.py` writes the three-table RelBench database for RT-J. The database holds no response value; labels sit
    only in the task's training table, test rows carry a fixed placeholder, and the truth is kept outside the folder.
    Time is synthetic.
  - `rt_run.py` validates, preprocesses and scores each cell with the released `relational-transformer` 1.11.0 and the
    `stanford-star/rt-j` checkpoint, resumably.
  - `cpu_patch.py` holds the two patches that let RT-J run on a CPU without CUDA: plain attention with the model's own
    dense mask, and fp32 weights.
  - `baselines.py`: global rate, item mean, person mean, both combined on the logit scale, and 1PL and 2PL by MAP,
    predicting with each person's posterior over an empirical ability prior.
  - `metrics.py`: AUC, log loss, accuracy, and a paired cluster bootstrap over persons.
  - `run_baselines.py`, `summarize.py`.
- `tests/`: pytest tests (plus vitest tests in `site/`), offline, no GPU. They cover the split (no held-out pair in any
  training set at any `k`, nesting, fixed test rows), the RT-J database audit, metrics, IRT parameter recovery on
  synthetic data, baselines being blind to held-out labels, a canary that shows the checks can fail, and the generated
  sentences.
- `scripts/`: `download.sh` (pinned IRW versions, SHA-256 checked), `run_all.sh` (everything, in order),
  `run_extras.sh` with the label-invariance, label-sensitivity, context, order and fp32 checks, and the figure and
  write-up builders.
- `results/`: every derived number. `rt/` holds RT-J probabilities per cell with settings and timings, `baselines/` the
  baseline predictions, `summary.json` every number shown on the page and in the write-up.
- `site/`: the results page (Tailwind CSS v4, React, Recharts). `site/dist/` is the committed static build:
  `cd site/dist && python3 -m http.server 8765`, then open http://127.0.0.1:8765/ (a double-click on `index.html` shows
  an empty page, because browsers block module scripts from `file://`).
- `note/`: a two-page write-up, `note/out/note-a4.pdf` and `note-letter.pdf`, filled from `summary.json`.

## How to run

```sh
scripts/download.sh                      # the three IRW tables into data/raw/ (gitignored), SHA-256 checked
scripts/run_all.sh                       # baselines, RT-J grid (resumable), extras, summary, figure, PDFs, page
uv run pytest -q && uv run ruff check . && uv run ruff format --check .
(cd site && npm ci && npm run check)     # lint, vitest (including "every number on the page is in summary.json"), build
```

`run_all.sh` runs RT-J offline from the local Hugging Face cache (`HF_HUB_OFFLINE=1`), so download the checkpoint
first. One cell (480 rows at context 2,048) takes about 5 to 10 minutes on a 12-core laptop CPU with other jobs running;
the 27 cells of the main grid took 3.18 hours of evaluation (0.88 s per row). To redo a cell, delete its CSV in
`results/rt/`. The write-up is printed with Google Chrome (`note/render-pdf.sh`, macOS path).

## Results

<!-- RESULTS:START -->
All numbers below are read from `results/summary.json`; 27 of 27 RT-J cells ran. Each table: the same 480 held-out responses for every method (120 evaluation persons, 4 each), 95% percentile bootstrap intervals over persons (2,000 resamples), split seed 0.

**With each person's full history, RT-J's AUC is lower than the 2PL model's on all three tables, by 0.128 to 0.219.** RT-J ran zero-shot with a context of 2,048 cells on a CPU, a quarter of the paper's default context of 8,192 cells; held-out responses were never in its input.

| Table | Method | AUC | Log loss | Accuracy |
|---|---|---|---|---|
| Residency exam (full history, k = 100) | RT-J | 0.642 [0.593, 0.686] | 0.659 [0.646, 0.671] | 62.1% [57.7, 66.7] |
|  | 2PL | 0.770 [0.728, 0.808] | 0.562 [0.523, 0.605] | 70.0% [66.0, 74.0] |
|  | 1PL | 0.767 [0.725, 0.805] | 0.567 [0.528, 0.610] | 69.2% [65.2, 72.9] |
|  | Item and person means | 0.768 [0.727, 0.807] | 0.567 [0.529, 0.607] | 69.2% [65.2, 73.1] |
|  | Item mean | 0.741 [0.698, 0.784] | 0.587 [0.549, 0.627] | 68.3% [64.2, 72.3] |
|  | Person mean | 0.603 [0.549, 0.656] | 0.667 [0.644, 0.690] | 60.8% [56.0, 65.4] |
|  | Global rate | 0.500 (constant) | 0.683 [0.671, 0.696] | 57.1% [52.3, 61.5] |
| Credentialing exam (full history, k = 160) | RT-J | 0.556 [0.499, 0.610] | 0.655 [0.642, 0.668] | 66.7% [61.9, 71.2] |
|  | 2PL | 0.737 [0.687, 0.787] | 0.554 [0.503, 0.600] | 73.3% [69.2, 77.3] |
|  | 1PL | 0.724 [0.672, 0.775] | 0.563 [0.513, 0.611] | 72.1% [67.9, 76.0] |
|  | Item and person means | 0.726 [0.674, 0.776] | 0.561 [0.512, 0.608] | 72.7% [68.5, 76.7] |
|  | Item mean | 0.690 [0.641, 0.738] | 0.589 [0.540, 0.639] | 69.8% [65.0, 74.4] |
|  | Person mean | 0.624 [0.562, 0.679] | 0.619 [0.576, 0.662] | 67.5% [62.9, 72.1] |
|  | Global rate | 0.500 (constant) | 0.644 [0.598, 0.692] | 66.7% [61.7, 71.5] |
| Creative achievement (full history, k = 61) | RT-J | 0.677 [0.614, 0.737] | 0.638 [0.632, 0.643] | 83.5% [80.2, 86.9] |
|  | 2PL | 0.896 [0.864, 0.927] | 0.297 [0.242, 0.352] | 85.6% [82.3, 89.0] |
|  | 1PL | 0.882 [0.847, 0.915] | 0.315 [0.259, 0.370] | 84.4% [80.8, 87.9] |
|  | Item and person means | 0.880 [0.845, 0.914] | 0.316 [0.262, 0.370] | 84.6% [81.0, 88.1] |
|  | Item mean | 0.883 [0.849, 0.916] | 0.312 [0.258, 0.366] | 85.8% [82.5, 89.2] |
|  | Person mean | 0.489 [0.420, 0.557] | 0.485 [0.425, 0.545] | 82.1% [78.5, 85.6] |
|  | Global rate | 0.500 (constant) | 0.474 [0.412, 0.536] | 82.1% [78.5, 85.6] |

RT-J's own AUC from no history to the full history: residency exam 0.634 to 0.642 (does not change clearly; paired interval of the change [−0.049, 0.065]); credentialing exam 0.626 to 0.556 (falls; paired interval of the change [−0.136, −0.005]); creative achievement 0.793 to 0.677 (falls; paired interval of the change [−0.184, −0.048]).

On all three tables the paired 95% interval of RT-J minus 2PL in AUC lies below zero both with no history and with the full history.

RT-J's predicted probabilities vary far less than the 2PL's (standard deviation at the full history, RT-J against 2PL: residency exam 0.059 against 0.243; credentialing exam 0.022 against 0.191; creative achievement 0.023 against 0.223). RT-J's mean probability against the share of 1s: residency exam 0.556 against 57.1%; credentialing exam 0.566 against 66.7%; creative achievement 0.462 against 17.9%.

Label invariance (`scripts/leakage_check.py`, 96 rows per table, k = 8): RT-J's probabilities with the placeholder, the true and permuted true labels in its test table are identical (maximum difference 0.0).
Label sensitivity (`scripts/label_sensitivity.py`): With every training and validation label flipped (96 rows per table, k = 8), RT-J's AUC falls on every table (residency exam 0.604 to 0.379; credentialing exam 0.602 to 0.369; creative achievement 0.861 to 0.152), so it does read the labelled history.
fp32 against bf16 weights (32 rows, context 1,024, both with the plain-attention patch): maximum difference in probability 0.0014, mean 0.0003.

| Table | Setting | RT-J AUC at the full history |
|---|---|---|
| Residency exam | context 1,024 | 0.650 [0.602, 0.694] |
| Residency exam | context 2,048 (main run) | 0.642 [0.593, 0.686] |
| Residency exam | context 4,096 | 0.625 [0.577, 0.671] |
| Residency exam | prefer_latest off | 0.662 [0.612, 0.711] |
| Credentialing exam | context 1,024 | 0.565 [0.507, 0.618] |
| Credentialing exam | context 2,048 (main run) | 0.556 [0.499, 0.610] |
| Credentialing exam | context 4,096 | 0.553 [0.496, 0.613] |
| Creative achievement | context 1,024 | 0.696 [0.634, 0.754] |
| Creative achievement | context 2,048 (main run) | 0.677 [0.614, 0.737] |
| Creative achievement | context 4,096 | 0.717 [0.662, 0.772] |

Is the 480-row subset typical? 2PL and item-mean AUC at the full history:

| Table | Method | 480 rows | All held-out rows (seed 0) | Range over 5 split seeds |
|---|---|---|---|---|
| Residency exam | 2PL | 0.770 | 0.784 [0.777, 0.791], 19,340 rows | 0.784 to 0.795 |
| Residency exam | Item mean | 0.741 | 0.753 [0.746, 0.761], 19,340 rows | 0.753 to 0.761 |
| Credentialing exam | 2PL | 0.737 | 0.754 [0.741, 0.764], 9,820 rows | 0.754 to 0.757 |
| Credentialing exam | Item mean | 0.690 | 0.712 [0.700, 0.723], 9,820 rows | 0.712 to 0.722 |
| Creative achievement | 2PL | 0.896 | 0.902 [0.897, 0.907], 33,900 rows | 0.898 to 0.903 |
| Creative achievement | Item mean | 0.883 | 0.884 [0.877, 0.889], 33,900 rows | 0.876 to 0.884 |

Prior sensitivity: halving or doubling every IRT prior scale changes AUC on the 480 rows by at most 0.003 (1PL) and 0.016 (2PL) over all tables and rungs.

RT-J compute: 12,960 rows scored in 3.18 hours of evaluation (0.88 s per row) on a 12-core Apple silicon Mac shared with other jobs. Every value per rung and method is in `results/curves.csv`.
<!-- RESULTS:END -->

## Limitations

- **One split seed for RT-J.** The baselines ran on 5 split seeds; their spread is in `summary.json` (`subset_check`).
- **Synthetic time.** IRW has no clock, and RelBench splits by time. Training responses get a random order over 1 to 9 January 2000, and RT-J's sampler prefers the latest rows. One cell ran with that preference off.
- **Different information.** RT-J sees a sample of the training responses in its context, while the baselines are fitted on all of them.
- **Scope.** Three dichotomous tables. No item text, response times or person covariates in any model. A person-covariates ablation on the credentialing table was not run, and the other checkpoint revision (`360798f5`) was not run (not downloaded).
- **Credentialing exam counts.** It has 200 items with scored responses (170 answered by everyone, 30 pretest items answered by part of the sample), 180 per person.
- **IRT predictions.** Predictions for evaluation persons use the posterior of their ability, with the calibration persons' fitted abilities as the prior, not a plug-in at theta = 0. On the skewed creative-achievement scale the plug-in was badly calibrated. On that table 5 of 81 2PL slopes reach the bound `a = 20`.

## Sources and licence

`SOURCES.md` lists the papers, code, model, data and third-party components. Code: MIT (see `LICENSE`). Data licences:
`borges_brazil_residency_2024_cbt` and `condon_2025_caq` are CC0 1.0; `credentialform_lnirt` is GPL-3.0. Raw tables stay
in `data/raw/` and are never committed; only derived numbers are.

By Milan Gorislavets and Kamilya Mukh.
