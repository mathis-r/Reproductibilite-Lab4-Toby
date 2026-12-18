#!/usr/bin/env python3
"""Evaluate Toby 2.0 (UCI) vs Maia-3 79M on JSONL chess positions with Stockfish 19 judge and game-level bootstrap."""

import argparse
import json
import math
import random
import re
import subprocess
import time
from collections import defaultdict
from pathlib import Path

import chess
import chess.engine
import numpy as np
import torch
from maia3.uci import Maia3UCIEngine, get_legal_moves_mask, parse_args as maia_parse_args

ROOT = Path(__file__).resolve().parent.parent
TOBY_DIR = ROOT / "Toby-linux-full-2.0-2026-11-22" / "Toby"
TOBY_BIN = TOBY_DIR / "toby"
STOCKFISH_BIN = TOBY_DIR / "stockfish" / "stockfish"

MOVE_RE = re.compile(r"^info string toby move (\S+) san \S+ prob ([0-9.eE+-]+)")
POS_WDL_RE = re.compile(r"^info string toby position wdl (\d+) (\d+) (\d+) es ([0-9.eE+-]+)")

RATING_BANDS = [
    "600-800", "800-1000", "1000-1200", "1200-1400", "1400-1600",
    "1600-1800", "1800-2000", "2000-2200", "2200-2400", "2400-2600", "2600+",
]


def get_elo_band(elo: int) -> str:
    if elo >= 2600:
        return "2600+"
    low = max(600, (elo // 200) * 200)
    return f"{low}-{low + 200}"


class TobyUCIWrapper:
    """Persistent UCI driver for Toby 2.0."""

    def __init__(self, product: str = "Standard", network_device: str = "CPU", deepening: bool = False):
        self.proc = subprocess.Popen(
            [str(TOBY_BIN)],
            cwd=str(TOBY_DIR),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        self._send("uci")
        self._wait_for("uciok")
        self._send(f"setoption name Toby 2 Product value {product}")
        self._send(f"setoption name Network Device value {network_device}")
        self._send("setoption name Display value Full")
        self._send("setoption name MultiPV value 500")
        self._send(f"setoption name Deepening value {'true' if deepening else 'false'}")
        self._send("isready")
        self._wait_for("readyok")
        self.last_opts = None

    def _send(self, cmd: str):
        self.proc.stdin.write(cmd + "\n")
        self.proc.stdin.flush()

    def _wait_for(self, prefix: str):
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError("Toby process terminated unexpectedly")
            if line.strip().startswith(prefix):
                return line.strip()

    def evaluate(self, history_uci: list[str], white_elo: int, black_elo: int, rating_source: str, time_control: str) -> dict:
        opts = (white_elo, black_elo, rating_source, time_control)
        if opts != self.last_opts:
            self._send(f"setoption name White Rating value {max(0, min(3600, white_elo))}")
            self._send(f"setoption name Black Rating value {max(0, min(3600, black_elo))}")
            self._send(f"setoption name Rating Source value {rating_source}")
            self._send(f"setoption name Time Control value {time_control}")
            self.last_opts = opts

        moves_str = " moves " + " ".join(history_uci) if history_uci else ""
        self._send(f"position startpos{moves_str}")
        self._send("go infinite")

        probs = {}
        pos_wdl = (333, 334, 333)
        pos_es = 0.5
        in_final = False

        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError("Toby process terminated during search")
            s = line.strip()
            if s.startswith("info string toby begin stage 3 final 1"):
                in_final = True
                probs.clear()
            elif in_final:
                m_move = MOVE_RE.match(s)
                if m_move:
                    probs[m_move.group(1)] = float(m_move.group(2))
                    continue
                m_wdl = POS_WDL_RE.match(s)
                if m_wdl:
                    pos_wdl = (int(m_wdl.group(1)), int(m_wdl.group(2)), int(m_wdl.group(3)))
                    pos_es = float(m_wdl.group(4))
                    continue
                if s.startswith("info string toby end stage 3 final 1"):
                    break

        self._send("stop")
        self._wait_for("bestmove")
        return {"probs": probs, "wdl": pos_wdl, "es": pos_es}

    def close(self):
        try:
            self._send("quit")
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


class Maia3Evaluator:
    """In-process Maia-3 79M evaluator returning full legal-move softmax probabilities."""

    def __init__(self, device: str = "cpu"):
        cfg = maia_parse_args(["--model", "79m", "--device", device, "--use_uci_history"])
        self.eng = Maia3UCIEngine(cfg)
        self.eng.ensure_model_loaded()

    @torch.no_grad()
    def evaluate(self, history_uci: list[str], self_elo: int, oppo_elo: int) -> dict[str, float]:
        moves_str = " moves " + " ".join(history_uci) if history_uci else ""
        self.eng.cmd_position(f"position startpos{moves_str}")
        legal_mask = get_legal_moves_mask(self.eng.board, self.eng.all_moves_dict)
        tokens = self.eng._tokens_from_history(self.eng.history).unsqueeze(0).to(self.eng.cfg.device)
        s_elo = torch.tensor([max(600, min(3000, self_elo))], dtype=torch.long, device=self.eng.cfg.device)
        o_elo = torch.tensor([max(600, min(3000, oppo_elo))], dtype=torch.long, device=self.eng.cfg.device)

        logits_move, _, _ = self.eng.model(tokens, s_elo, o_elo)
        logits = logits_move[0].float().masked_fill(~legal_mask.to(self.eng.cfg.device), float("-inf"))
        probs_t = torch.softmax(logits, dim=-1).cpu()

        legal_idxs = torch.nonzero(legal_mask, as_tuple=False).squeeze(-1).tolist()
        if isinstance(legal_idxs, int):
            legal_idxs = [legal_idxs]
        return {self.eng._move_from_index(i).uci(): float(probs_t[i].item()) for i in legal_idxs}


def sf_expected_score_after_move(sf: chess.engine.SimpleEngine, board: chess.Board, move_uci: str, nodes: int) -> float:
    """Return expected score (0..1) for board.turn after playing move_uci."""
    b2 = board.copy(stack=False)
    b2.push_uci(move_uci)
    if b2.is_game_over():
        res = b2.result(claim_draw=True)
        if res == "1-0":
            return 1.0 if board.turn == chess.WHITE else 0.0
        if res == "0-1":
            return 0.0 if board.turn == chess.WHITE else 1.0
        return 0.5
    info = sf.analyse(b2, chess.engine.Limit(nodes=nodes))
    wdl = info["score"].pov(board.turn).wdl()
    return wdl.expectation()


def sample_move(probs: dict[str, float], legal_moves: list[str], rng: random.Random) -> str:
    if not probs:
        return rng.choice(legal_moves)
    moves = [m for m in probs if m in legal_moves]
    if not moves:
        return rng.choice(legal_moves)
    weights = [max(0.0, probs[m]) for m in moves]
    if sum(weights) <= 0:
        return rng.choice(legal_moves)
    return rng.choices(moves, weights=weights, k=1)[0]


def load_stratified_positions(jsonl_path: Path, per_band_games: int, max_games: int, seed: int) -> list[dict]:
    by_game = defaultdict(list)
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            gid = rec.get("game_id") or f"{rec.get('site','')}_{rec.get('date','')}_{rec.get('white_elo')}_{rec.get('black_elo')}"
            rec["game_id"] = gid
            by_game[gid].append(rec)

    rng = random.Random(seed)
    game_ids = list(by_game.keys())
    rng.shuffle(game_ids)

    selected_games = []
    band_counts = defaultdict(int)
    for gid in game_ids:
        recs = by_game[gid]
        avg_elo = (recs[0]["white_elo"] + recs[0]["black_elo"]) // 2
        band = get_elo_band(avg_elo)
        if per_band_games > 0 and band_counts[band] >= per_band_games:
            continue
        selected_games.append(gid)
        band_counts[band] += 1
        if max_games > 0 and len(selected_games) >= max_games:
            break

    positions = []
    for gid in selected_games:
        positions.extend(by_game[gid])
    return positions


def bootstrap_ci(game_records: dict[str, list[dict]], metric_fn, n_boot: int = 1000, seed: int = 42) -> tuple[float, float, float]:
    gids = list(game_records.keys())
    if not gids:
        return float("nan"), float("nan"), float("nan")
    all_recs = [r for g in gids for r in game_records[g]]
    point = metric_fn(all_recs)

    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        sample_gids = rng.choices(gids, k=len(gids))
        sample_recs = [r for g in sample_gids for r in game_records[g]]
        v = metric_fn(sample_recs)
        if not math.isnan(v):
            vals.append(v)
    if not vals:
        return point, float("nan"), float("nan")
    vals.sort()
    lo = vals[int(0.025 * len(vals))]
    hi = vals[min(len(vals) - 1, int(0.975 * len(vals)))]
    return point, lo, hi


def compute_summary(records: list[dict], n_boot: int = 1000) -> dict:
    groups = defaultdict(lambda: defaultdict(list))
    for r in records:
        band = get_elo_band(r["player_elo"])
        groups[band][r["game_id"]].append(r)
        if r["player_elo"] < 2600:
            groups["<2600"][r["game_id"]].append(r)
        groups["All"][r["game_id"]].append(r)

    def m_acc(key):
        return lambda rs: 100.0 * sum(r[key] for r in rs) / len(rs)

    def m_ll(key):
        return lambda rs: sum(r[key] for r in rs) / len(rs)

    def m_blunder(key):
        return lambda rs: 100.0 * sum(1 for r in rs if r[key] > 20.0) / len(rs)

    def m_mistake(key):
        return lambda rs: 100.0 * sum(1 for r in rs if 10.0 < r[key] <= 20.0) / len(rs)

    def m_aesl(key):
        return lambda rs: sum(r[key] for r in rs) / len(rs)

    summary = {}
    order = [b for b in RATING_BANDS if b in groups] + [k for k in ("<2600", "2600+", "All") if k in groups]
    for grp in order:
        gmap = groups[grp]
        n_pos = sum(len(v) for v in gmap.values())
        summary[grp] = {
            "n_games": len(gmap),
            "n_positions": n_pos,
            "toby_top1": bootstrap_ci(gmap, m_acc("toby_top1"), n_boot),
            "maia_top1": bootstrap_ci(gmap, m_acc("maia_top1"), n_boot),
            "toby_ll": bootstrap_ci(gmap, m_ll("toby_ll"), n_boot),
            "maia_ll": bootstrap_ci(gmap, m_ll("maia_ll"), n_boot),
            "real_blunder": bootstrap_ci(gmap, m_blunder("played_loss"), n_boot),
            "toby_blunder": bootstrap_ci(gmap, m_blunder("toby_loss"), n_boot),
            "maia_blunder": bootstrap_ci(gmap, m_blunder("maia_loss"), n_boot),
            "real_aesl": bootstrap_ci(gmap, m_aesl("played_loss"), n_boot),
            "toby_aesl": bootstrap_ci(gmap, m_aesl("toby_loss"), n_boot),
            "maia_aesl": bootstrap_ci(gmap, m_aesl("maia_loss"), n_boot),
        }

    # WDL calibration on All
    wdl_losses = []
    es_pairs = []
    for r in records:
        res = r["result"]
        if res not in ("1-0", "0-1", "1/2-1/2"):
            continue
        actual = 1.0 if ((res == "1-0" and r["turn"] == "white") or (res == "0-1" and r["turn"] == "black")) else (0.5 if res == "1/2-1/2" else 0.0)
        w, d, l = [max(1e-4, x / 1000.0) for x in r["toby_wdl"]]
        s = w + d + l
        w, d, l = w / s, d / s, l / s
        p_out = w if actual == 1.0 else (d if actual == 0.5 else l)
        wdl_losses.append(-math.log(p_out))
        es_pairs.append((r["toby_es"], actual))

    decile_gap = float("nan")
    if len(es_pairs) >= 10:
        es_pairs.sort(key=lambda x: x[0])
        chunks = np.array_split(es_pairs, 10)
        decile_gap = float(np.mean([abs(np.mean(c[:, 0]) - np.mean(c[:, 1])) * 100.0 for c in chunks]))

    summary["_wdl_calibration"] = {
        "n_positions": len(wdl_losses),
        "log_loss": float(np.mean(wdl_losses)) if wdl_losses else float("nan"),
        "mean_es_gap_pts": decile_gap,
    }
    return summary


def format_markdown(summary: dict, title: str) -> str:
    lines = [f"# {title}\n", "| Band | Games | Pos | Toby Top-1 [95% CI] | Maia-3 Top-1 | Toby LL | Maia-3 LL | Real Blunder | Toby Blunder | Maia Blunder |",
             "|---|---:|---:|---|---|---|---|---|---|---|"]
    for grp, d in summary.items():
        if grp.startswith("_"):
            continue
        fmt = lambda t, p=1: f"{t[0]:.{p}f} [{t[1]:.{p}f}; {t[2]:.{p}f}]"
        lines.append(
            f"| {grp} | {d['n_games']} | {d['n_positions']} | {fmt(d['toby_top1'])}% | {d['maia_top1'][0]:.1f}% | "
            f"{d['toby_ll'][0]:.3f} | {d['maia_ll'][0]:.3f} | {d['real_blunder'][0]:.1f}% | "
            f"{d['toby_blunder'][0]:.1f}% | {d['maia_blunder'][0]:.1f}% |"
        )
    wdl = summary.get("_wdl_calibration", {})
    lines.append(f"\n**WDL Calibration (All):** n={wdl.get('n_positions', 0)}, Log-loss={wdl.get('log_loss', float('nan')):.4f}, Mean ES Gap={wdl.get('mean_es_gap_pts', float('nan')):.2f} pts\n")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Evaluate Toby 2.0 Standard vs Maia-3 79M with Stockfish 19 judge.")
    parser.add_argument("--jsonl", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--rating-source", type=str, default="FIDE", choices=["FIDE", "Lichess Rapid", "Lichess Blitz"])
    parser.add_argument("--per-band-games", type=int, default=15, help="0 for all games")
    parser.add_argument("--max-games", type=int, default=0, help="0 for no global cap")
    parser.add_argument("--sf-nodes", type=int, default=2_000_000)
    parser.add_argument("--product", type=str, default="Standard", choices=["Standard", "Accurate"])
    parser.add_argument("--network-device", type=str, default="CPU", choices=["Auto", "CPU", "GPU"])
    parser.add_argument("--maia-device", type=str, default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--n-boot", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    per_pos_path = args.out_dir / "per_position.jsonl"

    positions = load_stratified_positions(args.jsonl, args.per_band_games, args.max_games, args.seed)
    done_keys = set()
    existing_records = []
    if per_pos_path.exists():
        with open(per_pos_path, "r", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                existing_records.append(r)
                done_keys.add((r["game_id"], r["ply"]))

    todo = [p for p in positions if (p["game_id"], p["ply"]) not in done_keys]
    print(f"[INFO] Loaded {len(positions)} positions ({len(existing_records)} already done, {len(todo)} remaining).")

    if todo:
        rng = random.Random(args.seed)
        toby = TobyUCIWrapper(product=args.product, network_device=args.network_device, deepening=False)
        maia = Maia3Evaluator(device=args.maia_device)
        sf = chess.engine.SimpleEngine.popen_uci(str(STOCKFISH_BIN))
        sf.configure({"Threads": 4})

        t_start = time.perf_counter()
        try:
            with open(per_pos_path, "a", encoding="utf-8") as fout:
                for i, pos in enumerate(todo, 1):
                    board = chess.Board()
                    for uci in pos["history_uci"]:
                        board.push_uci(uci)
                    legal_moves = [m.uci() for m in board.legal_moves]
                    played = pos["played_move"]
                    tc = pos["time_control"]
                    r_src = args.rating_source if pos.get("source") == "OTB" else f"Lichess {tc}"

                    p_elo = pos["white_elo"] if pos["turn"] == "white" else pos["black_elo"]
                    o_elo = pos["black_elo"] if pos["turn"] == "white" else pos["white_elo"]

                    toby_res = toby.evaluate(pos["history_uci"], pos["white_elo"], pos["black_elo"], r_src, tc)
                    maia_probs = maia.evaluate(pos["history_uci"], p_elo, o_elo)

                    toby_probs = toby_res["probs"]
                    toby_best = max(toby_probs, key=toby_probs.get) if toby_probs else legal_moves[0]
                    maia_best = max(maia_probs, key=maia_probs.get) if maia_probs else legal_moves[0]

                    toby_p_played = max(1e-6, toby_probs.get(played, 1e-6))
                    maia_p_played = max(1e-6, maia_probs.get(played, 1e-6))

                    toby_sample = sample_move(toby_probs, legal_moves, rng)
                    maia_sample = sample_move(maia_probs, legal_moves, rng)

                    # Stockfish 19 judge
                    sf_info = sf.analyse(board, chess.engine.Limit(nodes=args.sf_nodes))
                    es_best = sf_info["score"].pov(board.turn).wdl().expectation()
                    best_sf_move = sf_info["pv"][0].uci() if sf_info.get("pv") else played

                    es_cache = {best_sf_move: es_best}
                    for mv in {played, toby_sample, maia_sample}:
                        if mv not in es_cache:
                            es_cache[mv] = sf_expected_score_after_move(sf, board, mv, args.sf_nodes)

                    rec = {
                        "game_id": pos["game_id"],
                        "ply": pos["ply"],
                        "turn": pos["turn"],
                        "player_elo": p_elo,
                        "time_control": tc,
                        "result": pos["result"],
                        "toby_top1": 1 if toby_best == played else 0,
                        "maia_top1": 1 if maia_best == played else 0,
                        "toby_ll": math.log(toby_p_played),
                        "maia_ll": math.log(maia_p_played),
                        "played_loss": max(0.0, (es_best - es_cache[played]) * 100.0),
                        "toby_loss": max(0.0, (es_best - es_cache[toby_sample]) * 100.0),
                        "maia_loss": max(0.0, (es_best - es_cache[maia_sample]) * 100.0),
                        "toby_wdl": list(toby_res["wdl"]),
                        "toby_es": toby_res["es"],
                    }
                    fout.write(json.dumps(rec) + "\n")
                    fout.flush()
                    existing_records.append(rec)

                    if i % 10 == 0 or i == len(todo):
                        elapsed = time.perf_counter() - t_start
                        rate = elapsed / i
                        eta = rate * (len(todo) - i)
                        print(f"  [{i}/{len(todo)}] {rate:.2f}s/pos | ETA {eta/60:.1f} min")
        finally:
            toby.close()
            sf.quit()

    summary = compute_summary(existing_records, n_boot=args.n_boot)
    with open(args.out_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    md = format_markdown(summary, f"Evaluation Summary ({args.jsonl.name})")
    (args.out_dir / "summary.md").write_text(md, encoding="utf-8")
    print("\n" + md)


if __name__ == "__main__":
    main()
