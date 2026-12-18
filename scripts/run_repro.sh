#!/usr/bin/env bash
set -euo pipefail

PRODUCT="${TOBY_PRODUCT:-Standard}"
NET_DEV="${TOBY_NET_DEV:-CPU}"
MAIA_DEV="${MAIA_DEV:-cpu}"
TAG="${OUT_TAG:-pilot}"

if [[ "${PRODUCT}" == "Accurate" ]]; then
  OTB_PREFIX="OTB_Accurate"
  ONLINE_PREFIX="Online_Accurate"
  PLOTS_DIR="results/plots_accurate"
else
  OTB_PREFIX="OTB"
  ONLINE_PREFIX="Online"
  PLOTS_DIR="results/plots"
fi

# 1. Filter OTB broadcasts (if raw PGN is present and JSONL not yet generated)
if [[ -f "lichess_db_broadcast_2026-11.pgn" && ! -f "data/otb_test_positions.jsonl" ]]; then
  python3 scripts/filter_broadcast_pgn.py lichess_db_broadcast_2026-11.pgn \
    --per-band 100 \
    --out-pgn data/otb_classical_filtered.pgn \
    --out-jsonl data/otb_test_positions.jsonl
fi

# 2. Extract online positions (if filtered PGN is present and JSONL not yet generated)
if [[ -f "toby_test_2026-11-30.pgn" && ! -f "data/online_test_positions.jsonl" ]]; then
  python3 -c "from pathlib import Path; from filter_lichess_pgn import extract_positions_jsonl; extract_positions_jsonl(Path('toby_test_2026-11-30.pgn'), Path('data/online_test_positions.jsonl'), seed=42)"
fi

# 3. Run stratified pilot evaluation (OTB Classical + Online Rapid/Blitz)
python3 scripts/evaluate_toby.py \
  --jsonl data/otb_test_positions.jsonl \
  --out-dir "results/${TAG}_otb" \
  --rating-source FIDE \
  --per-band-games 20 \
  --sf-nodes 250000 \
  --product "${PRODUCT}" \
  --network-device "${NET_DEV}" \
  --maia-device "${MAIA_DEV}"

python3 scripts/evaluate_toby.py \
  --jsonl data/online_test_positions.jsonl \
  --out-dir "results/${TAG}_online" \
  --per-band-games 20 \
  --sf-nodes 250000 \
  --product "${PRODUCT}" \
  --network-device "${NET_DEV}" \
  --maia-device "${MAIA_DEV}"

# 4. Generate comparison plots
python3 scripts/plot_results.py --summary "results/${TAG}_otb/summary.json" --out-dir "${PLOTS_DIR}" --prefix "${OTB_PREFIX}"
python3 scripts/plot_results.py --summary "results/${TAG}_online/summary.json" --out-dir "${PLOTS_DIR}" --prefix "${ONLINE_PREFIX}"
