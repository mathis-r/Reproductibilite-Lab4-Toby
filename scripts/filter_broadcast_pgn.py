#!/usr/bin/env python3
"""Filter Lichess Broadcast PGN (OTB) by clock/time control and 200-Elo bands, and extract positions."""

import argparse
import json
import random
import re
from collections import defaultdict
from pathlib import Path

RATING_BANDS = [
    (600, 800),
    (800, 1000),
    (1000, 1200),
    (1200, 1400),
    (1400, 1600),
    (1600, 1800),
    (1800, 2000),
    (2000, 2200),
    (2200, 2400),
    (2400, 2600),
    (2600, 4000),
]

TAG_RE = re.compile(r'^\[(\w+)\s+"(.*)"\]$')
CLK_RE = re.compile(r'\[%clk\s+(\d+):(\d+):(\d+)\]')


def get_band(elo: int) -> str | None:
    for low, high in RATING_BANDS:
        if low <= elo < high:
            return f"{low}-{high}" if high < 4000 else "2600+"
    return None


def parse_first_clock_seconds(moves_text: str) -> int | None:
    """Return the first [%clk H:MM:SS] value in seconds, if present."""
    m = CLK_RE.search(moves_text)
    if not m:
        return None
    h, m_, s = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return h * 3600 + m_ * 60 + s


def parse_base_seconds_from_header(tc_header: str) -> int | None:
    """Parse base time in seconds from TimeControl header (e.g. '5400+30' or '90 minutes + 30 seconds')."""
    if not tc_header or tc_header in ("-", "?"):
        return None
    m = re.match(r"^(\d+)(?:\+\d+)?$", tc_header.strip())
    if m:
        return int(m.group(1))
    m_min = re.search(r"(\d+)\s*min", tc_header.lower())
    if m_min:
        return int(m_min.group(1)) * 60
    return None


def classify_otb_time_control(headers: dict, moves_text: str) -> str | None:
    """Classify OTB game as Classical (>= 60 min initial clock) or Rapid/Blitz."""
    first_clk = parse_first_clock_seconds(moves_text)
    if first_clk is not None:
        if first_clk >= 3600:  # >= 60 min on clock (FIDE standard >= 90 min, Rapid <= 30 min)
            return "Classical"
        if first_clk >= 600:
            return "Rapid"
        return "Blitz"

    base_s = parse_base_seconds_from_header(headers.get("TimeControl", ""))
    if base_s is not None:
        if base_s >= 3600:
            return "Classical"
        if base_s >= 600:
            return "Rapid"
        return "Blitz"
    return None


def iter_raw_pgn_games(filepath: Path):
    headers = {}
    moves_lines = []
    in_moves = False

    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if not s:
                if in_moves and headers:
                    yield headers, " ".join(moves_lines)
                    headers = {}
                    moves_lines = []
                    in_moves = False
                continue

            if s.startswith("["):
                if in_moves and headers:
                    yield headers, " ".join(moves_lines)
                    headers = {}
                    moves_lines = []
                    in_moves = False
                m = TAG_RE.match(s)
                if m:
                    headers[m.group(1)] = m.group(2)
            else:
                in_moves = True
                moves_lines.append(s)

    if headers and moves_lines:
        yield headers, " ".join(moves_lines)


def format_pgn_block(headers: dict, moves_text: str) -> str:
    header_block = "\n".join(f'[{k} "{v}"]' for k, v in headers.items())
    return f"{header_block}\n\n{moves_text}\n\n"


def extract_positions_jsonl(pgn_path: Path, jsonl_path: Path, seed: int = 42, positions_per_game: int = 10):
    import chess.pgn

    rng = random.Random(seed)
    count = 0
    games_used = 0

    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with open(pgn_path, "r", encoding="utf-8") as fin, open(jsonl_path, "w", encoding="utf-8") as fout:
        while True:
            game = chess.pgn.read_game(fin)
            if game is None:
                break

            headers = game.headers
            moves = list(game.mainline_moves())
            if len(moves) < 25:
                continue

            start_idx = 19
            end_idx = min(98, len(moves) - 1)
            if end_idx < start_idx:
                continue

            candidates = list(range(start_idx, end_idx + 1))
            chosen = sorted(rng.sample(candidates, min(positions_per_game, len(candidates))))

            result_str = headers.get("Result", "*")
            white_elo = int(headers.get("WhiteElo", 0))
            black_elo = int(headers.get("BlackElo", 0))
            tc = headers.get("_TobyTC", "Classical")
            game_id = headers.get("GameURL", headers.get("Site", f"otb_{games_used}"))

            for idx in chosen:
                history_uci = [m.uci() for m in moves[:idx]]
                played_move_uci = moves[idx].uci()
                turn = "white" if idx % 2 == 0 else "black"

                record = {
                    "game_id": game_id,
                    "site": headers.get("Site", ""),
                    "date": headers.get("UTCDate", headers.get("Date", "")),
                    "source": "OTB",
                    "time_control": tc,
                    "white_elo": white_elo,
                    "black_elo": black_elo,
                    "elo_band": get_band((white_elo + black_elo) // 2),
                    "turn": turn,
                    "ply": idx + 1,
                    "history_uci": history_uci,
                    "played_move": played_move_uci,
                    "result": result_str,
                }
                fout.write(json.dumps(record) + "\n")
                count += 1
            games_used += 1

    print(f"[OK] {count} positions extraites ({games_used} parties) -> {jsonl_path}")


def main():
    parser = argparse.ArgumentParser(description="Filtre un PGN Lichess Broadcast OTB par pendules et tranches de 200 Elo.")
    parser.add_argument("input_pgn", type=Path, help="Fichier PGN broadcast")
    parser.add_argument("--out-pgn", type=Path, default=Path("data/otb_classical_filtered.pgn"))
    parser.add_argument("--out-jsonl", type=Path, default=Path("data/otb_test_positions.jsonl"))
    parser.add_argument("--per-band", type=int, default=100, help="Parties max par tranche de 200 Elo")
    parser.add_argument("--min-plies", type=int, default=40)
    parser.add_argument("--time-control", type=str, default="Classical", choices=["Classical", "Rapid", "Blitz"])
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    counts = defaultdict(int)
    saved = 0
    scanned = 0
    args.out_pgn.parent.mkdir(parents=True, exist_ok=True)

    with open(args.out_pgn, "w", encoding="utf-8") as fout:
        for headers, moves_text in iter_raw_pgn_games(args.input_pgn):
            scanned += 1
            if headers.get("Variant", "Standard") != "Standard":
                continue
            if headers.get("WhiteTitle") == "BOT" or headers.get("BlackTitle") == "BOT":
                continue
            if headers.get("Result") not in ("1-0", "0-1", "1/2-1/2"):
                continue

            tc = classify_otb_time_control(headers, moves_text)
            if tc != args.time_control:
                continue

            try:
                w_elo = int(headers["WhiteElo"])
                b_elo = int(headers["BlackElo"])
            except (KeyError, ValueError):
                continue

            avg_elo = (w_elo + b_elo) // 2
            band = get_band(avg_elo)
            if band is None:
                continue

            if counts[band] >= args.per_band:
                continue

            if moves_text.count(".") < (args.min_plies // 2):
                continue

            headers["_TobyTC"] = tc
            fout.write(format_pgn_block(headers, moves_text))
            counts[band] += 1
            saved += 1

    print(f"[OK] {saved} parties {args.time_control} OTB sauvegardees dans {args.out_pgn} (sur {scanned:,} lues).")
    for band, n in sorted(counts.items()):
        print(f"  {args.time_control:<10} | {band:<10} : {n}")

    if saved > 0:
        extract_positions_jsonl(args.out_pgn, args.out_jsonl, seed=args.seed)


if __name__ == "__main__":
    main()
