#!/bin/sh
# Buka engine dan patch. Pakai: sh buka.sh /lokasi/prdnxbe.key  atau  sh buka.sh (lalu ketik password)
set -eu
repo=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
set -- "${1:-}" "$repo" "$tmp"
. "$repo/ambil_kunci.sh"
cd "$repo"
# semua berkas harus bisa dibuka sebelum ada yang ditulis
for f in prdnxbe.enc patchprdn_*.enc; do
    openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 -pass "file:$KEY" -in "$f" -out "$tmp/${f%.enc}.tgz" 2>/dev/null && tar -tzf "$tmp/${f%.enc}.tgz" >/dev/null 2>&1 || { echo "Kunci salah atau $f rusak" >&2; exit 1; }
done
for t in "$tmp"/*.tgz; do tar -xzf "$t"; done
echo "Terbuka: prdnxbe/ dan patchprdn_*/"
