# Walkthrough — Reproduction et protocole de réplication de Toby 2.0

## Changements et livrables réalisés

- **Diagnostic moteur & GPU :** [scripts/check_engines.py](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/scripts/check_engines.py)
  - Test de **Toby 2.0 Accurate** (Option B : `cuda12-libs` dans `LD_LIBRARY_PATH` + `Network Device = CPU`) sur MX350 (2 Go VRAM) : le probe GPU/lc0 dépasse le timeout de 12 s et bascule sur **Toby 2.0 Standard** (`info string Toby 2 Accurate is not available here`).
  - Validation de **Toby 2.0 Standard** (CPU + Stockfish 19), **Maia-3 79M** (CPU, `--use_uci_history`, PyTorch 2.12 ne supportant plus `sm_61`), et **Stockfish 19**.
- **Préparation des données :** [scripts/filter_broadcast_pgn.py](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/scripts/filter_broadcast_pgn.py)
  - Filtrage de `lichess_db_broadcast_2026-11.pgn` (36 537 parties) par pendules (`[%clk]` ≥ 60 min) et tranches de 200 Elo : **760 parties Classique OTB** → **7 441 positions** extraites dans [data/otb_test_positions.jsonl](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/data/otb_test_positions.jsonl).
  - Extraction de **19 706 positions** en ligne Rapid/Blitz depuis `toby_test_2026-11-30.pgn` vers [data/online_test_positions.jsonl](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/data/online_test_positions.jsonl).
- **Évaluation & bootstrap :** [scripts/evaluate_toby.py](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/scripts/evaluate_toby.py) et [scripts/plot_results.py](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/scripts/plot_results.py)
  - Sauvegarde incrémentale, intervalles de confiance à 95 % par bootstrap (1 000 tirages par partie entière), juge Stockfish 19 (250k nœuds), calibration WDL.
- **Reproductibilité & TP4 :** [Dockerfile](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/Dockerfile), [scripts/run_repro.sh](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/scripts/run_repro.sh), [toby_variability.uvl](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/toby_variability.uvl), [README.md](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/README.md) (modèle `tp4-template.md`), [.gitignore](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/.gitignore) et dépôt `git` initialisé.

## Résultats validés

| Jeu pilote | Modèle | Top-1 [IC 95%] | Log-Likelihood | Blunders | WDL Log-loss / Gap |
|---|---|---|---:|---|---|
| **OTB Classique** (93 parties, 930 pos) | **Toby 2.0 Standard** | **63,5 %** [60,5 ; 66,6] | **-1,162** | **0,0 %** (`2600+`), **7,5 %** (`<2600`) | `0,6140` / `3,09 pts` |
| **OTB Classique** (93 parties, 930 pos) | Maia-3 79M | 50,6 % | -1,438 | 5,5 % (`2600+`), 15,3 % (`<2600`) | — |
| **OTB Classique** (joueurs réels) | Humains | — | — | 0,0 % (`2600+`), 6,3 % (`<2600`) | — |
| **Online Rapid/Blitz** (44 parties, 437 pos) | **Toby 2.0 Standard** | **55,4 %** [51,6 ; 58,8] | **-1,492** | **9,4 %** | `0,7645` / `9,05 pts` |
| **Online Rapid/Blitz** (44 parties, 437 pos) | Maia-3 79M | 58,4 % | -1,291 | 11,7 % | — |

- **Docker :** `docker build -t reproducible-project .` validé avec succès (exit code 0).

![OTB Accuracy and Log-Likelihood](/home/mathis/.gemini/antigravity-cli/brain/6b0ab036-97f4-4f23-93f2-fa9ef9a17cc1/otb_accuracy_ll.png)
![OTB Blunders](/home/mathis/.gemini/antigravity-cli/brain/6b0ab036-97f4-4f23-93f2-fa9ef9a17cc1/otb_blunders.png)
![Online Accuracy and Log-Likelihood](/home/mathis/.gemini/antigravity-cli/brain/6b0ab036-97f4-4f23-93f2-fa9ef9a17cc1/online_accuracy_ll.png)
![Online Blunders](/home/mathis/.gemini/antigravity-cli/brain/6b0ab036-97f4-4f23-93f2-fa9ef9a17cc1/online_blunders.png)

## Ce qu'il vous reste à faire avant le rendu (18 déc.)

1. **Rédiger avec vos propres mots** dans [README.md](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/README.md) les sections *Introduction*, *What the study is about* (Étapes 1–2), les commentaires/interprétations des résultats, *Is the original study reproducible?* et *Conclusion*.
2. **Importer [toby_variability.uvl](file:///home/mathis/Téléchargements/Reproductibilite-Lab4-Toby/toby_variability.uvl) dans UVL Studio** pour exporter le diagramme et relever le nombre de configurations valides.
3. **Commit & push** sur votre dépôt Git de rendu (`git add ... && git commit`).
