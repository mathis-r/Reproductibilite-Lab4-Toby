1. Cloner le dépôt et installer les dépendances


```bash
    git clone https://github.com/mathis-r/Reproductibilite-Lab4-Toby.git
    cd Reproductibilite-Lab4-Toby
    # Dépendances Python + Maia-3
    pip install python-chess torch numpy matplotlib
    git clone https://github.com/CSSLab/maia3.git
    pip install --no-deps -e ./maia3
```

(Le poids Maia3-79M se téléchargera automatiquement depuis HuggingFace au premier lancement.)

2. Télécharger Toby 2.0 Linux (version NVIDIA)

  Télécharger Linux, NVIDIA (Toby-linux-full-2.0-2026-11-22) depuis https://toby.tribychess.org et le décompresser à la racine du dépôt pour obtenir :
  Toby-linux-full-2.0-2026-11-22/Toby/toby

  (Si système est sous CUDA 13 et non CUDA 12, lc0 aura besoin de libcublas.so.12 / libcudart.so.12 dans LD_LIBRARY_PATH, par ex. via pip install nvidia-cublas-cu12
  nvidia-cuda-runtime-cu12.)

3. Activer Accurate dans le script

Dans scripts/evaluate_toby.py:56-57, remplacer :

```python
    self._send("setoption name Toby 2 Product value Standard")
    self._send("setoption name Network Device value CPU")
```
par :
```python
    self._send("setoption name Toby 2 Product value Accurate")
    self._send("setoption name Network Device value Auto")
```
  (Optionnel : ligne 358, passer Maia3Evaluator(device="cuda") si GPU est compatible avec sa version de PyTorch.)

  4. Vérifier que Accurate s'active bien (avant de lancer le batch)
```bash
    python3 scripts/check_engines.py
```
  Il doit voir "actual_product": "Toby 2 Accurate" dans le bloc 1 (et non "Toby 2 Standard").

  5. Lancer l'évaluation dans un nouveau dossier de sortie

  (Ne pas réutiliser results/pilot_otb qui contient déjà vos résultats Standard, car le script reprend là où per_position.jsonl s'est arrêté.)
```bash
    # OTB Classique (échantillon pilote identique : 93 parties / 930 pos)
    python3 scripts/evaluate_toby.py \
      --jsonl data/otb_test_positions.jsonl \
      --out-dir results/accurate_otb \
      --rating-source FIDE \
      --per-band-games 10 \
      --sf-nodes 250000
```
```bash
    # Graphiques
    python3 scripts/plot_results.py \
      --summary results/accurate_otb/summary.json \
      --out-dir results/plots_accurate \
      --prefix OTB_Accurate
```
