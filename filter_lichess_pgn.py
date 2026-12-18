import argparse
import json
import random
import re
from collections import defaultdict
from pathlib import Path

# Tranches Elo fidèles au protocole Toby (600 à 2600+)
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


def get_band(elo: int) -> str | None:
    for low, high in RATING_BANDS:
        if low <= elo < high:
            return f"{low}-{high}" if high < 4000 else "2600+"
    return None


def classify_time_control(event: str) -> str | None:
    ev = event.lower()
    if "classical" in ev:
        return "Classical"
    if "rapid" in ev:
        return "Rapid"
    if "blitz" in ev:
        return "Blitz"
    return None


def iter_raw_pgn_games(filepath: Path):
    """Lit un fichier PGN géant partie par partie sans le charger en RAM."""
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
    """Extrait jusqu'à 10 positions aléatoires (demi-coups 20 à 99) avec l'historique UCI."""
    import chess.pgn

    rng = random.Random(seed)
    count = 0

    with open(pgn_path, "r", encoding="utf-8") as fin, open(jsonl_path, "w", encoding="utf-8") as fout:
        while True:
            game = chess.pgn.read_game(fin)
            if game is None:
                break

            headers = game.headers
            moves = list(game.mainline_moves())
            if len(moves) < 25:  # Partie trop courte
                continue

            # Demi-coups 20 à 99 (index 0-based: 19 à min(98, len-1))
            start_idx = 19
            end_idx = min(98, len(moves) - 1)
            if end_idx < start_idx:
                continue

            candidates = list(range(start_idx, end_idx + 1))
            chosen = sorted(rng.sample(candidates, min(positions_per_game, len(candidates))))

            result_str = headers.get("Result", "*")
            white_elo = int(headers.get("WhiteElo", 0))
            black_elo = int(headers.get("BlackElo", 0))
            tc = classify_time_control(headers.get("Event", ""))

            for idx in chosen:
                history_uci = [m.uci() for m in moves[:idx]]
                played_move_uci = moves[idx].uci()
                turn = "white" if idx % 2 == 0 else "black"

                record = {
                    "site": headers.get("Site", ""),
                    "date": headers.get("UTCDate", headers.get("Date", "")),
                    "time_control": tc,
                    "white_elo": white_elo,
                    "black_elo": black_elo,
                    "turn": turn,
                    "ply": idx + 1,
                    "history_uci": history_uci,
                    "played_move": played_move_uci,
                    "result": result_str,
                }
                fout.write(json.dumps(record) + "\n")
                count += 1

    print(f"[OK] {count} positions extraites -> {jsonl_path}")


def main():
    parser = argparse.ArgumentParser(description="Filtre un dump PGN Lichess selon le protocole Toby.")
    parser.add_argument("input_pgn", type=Path, help="Chemin du gros fichier .pgn décompressé")
    parser.add_argument("--out-pgn", type=Path, default=Path("toby_test_2026-11-30.pgn"), help="Fichier PGN de sortie")
    parser.add_argument("--out-jsonl", type=Path, default=Path("toby_test_positions.jsonl"), help="Fichier JSONL des positions")
    parser.add_argument("--date", type=str, default="2026.11.30", help="Date UTC à filtrer (YYYY.MM.DD)")
    parser.add_argument("--per-band", type=int, default=100, help="Nombre max de parties par tranche Elo et par cadence")
    parser.add_argument("--min-plies", type=int, default=40, help="Nombre minimal de demi-coups estimé (filtre rapide)")
    parser.add_argument("--include-classical", action="store_true", help="Inclure aussi la cadence Classical en ligne")
    parser.add_argument("--extract-positions", action="store_true", help="Génère aussi le JSONL de 10 positions/partie")
    parser.add_argument("--seed", type=int, default=42, help="Graine aléatoire pour le tirage des positions")
    args = parser.parse_args()

    allowed_tcs = {"Rapid", "Blitz"}
    if args.include_classical:
        allowed_tcs.add("Classical")

    # Quotas par (time_control, elo_band)
    counts = defaultdict(int)
    max_possible = len(allowed_tcs) * len(RATING_BANDS) * args.per_band
    saved = 0
    scanned = 0

    print(f"Lecture de {args.input_pgn} (filtre UTCDate == {args.date}, {args.per_band}/tranche/cadence)...")

    with open(args.out_pgn, "w", encoding="utf-8") as fout:
        for headers, moves_text in iter_raw_pgn_games(args.input_pgn):
            scanned += 1
            if scanned % 500_000 == 0:
                print(f"  ... {scanned:,} parties parcourues | {saved}/{max_possible} conservées")

            # 1. Filtre Date (Lichess est trié chronologiquement : le 30 nov est en fin de fichier)
            utc_date = headers.get("UTCDate", headers.get("Date", ""))
            if utc_date != args.date:
                continue

            # 2. Exclusion des bots
            if headers.get("WhiteTitle") == "BOT" or headers.get("BlackTitle") == "BOT":
                continue

            # 3. Cadence + parties classées (Rated)
            event = headers.get("Event", "")
            if "Rated" not in event:
                continue
            tc = classify_time_control(event)
            if tc not in allowed_tcs:
                continue

            # 4. Vérification Elo valide et tranche
            try:
                w_elo = int(headers["WhiteElo"])
                b_elo = int(headers["BlackElo"])
            except (KeyError, ValueError):
                continue

            avg_elo = (w_elo + b_elo) // 2
            band = get_band(avg_elo)
            if band is None:
                continue

            key = (tc, band)
            if counts[key] >= args.per_band:
                continue

            # 5. Exclusion des parties avortées / trop courtes (estimation rapide sans parser le PGN)
            if headers.get("Termination") == "Abandoned" or moves_text.count(".") < (args.min_plies // 2):
                continue

            fout.write(format_pgn_block(headers, moves_text))
            counts[key] += 1
            saved += 1

            # Arrêt anticipé dès que tous les quotas sont pleins
            if saved >= max_possible:
                print("Tous les quotas sont atteints, arrêt anticipé.")
                break

    print(f"\n[OK] Terminé : {saved} parties sauvegardées dans {args.out_pgn} (sur {scanned:,} lues).")
    for (tc, band), n in sorted(counts.items()):
        print(f"  {tc:<10} | {band:<10} : {n}")

    if args.extract_positions and saved > 0:
        print("\nExtraction des positions aléatoires (demi-coups 20-99)...")
        extract_positions_jsonl(args.out_pgn, args.out_jsonl, seed=args.seed)


if __name__ == "__main__":
    main()
