# Roadmap FCI-Android

## Sedang dikerjakan: force close saat boot (v0.1.1)
- Log: `crash_2026-12-31_10-38-58_14507.log`, Pixel 7a, Android 17, detik ke-4, belum ada frame.
- SIGSEGV di `sub_004ADF41` (dipanggil `sub_004AF8A6`), thread guest 0x14.
- `fault_addr=0x100000000` = awal memori guest, artinya game MENULIS ke alamat NULL.
- Akar masalah (kenapa pointernya NULL) belum diketahui. Belum ada perbaikan crash.

## Langkah berikutnya
- [ ] Build dengan `tools/fungsi_crash.py`, ambil `crash_funcs.log` dari Releases repo private.
- [ ] Analisis instruksi yang menulis ke NULL.
- [ ] Perbaiki, build, uji di HP.
