#!/usr/bin/env bash
# RT-J runs after the main grid: leakage proof, context and order ablations, the bf16 check.
# Each step skips cells whose CSV exists, so the script resumes after an interruption.
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 PYTHONPATH=src
run() { uv run --offline python "$@"; }

run scripts/leakage_check.py
run scripts/label_sensitivity.py            # training labels flipped, same 96 rows
for t in borges_brazil_residency_2024_cbt credentialform_lnirt condon_2025_caq; do
  run -m irw_rt.rt_run cell "$t" -1 --ctx 1024
done
run -m irw_rt.rt_run cell borges_brazil_residency_2024_cbt -1 --random-order
run scripts/bf16_check.py
for t in borges_brazil_residency_2024_cbt credentialform_lnirt condon_2025_caq; do
  run -m irw_rt.rt_run cell "$t" -1 --ctx 4096
done
