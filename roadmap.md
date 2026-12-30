# Roadmap Porting `FarCry Instincts` ke `PrdnXBE` (GitHub Actions Publik)

Dokumen ini memetakan langkah-langkah porting **FarCry Instincts** (Original Xbox) ke engine **PrdnXBE** (berbasis **Xbox XBE Recomp SDK**) dengan alur build menggunakan **GitHub Actions pada repositori publik**.

> **Catatan keamanan repositori publik**
> - Jangan pernah mengunggah `default.xbe`, aset game (`.fat`, `.dat`, `.bik`, `SOUNDS_DVD/`), hasil dekompilasi/rekompilasi (`generated/game/`), folder terbuka `prdnxbe/` dan `patchprdn_farcryinstincts/`, maupun password/file key ke repositori git.
> - Gunakan **GitHub Actions Secrets** untuk menyimpan kunci dekripsi dan sumber `default.xbe` (misalnya URL privat / secret). Pastikan password asli tidak pernah tertulis di file, commit, maupun log workflow.

---

## Ringkasan Teknis Hasil Analisis

| Komponen | `FarCry Instincts` (`default.xbe`) | Engine `PrdnXBE` (`spiderman2-source.zip`) |
| :--- | :--- | :--- |
| **Title / Title ID** | `FarCry Instincts` (`0x55530008`, NA / JP / RoW) | Netral per game lewat `patch_identity.h` |
| **Binary Asal** | `FarCry_XBox.exe` (x86 32-bit, NV2A, 64 MB RAM) | Recompiler x86 → C++ + host Vulkan/SDL3 |
| **Ukuran & Memory Map** | `6.68 MB` di disk · `ImageSize 7.00 MB` · Base `0x00010000` | — |
| **Entry & Kernel** | Entry `0x004AB7E0` · Kernel Thunk `0x005C69E0` (**153** ordinal `XBOXKRNL`) | Stub/implementasi kernel portabel |
| **Section Kode** | `.text` ~`5.19 MB` (`0x004F40C0`), total 34 section | Partisi file `x86_recomp.*.cpp` |
| **Versi XDK** | **`1.0.5849`** (`XAPILIB`, `D3D8`, `D3DX8`, `XGRAPHC`, `DSOUND`, `XONLINES`, `XVOICE`, `VOICMAIL`, `XBOXKRNL`, `LIBCMT`, `LIBCPMT`) | **`publik/sdk/xdk/5849/`** (`signatures.toml` + `layout.toml`) **cocok langsung** |
| **Middleware** | **Bink** (`.bik`), **WMA / Dolby / DirectSound** (`WMADEC`, `DSOUND`, `DOLBY`), **Lua** (`scripts/main.lua`, `%slua.dat`, `Xbox_GameCfg.Lua`, `Xbox_InputCfg.Lua`) | `prdnxbe/sound/`, deteksi movie (`MovieFlag()`), SDL3 / `mediandk` |
| **Arsitektur Lapisan** | — | **Core** (bebas) · **`prdnxbe/`** (`prdnxbe.enc`) · **`patchprdn_<game>/`** (`patchprdn_<game>.enc`) |

---

## Arsitektur Repositori Publik

```text
farcry-instincts-android/          # Repo publik (tanpa aset game & tanpa plaintext engine/patch)
├── .github/workflows/
│   └── build.yml                  # Pipeline GitHub Actions (Linux check + Android APK)
├── .gitignore                     # Wajib ignore: assets/, generated/, prdnxbe/, patchprdn_*/, *.key
├── CMakeLists.txt                 # Core: ganti target & nama PATCH -> patchprdn_farcryinstincts
├── app/                           # Core: Gradle, Java/Kotlin Activity, GameImporter
├── config/
│   ├── game.toml                  # Dihasilkan xbe_symbols (atau di-generate saat CI jika perlu)
│   └── simbol_manual.toml         # Daftar simbol manual hasil analisa default.xbe
├── tools/
│   ├── ensure_symbols.py          # Bersihkan OVERRIDES milik Spider-Man 2, isi alamat FarCry Instincts
│   ├── host_symbols.txt           # 263 simbol yang dipakai host PrdnXBE
│   └── game_hooks.toml            # Tempat semua [[hook]] agar tidak tertimpa xbe_symbols
├── prdnxbe.enc                    # Engine terenkripsi (sama dengan repo referensi)
├── patchprdn_farcryinstincts.enc  # Patch khusus FarCry Instincts terenkripsi
├── buka.sh                        # Skrip dekripsi (baca dari env/secret di CI)
├── kunci.sh                       # Skrip enkripsi ulang setelah update patch/engine
└── ambil_kunci.sh                 # Helper pengambilan kunci
```

### Secrets yang Disiapkan di GitHub Actions

Simpan di **Settings → Secrets and variables → Actions**:
- `PRDNXBE_KEY_B64` (atau `PRDNXBE_PASSWORD`): kunci/password untuk membuka `prdnxbe.enc` dan `patchprdn_farcryinstincts.enc`.
- `XBE_SOURCE_URL` / metode privat: hanya jika `default.xbe` diambil otomatis saat build CI (tetap jangan pernah disimpan di repo publik atau di-upload sebagai public artifact).
- `KEYSTORE_B64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`: untuk menandatangani APK release.

> Pastikan skrip di workflow **tidak mencetak** isi secret, tidak mengunggah `prdnxbe/`, `patchprdn_farcryinstincts/`, `assets/default.xbe`, atau `generated/game/` ke `actions/upload-artifact` di repo publik.

---

## Fase-Fase Porting

### Fase 1 — Setup Repositori Publik & Skeleton Core
- [ ] Buat repositori publik baru dari struktur proyek `private/spiderman2/`.
- [ ] Pasang `.gitignore` ketat sebelum commit pertama (`assets/`, `generated/`, `prdnxbe/`, `patchprdn_*/`, `*.key`, `*.xbe`, `*.iso`).
- [ ] Sesuaikan [CMakeLists.txt](file:///home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/a80481ce-9fca-4d40-8138-734df08548a4/scratch/engine/private/spiderman2/CMakeLists.txt):
  - Ubah `PATCH` menjadi `${CMAKE_CURRENT_SOURCE_DIR}/patchprdn_farcryinstincts`.
  - Ganti nama project & executable Linux (`street2_android` / `street2` → `farcry_instincts_android` / `farcry_instincts`).
- [ ] Sesuaikan Gradle & package Android (`app/build.gradle`, `GameImporter.java`, Activity) ke ID baru, misalnya `Recomp.PrdnID.FarCryInstincts`.
- [ ] Pastikan `prdnxbe.enc` memakai versi engine saat ini tanpa perubahan khusus game.

### Fase 2 — `config/game.toml` & Pemetaan Simbol XDK 5849
- [ ] Jalankan `xbe_symbols` terhadap `assets/default.xbe` memakai `sdk/xdk/5849/`:
  ```sh
  xbe_symbols assets/default.xbe sdk/xdk --library FarCryInstincts.dll --out config/game.toml
  ```
- [ ] Salin `tools/host_symbols.txt` (**263 simbol**).
- [ ] Salin `tools/ensure_symbols.py` lalu **kosongkan seluruh dictionary `OVERRIDES`** bawaan Spider-Man 2.
- [ ] Jalankan `python3 tools/ensure_symbols.py config/game.toml tools/host_symbols.txt`, lalu catat semua simbol yang masih bernilai `0`.
- [ ] Cari tangan alamat fungsi prioritas di `default.xbe` `FarCry Instincts` (masukkan ke `OVERRIDES` / `config/simbol_manual.toml`):
  - `D3DDevice_RunPushBuffer`, `D3DDevice_BeginPush`, `D3DDevice_EndPush`
  - `D3DDevice_Reset`, `D3DDevice_SetPalette`
  - `D3DDevice_LoadVertexShaderProgram`, `D3DDevice_SelectVertexShader`, `D3DDevice_SetVertexShaderInput`
  - `IDirectSoundBuffer_Pause`, `IDirectSoundBuffer_SetMode`
- [ ] Simpan semua `[[hook]]` masa depan di `tools/game_hooks.toml` agar aman saat `xbe_symbols` dijalankan ulang.

### Fase 3 — Buat `patchprdn_farcryinstincts/` & Enkripsi
- [ ] Buat folder `patchprdn_farcryinstincts/` (di luar tracking git, lalu bungkus jadi `patchprdn_farcryinstincts.enc`).
- [ ] Buat `patch_identity.h`:
  - `PRDN_TITLE`, `PRDN_TITLE_W` → `"FarCry Instincts"` / `L"FarCry Instincts"`
  - `PRDN_CARD_SUBDIR`, `PRDN_SHARED_DIR`, `PRDN_MOVIES_DIR`, `PRDN_PICTURES_DIR`
  - `PRDN_DATA_NAME`, `PRDN_MEDIA_PREFIX`
  - `PRDN_APP_ID` → `"Recomp.PrdnID.FarCryInstincts"`
  - `PRDN_JNI(name)` → sesuaikan dengan package & nama Activity baru
  - `PRDN_CREDIT`, `PRDN_COMMUNITY_URL`, `PRDN_MORE_GAMES`
- [ ] Implementasikan callback wajib `PrdnXBE` dengan nilai awal yang netral:
  - `HudUsesDepthTest()` → `true`
  - `StencilShadowsBroken()` → `false`
  - `StencilDarkenHalfWidth()` → `false` (uji dulu di game)
  - `SkyClearColor()` → `0`
  - `FixStencilVolumeConstants(...)` → `return false;`
  - `MovieFlag()`, `MoviePlaying()`, `NoteMovieRead(...)` + stub `Movie*` (seperti `movie_debug.cpp`)
- [ ] **Jangan menyalin** patch spesifik Spider-Man 2 (`camera_widen.cpp`, `unlock_all.cpp`, `text_patch.cpp`, `fifa_stub.cpp`, dll.).
- [ ] Enkripsi menjadi `patchprdn_farcryinstincts.enc` dengan kunci yang sama seperti `prdnxbe.enc`.

### Fase 4 — Pipeline GitHub Actions Publik (`.github/workflows/build.yml`)
Rancang 2 job agar iterasi cepat dan aman:

1. **Job `build-linux` (uji kompilasi & boot awal)**
   - Checkout repo publik + siapkan `sdk/` (clone `XboxXBE-Recomp`).
   - Dekripsi `prdnxbe.enc` & `patchprdn_farcryinstincts.enc` memakai GitHub Secret ke direktori kerja runner (tidak pernah dicetak ke log).
   - Ambil `assets/default.xbe` dari sumber privat sementara di runner.
   - Jalankan `xbe_symbols` + `ensure_symbols.py` + recompiler untuk menghasilkan `generated/game/`.
   - Cache dependency `FetchContent` (`SDL3`, `glslang`, `tomlplusplus`, `imgui`) dengan `actions/cache`.
   - Build target Linux (`Vulkan` + `Clang`/`Ninja`) untuk menangkap error simbol/link/header secepat mungkin.
   - Hapus folder sementara `prdnxbe/`, `patchprdn_farcryinstincts/`, `assets/`, dan `generated/` di step `if: always()`.

2. **Job `build-android` (hasilkan APK `arm64-v8a`)**
   - Jalankan setelah `build-linux` hijau (atau via `workflow_dispatch`).
   - Setup JDK + Android SDK/NDK + CMake/Ninja.
   - Dekripsi engine & patch dari Secret, siapkan `generated/game/`.
   - Jalankan `./gradlew assembleRelease` (pastikan flag `-Wl,-z,max-page-size=16384` di `CMakeLists.txt` tetap aktif untuk Android 15+).
   - **Upload hanya APK hasil build** (pastikan tidak ada `.xbe`, `.enc` terbuka, atau `generated/` ikut ter-upload).
   - Pertimbangkan: jika distribusi APK publik tidak boleh memuat kode game hasil rekompilasi, gunakan mekanisme import/build XBE atau simpan artifact APK di repo/storage privat.

### Fase 5 — First Boot, Video (Bink), Audio, Grafis & Input
- [ ] **Startup & File I/O**: verifikasi path Xbox (`D:\`, `T:\`, `Z:\`), pembacaan arsip `.fat` / `.dat`, dan stub offline untuk `XNET`, `XONLINE`, `XVOICE`, `VOICMAIL`.
- [ ] **Abaikan dulu `D:\ige.xbe`**: fokus penuh ke `default.xbe` single-player terlebih dahulu.
- [ ] **Bink Movies (`.bik`)**: `default.xbe` memuat banyak section `BINK*` (`Videos\Intro_FCI.bik`, `Videos\Crytek.bik`, dll.). Hubungkan deteksi pembacaan `.bik` ke `MovieFlag()` agar frame pace dan audio tidak terlalu cepat.
- [ ] **Audio (`DSOUND` + `WMADEC` + `DOLBY`)**: uji apakah efek suara & musik `D:\SOUNDS_DVD\` terdecode normal lewat `prdnxbe/sound/`. Catat jika `WMADEC` memerlukan penanganan tambahan.
- [ ] **Grafis Vulkan & Bayangan**: pantau `hud_diag.log` dan crash log untuk:
  - Shader terrain, air, dan efek `CastShadowMaps` / `RecvShadowMaps`.
  - Penyesuaian `HudUsesDepthTest()`, `StencilShadowsBroken()`, `StencilDarkenHalfWidth()`, dan `FixStencilVolumeConstants()` pada layar lebar.
- [ ] **Kontrol Sentuh FPS**: atur tata letak default dual-stick + aim/shoot/reload di launcher (`native/touch.cpp`) dan mapping `Xbox_InputCfg.Lua`.

### Fase 6 — Uji Vertical Slice, Optimasi & Promosi Patch
- [ ] Uji 1 alur penuh di HP Android: boot → cutscene Bink → menu → load map pertama → gerak/tembak/interaksi → audio → save/load.
- [ ] Optimasi frame pacing, kompilasi shader Vulkan (hindari stutter), dan penggunaan memori.
- [ ] Jika menemukan perbaikan yang bersifat **umum untuk semua game Xbox** (misalnya dukungan `WMADEC`, kompatibilitas NV2A/CryEngine, atau input FPS), baru naikkan ke `prdnxbe/` sesuai prosedur [PRDNXBE.md](file:///home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/a80481ce-9fca-4d40-8138-734df08548a4/scratch/engine/private/spiderman2/prdnxbe/PRDNXBE.md) dan naikkan `ENGINE_VERSION`.

---

## Checklist Cepat Sebelum Trigger GitHub Actions Pertama

- [ ] `.gitignore` memblokir semua aset game, `generated/`, `prdnxbe/`, `patchprdn_*/`, dan file key.
- [ ] `OVERRIDES` Spider-Man 2 sudah dibersihkan dari `tools/ensure_symbols.py`.
- [ ] `patch_identity.h` sudah memakai identitas `FarCry Instincts`.
- [ ] Callback wajib `PrdnXBE` sudah diimplementasikan dan dikemas ke `patchprdn_farcryinstincts.enc`.
- [ ] Secrets `PRDNXBE_*` sudah ditambahkan di GitHub repo settings.
- [ ] Workflow punya step cleanup `if: always()` dan tidak pernah mem-print secret ke log.
