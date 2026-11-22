#!/usr/bin/env bash
# Download the three IRW tables (public CSV route, no account) into data/raw/ and check SHA-256.
# Usage: scripts/download.sh [out_dir]   (default data/raw)
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:-data/raw}"
mkdir -p "$out"

# table  redivis-dataset:version  sha256 of the CSV as downloaded on 22 Nov 2026
while read -r table ref sha; do
  url="https://redivis.com/api/v1/tables/datapages.${ref}.${table}/rows?format=csv"
  echo "downloading ${table} (${ref})"
  curl -fsSL "$url" -o "${out}/${table}.csv"
  got=$(shasum -a 256 "${out}/${table}.csv" | cut -d' ' -f1)
  if [[ "$got" != "$sha" ]]; then
    echo "SHA-256 mismatch for ${table}: got ${got}, expected ${sha}" >&2
    exit 1
  fi
  echo "  ok ${got}"
done <<'EOF'
borges_brazil_residency_2024_cbt item_response_warehouse:v82_0 61cc3b2d050f4c9b68b8abb542d418c46e785514f50a3c8be893656a401ebcf9
credentialform_lnirt item_response_warehouse:v82_0 79190b0c2ad632a304464cc7c1065a8d4d7ceb0813afdecf6219713da5863235
condon_2025_caq item_response_warehouse_5:v12_0 e0e8b03884920c3d0e76cbd816b895c2ee825a7aebd477e0b01795c0d9574b60
EOF
