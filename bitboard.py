"""Core bitboard + legal move generator — AGEN-1, Perintah #004 tiny-checkers-01.

Interface (TECHNICAL-SPEC seksi 6, WAJIB):
  - Board = 4 bitboard (Python int): bm, bk, wm, wk.
    Bit i = kotak gelap i (0..31), urutan a1 c1 e1 g1 b2 d2 f2 h2 ...
    b8 d8 f8 h8 — SAMA dengan urutan string posisi env.
  - gen_moves(bm, bk, wm, wk, side) -> list[str]
    Daftar langkah legal LENGKAP, masing-masing "c3d4" / "a3c5e7" (format env).
  - parse_position(s) / format_position(...) — konversi string posisi env
    32 huruf + sisi jalan + plies tanpa tangkapan ("bbbb... b 0").
  - apply_move(bm, bk, wm, wk, side, move) -> (bm, bk, wm, wk)
    Dipakai search (Agen 2) untuk menelusuri pohon; bukan bagian dari env.

Aturan (spec seksi 1, OpenSpiel English draughts):
  - Black jalan duluan. Man: 1 kotak diagonal MAJU; makan HANYA diagonal maju.
    King: jalan/lompat 1 kotak ke SEMUA 4 arah diagonal (tidak ada flying king).
  - Makan WAJIB: kalau ada tangkapan, HANYA tangkapan yang dikembalikan.
  - Lompatan yang BISA berlanjut WAJIB dilanjutkan bidak yang SAMA sampai mentok;
    hanya rangkaian MAKSIMAL yang legal (berhenti lebih awal = ilegal).
  - Promosi King MENGAKHIRI langkah, meski King baru itu bisa lompat lagi.
  - Sisi tanpa langkah legal KALAH (daftar kosong = tidak ada langkah).

Catatan interpretasi (dilaporkan ke Mandor, jadi arena Agen 4 bisa memverifikasi
melawan legal_moves env): spec menulis man makan "diagonal maju" dan king
"SEMUA 4 arah" — modul ini mengikuti tulisan spec itu secara harfiah, yaitu
man TIDAK boleh lompat mundur. Kalau legal_moves env ternyata mengizinkan
lompat mundur untuk man, yang perlu diubah hanya tabel arah man di _DIRS_FWD
(di bawah) — seluruh struktur lain tidak berubah.

Stdlib saja, tanpa I/O, tanpa randomness, tanpa jam — deterministik penuh.
Ditulis bersih + terdokumentasi (bukan hasil golf); pemadatan jadi <=4096 byte
adalah tugas Agen 5 di integrasi.
"""

# ---------------------------------------------------------------- tabel papan
# Indeks 0..31; rank r = i // 4 (0 = rank 1), file f = 2*(i%4) + (r%2).
# Kotak gelap <=> (r + f) genap. a1 = indeks 0 (gelap, kiri sisi Black).

NAME = []          # NAME[i] -> "a1" .. "h8"
R = []             # R[i] -> rank 0..7
F = []             # F[i] -> file 0..7
INDEX = {}         # INDEX["c3"] -> i
for _i in range(32):
    _r = _i // 4
    _f = 2 * (_i % 4) + (_r % 2)
    R.append(_r)
    F.append(_f)
    _name = chr(97 + _f) + str(_r + 1)
    NAME.append(_name)
    INDEX[_name] = _i


def _sq(r, f):
    """Indeks kotak (r, f), atau -1 kalau di luar papan / bukan kotak gelap."""
    if 0 <= r < 8 and 0 <= f < 8 and (r + f) % 2 == 0:
        return r * 4 + (f // 2 if r % 2 == 0 else (f - 1) // 2)
    return -1


# 4 arah diagonal: 0 = (+rank, -file), 1 = (+rank, +file),
#                  2 = (-rank, -file), 3 = (-rank, +file).
# Black maju = rank naik (arah 0, 1); White maju = rank turun (arah 2, 3).
_DIRS = ((1, -1), (1, 1), (-1, -1), (-1, 1))
_DIRS_FWD = {"b": (0, 1), "w": (2, 3)}   # arah maju per sisi (man)

# STEP[i][d] = kotak sebelah arah d dari i (atau -1).
# JUMP[i][d] = kotak pendaratan lompatan arah d dari i (atau -1).
STEP = []
JUMP = []
for _i in range(32):
    _s, _j = [], []
    for _dr, _df in _DIRS:
        _s.append(_sq(R[_i] + _dr, F[_i] + _df))
        _j.append(_sq(R[_i] + 2 * _dr, F[_i] + 2 * _df))
    STEP.append(tuple(_s))
    JUMP.append(tuple(_j))

_PROMO_RANK = {"b": 7, "w": 0}   # rank tempat man dipromosikan jadi King


# ------------------------------------------------------- konversi posisi env
def parse_position(s):
    """String posisi env -> (bm, bk, wm, wk, side, no_capture_plies).

    Contoh: "bbbbbbbbbbbb........wwwwwwwwwwww b 0".
    """
    parts = s.split()
    board, side = parts[0], parts[1]
    ncp = int(parts[2]) if len(parts) > 2 else 0
    bm = bk = wm = wk = 0
    for i, ch in enumerate(board[:32]):
        if ch == "b":
            bm |= 1 << i
        elif ch == "B":
            bk |= 1 << i
        elif ch == "w":
            wm |= 1 << i
        elif ch == "W":
            wk |= 1 << i
    return bm, bk, wm, wk, side, ncp


def format_position(bm, bk, wm, wk, side, ncp=0):
    """(bm, bk, wm, wk, side, ncp) -> string posisi env 32 huruf."""
    out = []
    for i in range(32):
        bit = 1 << i
        if bm & bit:
            out.append("b")
        elif bk & bit:
            out.append("B")
        elif wm & bit:
            out.append("w")
        elif wk & bit:
            out.append("W")
        else:
            out.append(".")
    return "".join(out) + " " + side + " " + str(ncp)


# ------------------------------------------------------------- move generator
def _jumps(cur, captured, path, is_king, dirs, promo_rank, opp, occ0, out):
    """DFS lompatan berantai dari kotak cur.

    captured = bitmask bidak musuh yang sudah dimakan di rangkaian ini.
    occ0     = okupansi awal TANPA kotak awal bidak yang bergerak (kotak itu
               kosong selama rangkaian; pendaratan kembali ke sana legal).
    out      = daftar path (list indeks) yang sudah MAKSIMAL.
    """
    found = False
    for d in dirs:
        adj = STEP[cur][d]
        land = JUMP[cur][d]
        if adj < 0 or land < 0:
            continue
        if not (opp >> adj) & 1:
            continue                 # tidak ada bidak musuh di sebelah
        if (captured >> adj) & 1:
            continue                 # bidak itu sudah dimakan di rangkaian ini
        if (occ0 >> land) & 1 and not (captured >> land) & 1:
            continue                 # pendaratan terisi bidak yang masih hidup
        found = True
        new_path = path + [land]
        if not is_king and R[land] == promo_rank:
            out.append(new_path)     # promosi MENGAKHIRI langkah
        else:
            _jumps(land, captured | (1 << adj), new_path, is_king,
                   dirs, promo_rank, opp, occ0, out)
    if not found and len(path) > 1:
        out.append(path)             # rangkaian maksimal: tidak bisa lanjut


def gen_moves(bm, bk, wm, wk, side):
    """Semua langkah legal untuk `side` ("b"/"w") -> list[str] format env.

    Tangkapan WAJIB: bila ada satu pun tangkapan, hanya tangkapan yang
    dikembalikan. Tiap tangkapan adalah rangkaian lompatan MAKSIMAL penuh.
    """
    if side == "b":
        mm, mk, om, ok = bm, bk, wm, wk
    else:
        mm, mk, om, ok = wm, wk, bm, bk
    mine = mm | mk
    opp = om | ok
    occ = mine | opp
    fwd = _DIRS_FWD[side]
    promo_rank = _PROMO_RANK[side]

    # -- fase tangkapan (wajib) -------------------------------------------
    caps = []
    rest = mine
    while rest:
        bit = rest & -rest
        sq = bit.bit_length() - 1
        rest ^= bit
        is_king = (mk >> sq) & 1
        dirs = (0, 1, 2, 3) if is_king else fwd
        _jumps(sq, 0, [sq], is_king, dirs, promo_rank,
               opp, occ & ~(1 << sq), caps)
    if caps:
        return ["".join(NAME[s] for s in path) for path in caps]

    # -- fase langkah biasa (hanya bila tidak ada tangkapan) ---------------
    moves = []
    rest = mine
    while rest:
        bit = rest & -rest
        sq = bit.bit_length() - 1
        rest ^= bit
        is_king = (mk >> sq) & 1
        for d in ((0, 1, 2, 3) if is_king else fwd):
            dest = STEP[sq][d]
            if dest >= 0 and not (occ >> dest) & 1:
                moves.append(NAME[sq] + NAME[dest])
    return moves


# ------------------------------------------------------------------ apply
def apply_move(bm, bk, wm, wk, side, move):
    """Terapkan langkah format env ("c3d4" / "a3c5e7") -> bitboard baru.

    Menghapus bidak yang dilompati (kotak tengah tiap lompatan 2 kotak),
    memindahkan bidak, dan mempromosikan man yang mencapai rank terjauh.
    """
    sqs = [INDEX[move[i:i + 2]] for i in range(0, len(move), 2)]
    start, end = sqs[0], sqs[-1]
    if side == "b":
        mm, mk, om, ok = bm, bk, wm, wk
    else:
        mm, mk, om, ok = wm, wk, bm, bk
    is_king = (mk >> start) & 1
    # hapus bidak dari kotak awal
    if is_king:
        mk &= ~(1 << start)
    else:
        mm &= ~(1 << start)
    # hapus tiap bidak yang dilompati
    for a, b in zip(sqs, sqs[1:]):
        if abs(R[a] - R[b]) == 2:
            mid = _sq((R[a] + R[b]) // 2, (F[a] + F[b]) // 2)
            om &= ~(1 << mid)
            ok &= ~(1 << mid)
    # letakkan di kotak akhir (promosi bila man sampai rank terjauh)
    if is_king or R[end] == _PROMO_RANK[side]:
        mk |= 1 << end
    else:
        mm |= 1 << end
    if side == "b":
        return mm, mk, om, ok
    return om, ok, mm, mk


def count_pieces(bm, bk, wm, wk):
    """(black_man, black_king, white_man, white_king) — untuk eval/arena."""
    return (bin(bm).count("1"), bin(bk).count("1"),
            bin(wm).count("1"), bin(wk).count("1"))


START_POSITION = "bbbbbbbbbbbb........wwwwwwwwwwww b 0"
