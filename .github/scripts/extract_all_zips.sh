#!/usr/bin/env bash
# Ekstrak SEMUA file .zip tanpa bergantung pada nama file tertentu.
# Pencarian dilakukan di direktori sumber (default: repo root & _work/downloads).
set -euo pipefail

DEST="${1:-_work/extracted}"
PASS="${PRDNXBE_PASSWORD:-}"
mkdir -p "$DEST"

mapfile -d '' ZIPS < <(
  find . _work/downloads -maxdepth 3 -type f -iname "*.zip" -not -path "./.git/*" -not -path "./_work/extracted/*" -print0 2>/dev/null || true
)

if [ "${#ZIPS[@]}" -eq 0 ]; then
  echo "Tidak ada file .zip ditemukan di workspace maupun _work/downloads."
  exit 0
fi

echo "Ditemukan ${#ZIPS[@]} file .zip untuk diekstrak."

for z in "${ZIPS[@]}"; do
  base="$(basename "$z")"
  # Buat subfolder aman berbasis hash agar nama zip berbeda tidak saling menimpa
  # dan tidak bergantung pada nama khusus file zip.
  tag="$(printf '%s' "$z" | sha256sum | cut -c1-12)"
  out="$DEST/$tag"
  mkdir -p "$out"
  echo "-> Mengekstrak: $base -> $out"

  # Coba ekstrak tanpa password dulu; jika terenkripsi dan secret tersedia, coba dengan password.
  if unzip -oq "$z" -d "$out" 2>/dev/null; then
    echo "   OK (tanpa password)"
  elif [ -n "$PASS" ] && unzip -oq -P "$PASS" "$z" -d "$out" 2>/dev/null; then
    echo "   OK (dengan password secret)"
  else
    echo "   GAGAL mengekstrak $base (file rusak atau password secret belum cocok)." >&2
    exit 1
  fi
done

# Deteksi otomatis default.xbe (tanpa peduli huruf besar/kecil atau nama zip asal)
if [ ! -f "assets/default.xbe" ]; then
  FOUND_XBE="$(find "$DEST" -type f -iname "default.xbe" | head -n 1 || true)"
  if [ -n "$FOUND_XBE" ]; then
    mkdir -p assets
    cp "$FOUND_XBE" assets/default.xbe
    echo "-> Terdeteksi default.xbe -> assets/default.xbe"
  fi
fi

# Deteksi otomatis folder SDK (jika belum ada di repo)
if [ ! -f "sdk/cmake/XbeRecomp.cmake" ]; then
  FOUND_CMAKE="$(find "$DEST" -type f -path "*/cmake/XbeRecomp.cmake" | head -n 1 || true)"
  if [ -n "$FOUND_CMAKE" ]; then
    SDK_SRC="$(dirname "$(dirname "$FOUND_CMAKE")")"
    mkdir -p sdk
    cp -a "$SDK_SRC/." sdk/
    echo "-> Terdeteksi SDK -> sdk/"
  fi
fi

# Deteksi otomatis file terenkripsi PrdnXBE / patch jika ikut ada di dalam zip
for enc in $(find "$DEST" -maxdepth 5 -type f \( -name "prdnxbe.enc" -o -name "patchprdn_*.enc" -o -name "kunci_password.enc" \) 2>/dev/null || true); do
  name="$(basename "$enc")"
  if [ ! -f "$name" ]; then
    cp "$enc" "./$name"
    echo "-> Terdeteksi $name -> ./$name"
  fi
done

echo "Ekstrak selesai."
