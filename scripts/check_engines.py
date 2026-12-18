#!/usr/bin/env python3
"""Diagnostic script for Toby 2.0 (Accurate vs Standard), Maia-3 79M, and Stockfish 19."""

import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOBY_DIR = ROOT / "Toby-linux-full-2.0-2026-11-22" / "Toby"
TOBY_BIN = TOBY_DIR / "toby"
STOCKFISH_BIN = TOBY_DIR / "stockfish" / "stockfish"
CUDA12_ROOT = ROOT / "cuda12-libs" / "nvidia"


def get_cuda12_ld_path() -> str:
    lib_dirs = [str(p) for p in sorted(CUDA12_ROOT.glob("*/lib")) if p.is_dir()]
    existing = os.environ.get("LD_LIBRARY_PATH", "")
    parts = lib_dirs + ([existing] if existing else [])
    return ":".join(parts)


def run_toby_probe(product: str, network_device: str, use_cuda12_env: bool) -> dict:
    env = os.environ.copy()
    if use_cuda12_env:
        env["LD_LIBRARY_PATH"] = get_cuda12_ld_path()

    cmds = [
        "uci",
        f"setoption name Toby 2 Product value {product}",
        f"setoption name Network Device value {network_device}",
        "setoption name Display value Full",
        "setoption name White Rating value 2200",
        "setoption name Black Rating value 2200",
        "setoption name Rating Source value FIDE",
        "setoption name Time Control value Classical",
        "setoption name Deepening value false",
        "isready",
        "position startpos moves e2e4 c7c5",
        "go infinite",
    ]

    t0 = time.perf_counter()
    proc = subprocess.Popen(
        [str(TOBY_BIN)],
        cwd=str(TOBY_DIR),
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    path_info = None
    moves = []
    pos_wdl = None
    accurate_unavailable = None
    ready_time = None
    lines_seen = []

    try:
        for cmd in cmds[:10]:
            proc.stdin.write(cmd + "\n")
        proc.stdin.flush()

        # Wait for readyok
        while True:
            line = proc.stdout.readline()
            if not line:
                break
            line = line.strip()
            lines_seen.append(line)
            if line == "readyok":
                ready_time = time.perf_counter() - t0
                break

        # Send position and go infinite
        t_search = time.perf_counter()
        for cmd in cmds[10:]:
            proc.stdin.write(cmd + "\n")
        proc.stdin.flush()

        while True:
            line = proc.stdout.readline()
            if not line:
                break
            line = line.strip()
            lines_seen.append(line)
            if line.startswith("info string toby path "):
                try:
                    path_info = json.loads(line[len("info string toby path "):])
                except json.JSONDecodeError:
                    pass
            elif "accurate_unavailable" in line or "not available here" in line:
                accurate_unavailable = line
            elif line.startswith("info string toby move ") and "wdl - - -" not in line:
                moves.append(line)
            elif line.startswith("info string toby position wdl "):
                pos_wdl = line
            elif line.startswith("info string toby end stage 3 final 1"):
                break
            if time.perf_counter() - t_search > 90:
                lines_seen.append("[TIMEOUT 90s]")
                break

        search_time = time.perf_counter() - t_search
        proc.stdin.write("stop\nquit\n")
        proc.stdin.flush()
    finally:
        proc.wait(timeout=10)

    return {
        "requested_product": product,
        "network_device": network_device,
        "cuda12_env": use_cuda12_env,
        "ready_time_s": round(ready_time, 2) if ready_time else None,
        "search_time_s": round(search_time, 2),
        "actual_product": path_info.get("product") if path_info else None,
        "accurate_unavailable": accurate_unavailable or (path_info.get("accurate_unavailable") if path_info else None),
        "path_info": path_info,
        "n_final_moves": len(moves),
        "pos_wdl": pos_wdl,
    }


def check_maia3() -> dict:
    from maia3.uci import Maia3UCIEngine, parse_args

    t0 = time.perf_counter()
    cfg = parse_args(["--model", "79m", "--device", "cpu", "--use_uci_history"])
    eng = Maia3UCIEngine(cfg)
    eng.ensure_model_loaded()
    load_t = time.perf_counter() - t0

    eng.cmd_position("position startpos moves e2e4 c7c5")
    eng.self_elo = 2200
    eng.oppo_elo = 2200

    t1 = time.perf_counter()
    _, top_moves = eng.score_moves()
    infer_t = time.perf_counter() - t1

    return {
        "device": cfg.device,
        "load_time_s": round(load_t, 2),
        "infer_time_s": round(infer_t, 3),
        "top_move": top_moves[0]["move"].uci() if top_moves else None,
        "top_prob": round(top_moves[0]["policy"], 4) if top_moves else None,
    }


def check_stockfish() -> dict:
    import chess
    import chess.engine

    t0 = time.perf_counter()
    with chess.engine.SimpleEngine.popen_uci(str(STOCKFISH_BIN)) as sf:
        board = chess.Board("rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2")
        info = sf.analyse(board, chess.engine.Limit(nodes=100_000))
        elapsed = time.perf_counter() - t0
        wdl = info["score"].pov(board.turn).wdl()
        return {
            "name": sf.id.get("name"),
            "elapsed_100k_s": round(elapsed, 3),
            "wdl": (wdl.wins, wdl.draws, wdl.losses),
        }


if __name__ == "__main__":
    print("=== 1. Test Toby 2.0 Accurate (Option B: cuda12-libs + Network Device=CPU) ===")
    res_acc = run_toby_probe("Accurate", "CPU", use_cuda12_env=True)
    print(json.dumps(res_acc, indent=2, ensure_ascii=False))

    print("\n=== 2. Test Toby 2.0 Standard (Option A) ===")
    res_std = run_toby_probe("Standard", "CPU", use_cuda12_env=False)
    print(json.dumps(res_std, indent=2, ensure_ascii=False))

    print("\n=== 3. Test Maia-3 79M ===")
    print(json.dumps(check_maia3(), indent=2, ensure_ascii=False))

    print("\n=== 4. Test Stockfish 19 ===")
    print(json.dumps(check_stockfish(), indent=2, ensure_ascii=False))
