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

## Perbandingan dengan basis Spider-Man 2
- Engine sama persis (selain satu dokumen SOP).
- `sdk/`: hanya `MmQueryAddressProtect` di `xboxkrnl.cpp` yang berbeda. Kecil kemungkinan penyebab crash.
- RAM 128 MB sudah ada di basis, bukan ubahan saat port.
- Patch FCI berisi stub kosong; hook dan OVERRIDES alamat FarCry belum ada.

## Hasil uji RAM 64 MB (crash_2026-12-31_11-26-51_27559.log)
- [x] Crash heap tidak muncul lagi. Sempat keluar suara, 1 frame, jalan 6 detik.
- Crash baru: `sub_00513060` (dipanggil `sub_00220200`), mengakses alamat guest `0x8704`.
- Dugaan: pointer NULL + offset. Belum dibuktikan.

## Crash video pembuka (sub_00513060 = D3DDevice_UpdateOverlay)
- Penyebab: menulis register overlay GPU lewat pointer NULL (device+0x934).
- [x] Patch `overlay_video.cpp`: fungsi dilewati. Belum dibuild dan diuji di HP.
- [ ] Tampilkan gambar video (saat ini hanya suara).

## Sampai menu utama (crash_7e6629.log, screenshot)
- [x] Boot, layar pembuka, dan menu "PRESS START" tampil.
- Lalu macet (tidak ada frame 10 detik setelah 1320 frame). Thread utama berputar terus.
- [ ] Video masih dilewati (layar hitam).

## Macet saat START
- Penyebab loop: `sub_00274310` menerima pengelola NULL (`[obj+0x3A0]`), pencarian std::map berputar di alamat 0.
- [x] Pengaman `start_game.cpp`: kembalikan gagal kalau NULL. Belum dibuild dan diuji di HP.
- [ ] Cari kenapa pengelola itu tidak dibuat.

## Langkah berikutnya
- [ ] Build, uji START, ambil `crash_funcs.log`.
