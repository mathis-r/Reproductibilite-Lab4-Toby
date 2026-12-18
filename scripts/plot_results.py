#!/usr/bin/env python3
"""Generate comparison plots (Top-1, Log-likelihood, Blunders) against Toby 2.0 paper/site benchmarks."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt


def plot_elo_curves(summary: dict, out_dir: Path, prefix: str):
    bands = [k for k in summary if not k.startswith("_") and k not in ("<2600", "2600+", "All")]
    if not bands:
        return

    toby_top1 = [summary[b]["toby_top1"][0] for b in bands]
    toby_top1_lo = [summary[b]["toby_top1"][0] - summary[b]["toby_top1"][1] for b in bands]
    toby_top1_hi = [summary[b]["toby_top1"][2] - summary[b]["toby_top1"][0] for b in bands]
    maia_top1 = [summary[b]["maia_top1"][0] for b in bands]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

    x = range(len(bands))
    ax1.errorbar(x, toby_top1, yerr=[toby_top1_lo, toby_top1_hi], marker="o", capsize=4, label="Toby 2.0 Standard (Repro)")
    ax1.plot(x, maia_top1, marker="s", linestyle="--", label="Maia-3 79M (Repro)")
    ax1.axhline(65.8, color="tab:blue", linestyle=":", alpha=0.6, label="Toby 2.0 Accurate (Site: 65.8%)")
    ax1.axhline(58.7, color="tab:orange", linestyle=":", alpha=0.6, label="Maia-3 (Site: 58.7%)")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(bands, rotation=45, ha="right")
    ax1.set_ylabel("Top-1 Accuracy (%)")
    ax1.set_title(f"{prefix}: Top-1 Move Accuracy by Elo Band")
    ax1.grid(alpha=0.3)
    ax1.legend(fontsize=8)

    toby_ll = [summary[b]["toby_ll"][0] for b in bands]
    toby_ll_lo = [summary[b]["toby_ll"][0] - summary[b]["toby_ll"][1] for b in bands]
    toby_ll_hi = [summary[b]["toby_ll"][2] - summary[b]["toby_ll"][0] for b in bands]
    maia_ll = [summary[b]["maia_ll"][0] for b in bands]

    ax2.errorbar(x, toby_ll, yerr=[toby_ll_lo, toby_ll_hi], marker="o", capsize=4, label="Toby 2.0 Standard (Repro)")
    ax2.plot(x, maia_ll, marker="s", linestyle="--", label="Maia-3 79M (Repro)")
    ax2.axhline(-0.97, color="tab:blue", linestyle=":", alpha=0.6, label="Toby 2.0 Accurate (Site: -0.97)")
    ax2.axhline(-1.20, color="tab:orange", linestyle=":", alpha=0.6, label="Maia-3 (Site: -1.20)")
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(bands, rotation=45, ha="right")
    ax2.set_ylabel("Mean Log-Likelihood")
    ax2.set_title(f"{prefix}: Log-Likelihood by Elo Band")
    ax2.grid(alpha=0.3)
    ax2.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(out_dir / f"{prefix.lower()}_accuracy_ll.png", dpi=150)
    plt.close()


def plot_blunders(summary: dict, out_dir: Path, prefix: str):
    groups = [g for g in ("<2600", "2600+", "All") if g in summary]
    if not groups:
        return

    fig, ax = plt.subplots(figsize=(8, 5))
    x = range(len(groups))
    w = 0.25

    real_b = [summary[g]["real_blunder"][0] for g in groups]
    toby_b = [summary[g]["toby_blunder"][0] for g in groups]
    maia_b = [summary[g]["maia_blunder"][0] for g in groups]

    ax.bar([i - w for i in x], real_b, width=w, label="Real Players")
    ax.bar(list(x), toby_b, width=w, label="Toby 2.0 Standard")
    ax.bar([i + w for i in x], maia_b, width=w, label="Maia-3 79M")
    ax.set_xticks(list(x))
    ax.set_xticklabels(groups)
    ax.set_ylabel("Blunder Rate (% moves with >20 pts ES loss)")
    ax.set_title(f"{prefix}: Blunder Realism (Stockfish 19 Judge)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()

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
    plot_elo_curves(summary, args.out_dir, args.prefix)
    plot_blunders(summary, args.out_dir, args.prefix)
    print(f"[OK] Plots saved in {args.out_dir}")


if __name__ == "__main__":
    main()
