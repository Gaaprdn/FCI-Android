#!/usr/bin/env bash
# Ekstrak SEMUA file .zip tanpa bergantung pada nama file tertentu.
set -euo pipefail

DEST="${1:-_work/extracted}"
PASS="${PRDNXBE_PASSWORD:-}"
mkdir -p "$DEST"

# Cari hanya dari '.' agar _work/downloads tidak dipindai dua kali.
mapfile -d '' ZIPS < <(
  find . -maxdepth 4 -type f -iname "*.zip" \
    -not -path "./.git/*" \
    -not -path "./_work/extracted/*" \
    -print0 2>/dev/null || true
)

if [ "${#ZIPS[@]}" -eq 0 ]; then
  echo "Tidak ada file .zip ditemukan."
  exit 0
fi

echo "Ditemukan ${#ZIPS[@]} file .zip untuk diekstrak."

for z in "${ZIPS[@]}"; do
  base="$(basename "$z")"
  tag="$(printf '%s' "$z" | sha256sum | cut -c1-12)"
  out="$DEST/$tag"
  mkdir -p "$out"
  echo "-> Mengekstrak: $base -> $out"

  if unzip -oq "$z" -d "$out" 2>/dev/null; then
    echo "   OK (tanpa password)"
  elif [ -n "$PASS" ] && unzip -oq -P "$PASS" "$z" -d "$out" 2>/dev/null; then
    echo "   OK (dengan password secret)"
  else
    echo "   GAGAL mengekstrak $base (file rusak atau password secret belum cocok)." >&2
    exit 1
  fi
done

# Deteksi otomatis default.xbe
if [ ! -f "assets/default.xbe" ]; then
  FOUND_XBE="$(find "$DEST" -type f -iname "default.xbe" | head -n 1 || true)"
  if [ -n "$FOUND_XBE" ]; then
    mkdir -p assets
    cp "$FOUND_XBE" assets/default.xbe
    echo "-> Terdeteksi default.xbe -> assets/default.xbe"
  fi
fi

# Deteksi otomatis folder SDK
if [ ! -f "sdk/cmake/XbeRecomp.cmake" ]; then
  FOUND_CMAKE="$(find "$DEST" -type f -path "*/cmake/XbeRecomp.cmake" | head -n 1 || true)"
  if [ -n "$FOUND_CMAKE" ]; then
    SDK_SRC="$(dirname "$(dirname "$FOUND_CMAKE")")"
    mkdir -p sdk
    cp -a "$SDK_SRC/." sdk/
    echo "-> Terdeteksi SDK -> sdk/"
  fi
fi

# Deteksi otomatis skeleton proyek (CMakeLists.txt, app/, gradle/, tools/)
# Sengaja TIDAK menyalin config/game.toml milik Spider-Man 2
if [ ! -f "CMakeLists.txt" ]; then
  FOUND_PROJ_CMAKE="$(find "$DEST" -maxdepth 6 -type f -name "CMakeLists.txt" \
    -not -path "*/sdk/*" -not -path "*/cmake/*" | head -n 1 || true)"
  if [ -n "$FOUND_PROJ_CMAKE" ]; then
    PROJ_SRC="$(dirname "$FOUND_PROJ_CMAKE")"
    echo "-> Terdeteksi proyek inti di: $PROJ_SRC"
    for item in CMakeLists.txt build.gradle settings.gradle gradle.properties gradlew gradlew.bat; do
      if [ -f "$PROJ_SRC/$item" ] && [ ! -f "./$item" ]; then
        cp "$PROJ_SRC/$item" "./$item"
        echo "   copy $item -> ./$item"
      fi
    done
    for dir in app gradle tools; do
      if [ -d "$PROJ_SRC/$dir" ] && [ ! -d "./$dir" ]; then
        cp -a "$PROJ_SRC/$dir" "./$dir"
        echo "   copy $dir/ -> ./$dir/"
      fi
    done
    # Kosongkan OVERRIDES Spider-Man 2 agar tidak masuk ke FarCry Instincts
    if [ -f "./tools/ensure_symbols.py" ]; then
      python3 -c 'import re; p="tools/ensure_symbols.py"; s=open(p).read(); s=re.sub(r"OVERRIDES\s*=\s*\{[^}]*\}", "OVERRIDES = {}", s); open(p,"w").write(s)'
      rm -f "./tools/game_hooks.toml"
    fi
    [ -f "./gradlew" ] && chmod +x "./gradlew"
  fi
fi

# Deteksi otomatis rebrand_fci.py, generate_fci_patch.py & folder branding/ dari .zip yang diunggah
FOUND_REBRAND="$(find "$DEST" -maxdepth 6 -type f -name "rebrand_fci.py" | head -n 1 || true)"
if [ -n "$FOUND_REBRAND" ]; then
  mkdir -p .github/scripts
  cp "$FOUND_REBRAND" .github/scripts/rebrand_fci.py
  chmod +x .github/scripts/rebrand_fci.py
  echo "-> Terdeteksi rebrand_fci.py -> .github/scripts/rebrand_fci.py"
fi

FOUND_PATCH_GEN="$(find "$DEST" -maxdepth 6 -type f -name "generate_fci_patch.py" | head -n 1 || true)"
if [ -n "$FOUND_PATCH_GEN" ]; then
  mkdir -p .github/scripts
  cp "$FOUND_PATCH_GEN" .github/scripts/generate_fci_patch.py
  chmod +x .github/scripts/generate_fci_patch.py
  echo "-> Terdeteksi generate_fci_patch.py -> .github/scripts/generate_fci_patch.py"
fi

FOUND_BRANDING="$(find "$DEST" -maxdepth 6 -type d -name "branding" | head -n 1 || true)"
if [ -n "$FOUND_BRANDING" ]; then
  mkdir -p branding
  cp -a "$FOUND_BRANDING/." branding/
  echo "-> Terdeteksi branding/ -> ./branding/"
fi

# Rebranding otomatis skeleton Spider-Man 2 -> FarCry Instincts (core)
if [ -f ".github/scripts/rebrand_fci.py" ] && { [ -f "CMakeLists.txt" ] || [ -d "app" ]; }; then
  python3 .github/scripts/rebrand_fci.py --stage core
fi

# Deteksi otomatis file terenkripsi PrdnXBE / patch & helper dekripsi
for f in $(find "$DEST" -maxdepth 6 -type f \( \
    -name "prdnxbe.enc" -o \
    -name "patchprdn_*.enc" -o \
    -name "kunci_password.enc" -o \
    -name "buka.sh" -o \
    -name "ambil_kunci.sh" \
  \) 2>/dev/null || true); do
  name="$(basename "$f")"
  if [ ! -f "$name" ]; then
    cp "$f" "./$name"
    echo "-> Terdeteksi $name -> ./$name"
  fi
done

echo "Ekstrak selesai."
