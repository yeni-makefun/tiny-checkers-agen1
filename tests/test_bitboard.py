"""Tes bitboard.py — verifikasi INDEPENDEN, bukan tes terhadap dirinya sendiri.

Strategi verifikasi (3 lapis):
  1. Implementasi REFERENSI terpisah (array 8x8, logika ditulis ulang dari
     spec, tanpa memakai bitboard.py sama sekali) — kedua generator harus
     menghasilkan daftar langkah yang IDENTIK di ribuan posisi.
  2. Perft dari posisi awal (jumlah urutan langkah) — bitboard vs referensi.
  3. Kasus aturan yang ditargetkan: forced capture, multi-jump, promosi
     mengakhiri langkah, king 4 arah, posisi tanpa langkah, round-trip
     string posisi.

Jalankan:  python3 tests/test_bitboard.py
"""

import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bitboard import (  # noqa: E402
    INDEX, START_POSITION, apply_move, format_position, gen_moves,
    parse_position,
)

# ============================================================ REFERENSI 8x8
# Ditulis ulang dari spec seksi 1, sengaja TIDAK memakai bitboard.py.
# Papan: board[r][f], r 0..7 (rank 1..8), f 0..7 (file a..h).
# '.' kosong, 'b'/'B' Black man/king, 'w'/'W' White man/king.

_REF_DIRS_ALL = [(1, -1), (1, 1), (-1, -1), (-1, 1)]


def _ref_parse(pos_str):
    parts = pos_str.split()
    s = parts[0]
    board = [["."] * 8 for _ in range(8)]
    order = []
    for r in range(8):
        files = [0, 2, 4, 6] if r % 2 == 0 else [1, 3, 5, 7]
        for f in files:
            order.append((r, f))
    for (r, f), ch in zip(order, s):
        board[r][f] = ch
    return board, parts[1]


def _ref_jumps(board, r, f, side, captured, path, out, is_king=None):
    # is_king diteruskan sebagai parameter: board TIDAK pernah di-mutasi saat
    # lompat berantai, jadi board[r][f] di kotak tengah TIDAK berisi bidak.
    if is_king is None:
        is_king = board[r][f].isupper()
    if side == "b":
        fwd = [(1, -1), (1, 1)]
        promo = 7
        enemy = "wW"
    else:
        fwd = [(-1, -1), (-1, 1)]
        promo = 0
        enemy = "bB"
    dirs = _REF_DIRS_ALL if is_king else fwd
    found = False
    for dr, df in dirs:
        r1, f1 = r + dr, f + df
        r2, f2 = r + 2 * dr, f + 2 * df
        if not (0 <= r2 < 8 and 0 <= f2 < 8):
            continue
        if board[r1][f1] not in enemy:
            continue
        if (r1, f1) in captured:
            continue
        if board[r2][f2] != "." and (r2, f2) not in captured \
                and (r2, f2) != path[0]:
            continue
        found = True
        new_path = path + [(r2, f2)]
        if not is_king and r2 == promo:
            out.append(new_path)
        else:
            _ref_jumps(board, r2, f2, side, captured | {(r1, f1)},
                       new_path, out, is_king)
    if not found and len(path) > 1:
        out.append(path)


def _ref_moves(pos_str):
    """Daftar langkah legal (string env) menurut implementasi referensi."""
    board, side = _ref_parse(pos_str)
    mine = "bB" if side == "b" else "wW"
    caps = []
    for r in range(8):
        for f in range(8):
            if board[r][f] in mine:
                paths = []
                _ref_jumps(board, r, f, side, set(), [(r, f)], paths)
                caps.extend(paths)
    if caps:
        return sorted(
            "".join(chr(97 + f) + str(r + 1) for r, f in p) for p in caps)
    moves = []
    for r in range(8):
        for f in range(8):
            piece = board[r][f]
            if piece not in mine:
                continue
            is_king = piece.isupper()
            if side == "b":
                dirs = _REF_DIRS_ALL if is_king else [(1, -1), (1, 1)]
            else:
                dirs = _REF_DIRS_ALL if is_king else [(-1, -1), (-1, 1)]
            for dr, df in dirs:
                r2, f2 = r + dr, f + df
                if 0 <= r2 < 8 and 0 <= f2 < 8 and board[r2][f2] == ".":
                    moves.append(chr(97 + f) + str(r + 1)
                                 + chr(97 + f2) + str(r2 + 1))
    return sorted(moves)


def _bb_moves(pos_str):
    bm, bk, wm, wk, side, _ = parse_position(pos_str)
    return sorted(gen_moves(bm, bk, wm, wk, side))


def _pos(pieces, side):
    """Bangun string posisi dari {kotak: bidak}, mis. {"c3": "b"}."""
    chars = ["."] * 32
    for sq, ch in pieces.items():
        chars[INDEX[sq]] = ch
    return "".join(chars) + " " + side + " 0"


# ============================================================ perft (bitboard)
def _perft(bm, bk, wm, wk, side, depth):
    if depth == 0:
        return 1
    total = 0
    nxt = "w" if side == "b" else "b"
    for mv in gen_moves(bm, bk, wm, wk, side):
        nb = apply_move(bm, bk, wm, wk, side, mv)
        total += _perft(*nb, nxt, depth - 1)
    return total


def _perft_ref(pos_str, depth):
    if depth == 0:
        return 1
    board, side = _ref_parse(pos_str)
    total = 0
    nxt = "w" if side == "b" else "b"
    for mv in _ref_moves(pos_str):
        b2 = [row[:] for row in board]
        sqs = [(int(mv[i + 1]) - 1, ord(mv[i]) - 97)
               for i in range(0, len(mv), 2)]
        r0, f0 = sqs[0]
        piece = b2[r0][f0]
        b2[r0][f0] = "."
        for (ra, fa), (rb, fb) in zip(sqs, sqs[1:]):
            if abs(ra - rb) == 2:
                b2[(ra + rb) // 2][(fa + fb) // 2] = "."
        r1, f1 = sqs[-1]
        promo = (side == "b" and r1 == 7) or (side == "w" and r1 == 0)
        b2[r1][f1] = piece.upper() if promo else piece
        s = "".join(
            b2[r][f]
            for r in range(8)
            for f in ([0, 2, 4, 6] if r % 2 == 0 else [1, 3, 5, 7]))
        total += _perft_ref(s + " " + nxt + " 0", depth - 1)
    return total


# ============================================================ kasus aturan
CASES = [
    # (posisi, langkah-legal-yang-diharapkan, keterangan)
    (START_POSITION,
     ["a3b4", "c3b4", "c3d4", "e3d4", "e3f4", "g3f4", "g3h4"],
     "posisi awal: 7 langkah Black"),
    (_pos({"c3": "b", "d4": "w"}, "b"),
     ["c3e5"],
     "forced capture: hanya c3xe5, langkah biasa tersaring"),
    (_pos({"a3": "b", "b4": "w", "d6": "w"}, "b"),
     ["a3c5e7"],
     "multi-jump penuh a3-c5-e7, bidak yang sama"),
    (_pos({"d6": "b", "e7": "w", "g7": "w"}, "b"),
     ["d6f8"],
     "promosi d6xf8 mengakhiri langkah (King baru tak lanjut lompat g7)"),
    (_pos({"c3": "B"}, "b"),
     ["c3b2", "c3b4", "c3d2", "c3d4"],
     "king jalan 4 arah"),
    (_pos({"c3": "B", "d4": "w"}, "b"),
     ["c3e5"],
     "king lompat mundur c3xe5"),
    (_pos({"c3": "b", "b2": "w"}, "b"),
     ["c3b4", "c3d4"],
     "man TIDAK lompat mundur (spec: man makan diagonal maju)"),
    (_pos({"a1": "b", "b2": "w", "c3": "w"}, "b"),
     [],
     "Black tanpa langkah legal (a1 terblokir b2/c3) -> kalah"),
    (_pos({"a3": "B", "b4": "w", "d4": "w", "d2": "w", "b2": "w"}, "b"),
     ["a3c1e3c5a3", "a3c5e3c1a3"],
     "king multi-jump 4 lompatan, kembali ke kotak awal"),
    (_pos({"h8": "W", "g7": "b"}, "w"),
     ["h8f6"],
     "White king makan mundur h8xf6 (lompat g7)"),
]


def _run_cases():
    n_ok = 0
    for pos, expected, note in CASES:
        got = _bb_moves(pos)
        ref = _ref_moves(pos)
        assert got == ref, f"{note}: bitboard {got} != referensi {ref}"
        if expected is not None:
            assert got == sorted(expected), \
                f"{note}: dapat {got}, harap {sorted(expected)}"
        n_ok += 1
        print(f"  OK kasus: {note} -> {got}")
    return n_ok


# ============================================================ posisi acak
def _random_playout(rng, max_plies=90):
    """Main acak dari posisi awal; kembalikan daftar string posisi."""
    bm, bk, wm, wk, side, _ = parse_position(START_POSITION)
    out = []
    for _ in range(max_plies):
        moves = gen_moves(bm, bk, wm, wk, side)
        if not moves:
            break
        out.append(format_position(bm, bk, wm, wk, side, 0))
        mv = rng.choice(moves)
        bm, bk, wm, wk = apply_move(bm, bk, wm, wk, side, mv)
        side = "w" if side == "b" else "b"
    out.append(format_position(bm, bk, wm, wk, side, 0))
    return out


def _random_placement(rng):
    """Posisi acak yang sah: man tidak di rank promosi, tanpa duplikat."""
    squares = list(range(32))
    rng.shuffle(squares)
    nb = rng.randint(1, 8)
    nw = rng.randint(1, 8)
    chars = ["."] * 32
    for i in squares[:nb]:
        # black man tidak di rank 8 (indeks 28..31)
        chars[i] = "B" if rng.random() < 0.25 else ("b" if i < 28 else "B")
    for i in squares[nb:nb + nw]:
        chars[i] = "W" if rng.random() < 0.25 else ("w" if i >= 4 else "W")
    side = rng.choice("bw")
    return "".join(chars) + " " + side + " 0"


def main():
    print("== 1. kasus aturan ==")
    n_cases = _run_cases()

    print("== 2. round-trip string posisi ==")
    for pos in [START_POSITION,
                _pos({"c3": "b", "d4": "w"}, "b"),
                _pos({"c3": "B", "d4": "w"}, "w")]:
        bm, bk, wm, wk, side, ncp = parse_position(pos)
        assert format_position(bm, bk, wm, wk, side, ncp) == pos, pos
    print("  OK round-trip 3 posisi")

    print("== 3. perft posisi awal (bitboard vs referensi) ==")
    bm, bk, wm, wk, side, _ = parse_position(START_POSITION)
    for depth in range(1, 7):
        a = _perft(bm, bk, wm, wk, side, depth)
        b = _perft_ref(START_POSITION, depth) if depth <= 5 else None
        if b is not None:
            assert a == b, f"perft d{depth}: {a} != {b}"
        print(f"  OK perft depth {depth}: {a}"
              + (f" (referensi cocok: {b})" if b is not None else ""))

    print("== 4. posisi acak: bitboard vs referensi ==")
    rng = random.Random(20261201)
    positions = []
    for _ in range(120):
        positions.extend(_random_playout(rng))
    positions.extend(_random_placement(rng) for _ in range(400))
    bad = 0
    for pos in positions:
        if _bb_moves(pos) != _ref_moves(pos):
            bad += 1
            print("  TIDAK COCOK:", pos, _bb_moves(pos), _ref_moves(pos))
            if bad >= 5:
                break
    assert bad == 0, f"{bad} posisi tidak cocok"
    print(f"  OK {len(positions)} posisi acak cocok 100%")

    print("== 5. kecepatan move-gen ==")
    sample = positions[:500]
    t0 = time.perf_counter()
    total_moves = 0
    reps = 20
    for _ in range(reps):
        for pos in sample:
            total_moves += len(_bb_moves(pos))
    dt = time.perf_counter() - t0
    calls = len(sample) * reps
    print(f"  {calls} panggilan gen_moves dalam {dt:.2f}s "
          f"-> {calls / dt:,.0f} panggilan/detik, "
          f"rata-rata {total_moves / calls:.1f} langkah/posisi")

    print(f"\nSEMUA TES LULUS: {n_cases} kasus + perft + "
          f"{len(positions)} posisi acak + round-trip + kecepatan.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
