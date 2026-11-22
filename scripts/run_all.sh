#!/usr/bin/env bash
# Rebuild every result from data/raw/ (run scripts/download.sh first).
# RT-J cells are resumable: a cell whose CSV is in results/rt/ is skipped. Delete it to rerun.
# Main grid at context 2,048 on a 12-core laptop CPU: about 2.5 to 3 hours; extras about 1.5 hours.
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}" PYTHONPATH=src
run() { uv run python "$@"; }

run -m irw_rt.run_baselines                 # baselines, 5 split seeds, every rung (about 15 min)
run -m irw_rt.rt_run grid --pass 1          # RT-J at k = 0, 8, 32 and the full history
run -m irw_rt.rt_run grid --pass 2          # RT-J at the other rungs
scripts/run_extras.sh                       # leakage proof, context and order ablations, bf16 check
uv run pytest -q | tail -1 > results/pytest.txt
run -m irw_rt.summarize                     # results/summary.json, table.csv, curves.csv
run scripts/make_figures.py                 # results/figures/
run scripts/build_note.py                   # note/note.html from note/note.src.html and summary.json
(cd note && npm ci && npm run pdf)          # the write-up, A4 and Letter
run scripts/readme_results.py               # README "Results" section from summary.json
(cd site && npm ci && npm run build)        # the results page, site/dist/
