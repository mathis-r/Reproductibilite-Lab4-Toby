# Reproduction et protocole de réplication de Toby (The Oracle By Yosha)

*Mathis — INSA REP 2026-2027*
*Étude : Yosha Iglesias, **Toby - The Oracle By Yosha** (Toby 1.0 `docs/METHOD.md` & Toby 2.0 `toby.tribychess.org`, [github.com/Yosha87/Toby](https://github.com/Yosha87/Toby)).*

## Introduction

*À compléter avec vos propres mots : présentez brièvement le sujet de l'étude (prédiction de coups humains aux échecs via Intuition + Calcul), le problème adressé, et les principaux résultats obtenus lors de votre reproduction et de la conception du protocole de réplication.*

## What the study is about

*Steps 1 and 2 of the instructions: AI-free, short answers, in your own words.*

### Research question and results

- **Main research question or hypothesis, and why it is significant:** *À compléter avec vos propres mots.*
- **Gap addressed and prior work it builds upon or differs from:** *À compléter avec vos propres mots.*
- **Primary objectives, and secondary or exploratory questions (if any):** *À compléter avec vos propres mots.*
- **Key results:** *À compléter avec vos propres mots.*

### What reproducing requires

- **Data, source code, software and inputs:** *À compléter avec vos propres mots (bases Lichess/TWIC, jeu scellé privé, binaires/poids Toby 2.0, Maia-3 79M, Stockfish 19, Lc0 + BT3).*
- **Methods and algorithms:** *À compléter avec vos propres mots.*
- **Material resources:** *À compléter avec vos propres mots (impact de la MX350 2 Go VRAM sur le mode Accurate vs Standard).*

### Ambiguities and variability factors

*À compléter avec vos propres mots (liste des ambiguïtés et facteurs de variabilité identifiés lors de la lecture).*

## Reproducibility

### How to reproduce the results

1. **Requirements**
   - **OS & Hardware :** Linux x86_64 (Fedora), CPU (testé sur laptop avec NVIDIA GeForce MX350 2 Go VRAM — insuffisante pour `Toby 2.0 Accurate` qui requiert ≥ 4–8 Go VRAM / RTX 30xx+).
   - **Logiciels & versions :**
     - Python `3.14` (ou `3.12` dans Docker), `python-chess`, `torch`, `numpy`, `matplotlib`
     - `maia3` (`Maia3-79M` via HuggingFace cache)
     - `Toby-linux-full-2.0-2026-11-22/Toby` (`toby` v2.0, `stockfish` 19, `lc0` v0.32.1)
   - **Choix documentés (non spécifiés ou adaptés) :**
     - Utilisation de `Toby 2.0 Standard` (CPU + Stockfish 19) en raison de l'échec du probe `lc0`/GPU (< 12 s) sur MX350 2 Go.
     - Reconstitution d'un jeu de test à partir de `lichess_db_broadcast_2026-11.pgn` (parties OTB filtrées par pendules `[%clk]` ≥ 60 min et tranches de 200 Elo) et `toby_test_2026-11-30.pgn` (parties en ligne Rapid/Blitz), avec `seed=42` pour le tirage de 10 positions par partie (demi-coups 20–99).
     - Juge Stockfish 19 configuré à `--sf-nodes 250000` (ou `2000000` pour le budget complet) sur l'échantillon pilote stratifié.

2. **Setting up the environment**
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

3. **Reproducing the results**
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

| Result (table/figure of the study) | Original (source exacte) | Reproduced (Toby 2.0 Standard, demi-coups 20–99) | Comment |
|---|---|---|---|
| Classical OTB Top-1 (`Toby 2` vs `Maia-3`) | **65.8%** vs **58.7%** (*Toby 2.0 Accurate, tous coups, `img/toby2_top1_ll.png`*) | **63.5% [60.5; 66.6]** vs **50.6%** (93 parties / 930 pos) | *À commenter (mode Standard vs Accurate + demi-coups 20–99)* |
| Classical OTB Log-likelihood (`Toby 2` vs `Maia-3`) | **-0.97** vs **-1.20** (*Toby 2.0 Accurate, `img/toby2_top1_ll.png`*) | **-1.162** vs **-1.438** | *À commenter* |
| Classical Blunders `2600+` | **0.6%** (Toby 2 Acc) vs **0.6%** (Real) vs **7.1%** (Maia-3) (*`img/toby2_blunders_2600.png`*) | **0.0%** (Toby 2 Std) vs **0.0%** (Real) vs **5.5%** (Maia-3) | *À commenter* |
| Classical Blunders `<2600` | **1.7%** (Toby 2 Acc) / **1.9%** (Toby 2 Std) vs **2.1%** (Real) (*`toby.tribychess.org.html`*) | **7.5%** (Toby 2 Std) vs **6.3%** (Real) vs **15.3%** (Maia-3) | *À commenter (demi-coups 20–99 excluent les ouvertures faciles 1–19)* |
| Classical WDL Calibration *(réf. Toby 1.0 `METHOD.md`)* | Log-loss **0.7157–0.7884**, Gap **7.4 pts** (*Toby 1.0 `METHOD.md` §5.3*) | Log-loss **0.6140**, Mean ES Gap **3.09 pts** | *À commenter* |
| Online Rapid/Blitz Top-1 *(réf. Toby 1.0 `METHOD.md`)* | Gain quasi nul en ligne (*Toby 1.0 `METHOD.md` §5.1*) | **53.4% [49.9; 57.2]** vs **56.7%** (55 parties / 547 pos) | *À commenter* |
| Online Rapid/Blitz Blunders & WDL *(réf. Toby 1.0 `METHOD.md`)* | Blunders **4.1–5.8%**, Log-loss **0.818–0.839** (*Toby 1.0 `METHOD.md` §5.2–5.4*) | Blunders **8.8%** vs **10.6%** (Real) vs **11.7%** (Maia-3) ; Log-loss **0.7313**, Gap **8.34 pts** | *À commenter* |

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

- *À compléter avec vos propres mots (bilan reproductibilité, limites, prochaines étapes comme l'exécution du mode Accurate sur GPU ≥ 8 Go).*

## AI usage statement

*Steps 1 and 2 are AI-free. From Step 3 on, declare each usage.*

| Tool and model | Used for | What you checked |
|---|---|---|
| Gemini (discussion `gemini.md` & `test_cuda_gpu.txt`) | Compréhension technique de l'architecture v1/v2 et dépannage CUDA/OpenCL/ONNX | Sorties `nvidia-smi`, logs UCI de `toby`, compilation `lc0` |
| Antigravity (Gemini 4 Hydrogen Medium) | Scripts Python de filtrage OTB (`filter_broadcast_pgn.py`), évaluation UCI/bootstrap (`evaluate_toby.py`), graphiques (`plot_results.py`), `Dockerfile`, squelette `toby_variability.uvl` et `README.md` | Exécution du diagnostic `check_engines.py`, test fumée sur 5 parties, vérification des résultats et graphiques générés |
