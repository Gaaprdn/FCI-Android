# FCI-Android (`FarCry Instincts` → `PrdnXBE`)

Porting **FarCry Instincts** (Original Xbox, XDK `1.0.5849`) ke Android & Linux memakai engine **PrdnXBE** dengan build otomatis lewat **GitHub Actions publik**.

> Repositori ini **tidak memuat** aset game, `default.xbe`, hasil rekompilasi, password, file key, maupun keystore.

## Cara Pakai dari HP (Tanpa PC)
1. **Upload `.zip`** (apa saja namanya) ke repo atau atur secret `ENGINE_ZIP_URL` / `GAME_ZIP_URL`. Skrip `.github/scripts/extract_all_zips.sh` otomatis mengekstrak semua `*.zip` tanpa nama khusus.
2. **GitHub Actions Secrets** sudah disiapkan di **Settings → Secrets and variables → Actions**:
   - `PRDNXBE_KEY_B64` (kunci engine `PrdnXBE`)
   - `KEYSTORE64`, `BLACK_KEYSTORE_PASSWORD`, `BLACK_KEY_ALIAS`, `BLACK_KEY_PASSWORD` (signing APK release)
3. Buka tab **Actions** → **`Build FarCry Instincts (PrdnXBE)`** → **Run workflow** → pilih:
   - **Build 1 — Linux (Vulkan)**
   - **Build 2 — Android APK (`arm64-v8a`)**
4. Setelah selesai, unduh APK dari bagian **Artifacts** → `farcry-instincts-apk`.

Lihat roadmap lengkap di [roadmap.md](./roadmap.md).
