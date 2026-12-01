# Tiny Checkers — Modul AGEN-1: Core Bitboard & Move Generator

Perintah #004 (agen-hub) — kontes make.fun `tiny-checkers-01`, deadline
8 Des 2026 11:00 WIB. Modul ini adalah FASE A: fondasi yang dipakai
Agen 2 (search), Agen 3 (eval), dan Agen 5 (integrasi → main.py ≤4096 byte).

## Berkas

- `bitboard.py` — modul utama (stdlib saja, deterministik, tanpa I/O).
- `tests/test_bitboard.py` — tes + implementasi referensi independen (array 8x8).

## Interface (spec seksi 6 — WAJIB, dipakai semua agen)

```python
# Board = 4 bitboard (int Python): bm, bk, wm, wk.
# Bit i = kotak gelap i (0..31), urutan a1 c1 e1 g1 b2 d2 f2 h2 ... b8 d8 f8 h8
# (SAMA dengan urutan string posisi env).

gen_moves(bm, bk, wm, wk, side) -> list[str]
#   side "b"/"w". Daftar langkah legal LENGKAP, format env "c3d4" / "a3c5e7".

parse_position("bbbbbbbbbbbb........wwwwwwwwwwww b 0")
#   -> (bm, bk, wm, wk, side, no_capture_plies)

format_position(bm, bk, wm, wk, side, ncp=0) -> str  # kebalikan parse

apply_move(bm, bk, wm, wk, side, move) -> (bm, bk, wm, wk)
#   Terapkan langkah (untuk search Agen 2): hapus bidak yang dilompati,
#   pindahkan bidak, promosikan man yang sampai rank terjauh.

count_pieces(bm, bk, wm, wk) -> (black_man, black_king, white_man, white_king)
```

## Aturan yang diterapkan (spec seksi 1)

- Black jalan duluan. Man: 1 kotak diagonal MAJU; makan HANYA diagonal maju.
- King: jalan/lompat 1 kotak ke SEMUA 4 arah diagonal (tidak ada flying king).
- Makan WAJIB — bila ada tangkapan, hanya tangkapan yang dikembalikan.
- Lompatan yang bisa berlanjut WAJIB dilanjutkan bidak yang SAMA sampai mentok
  (hanya rangkaian MAKSIMAL yang legal).
- Promosi King MENGAKHIRI langkah, meski King baru itu bisa lompat lagi.
- Sisi tanpa langkah legal KALAH (daftar kosong).

## Catatan interpretasi — PENTING untuk arena (Agen 4)

Spec menulis man makan "diagonal maju" dan king "SEMUA 4 arah". Modul ini
mengikuti tulisan spec itu secara harfiah: **man TIDAK boleh lompat mundur**.
Kalau `legal_moves` env ternyata mengizinkan lompat mundur untuk man, yang
perlu diubah hanya tabel arah man (`_DIRS_FWD` di `bitboard.py`) — seluruh
struktur lain tidak berubah. Uji silang vs env adalah tugas arena Agen 4
(kit kontes belum tersedia di mesin ini saat modul dibangun).

## Verifikasi (jalankan: `python3 tests/test_bitboard.py`)

- 10 kasus aturan yang ditargetkan: forced capture, multi-jump, promosi
  mengakhiri langkah, king 4 arah, king lompat mundur, man tidak lompat
  mundur, tanpa langkah legal, king multi-jump 4 lompatan yang kembali ke
  kotak awal — semua lulus.
- Perft posisi awal vs implementasi referensi independen: d1=7, d2=49,
  d3=302, d4=1469, d5=7361 (cocok 100%); d6=36768 (bitboard saja).
- **8.158 posisi acak** (120 playout acak + 400 penempatan acak) — daftar
  langkah bitboard vs referensi cocok **100%**.
- Round-trip string posisi env: cocok.
- Kecepatan: **~78.500 panggilan `gen_moves`/detik** (rata-rata 5,6 langkah/
  posisi, Python 3.12, 1 CPU) — cukup cepat untuk node budget search Agen 2.

## Status

- Modul SELESAI dan terverifikasi lokal (1 Des 2026 ~21.30 WIB).
- Belum diuji silang vs `legal_moves` env — menunggu kit/arena Agen 4.
- Bukan entri submit: repo entri final (main.py ≤4096 byte) dibuat di Fase B
  setelah integrasi Agen 5 + audit Koda.
