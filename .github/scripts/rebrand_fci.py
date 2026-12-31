#!/usr/bin/env python3
"""Rebrand extracted Spider-Man 2 PrdnXBE skeleton & patch headers to FarCry Instincts.

Designed to run inside GitHub Actions right after:
  1. extract_all_zips.sh (--stage core)
  2. buka.sh decryption  (--stage patch)

Uses only the Python 3 standard library. Safe to run multiple times (idempotent).
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

OLD_PKG = "Recomp.PrdnID.SpiderMan2"
NEW_PKG = "Recomp.PrdnID.FarCryInstincts"

OLD_PKG_PATH = "Recomp/PrdnID/SpiderMan2"
NEW_PKG_PATH = "Recomp/PrdnID/FarCryInstincts"

OLD_PKG_JNI = "Recomp_PrdnID_SpiderMan2"
NEW_PKG_JNI = "Recomp_PrdnID_FarCryInstincts"

OLD_TITLE = "Spider-Man 2"
NEW_TITLE = "FarCry Instincts"

OLD_DATA_DIR = "PrdnID/SpiderMan2"
NEW_DATA_DIR = "PrdnID/FarCryInstincts"

OLD_LIB_NAME = "street2"
NEW_LIB_NAME = "farcry_instincts"

OLD_PROJECT_NAME = "street2_android"
NEW_PROJECT_NAME = "farcry_instincts_android"

CLASS_RENAMES: list[tuple[str, str]] = [
    ("Street2Activity", "FarCryInstinctsActivity"),
    ("StreetScreen", "FarCryScreen"),
    ("StreetImport", "FarCryImport"),
]

TEXT_EXTENSIONS = {
    ".java",
    ".kt",
    ".xml",
    ".gradle",
    ".kts",
    ".pro",
    ".properties",
    ".json",
    ".txt",
    ".c",
    ".cpp",
    ".cc",
    ".cxx",
    ".h",
    ".hpp",
    ".inc",
    ".cmake",
}

SKIP_DIR_NAMES = {
    ".git",
    "_work",
    "sdk",
    "generated",
    "build",
    "build-linux",
    ".gradle",
}

AUDIT_PATTERN = re.compile(
    r"(spider[\s_-]?man|street2|activision|marvel)",
    re.IGNORECASE,
)


def is_text_file(path: Path) -> bool:
    if path.name == "CMakeLists.txt":
        return True
    return path.suffix.lower() in TEXT_EXTENSIONS


def read_text_utf8(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def write_if_changed(path: Path, original: str, updated: str, changed: list[str]) -> None:
    if updated != original:
        path.write_text(updated, encoding="utf-8")
        changed.append(str(path))


def apply_common_replacements(text: str, is_strings_xml: bool = False) -> str:
    # 1. Exact identifiers, packages, JNI prefixes, and data folders
    pairs: list[tuple[str, str]] = [
        (OLD_PKG, NEW_PKG),
        (OLD_PKG_PATH, NEW_PKG_PATH),
        (OLD_PKG_JNI, NEW_PKG_JNI),
        (OLD_DATA_DIR, NEW_DATA_DIR),
        (OLD_DATA_DIR.replace("/", "\\"), NEW_DATA_DIR.replace("/", "\\")),
        (OLD_PROJECT_NAME, NEW_PROJECT_NAME),
        ("SPIDER-MAN 2", "FARCRY INSTINCTS"),
        ("SPIDER-MAN2", "FARCRY INSTINCTS"),
        ("Spider-Man 2", NEW_TITLE),
        ("SpiderMan 2", NEW_TITLE),
        ("spider-man 2", "farcry instincts"),
        ("SpiderMan2", "FarCryInstincts"),
    ]
    for old, new in pairs:
        text = text.replace(old, new)

    # 2. Class names
    for old_cls, new_cls in CLASS_RENAMES:
        text = text.replace(old_cls, new_cls)

    # 3. Native library name references (AndroidManifest + Java)
    text = re.sub(
        r'(System\.loadLibrary\s*\(\s*")street2("\s*\))',
        rf"\1{NEW_LIB_NAME}\2",
        text,
    )
    text = re.sub(
        r'(<meta-data[^>]*android:name="android\.app\.lib_name"[^>]*android:value=")street2(")',
        rf"\1{NEW_LIB_NAME}\2",
        text,
    )
    text = re.sub(
        r'(<meta-data[^>]*android:value=")street2("[^>]*android:name="android\.app\.lib_name")',
        rf"\1{NEW_LIB_NAME}\2",
        text,
    )
    # Match library arrays such as: return new String[] { "street2" };
    text = re.sub(
        r'(\breturn\s+new\s+String\s*\[\s*\]\s*\{[^}]*)"street2"([^}]*\})',
        rf'\1"{NEW_LIB_NAME}"\2',
        text,
    )

    # 4. Publisher / display text inside Android strings.xml
    if is_strings_xml:
        text = re.sub(r"\bStreet2\b", NEW_TITLE, text)
        text = re.sub(r"\bstreet2\b", "farcry_instincts", text)
        text = re.sub(r"\bActivision\b", "Ubisoft", text)
        text = re.sub(r"\bMarvel\b", "Crytek", text)
        text = re.sub(r"\bTreyarch\b", "Crytek", text)
        text = re.sub(r"\bspiderman2\b", "farcryinstincts", text, flags=re.IGNORECASE)

    return text


def rebrand_cmake(root: Path, changed: list[str]) -> None:
    cmake_path = root / "CMakeLists.txt"
    if not cmake_path.is_file():
        return
    original = read_text_utf8(cmake_path)
    if original is None:
        return
    updated = original

    # Project name
    updated = updated.replace(OLD_PROJECT_NAME, NEW_PROJECT_NAME)

    # Output library / executable name
    updated = re.sub(
        r'(OUTPUT_NAME\s+)"?street2"?',
        rf"\1{NEW_LIB_NAME}",
        updated,
    )

    # Only switch PATCH path when patchprdn_farcryinstincts already exists;
    # otherwise keep pointing to patchprdn_spiderman2 so CI keeps building
    # until Point 2 (patchprdn_farcryinstincts.enc) is completed.
    if (root / "patchprdn_farcryinstincts").is_dir():
        updated = re.sub(
            r"(set\s*\(\s*PATCH\s+[^)]*?)patchprdn_spiderman2",
            r"\1patchprdn_farcryinstincts",
            updated,
        )
    else:
        if "patchprdn_spiderman2" in updated:
            print(
                "[rebrand] INFO: patchprdn_farcryinstincts/ belum ada; "
                "membiarkan PATCH tetap ke patchprdn_spiderman2 di CMakeLists.txt."
            )

    write_if_changed(cmake_path, original, updated, changed)


def rebrand_java_package_dir(root: Path, changed: list[str]) -> None:
    for lang in ("java", "kotlin"):
        base = root / "app" / "src" / "main" / lang
        old_dir = base / Path(OLD_PKG_PATH)
        new_dir = base / Path(NEW_PKG_PATH)
        if not old_dir.is_dir():
            continue

        new_dir.mkdir(parents=True, exist_ok=True)
        for item in sorted(old_dir.rglob("*")):
            if item.is_dir():
                continue
            rel = item.relative_to(old_dir)
            dest_rel = rel
            for old_cls, new_cls in CLASS_RENAMES:
                if dest_rel.stem == old_cls:
                    dest_rel = dest_rel.with_name(new_cls + dest_rel.suffix)
                    break
            dest = new_dir / dest_rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(item), str(dest))
            changed.append(f"MOVE {item} -> {dest}")

        # Remove now-empty old package directories
        for d in sorted(old_dir.rglob("*"), reverse=True):
            if d.is_dir():
                try:
                    d.rmdir()
                except OSError:
                    pass
        try:
            old_dir.rmdir()
        except OSError:
            pass

    # Also rename any matching class files that might already live in new_dir
    for lang in ("java", "kotlin"):
        new_dir = root / "app" / "src" / "main" / lang / Path(NEW_PKG_PATH)
        if not new_dir.is_dir():
            continue
        for old_cls, new_cls in CLASS_RENAMES:
            for ext in (".java", ".kt"):
                src = new_dir / f"{old_cls}{ext}"
                if src.is_file():
                    dst = new_dir / f"{new_cls}{ext}"
                    shutil.move(str(src), str(dst))
                    changed.append(f"MOVE {src} -> {dst}")


def rebrand_gradle_and_app_tree(root: Path, changed: list[str]) -> None:
    targets: list[Path] = []
    for name in ("build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts", "gradle.properties"):
        p = root / name
        if p.is_file():
            targets.append(p)
    app_dir = root / "app"
    if app_dir.is_dir():
        for dirpath, dirnames, filenames in os.walk(app_dir):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES]
            for fn in filenames:
                p = Path(dirpath) / fn
                if is_text_file(p):
                    targets.append(p)

    for p in targets:
        original = read_text_utf8(p)
        if original is None:
            continue
        is_strings = p.name == "strings.xml"
        updated = apply_common_replacements(original, is_strings_xml=is_strings)
        write_if_changed(p, original, updated, changed)


def apply_branding_assets(root: Path, changed: list[str]) -> None:
    branding_dir = root / "branding"
    if not branding_dir.is_dir():
        print("[rebrand] INFO: folder branding/ tidak ditemukan, melewati penggantian aset gambar.")
        return

    res_dir = root / "app" / "src" / "main" / "res"
    assets_dir = root / "app" / "src" / "main" / "assets"

    # Mipmap launcher icons (skip mipmap-anydpi* which contain adaptive XML icons)
    launcher_src = branding_dir / "ic_launcher.png"
    if launcher_src.is_file() and res_dir.is_dir():
        for mipmap in sorted(res_dir.glob("mipmap-*")):
            if not mipmap.is_dir():
                continue
            if mipmap.name.startswith("mipmap-anydpi"):
                stray_png = mipmap / "ic_launcher.png"
                if stray_png.is_file() and (mipmap / "ic_launcher.xml").is_file():
                    stray_png.unlink()
                    changed.append(f"DELETE {stray_png}")
                continue
            dst = mipmap / "ic_launcher.png"
            shutil.copy2(launcher_src, dst)
            changed.append(f"COPY {launcher_src} -> {dst}")

    launcher_round_src = branding_dir / "ic_launcher_round.png"
    if launcher_round_src.is_file() and res_dir.is_dir():
        for mipmap in sorted(res_dir.glob("mipmap-*")):
            if not mipmap.is_dir() or mipmap.name.startswith("mipmap-anydpi"):
                continue
            if (mipmap / "ic_launcher_round.png").is_file():
                dst = mipmap / "ic_launcher_round.png"
                shutil.copy2(launcher_round_src, dst)
                changed.append(f"COPY {launcher_round_src} -> {dst}")

    # Foreground & art drawables
    drawable_nodpi = res_dir / "drawable-nodpi"
    for name in ("ic_launcher_fg.png", "ic_launcher_art.png"):
        src = branding_dir / name
        if src.is_file() and res_dir.is_dir():
            drawable_nodpi.mkdir(parents=True, exist_ok=True)
            dst = drawable_nodpi / name
            shutil.copy2(src, dst)
            changed.append(f"COPY {src} -> {dst}")

    # Touch performance badge
    badge_src = branding_dir / "perf_sm_badge.png"
    if badge_src.is_file() and (assets_dir / "touch").is_dir():
        dst = assets_dir / "touch" / "perf_sm_badge.png"
        shutil.copy2(badge_src, dst)
        changed.append(f"COPY {badge_src} -> {dst}")


def rebrand_patch_identity_text(text: str) -> str:
    # Keep patch directory name safe; update macros and JNI/class references
    text = apply_common_replacements(text, is_strings_xml=False)

    # Update common PRDN_* identity macros in patch_identity.h
    macro_string_overrides = {
        "PRDN_TITLE": NEW_TITLE,
        "PRDN_APP_ID": NEW_PKG,
        "PRDN_CARD_SUBDIR": "FarCryInstincts",
        "PRDN_SHARED_DIR": "PrdnID/FarCryInstincts",
        "PRDN_MOVIES_DIR": "FarCryInstincts",
        "PRDN_PICTURES_DIR": "FarCryInstincts",
        "PRDN_DATA_NAME": "farcry_instincts",
    }
    for macro, value in macro_string_overrides.items():
        text = re.sub(
            rf'(#define\s+{macro}\s+)"[^"]*"',
            rf'\1"{value}"',
            text,
        )
    text = re.sub(
        r'(#define\s+PRDN_TITLE_W\s+)L"[^"]*"',
        rf'\1L"{NEW_TITLE}"',
        text,
    )
    return text


def rebrand_patch_and_engine(root: Path, changed: list[str]) -> None:
    scan_dirs: list[Path] = []
    for p in sorted(root.glob("patchprdn_*")):
        if p.is_dir():
            scan_dirs.append(p)
    engine_dir = root / "prdnxbe"
    if engine_dir.is_dir():
        scan_dirs.append(engine_dir)

    if not scan_dirs:
        print("[rebrand] INFO: tidak ada folder patchprdn_*/ atau prdnxbe/ untuk di-rebrand.")
        return

    for base in scan_dirs:
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES]
            for fn in filenames:
                p = Path(dirpath) / fn
                if not is_text_file(p):
                    continue
                original = read_text_utf8(p)
                if original is None:
                    continue
                if p.name == "patch_identity.h":
                    updated = rebrand_patch_identity_text(original)
                else:
                    updated = apply_common_replacements(original, is_strings_xml=False)
                write_if_changed(p, original, updated, changed)


def audit_remaining(root: Path, roots_to_scan: list[Path]) -> None:
    hits: list[str] = []
    for base in roots_to_scan:
        if not base.exists():
            continue
        files = [base] if base.is_file() else []
        if base.is_dir():
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES]
                for fn in filenames:
                    p = Path(dirpath) / fn
                    if is_text_file(p):
                        files.append(p)
        for p in files:
            content = read_text_utf8(p)
            if content is None:
                continue
            for idx, line in enumerate(content.splitlines(), start=1):
                if "patchprdn_spiderman2" in line:
                    continue
                if AUDIT_PATTERN.search(line):
                    hits.append(f"  {p}:{idx}: {line.strip()[:140]}")
                    if len(hits) >= 40:
                        break
            if len(hits) >= 40:
                break
        if len(hits) >= 40:
            break

    if hits:
        print(f"[rebrand] AUDIT: masih ada sisa referensi Spider-Man 2 / Street2 ({len(hits)}+ baris):")
        for h in hits:
            print(h)
    else:
        print("[rebrand] AUDIT: bersih, tidak ada sisa referensi Spider-Man 2 / Street2 di file teks yang dipindai.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebrand PrdnXBE Spider-Man 2 skeleton to FarCry Instincts.")
    parser.add_argument(
        "--stage",
        choices=("core", "patch", "all"),
        default="all",
        help="Tahap rebranding yang dijalankan.",
    )
    parser.add_argument(
        "--root",
        default=".",
        help="Root directory proyek (default: direktori saat ini).",
    )
    args = parser.parse_args()
    root = Path(args.root).resolve()
    changed: list[str] = []

    print(f"[rebrand] stage={args.stage} root={root}")

    if args.stage in ("core", "all"):
        rebrand_cmake(root, changed)
        rebrand_java_package_dir(root, changed)
        rebrand_gradle_and_app_tree(root, changed)
        apply_branding_assets(root, changed)
        audit_remaining(root, [root / "CMakeLists.txt", root / "app"])

    if args.stage in ("patch", "all"):
        rebrand_patch_and_engine(root, changed)
        audit_roots = [p for p in sorted(root.glob("patchprdn_*")) if p.is_dir()]
        if (root / "prdnxbe").is_dir():
            audit_roots.append(root / "prdnxbe")
        audit_remaining(root, audit_roots)

    print(f"[rebrand] Selesai. Total perubahan: {len(changed)}")
    for item in changed[:60]:
        print(f"  - {item}")
    if len(changed) > 60:
        print(f"  ... dan {len(changed) - 60} perubahan lainnya.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
