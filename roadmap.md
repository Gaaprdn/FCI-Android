# Roadmap FCI-Android

## Sedang dikerjakan: force close saat boot (v0.1.1)
- Log: `crash_2026-12-31_10-38-58_14507.log`, Pixel 7a, Android 17, detik ke-4, belum ada frame.
- SIGSEGV di `sub_004ADF41` (dipanggil `sub_004AF8A6`), thread guest 0x14.
- `fault_addr=0x100000000` = awal memori guest, artinya game MENULIS ke alamat NULL.
- Akar masalah (kenapa pointernya NULL) belum diketahui. Belum ada perbaikan crash.

## Temuan dari crash_funcs.log
- Crash ada di heap Xbox: `free` -> `sub_004AF8A6` (RtlFreeHeap) -> `sub_004ADF41` (gabung blok kosong).
- Blok tetangga punya pointer daftar rusak (Blink = 0), jadi heap sudah korup sebelum crash.
- Alamat bloknya `0x87FF....`, di ujung memori fisik, bukan di area heap biasa.
- `free` dipanggil dari perluasan tabel hash `sub_0029C700`.

## Langkah berikutnya
- [ ] Uji memori fisik 64 MB (`sdk/runtime/kernel/memory.h`). Ini hipotesis, belum terbukti.
- [ ] Ambil fungsi tahap 2 (alokator tabel hash dan pool).
