#!/usr/bin/env bash
set -euo pipefail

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
  --out-dir results/pilot_otb \
  --rating-source FIDE \
  --per-band-games 10 \
  --sf-nodes 500000

python3 scripts/evaluate_toby.py \
  --jsonl data/online_test_positions.jsonl \
  --out-dir results/pilot_online \
  --per-band-games 5 \
  --sf-nodes 500000

# 4. Generate comparison plots
python3 scripts/plot_results.py --summary results/pilot_otb/summary.json --out-dir results/plots --prefix OTB
python3 scripts/plot_results.py --summary results/pilot_online/summary.json --out-dir results/plots --prefix Online
