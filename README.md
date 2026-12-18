# Reproduction and replication protocol of Toby (The Oracle By Yosha)

*Mathis ROQUAIN, Jules LEMAITRE - INSA REP 2026-2027*
*Study: Yosha Iglesias, **Toby - The Oracle By Yosha** (Toby 1.0 `docs/METHOD.md` & Toby 2.0 `toby.tribychess.org`, [github.com/Yosha87/Toby](https://github.com/Yosha87/Toby)).*

## Introduction

For the "Reproducibility of experiments" course project, we aim to reproduce the results obtained by Yosha87 on their chess engine Toby. This engine is supposed to predict the next move played by a real human player, rather than necessarily the best possible move.

## What the study is about

Toby predicts the moves humans play, from beginner to 2900, in classical, rapid, and blitz, and what each move is worth for them: win, draw, or loss for players of that level, against that opponent. We want to rerun simulations from a Lichess database to check whether Yosha87's results are reproducible.

### Research question and results

- **Main research question or hypothesis, and why it is significant:** Can we predict the next move played by a human player considering their Elo level better than Maia-3?
- **Gap addressed and prior work it builds upon or differs from:** Maia-3 predicts moves played by humans, but makes more blunders than real human players. Stockfish and Lc0 give the best moves, not the human ones. Toby 2 uses Stockfish and Lc0 with a neural network to predict human moves while avoiding major blunders.
- **Primary objectives, and secondary or exploratory questions (if any):** We want to see whether Toby 2 outperforms Maia-3 (Top-1 and log-likelihood), and also whether its blunder rate is similar to that of real human players.
- **Key results:** We aim to reproduce the experiment to compare with Yosha87's results:
  - Top-1 Move Accuracy: 65.8% for Toby 2 in accurate mode, 58.7% for Maia-3
  - Log-likelihood: -0.97 for Toby 2 in accurate mode, -1.20 for Maia-3
  - Blunder rate at 2600+ Elo: 0.6% for Toby 2 in accurate mode (same as real), 7.1% for Maia-3

The author states that those measures were obtained by testing the engines on 2,201 games, using every move of each game. However, they do not specify how these games were chosen, only that they were not used for training the engines. To minimize potential overlap with training data, we rebuilt public test sets from November 2026: 2,115 online Rapid/Blitz games played on 30 November 2026 (after the 22 November 2026 release) and 760 Classical OTB broadcast games from November 2026.

### What reproducing requires

- **Data, source code, software and inputs:** We used the Lichess Database: online games from November 2026 as well as broadcast games. We did not have access to the test set, so we filtered the games to keep only those from the last day (the 30th). We used Toby 2 as it is distributed (release on website) and the Maia-3 repo and the 79M weights. We also used Stockfish 19 and Leela Chess Zero (lc0), with the BT3 weights, because they are bundled in the Toby 2 release.
- **Methods and algorithms:** Toby 2 is executed with its released weights from Yosha87's repository (see documented runtime flags below).
- **Material resources:**
  - A GPU able to run the `Accurate` mode (`lc0` + BT3 network)
  - Enough storage to store and filter the games (220 GB for 95 million games, filtered down to a 5.8 MB file of 2,115 online games) to build a test file outside the training set, since we do not have access to the author's sealed test file.

### Ambiguities and variability factors

- The games used by the author to test the engine are not the same as ours, since we do not have access to them.
- Limited details are provided about the exact protocol used by Yosha87 to compare Toby 2 and Maia-3 (e.g., blunder definition/threshold, Stockfish judge budget, and exact training cutoff date).

## Reproducibility

### How to reproduce the results

1. **Requirements**
  - **OS & Hardware:**
    - *CPU / Standard:* Linux x86_64 (tested on Fedora, Intel Core i7-10510U CPU, with NVIDIA GeForce MX350 2 GB VRAM: insufficient for `Accurate`, whose `lc0` probe exceeds 12 s).
    - *GPU / Accurate:* Linux x86_64 with an NVIDIA RTX 30xx/40xx+ GPU (tested on **RTX 4050 Laptop GPU**, `sm_89`, `lc0 1024 nodes cuda-fp16`, with `toby2_b.pt` and `Maia-3` on CPU).
  - **Software & versions:**
    - Python `3.14` (host) or `3.12` (Docker), `python-chess`, `torch` (CPU), `numpy`, `matplotlib`
    - `maia3` (`Maia3-79M` via HuggingFace cache)
    - `Toby-linux-full-2.0-2026-11-22/Toby` (`toby` v2.0, `stockfish` 19, `lc0` v0.32.1)
    - Under CUDA 13+, `lc0` requires `libcublas.so.12` and `libcudart.so.12` in `LD_LIBRARY_PATH` (provided via `cuda12-libs` or `Dockerfile.gpu`).
  - **Documented choices (unspecified or adapted):**
    - Reconstruction of a test set from `lichess_db_broadcast_2026-11.pgn` (760 Classical OTB games filtered by `[%clk]` clocks ≥ 60 min and 200-Elo bands) and `toby_test_2026-11-30.pgn` (2,115 online Rapid/Blitz games), using `seed=42` to sample 10 positions per game (plies 20–99).
    - `Deepening = false` during move evaluation to cut computation time in half, and Stockfish 19 judge configured with `--sf-nodes 250000`.
    - Stratified sampling sizes differ between runs: `--per-band-games 10` (OTB: 93 games / 930 pos) and `4` (Online: 44 games / 437 pos) for `Standard`, versus `--per-band-games 20` (OTB: 181 games / 1,800 pos; Online: 220 games / 2,185 pos) for `Accurate`.

2. **Setting up the environment (Docker CPU & GPU)**
  - **Prerequisite: clone `maia3` before building:**
    Both `Dockerfile` and `Dockerfile.gpu` copy `./maia3` into the image (`COPY maia3 /workspace/maia3`) and install it inside the container (`pip install --no-cache-dir --no-deps -e /workspace/maia3`). Clone the repository at the project root **before** running `docker build`:
     ```bash
     git clone https://github.com/CSSLab/maia3.git
     ```
     *(If running outside Docker, install it in your local environment with `python -m pip install -e maia3`.)*
  - **Install and extract Toby 2 (at the repo root) from [toby.tribychess.org](https://toby.tribychess.org)** (under the name `Toby-linux-full-2.0-2026-11-22`)
  - **CPU version (`Toby 2.0 Standard`):**
     ```bash
     docker build -t reproducible-project .
     docker run --rm \
       -v "$(pwd)/Toby-linux-full-2.0-2026-11-22:/workspace/Toby-linux-full-2.0-2026-11-22:Z" \
       -v "$(pwd)/data:/workspace/data:Z" \
       -v "$(pwd)/results:/workspace/results:Z" \
       -v "$HOME/.cache/huggingface:/root/.cache/huggingface:Z" \
       reproducible-project
     ```
  - **GPU version (`Toby 2.0 Accurate` on RTX 30xx/40xx+, requires `nvidia-container-toolkit`):**
     ```bash
     docker build -f Dockerfile.gpu -t reproducible-project-gpu .
     docker run --rm --gpus all \
       -v "$(pwd)/Toby-linux-full-2.0-2026-11-22:/workspace/Toby-linux-full-2.0-2026-11-22:Z" \
       -v "$(pwd)/data:/workspace/data:Z" \
       -v "$(pwd)/results:/workspace/results:Z" \
       -v "$HOME/.cache/huggingface:/root/.cache/huggingface:Z" \
       reproducible-project-gpu
     ```
   *(On Fedora with SELinux enabled, `:Z` relabels the mounted volumes. Mounting the HuggingFace cache avoids re-downloading `Maia3-79M`.)*

3. **Reproducing the results (CPU or GPU, outside or inside Docker)**
  - **Engine diagnostics (checks `Accurate` vs `Standard`, `Maia-3`, `Stockfish 19`):**
     ```bash
     python3 scripts/check_engines.py
     ```
  - **Automated pipeline (`--per-band-games 20` on the latest commit):**
     ```bash
     # Standard mode (CPU -> results/pilot_otb, results/pilot_online, results/plots)
     bash scripts/run_repro.sh

     # Accurate mode (GPU -> results/accurate_otb, results/accurate_online, results/plots_accurate)
     TOBY_PRODUCT=Accurate TOBY_NET_DEV=CPU MAIA_DEV=cpu OUT_TAG=accurate bash scripts/run_repro.sh
     ```
     *(Note: our saved `results/pilot_*` outputs came from an earlier run with `--per-band-games 10` for OTB and `4` for Online. To reproduce those exact `Standard` numbers, use the manual commands below.)*
  - **Manual targeted runs matching the saved `Standard` results (`--per-band-games 10` / `4`):**
     ```bash
     python3 scripts/evaluate_toby.py --jsonl data/otb_test_positions.jsonl --out-dir results/pilot_otb --rating-source FIDE --per-band-games 10 --sf-nodes 250000 --product Standard --network-device CPU
     python3 scripts/evaluate_toby.py --jsonl data/online_test_positions.jsonl --out-dir results/pilot_online --per-band-games 4 --sf-nodes 250000 --product Standard --network-device CPU
     ```
  - **Execution time:** ~2 s/pos on CPU (`Standard`, ~31 min for 930 OTB pos, ~15 min for 437 online pos); ~1 s/pos on RTX 4050 (`Accurate`, ~30 min for 1,800 OTB pos, ~36 min for 2,185 online pos). Outputs are saved in `results/{pilot,accurate}_{otb,online}/summary.{md,json}` and `results/plots*/`.

### Reproduced results

*This table compares our results with the tables/figures from **Toby 2.0** ([`toby.tribychess.org`](https://toby.tribychess.org)) and, for metrics not published on the v2 site (WDL & online), with **Toby 1.0** (`docs/METHOD.md`). Note that `Standard` (CPU) and `Accurate` (GPU) ran on different sample sizes (`--per-band-games 10/4` vs `20/20` on the latest commit), so they are not compared on the exact same number of games.*

| Result (table/figure of the study) | Original (exact source) | Reproduced Standard (CPU) | Reproduced Accurate (RTX 4050) | Comment |
|---|---|---|---|---|
| Classical OTB Top-1 (`Toby 2` vs `Maia-3`) | **65.8%** vs **58.7%** (*Toby 2.0 Accurate, all moves, `toby.tribychess.org`*) | **63.5% [60.5; 66.6]** vs **50.6% [47.3; 54.1]** *(93 games / 930 pos)* | **64.5% [62.3; 66.9]** vs **52.9% [50.7; 55.2]** *(181 games / 1,800 pos)* | Matches the study: Toby 2 clearly beats Maia-3 and 65.8% is inside our CI. Maia-3 is lower than in the study, likely because we skipped opening moves (plies 1–19) and used different games. |
| Classical OTB Log-likelihood (`Toby 2` vs `Maia-3`) | **-0.97** vs **-1.20** (*Toby 2.0 Accurate, `toby.tribychess.org`*) | **-1.162 [-1.271; -1.054]** vs **-1.438 [-1.534; -1.345]** *(930 pos)* | **-1.145 [-1.236; -1.065]** vs **-1.387 [-1.455; -1.326]** *(1,800 pos)* | Same gap between Toby 2 and Maia-3 (+0.24 vs +0.23 in the study). Both scores are a bit lower overall because openings aren't included. |
| Classical Blunders `2600+` | **0.6%** (Toby 2 Acc) vs **0.6%** (Real) vs **7.1%** (Maia-3) (*`toby.tribychess.org`*) | **0.0% [0.0; 0.0]** (Toby 2) vs **0.0% [0.0; 0.0]** (Real) vs **6.6% [2.5; 10.7]** (Maia-3) *(11 games / 91 pos)* | **1.1% [0.0; 2.9]** (Toby 2) vs **1.1% [0.0; 2.8]** (Real) vs **8.1% [4.0; 12.6]** (Maia-3) *(24 games / 185 pos)* | Very close to the study, especially in Accurate mode: Toby 2 matches real players (1.1% vs 1.1%) and stays way below Maia-3 (8.1%). |
| Classical Blunders `<2600` | **1.7%** (Toby 2 Acc) / **1.9%** (Toby 2 Std) vs **2.1%** (Real) (*`toby.tribychess.org`*) | **7.0% [5.3; 8.9]** (Toby 2) vs **6.2% [4.4; 8.1]** (Real) vs **15.0% [12.2; 18.0]** (Maia-3) *(86 games / 839 pos)* | **5.6% [4.4; 6.9]** (Toby 2) vs **5.4% [4.1; 6.7]** (Real) vs **12.8% [10.9; 14.6]** (Maia-3) *(168 games / 1,615 pos)* | Same trend: Toby 2 is close to real players, Maia-3 blunders ~2× more. Rates are higher for everyone here, likely due to skipping openings, Stockfish at 250k nodes, and the weird `600-800` OTB games. |
| Classical WDL Calibration *(ref. Toby 1.0 `METHOD.md` §4.4)* | Log-loss **0.715**, Gap **0.9 pt** (*Toby 1.0 `METHOD.md` §4.4*) | Log-loss **0.6140**, Gap **3.09 pts** *(930 pos)* | Log-loss **0.6279**, Gap **2.08 pts** *(1,800 pos)* | Better log-loss than Toby 1.0. The gap gets closer to 0.9 pt with more games (3.09 → 2.08 pts), though it is still higher. |
| Online Rapid/Blitz Top-1 *(ref. Toby 1.0 `METHOD.md` §4.2)* | Rapid **58.3%** vs **57.8%**; Blitz **58.2%** vs **58.1%** (*§4.2*) | **55.4% [51.6; 58.8]** vs **58.4% [54.9; 61.8]** *(44 games / 437 pos)* | **53.0% [50.9; 55.0]** vs **57.2% [55.2; 59.2]** *(220 games / 2,185 pos)* | Different from Toby 1.0: Toby 2 loses to Maia-3 online (-4.2 pts in Accurate, where Toby 1.0 was about even). |
| Online Rapid/Blitz Log-likelihood | *Unpublished (Toby 1.0/2.0)* | **-1.492 [-1.717; -1.301]** vs **-1.291 [-1.392; -1.186]** *(437 pos)* | **-1.563 [-1.662; -1.467]** vs **-1.305 [-1.359; -1.248]** *(2,185 pos)* | Maia-3 is clearly better than Toby 2 online here too. Toby's minimum probability clip at `1e-6` probably hurts its score. |
| Online Rapid/Blitz Blunders & WDL *(ref. Toby 1.0 `METHOD.md` §4.3–4.4)* | Blunders **6.9%** vs **6.7%** (Real); WDL **0.713–0.775**, Gap **1.3–3.0 pts** (*§4.3–4.4*) | Blunders **9.6% [6.4; 13.5]** (Toby 2) vs **8.9% [5.9; 12.1]** (Real) vs **11.2% [8.3; 14.5]** (Maia-3); WDL **0.7645**, Gap **9.05 pts** *(437 pos)* | Blunders **8.7% [7.3; 10.2]** (Toby 2) vs **11.4% [9.7; 12.9]** (Real) vs **12.5% [10.9; 14.2]** (Maia-3); WDL **0.7741**, Gap **3.43 pts** *(2,185 pos)* | In Accurate, Toby 2 blunders a bit less than real players (8.7% vs 11.4%) and less than Maia-3 (12.5%). WDL is close to the Toby 1.0 range. |

Generated plots:
- Standard: [otb_accuracy_ll.png](results/plots/otb_accuracy_ll.png), [otb_blunders.png](results/plots/otb_blunders.png), [online_accuracy_ll.png](results/plots/online_accuracy_ll.png), [online_blunders.png](results/plots/online_blunders.png)
- Accurate: [otb_accurate_accuracy_ll.png](results/plots_accurate/otb_accurate_accuracy_ll.png), [otb_accurate_blunders.png](results/plots_accurate/otb_accurate_blunders.png), [online_accurate_accuracy_ll.png](results/plots_accurate/online_accurate_accuracy_ll.png), [online_accurate_blunders.png](results/plots_accurate/online_accurate_blunders.png)

### Deviations and challenges

#### Hardware / GPU (`Accurate` unavailable on the MX350)
  - The bundled `lc0` binary requires `libcublas.so.12` and `libcudart.so.12`, which are absent from the system `LD_LIBRARY_PATH` under CUDA 13.
  - The `BT3-768x15x24h` network (~2.6 GB of VRAM) exceeds the 2 GB of the MX350, which causes a fallback to `Toby 2 Standard`.
  - In addition, PyTorch `2.12+cu130` no longer supports `sm_61` (Pascal), so `Maia-3` has to run on CPU.

#### Private sealed data
  - We do not use the same games for testing as the author: the author's private sealed test set is not available, so the test set was rebuilt from public data.

#### OTB rating-band filtering anomaly
  - Auditing `data/otb_classical_filtered.pgn` (760 games) showed that filtering by average Elo (`(w_elo + b_elo) // 2`) placed 60 games in `<1400` bands (`18` in `<800`, `39` in `800-1000`, `3` in `1000-1200`), even though **all 60** pair a player rated `<800` with an opponent rated `≥ 1400` (0 players individually fall in `800-1400`).

#### Sampling and computation time
  - The datasets were subsampled (10 positions/game in plies 20–99, excluding openings) to reduce computation time, and `Standard` (`--per-band-games` `10`/`4`) and `Accurate` (`20`/`20`) were run at different sample sizes.

### Is the original study reproducible?

Yes, the original study is reproducible: we observe the same trends, for the Top1 move Accuracy, the Log-likelihood and the Blunder rate (Toby 2 clearly beats Maia-3 in Top-1 and log-likelihood, and stays close to real players on blunders). However, for some Elo Band, the results seem odd. For Elo from 1800 to 2000 and 2200 to 2400, the results we got are lower than the ones expected. This may be due to the lack of diversity of positions (due to the small subset of games we tested) or due to having more 'complex' games in those Elo bands. In Online Rapid/Blitz our Toby 2 Accurate run falls below Maia-3. This might be explained by the games present in our dataset.

## Replication protocol

Here are some of the factors that one could change to obtain a replication protocol:

### Variability factors

| Variability factor | Possible values | Why it is worth considering |
|---|---|---|
| `DataSource` | `OTB_Broadcasts`, `OTB_TWIC`, `Online_Lichess` | OTB and online games have very different draw rates and player behavior. |
| `TimeControl` | `Classical`, `Rapid`, `Blitz` | Toby's gain over Maia-3 is strong in Classical and negative or near zero in online Rapid/Blitz. |
| `ModelArchitecture` | `Maia3_Baseline`, `Toby1_Rule`, `Toby2_Network` | Compares the v1 heuristic, the v2 neural network, and the search-free baseline. |
| `EngineProduct` | `Standard_Stockfish`, `Accurate_Leela_GPU` | Tests the actual contribution of Leela (`lc0`) search compared to Stockfish alone. |
| `TobyNetDevice` | `TobyNet_CPU`, `TobyNet_GPU` | Allows running `toby2_b.pt` on CPU while reserving the GPU for `lc0`. |
| `Lc0Device` | `Lc0_None`, `Lc0_GPU_RTX4050Plus` | Determines the availability of `Accurate` mode and GPU non-determinism. |
| `Seed` | `Seed_42`, `Seed_123` | Measures sensitivity to the random sampling of 10 positions per game. |
| `SampleSize` | `Pilot_Sample`, `Full_Sealed_Scale` | Checks the stability of bootstrap confidence intervals across sample sizes. |
| `StockfishNodes` | `SF_100k`, `SF_250k`, `SF_500k`, `SF_2M` | Tests the sensitivity of blunder detection to the judge's search depth. |
| `Deepening` | `True`, `False` | Evaluates the impact of recursive deepening on WDL calibration. |

**Constraints across factors:**
- `Accurate_Leela_GPU => Lc0_GPU_RTX4050Plus` *(note: `Accurate_Leela_GPU` was originally constrained to `Classical` in the model, though we also executed it on online games)*
- `Standard_Stockfish => Lc0_None`
- `Toby2_Network => !Toby1_Rule`
- `OTB_Broadcasts => ClockVerification`

### Feature model of the replication

- UVL file: [toby_variability.uvl](toby_variability.uvl)

![toby_variability.svg](toby_variability.svg)

There are 7680 valid configurations *(for the current `.uvl` model; re-verify if constraints are updated)*.

### Hypotheses and expected results

| Variation | Hypothesis | Expected result | Deviation indicating fragility |
|---|---|---|---|
| `Standard_Stockfish` vs `Accurate_Leela_GPU` | In Classical OTB, `Standard` preserves most of the blunder-realism gain but loses slightly in Top-1 compared to `Accurate`. | Top-1 gap < 1.5 pt and blunder rate close to 1.9% vs 1.7%. | Top-1 gap > 3 pts or blunder rate > 2.5%. |
| `Seed_42` vs `Seed_123` | Aggregate results are robust to the random draw within plies 20–99. | Variations within the 95% bootstrap CI. | Top-1 gap > 2 pts outside the CI. |
| `StockfishNodes` (`250k` vs `2M`) | The relative blunder ranking (`Maia-3` >> `Toby 2` ≈ `Real`) is invariant to the judge's node budget. | `Maia-3` remains 3–10× more blunder-prone than `Toby 2`. | Reversal or disappearance of the `Maia-3` vs `Toby 2` gap. |
| `TimeControl` (`Classical` vs online `Blitz`) | The gain over `Maia-3` collapses in online Blitz compared to Classical OTB. | Top-1 gain < 1 pt in online Blitz vs > 4 pts in Classical. | Gain > 3 pts in Blitz or zero in Classical. |

## Conclusion

**Reproducibility assessment.** The study is reproducible. The main Classical OTB trends hold up, but absolute blunder rates below 2600 are higher than published, and Toby 2 underperforms Maia-3 on our online Rapid/Blitz set.

- **Classical OTB (confirmed):** Toby 2 clearly beats Maia-3 on both Top-1 accuracy and log-likelihood, and the published Top-1 score falls inside our confidence intervals. In `Accurate` mode for `2600+` games, Toby 2 matches real players on blunders and stays well below Maia-3.
- **Classical `<2600` blunders (trend confirmed, values higher):** Toby 2 stays close to real players while Maia-3 blunders roughly twice as often. Still, all rates (including real players') are much higher than in the study, likely because of our setup (no opening moves, blunder definition, Stockfish budget, and skewed low-Elo OTB games) rather than Toby itself.
- **Online Rapid/Blitz (diverges from Toby 1.0):** Unlike the near-parity reported for Toby 1.0, Toby 2 `Accurate` scores significantly below Maia-3 on Top-1 accuracy and log-likelihood online, while still making slightly fewer blunders than real players and Maia-3.
- **Standard vs Accurate:** Scores are close in Classical OTB, but because the two modes ran on different sample sizes, this is not a strict side-by-side comparison.

**Limitations.**
- The author's sealed test set is unavailable. Our online games postdate the release, but the November broadcast file covers the whole month and may overlap with training data.
- Sample sizes are modest and mismatched between `Standard` and `Accurate`, and testing only plies 20–99 skips opening moves.
- Bucketing games by average Elo created imbalanced `<1400` OTB games pairing beginners with much stronger opponents.
- Toby's online log-likelihood is hurt by probability floor clipping, and the WDL/online references come from Toby 1.0 since Toby 2.0 does not publish them.

**Next steps.**
- Filter OTB games on individual ratings with a narrower Elo gap, and run both `Standard` and `Accurate` on the same larger game set (openings included).
- Test multiple random seeds and Stockfish node budgets to check blunder sensitivity, and inspect Toby's online probability clipping.
- Benchmark `Accurate` mode on a GPU with at least 8 GB of VRAM, and ask the author for Toby 2's training cutoff date and exact blunder definition.

## AI usage statement

*Steps 1 and 2 are AI-free. From Step 3 on, declare each usage.*

| Tool and model | Used for | What you checked |
|---|---|---|
| Gemini 4 Hydrogen | Technical understanding of the v1/v2 architecture and CUDA/OpenCL/ONNX troubleshooting | `nvidia-smi` outputs, `toby` UCI logs, `lc0` compilation |
| Antigravity (Gemini 4 Hydrogen Medium) | Python filtering scripts (`filter_broadcast_pgn.py`), UCI/bootstrap evaluation (`evaluate_toby.py`), plotting (`plot_results.py`), `Dockerfile`, `toby_variability.uvl` skeleton | Ran `check_engines.py` diagnostics, 5-game smoke test, checked generated results and plots |