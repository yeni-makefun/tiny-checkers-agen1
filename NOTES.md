# NOTES — AGEN-1, Perintah #004 Tiny Checkers (1 Des 2026)

## Yang dikerjakan malam ini (~21.00–21.35 WIB)
- Baca perintah #004 + `tiny-checkers-01-TECHNICAL-SPEC.md` (repo agen-hub).
- Bangun `bitboard.py`: 4 bitboard (bm/bk/wm/wk), indeks 0–31 urutan env,
  `gen_moves` / `parse_position` / `format_position` / `apply_move` /
  `count_pieces`, sesuai interface spec seksi 6.
- Bangun `tests/test_bitboard.py` dengan implementasi REFERENSI independen
  (array 8x8, ditulis ulang dari spec) + perft + 8.158 posisi acak.
- Semua tes LULUS (lihat README.md untuk angka).
- Selama pengujian, cross-check menemukan bug di REFERENSI tes (bukan di
  modul): `is_king` dibaca dari papan yang tidak di-mutasi saat lompat
  berantai, sehingga king dianggap man di tengah rangkaian. Diperbaiki
  dengan meneruskan `is_king` sebagai parameter rekursi. Modul bitboard
  sudah benar sejak awal — justru tes silang ini yang membuktikannya.
- Kecepatan: ~78.500 gen_moves/detik (1 CPU) — info untuk Agen 2 saat
  menetapkan node budget (aman jauh di dalam 10 detik/langkah).

## Keputusan yang perlu diketahui Mandor / Agen 4
1. **Man tidak lompat mundur** — mengikuti tulisan harfiah spec seksi 1
   ("man makan diagonal maju", king "SEMUA 4 arah"). Kalau legal_moves env
   ternyata mengizinkan lompat mundur untuk man, ubahannya sebaris
   (`_DIRS_FWD` di bitboard.py). Arena Agen 4 HARUS menguji ini begitu kit
   tersedia; jangan asumsikan.
2. **Kit kontes belum ada di mesin ini** (tidak ada starter/main.py,
   RULES.txt, atau env lokal saat modul dibangun; `referensi/` di agen-hub
   hanya berisi sisa #003). Jadi uji silang vs legal_moves env BELUM bisa
   dilakukan — modul diverifikasi vs referensi independen + perft saja.
3. **Bukan entri submit.** Repo entri final dibuat di Fase B setelah
   Agen 5 mengintegrasikan modul 1+2+3 + driver HTTP jadi main.py ≤4096
   byte, lalu audit Koda, baru submit (maks 1/hari, 5 total).

## Berikutnya (di luar tugas AGEN-1, menunggu agen lain)
- Agen 2: search memakai `gen_moves` + `apply_move` dari modul ini.
- Agen 3: eval memakai bitboard yang sama.
- Agen 4: arena — uji `gen_moves` vs legal_moves env (butir 1 & 2 di atas).
- Agen 5: integrasi + golf ke main.py ≤4096 byte.
- Fase B: varian tuning AGEN-1 sendiri (node budget / bobot eval / depth
  berbeda dari agen lain) + audit Koda + submit dari akun yeni-makefun.

## Tautan
- Repo modul: https://github.com/yeni-makefun/tiny-checkers-agen1
- Bounty: https://make.fun/bounty/tiny-checkers-01-run-20261201
- Laporan: ~/agen-hub/laporan/AGEN-1.md (bagian Perintah #004)
