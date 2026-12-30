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

# Deteksi otomatis file terenkripsi PrdnXBE / patch & helper dekripsi
for f in $(find "$DEST" -maxdepth 5 -type f \( \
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
