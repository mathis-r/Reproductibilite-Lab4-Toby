# Reproduction et protocole de réplication de Toby (The Oracle By Yosha)

*Mathis — INSA REP 2026-2027*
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
- **Methods and algorithms:** *À compléter avec vos propres mots.*
- **Material resources:** *À compléter avec vos propres mots (impact de la MX350 2 Go VRAM sur le mode Accurate vs Standard).*

### Ambiguities and variability factors

*À compléter avec vos propres mots (liste des ambiguïtés et facteurs de variabilité identifiés lors de la lecture).*

## Reproducibility

### How to reproduce the results

1. **Requirements**
   - **OS & Hardware :**
     - Linux x86_64 (Fedora), CPU, et GPU NVIDIA GeForce MX350 (2 Go de VRAM).
     - Le mode `Toby 2.0 Accurate` (version « full » NVIDIA de l'auteur) demande au moins 4 à 8 Go de VRAM (RTX 30xx ou plus récent), donc il n'est pas utilisable sur cette machine.
     - Le calcul est long : environ 150 000 positions pour 2 201 parties, soit plusieurs heures à plusieurs jours selon le mode et le budget du juge Stockfish. L'exécution de `Maia-3` se fait sur CPU (PyTorch `2.12+cu130` ne supporte plus `sm_61`).
   - **Logiciels & versions :**
     - Toby 2.0, release du 22 novembre 2026 : `Toby-linux-full-2.0-2026-11-22/Toby` (archive « full » Linux NVIDIA).
     - Stockfish 19, Lc0 0.32.1, réseau BT3-768x15x24h : versions validées par l'auteur.
     - Python 3.12.3 (identique en local et dans Docker), `python-chess` 2.0.0, `torch`, `numpy`, `matplotlib` (versions exactes dans `requirements.txt`).
     - `maia3` (`Maia3-79M`, via le cache HuggingFace).
     - Docker pour reproduire l'environnement.
   - **Paramètres de Toby à fournir :**
     - `White Rating` et `Black Rating` (Elo réel de chaque joueur).
     - `Rating Source` : `FIDE` pour les parties sur l'échiquier.
     - `Time Control` : `Classical`.
     - Précision (Standard ou Accurate) et durée d'analyse (les chiffres se stabilisent après 2 à 3 secondes d'après l'auteur).
   - **Données d'entrée :**
     - Parties OTB classiques de `lichess_db_broadcast_2026-11.pgn` (cadence vérifiée avec les horloges `[%clk]`, Elo des deux joueurs connus et sourcés, doublons éliminés).
     - Parties en ligne Rapid/Blitz de `toby_test_2026-11-30.pgn`.
     - Les 2 201 parties du test datent toutes du 30 novembre 2026, donc après la sortie de Toby 2 (22 novembre 2026) : pas de risque de fuite d'entraînement. Le jeu scellé de l'auteur n'est pas disponible.
   - **Choix documentés (non spécifiés ou adaptés) :**
     - Utilisation de `Toby 2.0 Standard` (CPU + Stockfish 19) en raison de l'échec du probe `lc0`/GPU (< 12 s) sur MX350 2 Go.
     - Reconstitution d'un jeu de test à partir de `lichess_db_broadcast_2026-11.pgn` et `toby_test_2026-11-30.pgn`, avec `seed=42` pour le tirage de 10 positions par partie (demi-coups 20 à 99, comme dans les tests de l'auteur).
     - Juge Stockfish 19 configuré à `--sf-nodes 250000` (ou `2000000` pour le budget complet) sur l'échantillon pilote stratifié.
   - **Variabilité connue :** la recherche de Leela n'est pas déterministe (1 à 2 points d'écart d'une analyse à l'autre d'après le README de l'auteur). Elle est mesurée en relançant un sous-échantillon plusieurs fois.
   - **OS & Hardware :** Linux x86_64 (Fedora), CPU (testé sur laptop avec NVIDIA GeForce MX350 2 Go VRAM — insuffisante pour `Toby 2.0 Accurate` qui requiert ≥ 4–8 Go VRAM / RTX 30xx+).
   - **Logiciels & versions :**
     - Python `3.14` (ou `3.12` dans Docker), `python-chess`, `torch`, `numpy`, `matplotlib`
     - `maia3` (`Maia3-79M` via HuggingFace cache)
     - `Toby-linux-full-2.0-2026-11-22/Toby` (`toby` v2.0, `stockfish` 19, `lc0` v0.32.1)
   - **Choix documentés (non spécifiés ou adaptés) :**
     - Utilisation de `Toby 2.0 Standard` (CPU + Stockfish 19) en raison de l'échec du probe `lc0`/GPU (< 12 s) sur MX350 2 Go.
     - Reconstitution d'un jeu de test à partir de `lichess_db_broadcast_2026-11.pgn` (parties OTB filtrées par pendules `[%clk]` ≥ 60 min et tranches de 200 Elo) et `toby_test_2026-11-30.pgn` (parties en ligne Rapid/Blitz), avec `seed=42` pour le tirage de 10 positions par partie (demi-coups 20–99).
     - Juge Stockfish 19 configuré à `--sf-nodes 250000` (ou `2000000` pour le budget complet) sur l'échantillon pilote stratifié.

3. **Setting up the environment**
   ```bash
   docker build -t reproducible-project .
   docker run --rm \
     -v "$(pwd)/Toby-linux-full-2.0-2026-11-22:/workspace/Toby-linux-full-2.0-2026-11-22:Z" \
     -v "$(pwd)/data:/workspace/data:Z" \
     -v "$(pwd)/results:/workspace/results:Z" \
     -v "$HOME/.cache/huggingface:/root/.cache/huggingface:Z" \
     reproducible-project
   ```
   *(Sur Fedora / SELinux en mode `Enforcing`, le suffixe `:Z` est nécessaire pour autoriser le conteneur à lire/écrire dans les volumes montés. Le montage du cache HuggingFace évite de re-télécharger `Maia3-79M`.)*

4. **Reproducing the results**
   ```bash
   bash scripts/run_repro.sh
   ```
   - **Diagnostic moteurs :** `python3 scripts/check_engines.py`
   - **Filtrage OTB :** `python3 scripts/filter_broadcast_pgn.py lichess_db_broadcast_2026-11.pgn --per-band 100`
   - **Évaluation pilote :** `python3 scripts/evaluate_toby.py --jsonl data/otb_test_positions.jsonl --out-dir results/pilot_otb --rating-source FIDE --per-band-games 10 --sf-nodes 250000`
   - **Graphiques :** `python3 scripts/plot_results.py --summary results/pilot_otb/summary.json --out-dir results/plots --prefix OTB`
   - **Sorties :** `results/pilot_otb/summary.md`, `results/pilot_otb/summary.json`, `results/plots/*.png`.

### Reproduced results

*Comparer vos résultats avec les tableaux/graphiques de **Toby 2.0** (`toby.tribychess.org.html` et `img/toby2_top1_ll.png`, `img/toby2_blunders_2600.png`) et, pour les métriques non publiées sur le site v2 (WDL & en ligne), avec **Toby 1.0** (`Toby-full/Toby/docs/METHOD.md`).*
| Result (table/figure of the study) | Original (source exacte) | Reproduced (Toby 2.0 Standard, demi-coups 20–99) | Reproduced (Toby 2.0 Accurate GPU, demi-coups 20–99) |
|---|---|---|---|
| Classical OTB Top-1 (`Toby 2` vs `Maia-3`) | **65.8%** vs **58.7%** (*Toby 2.0 Accurate, tous coups, `img/toby2_top1_ll.png`*) | **63.5% [60.5; 66.6]** vs **50.6%** (93 parties / 930 pos) | **64.8% [61.8; 67.6]** vs **50.6%** (93 parties / 930 pos) |
| Classical OTB Log-likelihood (`Toby 2` vs `Maia-3`) | **-0.97** vs **-1.20** (*Toby 2.0 Accurate, `img/toby2_top1_ll.png`*) | **-1.162** vs **-1.438** | **-1.153** vs **-1.438** |
| Classical Blunders `2600+` | **0.6%** (Toby 2 Acc) vs **0.6%** (Real) vs **7.1%** (Maia-3) (*`img/toby2_blunders_2600.png`*) | **0.0%** (Toby 2 Std) vs **0.0%** (Real) vs **5.5%** (Maia-3) | **0.0%** (Toby 2 Acc) vs **0.0%** (Real) vs **6.6%** (Maia-3) (11 parties / 182 pos) |
| Classical Blunders `<2600` | **1.7%** (Toby 2 Acc) / **1.9%** (Toby 2 Std) vs **2.1%** (Real) (*`toby.tribychess.org.html`*) | **7.5%** (Toby 2 Std) vs **6.3%** (Real) vs **15.3%** (Maia-3) | **6.6%** (Toby 2 Acc) vs **6.1%** (Real) vs **14.9%** (Maia-3) (86 parties / 839 pos) |
| Classical WDL Calibration *(réf. Toby 1.0 `METHOD.md`)* | Log-loss **0.7157–0.7884**, Gap **7.4 pts** (*Toby 1.0 `METHOD.md` §5.3*) | Log-loss **0.6140**, Mean ES Gap **3.09 pts** | Log-loss **0.6140**, Mean ES Gap **3.08 pts** (n=930) |
| Online Rapid/Blitz Top-1 *(réf. Toby 1.0 `METHOD.md`)* | Gain quasi nul en ligne (*Toby 1.0 `METHOD.md` §5.1*) | **53.4% [49.9; 57.2]** vs **56.7%** (55 parties / 547 pos) | *Non exécuté en Accurate* |
| Online Rapid/Blitz Blunders & WDL *(réf. Toby 1.0 `METHOD.md`)* | Blunders **4.1–5.8%**, Log-loss **0.818–0.839** (*Toby 1.0 `METHOD.md` §5.2–5.4*) | Blunders **8.8%** vs **10.6%** (Real) vs **11.7%** (Maia-3) ; Log-loss **0.7313**, Gap **8.34 pts** | *Non exécuté en Accurate* |

Graphiques générés : [otb_accuracy_ll.png](results/plots/otb_accuracy_ll.png), [otb_blunders.png](results/plots/otb_blunders.png), [online_accuracy_ll.png](results/plots/online_accuracy_ll.png), [online_blunders.png](results/plots/online_blunders.png).

### Deviations and challenges

- **Hardware / GPU (`Accurate` indisponible sur MX350) :** Le binaire `lc0` embarqué requiert `libcublas.so.12`/`libcudart.so.12` (absents du `LD_LIBRARY_PATH` système sous CUDA 13) et le réseau `BT3-768x15x24h` (~2,6 Go VRAM) dépasse les 2 Go de la MX350, provoquant un repli sur `Toby 2 Standard`. De plus, PyTorch `2.12+cu130` ne supporte plus `sm_61` (Pascal), imposant l'exécution de `Maia-3` sur CPU.
- **Données scellées privées :** *À compléter avec vos observations.*
- **Échantillonnage et temps de calcul :** *À compléter avec vos observations.*

### Is the original study reproducible?

*À compléter avec vos propres mots : confirmez-vous les tendances principales (gain en Classique, réalisme des gaffes, limite en Blitz), à quel degré, et quels facteurs expliquent les écarts ?*

## Replication protocol

*Protocole de réplication conçu (non exécuté, conformément aux consignes actualisées).*

### Variability factors

| Variability factor | Possible values | Why it is worth considering |
|---|---|---|
| `DataSource` | `OTB_Broadcasts`, `OTB_TWIC`, `Online_Lichess` | Les parties OTB et en ligne ont des taux de nulles et des comportements très différents. |
| `TimeControl` | `Classical`, `Rapid`, `Blitz` | Le gain de Toby sur Maia-3 est fort en Classique et quasi nul en Blitz en ligne. |
| `ModelArchitecture` | `Maia3_Baseline`, `Toby1_Rule`, `Toby2_Network` | Compare l'heuristique v1, le réseau neuronal v2 et la baseline sans calcul. |
| `EngineProduct` | `Standard_Stockfish`, `Accurate_Leela_GPU` | Teste l'apport réel de la recherche Leela (`lc0`) par rapport à Stockfish seul. |
| `HardwareDevice` | `CPU_Only`, `GPU_LowVRAM_2GB`, `GPU_HighVRAM_8GBPlus` | Conditionne la disponibilité du mode `Accurate` et le non-déterminisme GPU. |
| `Seed` | `Seed_42`, `Seed_123` | Mesure la sensibilité au tirage aléatoire des 10 positions par partie. |
| `SampleSize` | `Pilot_Sample`, `Full_Sealed_Scale` | Vérifie la stabilité des intervalles de confiance bootstrap selon la taille d'échantillon. |
| `StockfishNodes` | `SF_100k`, `SF_500k`, `SF_2M` | Teste la sensibilité de la détection des gaffes à la profondeur du juge. |
| `Deepening` | `True`, `False` | Évalue l'impact du deepening récursif sur la calibration WDL. |

**Constraints across factors:**
- `Accurate_Leela_GPU => Classical`
- `Accurate_Leela_GPU => GPU_HighVRAM_8GBPlus`
- `Toby2_Network => !Toby1_Rule`
- `OTB_Broadcasts => ClockVerification`
- `Classical => !Online_Lichess`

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

## Conclusion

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
