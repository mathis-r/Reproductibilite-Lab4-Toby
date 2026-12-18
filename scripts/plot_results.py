#!/usr/bin/env python3
"""Generate comparison plots against Toby 2.0 website benchmarks (img/toby2_top1_ll.png & img/toby2_blunders_2600.png)."""

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

# Exact reference values read from img/toby2_top1_ll.png (Toby 2.0 Accurate, 2,201 OTB games, all moves)
TOBY2_BANDS = [
    ("1400-1700", 1400, 1700, 60.3, -1.18),
    ("1700-2000", 1700, 2000, 61.1, -1.10),
    ("2000-2250", 2000, 2250, 63.6, -1.08),
    ("2250-2400", 2250, 2400, 65.8, -0.96),
    ("2400-2500", 2400, 2500, 66.3, -0.94),
    ("2500-2600", 2500, 2600, 69.2, -0.86),
    ("2600-2700", 2600, 2700, 70.2, -0.85),
    ("2700+", 2700, 9999, 70.1, -0.87),
]


def _boot_ci(by_game: dict, fn, n_boot: int = 1000, seed: int = 42):
    gids = list(by_game.keys())
    if not gids:
        return None
    all_r = [r for g in gids for r in by_game[g]]
    pt = fn(all_r)
    rng = random.Random(seed)
    vals = sorted(fn([r for g in rng.choices(gids, k=len(gids)) for r in by_game[g]]) for _ in range(n_boot))
    return pt, vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))]


def plot_otb_vs_toby2_site(per_pos_path: Path, out_dir: Path, prefix: str = "OTB"):
    mode_label = "Accurate" if "accurate" in prefix.lower() else "Standard"
    records = [json.loads(l) for l in per_pos_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    labels, toby_t1, toby_t1_lo, toby_t1_hi, maia_t1 = [], [], [], [], []
    toby_ll, toby_ll_lo, toby_ll_hi, maia_ll = [], [], [], []
    ref_t1, ref_ll = [], []

    for label, lo, hi, r_t1, r_ll in TOBY2_BANDS:
        by_g = defaultdict(list)
        for r in records:
            if lo <= r["player_elo"] < hi:
                by_g[r["game_id"]].append(r)
        if not by_g:
            continue
        labels.append(label)
        ref_t1.append(r_t1)
        ref_ll.append(r_ll)

        t1 = _boot_ci(by_g, lambda rs: 100.0 * sum(x["toby_top1"] for x in rs) / len(rs))
        mt1 = 100.0 * sum(x["maia_top1"] for g in by_g.values() for x in g) / sum(len(g) for g in by_g.values())
        ll = _boot_ci(by_g, lambda rs: sum(x["toby_ll"] for x in rs) / len(rs))
        mll = sum(x["maia_ll"] for g in by_g.values() for x in g) / sum(len(g) for g in by_g.values())

        toby_t1.append(t1[0]); toby_t1_lo.append(t1[0] - t1[1]); toby_t1_hi.append(t1[2] - t1[0])
        maia_t1.append(mt1)
        toby_ll.append(ll[0]); toby_ll_lo.append(ll[0] - ll[1]); toby_ll_hi.append(ll[2] - ll[0])
        maia_ll.append(mll)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
    x = list(range(len(labels)))

    ax1.errorbar(x, toby_t1, yerr=[toby_t1_lo, toby_t1_hi], marker="o", capsize=4, color="#1f77b4", label=f"Toby 2.0 {mode_label} (Repro, plies 20-99)")
    ax1.plot(x, ref_t1, marker="D", linestyle="--", color="#e377c2", label="Toby 2.0 Accurate (Site toby.tribychess.org, all moves)")
    ax1.plot(x, maia_t1, marker="^", linestyle=":", color="#d4a017", label="Maia-3 79M (Repro)")
    ax1.set_xticks(x); ax1.set_xticklabels(labels, rotation=35, ha="right")
    ax1.set_ylabel("Top-1 Accuracy (%)")
    ax1.set_title(f"{prefix}: Top-1 Accuracy vs Toby 2.0 Website")
    ax1.grid(alpha=0.3); ax1.legend(fontsize=8)

    ax2.errorbar(x, toby_ll, yerr=[toby_ll_lo, toby_ll_hi], marker="o", capsize=4, color="#1f77b4", label=f"Toby 2.0 {mode_label} (Repro, plies 20-99)")
    ax2.plot(x, ref_ll, marker="D", linestyle="--", color="#e377c2", label="Toby 2.0 Accurate (Site toby.tribychess.org, all moves)")
    ax2.plot(x, maia_ll, marker="^", linestyle=":", color="#d4a017", label="Maia-3 79M (Repro)")
    ax2.set_xticks(x); ax2.set_xticklabels(labels, rotation=35, ha="right")
    ax2.set_ylabel("Mean Log-Likelihood")
    ax2.set_title(f"{prefix}: Log-Likelihood vs Toby 2.0 Website")
    ax2.grid(alpha=0.3); ax2.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(out_dir / f"{prefix.lower()}_accuracy_ll.png", dpi=150)
    plt.close()


def plot_elo_curves_generic(summary: dict, out_dir: Path, prefix: str):
    mode_label = "Accurate" if "accurate" in prefix.lower() else "Standard"
    bands = [k for k in summary if not k.startswith("_") and k not in ("<2600", "2600+", "All")]
    if not bands:
        return
    x = list(range(len(bands)))
    toby_t1 = [summary[b]["toby_top1"][0] for b in bands]
    toby_t1_lo = [summary[b]["toby_top1"][0] - summary[b]["toby_top1"][1] for b in bands]
    toby_t1_hi = [summary[b]["toby_top1"][2] - summary[b]["toby_top1"][0] for b in bands]
    maia_t1 = [summary[b]["maia_top1"][0] for b in bands]

    toby_ll = [summary[b]["toby_ll"][0] for b in bands]
    toby_ll_lo = [summary[b]["toby_ll"][0] - summary[b]["toby_ll"][1] for b in bands]
    toby_ll_hi = [summary[b]["toby_ll"][2] - summary[b]["toby_ll"][0] for b in bands]
    maia_ll = [summary[b]["maia_ll"][0] for b in bands]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    ax1.errorbar(x, toby_t1, yerr=[toby_t1_lo, toby_t1_hi], marker="o", capsize=4, label=f"Toby 2.0 {mode_label} (Repro)")
    ax1.plot(x, maia_t1, marker="^", linestyle="--", label="Maia-3 79M (Repro)")
    ax1.set_xticks(x); ax1.set_xticklabels(bands, rotation=45, ha="right")
    ax1.set_ylabel("Top-1 Accuracy (%)")
    ax1.set_title(f"{prefix}: Top-1 Move Accuracy by 200-Elo Band")
    ax1.grid(alpha=0.3); ax1.legend(fontsize=8)

    ax2.errorbar(x, toby_ll, yerr=[toby_ll_lo, toby_ll_hi], marker="o", capsize=4, label=f"Toby 2.0 {mode_label} (Repro)")
    ax2.plot(x, maia_ll, marker="^", linestyle="--", label="Maia-3 79M (Repro)")
    ax2.set_xticks(x); ax2.set_xticklabels(bands, rotation=45, ha="right")
    ax2.set_ylabel("Mean Log-Likelihood")
    ax2.set_title(f"{prefix}: Log-Likelihood by 200-Elo Band")
    ax2.grid(alpha=0.3); ax2.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(out_dir / f"{prefix.lower()}_accuracy_ll.png", dpi=150)
    plt.close()


def plot_blunders(summary: dict, out_dir: Path, prefix: str):
    mode_label = "Accurate" if "accurate" in prefix.lower() else "Standard"
    short_label = "Acc" if mode_label == "Accurate" else "Std"
    if "OTB" in prefix.upper() and "2600+" in summary and "<2600" in summary:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

        # 2600+ vs img/toby2_blunders_2600.png
        cats = ["Real\n(Repro)", "Real\n(Site)", f"Toby 2 {short_label}\n(Repro)", "Toby 2 Acc\n(Site)", "Toby 1 Acc\n(Site)", "Maia-3\n(Repro)", "Maia-3\n(Site)"]
        vals = [summary["2600+"]["real_blunder"][0], 0.6, summary["2600+"]["toby_blunder"][0], 0.6, 1.2, summary["2600+"]["maia_blunder"][0], 7.1]
        cols = ["#b0b8c1", "#d0d5dd", "#1f77b4", "#e377c2", "#7c7ce0", "#d4a017", "#e6be5a"]
        bars1 = ax1.bar(range(len(cats)), vals, color=cols)
        ax1.set_xticks(range(len(cats))); ax1.set_xticklabels(cats, fontsize=8)
        ax1.set_ylabel("Blunder Rate (%)")
        ax1.set_title(f"{prefix} 2600+: Blunders vs Toby 2.0 Site")
        ax1.grid(axis="y", alpha=0.3)
        for b, v in zip(bars1, vals):
            ax1.text(b.get_x() + b.get_width()/2, v + 0.15, f"{v:.1f}%", ha="center", va="bottom", fontsize=8)

        # <2600 vs toby.tribychess.org.html
        cats2 = ["Real\n(Repro)", "Real\n(Site)", f"Toby 2 {short_label}\n(Repro)", "Toby 2 Std\n(Site)", "Toby 2 Acc\n(Site)", "Maia-3\n(Repro)"]
        vals2 = [summary["<2600"]["real_blunder"][0], 2.1, summary["<2600"]["toby_blunder"][0], 1.9, 1.7, summary["<2600"]["maia_blunder"][0]]
        cols2 = ["#b0b8c1", "#d0d5dd", "#1f77b4", "#6baed6", "#e377c2", "#d4a017"]
        bars2 = ax2.bar(range(len(cats2)), vals2, color=cols2)
        ax2.set_xticks(range(len(cats2))); ax2.set_xticklabels(cats2, fontsize=8)
        ax2.set_ylabel("Blunder Rate (%)")
        ax2.set_title(f"{prefix} <2600: Blunders vs Toby 2.0 Site")
        ax2.grid(axis="y", alpha=0.3)
        for b, v in zip(bars2, vals2):
            ax2.text(b.get_x() + b.get_width()/2, v + 0.25, f"{v:.1f}%", ha="center", va="bottom", fontsize=8)

        plt.tight_layout()
        plt.savefig(out_dir / f"{prefix.lower()}_blunders.png", dpi=150)
        plt.close()
        return

    groups = [g for g in ("<2600", "2600+", "All") if g in summary]
    if not groups:
        return
    fig, ax = plt.subplots(figsize=(8, 5))
    x = list(range(len(groups)))
    w = 0.25
    ax.bar([i - w for i in x], [summary[g]["real_blunder"][0] for g in groups], width=w, label="Real Players")
    ax.bar(x, [summary[g]["toby_blunder"][0] for g in groups], width=w, label=f"Toby 2.0 {mode_label}")
    ax.bar([i + w for i in x], [summary[g]["maia_blunder"][0] for g in groups], width=w, label="Maia-3 79M")
    ax.set_xticks(x); ax.set_xticklabels(groups)
    ax.set_ylabel("Blunder Rate (% moves with >20 pts ES loss)")
    ax.set_title(f"{prefix}: Blunder Realism (Stockfish 19 Judge)")
    ax.grid(axis="y", alpha=0.3); ax.legend()
    plt.tight_layout()
    plt.savefig(out_dir / f"{prefix.lower()}_blunders.png", dpi=150)
    plt.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--prefix", type=str, default="OTB")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    per_pos = args.summary.parent / "per_position.jsonl"

    if "OTB" in args.prefix.upper() and per_pos.exists():
        plot_otb_vs_toby2_site(per_pos, args.out_dir, args.prefix)
    else:
        plot_elo_curves_generic(summary, args.out_dir, args.prefix)
    plot_blunders(summary, args.out_dir, args.prefix)
    print(f"[OK] Plots saved in {args.out_dir}")


if __name__ == "__main__":
    main()
