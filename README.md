# Reproduction et protocole de réplication de Toby (The Oracle By Yosha)

*Mathis ROQUAIN, Jules LEMAITRE - INSA REP 2026-2027*
*Étude : Yosha Iglesias, **Toby - The Oracle By Yosha** (Toby 1.0 `docs/METHOD.md` & Toby 2.0 `toby.tribychess.org`, [github.com/Yosha87/Toby](https://github.com/Yosha87/Toby)).*

## Introduction

For the project of the "Reproductibility of experiments" class' project, we want to reproduce the results obtained by Yosha87 on their chess engine Toby. This engine is supposud to predict the next move played by a real human player, and not necessarily the best possible move.

## What the study is about

Toby predicts the moves humans play, from beginner to 2900, in classical, rapid and blitz, and what each move is worth for them: win, draw or loss for players of that level, against that opponent. We want to rerun simulations from a lichess database, to check if Yosha87's results are reproducible.

### Research question and results

- **Main research question or hypothesis, and why it is significant:** Can we predict the next move played by a human player considering their Elo-level better than Maïa3 ?
- **Gap addressed and prior work it builds upon or differs from:** *Maïa3 predicts moves played by human, but has more blunder than true human player. Stockfish and Lc0 give the best moves, not the human one. Toby2 uses the Stockfish and Lc0 engines with a network to predict the human moves while avoiding major blunder.
- **Primary objectives, and secondary or exploratory questions (if any):** We want to see if Toby2 has better results than Maïa3 (Top1 and log-likelihood), and also if it as blunder similar to real human players.
- **Key results:** We need to reproduce the experiment to compare with Yosha87's results:
      - Top1 Move Accuracy: 65.8% for Toby2 in accurate mode, 58,7% for Maïa3
      - Log-likelihood: -0.97  for Toby2 in accurate mode, -1.20 for Maïa3
      - Blunder at 2600+ Elo: 0.6% for Toby2 in accurate mode (same as real), 7.1% for Maïa3

The author precises that those measures were made by testing the engines on 2201 games, with every moves of the games. However, they do not precise how these games were choosed, only that they were not used for the training of the engines. So we selected 2201 games that were played after the last release of the engine, to avoid taking any game used in training.

### What reproducing requires

- **Data, source code, software and inputs:** *À compléter avec vos propres mots (bases Lichess/TWIC, jeu scellé privé, binaires/poids Toby 2.0, Maia-3 79M, Stockfish 19, Lc0 + BT3).*
- **Methods and algorithms:** Toby2 is executed without specific parameters, we use the weights of the engine available in Yosha87's repository.
- **Material resources:**
        - GPU able to run the model
        - enough storage to stock the games and filtrate them (220 Go (95 million games), then filtrated to a 5,8 Mo file (2115 games)) (We do this to have a game file for testing with games that were not used in training, as we don't have acces to the author's test file.)
        

### Ambiguities and variability factors

- The games used by the author to test the engine are not the same as ours, as we don't have access to them.
- We don't have lots of information about the way Yosha87 confront the results of Toby2 and Maïa3.

## Reproducibility

### How to reproduce the results

1. **Requirements**
   - **OS & Hardware :**
     - *CPU / Standard :* Linux x86_64 (testé sur Fedora, CPU, avec NVIDIA GeForce MX350 2 Go VRAM — insuffisante pour `Accurate` dont le probe `lc0` dépasse 12 s).
     - *GPU / Accurate :* Linux x86_64 avec GPU NVIDIA RTX 30xx/40xx+ (testé sur **RTX 4050 Laptop GPU**, `sm_89`, `lc0 1024 nodes cuda-fp16`, avec `toby2_b.pt` et `Maia-3` sur CPU).
   - **Logiciels & versions :**
     - Python `3.14` (hôte) ou `3.12` (Docker), `python-chess`, `torch` (CPU), `numpy`, `matplotlib`
     - `maia3` (`Maia3-79M` via cache HuggingFace)
     - `Toby-linux-full-2.0-2026-11-22/Toby` (`toby` v2.0, `stockfish` 19, `lc0` v0.32.1)
     - Sous CUDA 13+, `lc0` requiert `libcublas.so.12` et `libcudart.so.12` dans `LD_LIBRARY_PATH` (fournis via `cuda12-libs` ou `Dockerfile.gpu`).
   - **Choix documentés (non spécifiés ou adaptés) :**
     - Reconstitution d'un jeu de test à partir de `lichess_db_broadcast_2026-11.pgn` (746 parties OTB Classique filtrées par pendules `[%clk]` ≥ 60 min et tranches de 200 Elo) et `toby_test_2026-11-30.pgn` (2 115 parties en ligne Rapid/Blitz), avec `seed=42` pour le tirage de 10 positions par partie (demi-coups 20–99).
     - `Deepening = false` lors de l'évaluation des coups pour diviser le temps de calcul par deux, et juge Stockfish 19 configuré à `--sf-nodes 250000` sur l'échantillon pilote stratifié (93 parties OTB / 930 positions).

2. **Setting up the environment (Docker CPU & GPU)**
   - **Version CPU (`Toby 2.0 Standard`) :**
     ```bash
     docker build -t reproducible-project .
     docker run --rm \
       -v "$(pwd)/Toby-linux-full-2.0-2026-11-22:/workspace/Toby-linux-full-2.0-2026-11-22:Z" \
       -v "$(pwd)/data:/workspace/data:Z" \
       -v "$(pwd)/results:/workspace/results:Z" \
       -v "$HOME/.cache/huggingface:/root/.cache/huggingface:Z" \
       reproducible-project
     ```
   - **Version GPU (`Toby 2.0 Accurate` sur RTX 30xx/40xx+, nécessite `nvidia-container-toolkit`) :**
     ```bash
     docker build -f Dockerfile.gpu -t reproducible-project-gpu .
     docker run --rm --gpus all \
       -v "$(pwd)/Toby-linux-full-2.0-2026-11-22:/workspace/Toby-linux-full-2.0-2026-11-22:Z" \
       -v "$(pwd)/data:/workspace/data:Z" \
       -v "$(pwd)/results:/workspace/results:Z" \
       -v "$HOME/.cache/huggingface:/root/.cache/huggingface:Z" \
       reproducible-project-gpu
     ```
   *(Sur Fedora avec SELinux actif, `:Z` relabelle les volumes montés. Le montage du cache HuggingFace évite de re-télécharger `Maia3-79M`.)*

3. **Reproducing the results (CPU ou GPU, hors Docker ou dans Docker)**
   - **Diagnostic moteurs (vérifie `Accurate` vs `Standard`, `Maia-3`, `Stockfish 19`) :**
     ```bash
     python3 scripts/check_engines.py
     ```
   - **Pipeline complet automatisé :**
     ```bash
     # Mode Standard (CPU -> results/pilot_otb, results/pilot_online, results/plots)
     bash scripts/run_repro.sh

     # Mode Accurate (GPU -> results/accurate_otb, results/accurate_online, results/plots_accurate)
     TOBY_PRODUCT=Accurate TOBY_NET_DEV=CPU MAIA_DEV=cpu OUT_TAG=accurate bash scripts/run_repro.sh
     ```
   - **Exécution ciblée manuelle (`accurate_otb` ou `accurate_online`) :**
     ```bash
     python3 scripts/evaluate_toby.py --jsonl data/otb_test_positions.jsonl --out-dir results/accurate_otb --rating-source FIDE --per-band-games 10 --sf-nodes 250000 --product Accurate --network-device CPU
     python3 scripts/evaluate_toby.py --jsonl data/online_test_positions.jsonl --out-dir results/accurate_online --per-band-games 4 --sf-nodes 250000 --product Accurate --network-device CPU
     python3 scripts/plot_results.py --summary results/accurate_otb/summary.json --out-dir results/plots_accurate --prefix OTB_Accurate
     python3 scripts/plot_results.py --summary results/accurate_online/summary.json --out-dir results/plots_accurate --prefix Online_Accurate
     ```
   - **Temps d'exécution :** ~2 s/pos en CPU (`Standard`, ~32 min pour 930 pos OTB) ; ~1 s/pos sur RTX 4050 (`Accurate`). Sorties dans `results/{pilot,accurate}_{otb,online}/summary.{md,json}` et `results/plots*/`.

### Reproduced results

*Comparer vos résultats avec les tableaux/graphiques de **Toby 2.0** (`toby.tribychess.org.html` et `img/toby2_top1_ll.png`, `img/toby2_blunders_2600.png`) et, pour les métriques non publiées sur le site v2 (WDL & en ligne), avec **Toby 1.0** (`docs/METHOD.md` v6 dans `gemini.md`).*

| Result (table/figure of the study) | Original (source exacte) | Reproduced Standard (CPU, 930 pos) | Reproduced Accurate (RTX 4050, 930 pos) | Comment |
|---|---|---|---|---|
| Classical OTB Top-1 (`Toby 2` vs `Maia-3`) | **65.8%** vs **58.7%** (*Toby 2.0 Accurate, tous coups, `img/toby2_top1_ll.png`*) | **63.5% [60.5; 66.6]** vs **50.6%** | **64.8% [61.8; 67.6]** vs **50.6%** | *À commenter* |
| Classical OTB Log-likelihood (`Toby 2` vs `Maia-3`) | **-0.97** vs **-1.20** (*Toby 2.0 Accurate, `img/toby2_top1_ll.png`*) | **-1.162** vs **-1.438** | **-1.153** vs **-1.438** | *À commenter* |
| Classical Blunders `2600+` (91 pos) | **0.6%** (Toby 2 Acc) vs **0.6%** (Real) vs **7.1%** (Maia-3) (*`img/toby2_blunders_2600.png`*) | **0.0%** (Toby 2) vs **0.0%** (Real) vs **5.5%** (Maia-3) | **0.0%** (Toby 2) vs **0.0%** (Real) vs **6.6%** (Maia-3) | *À commenter* |
| Classical Blunders `<2600` (839 pos) | **1.7%** (Toby 2 Acc) / **1.9%** (Toby 2 Std) vs **2.1%** (Real) (*`toby.tribychess.org.html`*) | **7.5%** (Toby 2) vs **6.3%** (Real) vs **15.3%** (Maia-3) | **6.6%** (Toby 2) vs **6.1%** (Real) vs **14.9%** (Maia-3) | *À commenter* |
| Classical WDL Calibration *(réf. Toby 1.0 `METHOD.md` v6 §4.4)* | Log-loss **0.715**, Gap **0.9 pt** (*Toby 1.0 `METHOD.md` v6 §4.4*) | Log-loss **0.6140**, Gap **3.09 pts** | Log-loss **0.6140**, Gap **3.08 pts** | *À commenter* |
| Online Rapid/Blitz Top-1 *(réf. Toby 1.0 `METHOD.md` v6 §4.2)* | Rapid **58.3%** vs **57.8%** ; Blitz **58.2%** vs **58.1%** (*§4.2*) | **53.4% [49.9; 57.2]** vs **56.7%** (55 parties / 547 pos) | *Non exécuté* | *À commenter* |
| Online Rapid/Blitz Blunders & WDL *(réf. Toby 1.0 `METHOD.md` v6 §4.3–4.4)* | Blunders **6.9%** vs **6.7%** (Real) ; WDL **0.713–0.775**, Gap **1.3–3.0 pts** (*§4.3–4.4*) | Blunders **8.8%** vs **10.6%** (Real) vs **11.7%** (Maia-3) ; Gap **8.34 pts** | *Non exécuté* | *À commenter* |

Graphiques générés :
- Standard : [otb_accuracy_ll.png](results/plots/otb_accuracy_ll.png), [otb_blunders.png](results/plots/otb_blunders.png), [online_accuracy_ll.png](results/plots/online_accuracy_ll.png), [online_blunders.png](results/plots/online_blunders.png)
- Accurate : [otb_accurate_accuracy_ll.png](results/plots_accurate/otb_accurate_accuracy_ll.png), [otb_accurate_blunders.png](results/plots_accurate/otb_accurate_blunders.png)

### Deviations and challenges

#### Hardware / GPU (`Accurate` unavailable on the MX350)
- The bundled `lc0` binary requires `libcublas.so.12` and `libcudart.so.12`, which are absent from the system `LD_LIBRARY_PATH` under CUDA 13.
- The `BT3-768x15x24h` network (~2.6 GB of VRAM) exceeds the 2 GB of the MX350, which causes a fallback to `Toby 2 Standard`.
- In addition, PyTorch `2.12+cu130` no longer supports `sm_61` (Pascal), so `Maia-3` has to run on CPU.

#### Private sealed data
- We do not use the same games for testing as the author: the author's private sealed test set is not available, so the test set was rebuilt from public data.

#### Sampling and computation time
- The test dataset was sampled to reduce computation time

### Is the original study reproducible?

Yes, the original study is reproducible: we observe the same trends, for the Top1 move Accuracy, the Log-likelihood and the Blunder rate. However, for some Elo Band, the results seem odd. For Elo from 1800 to 2000 and 2200 to 2400, the results we got are lower than the ones expected. This may be due to the lack of diversity of positions (due to the small subset of games we tested) or due to having more 'complex' games in those Elo bands. 

## Replication protocol

Here are some of the factors that one could change to obtain a replication protocol:

### Variability factors

| Variability factor | Possible values | Why it is worth considering |
|---|---|---|
| `DataSource` | `OTB_Broadcasts`, `OTB_TWIC`, `Online_Lichess` | Les parties OTB et en ligne ont des taux de nulles et des comportements très différents. |
| `TimeControl` | `Classical`, `Rapid`, `Blitz` | Le gain de Toby sur Maia-3 est fort en Classique et quasi nul en Blitz en ligne. |
| `ModelArchitecture` | `Maia3_Baseline`, `Toby1_Rule`, `Toby2_Network` | Compare l'heuristique v1, le réseau neuronal v2 et la baseline sans calcul. |
| `EngineProduct` | `Standard_Stockfish`, `Accurate_Leela_GPU` | Teste l'apport réel de la recherche Leela (`lc0`) par rapport à Stockfish seul. |
| `TobyNetDevice` | `TobyNet_CPU`, `TobyNet_GPU` | Permet de faire tourner `toby2_b.pt` sur CPU tout en réservant le GPU à `lc0`. |
| `Lc0Device` | `Lc0_None`, `Lc0_GPU_LowVRAM_2GB`, `Lc0_GPU_RTX4050Plus` | Conditionne la disponibilité du mode `Accurate` et le non-déterminisme GPU. |
| `Seed` | `Seed_42`, `Seed_123` | Mesure la sensibilité au tirage aléatoire des 10 positions par partie. |
| `SampleSize` | `Pilot_Sample`, `Full_Sealed_Scale` | Vérifie la stabilité des intervalles de confiance bootstrap selon la taille d'échantillon. |
| `StockfishNodes` | `SF_100k`, `SF_250k`, `SF_500k`, `SF_2M` | Teste la sensibilité de la détection des gaffes à la profondeur du juge. |
| `Deepening` | `True`, `False` | Évalue l'impact du deepening récursif sur la calibration WDL. |

**Constraints across factors:**
- `Accurate_Leela_GPU => Classical`
- `Accurate_Leela_GPU => Lc0_GPU_RTX4050Plus`
- `Standard_Stockfish => Lc0_None`
- `Toby2_Network => !Toby1_Rule`
- `OTB_Broadcasts => ClockVerification`

### Feature model of the replication

- Fichier UVL : [toby_variability.uvl](toby_variability.uvl)
- *À compléter après import dans UVL Studio : image du diagramme et nombre de configurations valides.*

### Hypotheses and expected results

| Variation | Hypothesis | Expected result | Deviation indicating fragility |
|---|---|---|---|
| `Standard_Stockfish` vs `Accurate_Leela_GPU` | En Classique OTB, `Standard` conserve l'essentiel du gain en réalisme des gaffes mais perd légèrement en Top-1 par rapport à `Accurate`. | Écart de Top-1 < 1,5 pt et taux de gaffes proche de 1,9 % vs 1,7 %. | Écart > 3 pts de Top-1 ou taux de gaffes > 2,5 %. |
| `Seed_42` vs `Seed_123` | Les résultats agrégés sont robustes au tirage des demi-coups 20–99. | Variations comprises dans l'IC à 95 % du bootstrap. | Écart > 2 pts de Top-1 hors IC. |
| `StockfishNodes` (`250k` vs `2M`) | Le classement relatif des gaffes (`Maia-3` >> `Toby 2` ≈ `Réel`) est invariant au budget du juge. | `Maia-3` reste 3–10× plus gaffeur que `Toby 2`. | Inversion ou disparition de l'écart `Maia-3` vs `Toby 2`. |
| `TimeControl` (`Classical` vs `Blitz` online) | Le gain sur `Maia-3` s'effondre en Blitz en ligne par rapport au Classique OTB. | Gain Top-1 < 1 pt en Blitz en ligne vs > 4 pts en Classique. | Gain > 3 pts en Blitz ou nul en Classique. |

## Conclusion

**Reproducibility assessment.** The study of Toby is **partially reproducible**. The qualitative trends are confirmed, but the absolute values of some metrics are not.

- **Confirmed:** in classical OTB play, Toby 2 predicts human moves better than Maia-3 (Top-1 of 63.5% in Standard and 64.8% in Accurate, versus 50.6%; log-likelihood of -1.16 and -1.15 versus -1.44). The original Top-1 (65.8%) falls within our confidence intervals. Online, Toby's advantage over Maia-3 disappears (53.4% versus 56.7%, a non-significant difference), as the author reports.
- **Reproduced qualitatively, gap in absolute values (blunders):** Toby stays close to real players on blunders (6.6% to 7.5% versus 6.1% to 6.3% for <2600), while Maia-3 makes about twice as many (about 15%). However, our absolute rates are 3 to 4 times higher than the published ones (1.7% to 1.9% for Toby, 2.1% for real players), including for real players. Since the gap also affects the real-player baseline, it probably comes from our measurement rather than from Toby: evaluation restricted to plies 20–99 (no opening moves), blunder definition or threshold, and the Stockfish judge budget (250k nodes). We did not test this.
- **Standard vs Accurate:** about 1.3 points of Top-1, within the uncertainty. Our data do not show a measurable gain from Accurate mode, and two runs on the same positions already differ by about 1 point for Toby.

**Limitations.**
- The author's sealed test set is not available. Our set (games from 30 November 2026) has a different population, and we assume the absence of training leakage without being able to prove it.
- The sample is small (93 OTB games, 55 online games, 10 positions per game): confidence intervals are wide, and the 2600+ band (11 games) or the online per-rating bands do not support firm conclusions.
- We evaluate plies 20 to 99, whereas the original evaluates all moves. Absolute Top-1 and log-likelihood values are therefore not strictly comparable.
- The WDL and online comparisons are made against Toby 1.0 (`METHOD.md`), since no Toby 2 figures are published, which limits what these rows can show.
- Accurate mode was not run on the online data, and variability was measured on only two runs.

**Next steps.**
- Measure variability across several seeds and runs, with confidence intervals for Maia-3 and for log-likelihood.
- Vary the Stockfish judge budget (250k, 500k, 2M nodes) to check whether the blunder gap is explained by the measurement.
- Evaluate all moves, openings included, and enlarge the sample (ideally the planned 2,201 games).
- Run Accurate mode on the online data, and on a GPU with at least 8 GB of VRAM.
- Contact the author to obtain the training cutoff date of Toby 2 and the exact definition of a blunder.

  
## AI usage statement

*Steps 1 and 2 are AI-free. From Step 3 on, declare each usage.*

| Tool and model | Used for | What you checked |
|---|---|---|
| Gemini (discussion `gemini.md` & `test_cuda_gpu.txt`) | Compréhension technique de l'architecture v1/v2 et dépannage CUDA/OpenCL/ONNX | Sorties `nvidia-smi`, logs UCI de `toby`, compilation `lc0` |
| Antigravity (Gemini 4 Hydrogen Medium) | Scripts Python de filtrage OTB (`filter_broadcast_pgn.py`), évaluation UCI/bootstrap (`evaluate_toby.py`), graphiques (`plot_results.py`), `Dockerfile`, squelette `toby_variability.uvl` et `README.md` | Exécution du diagnostic `check_engines.py`, test fumée sur 5 parties, vérification des résultats et graphiques générés |
