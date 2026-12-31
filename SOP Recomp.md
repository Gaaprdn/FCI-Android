# SOP Recomp: memindahkan game Xbox lain ke PrdnXBE

Dokumen ini untuk manusia dan asisten AI. Aturan akses di `PRDNXBE.md` tetap berlaku.
Berubahnya dokumen ini tidak menaikkan `ENGINE_VERSION`.

## 0. Aturan tetap
- Engine tetap netral: nama game, alamat, dan link hanya di `patchprdn_<game>/`, `config/`, atau `port.env`.
- Jangan pernah commit: `*.xbe`, `*.iso`, `*.key`, `*.jks`, `prdnxbe/`, `patchprdn_*/`, `generated/`.
- APK memuat kode game hasil rekompilasi. Simpan hanya di repo private, jangan disebarkan.
- XBE hanya dari disc milik sendiri.
- Laporkan jujur apa yang belum dikompilasi atau belum diuji di HP.

## 1. Bahan
1. Proyek inti dari port yang sudah jalan (`app/`, `tools/`, `config/`, `CMakeLists.txt`, gradle, `sdk/`).
2. `prdnxbe.enc` dan kuncinya.
3. `default.xbe` game baru.

## 2. Periksa XBE
Catat judul, Title ID, versi XDK, daftar section, dan SHA-1 (`sha1sum default.xbe`).
- `sdk/xdk/<versi>/` harus ada untuk versi XDK itu. Kalau tidak ada, tanda tangan simbol harus dibuat dulu.
- Catat middleware (misalnya section Bink atau XMV) untuk ditangani di tahap video.

## 3. Bersihkan sisa game sumber
- `tools/ensure_symbols.py`: kosongkan `OVERRIDES`.
- `tools/game_hooks.toml`: kosongkan.
- Hapus `config/game.toml` dan `config/simbol_manual.toml` lama.
- `app/`: ganti package, applicationId, nama Activity, judul, folder penyimpanan, nama file log dan setelan.
- `app/build.gradle`: kosongkan `defaultGithubRepo` supaya tidak mengecek update ke repo game lain.
- `CMakeLists.txt`: arahkan `PATCH` ke patch baru dan ganti `OUTPUT_NAME`.
- Cari sisa nama game lama di seluruh `app/`.

## 4. Buat `patchprdn_<game>/`
- `patch_identity.h`: salin susunan makro `PRDN_*` dari patch lama.
  `PRDN_SHARED_DIR`, `PRDN_MOVIES_DIR`, `PRDN_PICTURES_DIR` wajib path penuh `/storage/emulated/0/...`.
  `PRDN_JNI` harus cocok dengan package dan Activity.
- Callback `namespace game` yang dideklarasikan di `common/*.h`: isi netral
  (`HudUsesDepthTest` true, lainnya false atau 0).
- Jangan salin patch gameplay dari game lain.
- Cek sintaks: `clang++ -std=c++20 -fsyntax-only -Iprdnxbe -Iprdnxbe/native -Isdk/runtime -Isdk/harness/compat -Ipatchprdn_<game> patchprdn_<game>/*.cpp`

## 5. Kunci ulang
    tar -czf - patchprdn_<game> | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 -pass file:prdnxbe.key -out patchprdn_<game>.enc
    openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 -pass file:xbe.key -in default.xbe -out default.xbe.enc
Hapus `patchprdn_*.enc` milik game lain. Kunci XBE (`openssl rand -hex 32`) dibuat terpisah dari kunci engine.

## 6. Repo dan workflow
- Repo publik: proyek (zip), `default.xbe.enc`, `port.env`, `.github/workflows/build.yml` dan `ekstrak.yml`.
- Repo private: tempat APK dan log (Releases). Harus punya minimal satu file.
- `port.env`: `NAMA=`, `XBE_SHA1=`, `REPO_PRIVATE=` (tanpa spasi).
- Secret: `PRDNXBE_KEY_B64`, `XBE_KEY`, `PRIVATE_TOKEN` (Contents: read and write ke repo private).
  Opsional: `KEYSTORE64`, `BLACK_KEYSTORE_PASSWORD`, `BLACK_KEY_ALIAS`, `BLACK_KEY_PASSWORD`.

## 7. Build dan perbaikan
1. Jalankan `ekstrak`, lalu `build`.
2. Gagal rekompilasi: baca `recomp.log`. Gagal build: baca `build.log`.
3. Nilai 0 dari `ensure_symbols.py` berarti fungsi belum dikenali. Cari alamatnya di XBE, masukkan ke `OVERRIDES`.
4. Crash di HP: baca laporan bug dan `crash_<tanggal>.txt`.
5. Urutan uji: boot, video, menu, level pertama, kontrol, suara, simpan/muat.
6. Satu perubahan per build, catat hasilnya.
