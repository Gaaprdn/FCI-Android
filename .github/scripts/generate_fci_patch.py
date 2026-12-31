#!/usr/bin/env python3
"""Generate a clean, neutral patchprdn_farcryinstincts/ directory from decrypted prdnxbe/ headers.

Runs inside GitHub Actions right after `buka.sh` decrypts `prdnxbe.enc` when
`patchprdn_farcryinstincts.enc` is not yet available.

- Never copies Spider-Man 2 gameplay patches (unlock_all, text_patch, camera_widen, etc.).
- Reads exact function signatures from `prdnxbe/` headers so generated neutral stubs compile cleanly.
- Points `CMakeLists.txt`'s `PATCH` variable to `patchprdn_farcryinstincts`.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

IDENTITY_DEFAULTS: dict[str, str] = {
    "PRDN_TITLE": '"FarCry Instincts"',
    "PRDN_TITLE_W": 'L"FarCry Instincts"',
    "PRDN_CARD_SUBDIR": '"FarCryInstincts"',
    "PRDN_SHARED_DIR": '"PrdnID/FarCryInstincts"',
    "PRDN_MOVIES_DIR": '"FarCryInstincts"',
    "PRDN_PICTURES_DIR": '"FarCryInstincts"',
    "PRDN_DATA_NAME": '"farcry_instincts"',
    "PRDN_MEDIA_PREFIX": '"fci_"',
    "PRDN_APP_ID": '"Recomp.PrdnID.FarCryInstincts"',
    "PRDN_CREDIT": '"FarCry Instincts Android Port (PrdnXBE)"',
    "PRDN_COMMUNITY_URL": '""',
    "PRDN_MORE_GAMES": "",
    "PRDN_FULLSCREEN": "0",
}

ENGINE_OWNED_MACROS: set[str] = {
    "PRDN_FULLSCREEN_CROP",
    "PRDN_FULLSCREEN_WIDEN",
}

PRDN_JNI_DEF = (
    "#define PRDN_JNI(name) "
    "Java_Recomp_PrdnID_FarCryInstincts_FarCryInstinctsActivity_##name"
)

HEADER_EXTS = {".h", ".hpp", ".hh", ".hxx"}

CALLBACK_DEFAULTS: dict[str, str] = {
    "HudUsesDepthTest": "return true;",
    "StencilShadowsBroken": "return false;",
    "StencilDarkenHalfWidth": "return false;",
    "SkyClearColor": "return 0;",
    "FixStencilVolumeConstants": "return false;",
    "WidenAspect": "return 0;",
    "MovieFlag": "return false;",
    "MoviePlaying": "return false;",
    "NoteMovieRead": "",
}


def default_return_body(ret_type: str, func_name: str) -> str:
    if func_name in CALLBACK_DEFAULTS:
        body = CALLBACK_DEFAULTS[func_name]
        if ret_type.strip() == "void":
            return ""
        return body

    rt = re.sub(r"\s+", " ", ret_type).strip()
    if rt == "void":
        return ""
    if rt == "bool":
        return "return false;"
    if rt.endswith("*"):
        return "return nullptr;"
    if rt in ("float", "double"):
        return "return 0.0f;" if rt == "float" else "return 0.0;"
    return "return 0;"


def collect_engine_defined_macros(engine_dir: Path) -> set[str]:
    defined: set[str] = set(ENGINE_OWNED_MACROS)
    for f in engine_dir.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in (HEADER_EXTS | {".c", ".cpp"}):
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for m in re.finditer(r"^\s*#\s*define\s+(PRDN_[A-Z0-9_]+)\b", text, re.MULTILINE):
            defined.add(m.group(1))
    return defined


def collect_prdn_macros(engine_dir: Path, old_patch_dir: Path | None) -> list[str]:
    names: set[str] = set(IDENTITY_DEFAULTS.keys()) | {"PRDN_JNI"}
    engine_defined = collect_engine_defined_macros(engine_dir)
    scan_roots = [engine_dir]
    if old_patch_dir and (old_patch_dir / "patch_identity.h").is_file():
        scan_roots.append(old_patch_dir / "patch_identity.h")

    for root in scan_roots:
        files = [root] if root.is_file() else [
            p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in (HEADER_EXTS | {".c", ".cpp"})
        ]
        for f in files:
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for m in re.finditer(r"\b(PRDN_[A-Z0-9_]+)\b", text):
                name = m.group(1)
                if name not in engine_defined:
                    names.add(name)
    return sorted(names)


def write_patch_identity_h(out_dir: Path, engine_dir: Path, old_patch_dir: Path | None) -> None:
    all_macros = collect_prdn_macros(engine_dir, old_patch_dir)
    extra_macros = [m for m in all_macros if m not in IDENTITY_DEFAULTS and m != "PRDN_JNI"]

    lines = [
        "#pragma once",
        "",
        "// FarCry Instincts (Original Xbox, XDK 1.0.5849, Title ID 0x55530008)",
        "// Generated cleanly for PrdnXBE without Spider-Man 2 patch code.",
        "",
    ]
    for macro, val in IDENTITY_DEFAULTS.items():
        if val == "":
            lines.append(f"#define {macro}")
        else:
            lines.append(f"#define {macro} {val}")
    lines.append(PRDN_JNI_DEF)

    if extra_macros:
        lines.append("")
        lines.append("// Additional PRDN_* macros referenced by engine headers (neutral defaults):")
        for macro in extra_macros:
            lines.append(f"#ifndef {macro}")
            lines.append(f'#define {macro} ""')
            lines.append("#endif")

    lines.append("")
    (out_dir / "patch_identity.h").write_text("\n".join(lines), encoding="utf-8")
    print(f"[fci-patch] wrote {out_dir / 'patch_identity.h'}")


def find_game_declarations(engine_dir: Path) -> list[tuple[str, str, str]]:
    """Find function declarations inside `namespace game` across prdnxbe/ headers."""
    found: dict[str, tuple[str, str, str]] = {}
    decl_re = re.compile(
        r"^\s*(?:extern\s+)?([A-Za-z_][A-Za-z0-9_:*&\s<>]*?)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^;{}]*)\)\s*;",
        re.MULTILINE,
    )

    for p in sorted(engine_dir.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in HEADER_EXTS:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if "namespace game" not in text:
            continue

        # Extract rough body of `namespace game { ... }` blocks
        for ns in re.finditer(r"namespace\s+game\s*\{", text):
            depth = 1
            i = ns.end()
            while i < len(text) and depth > 0:
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                i += 1
            body = text[ns.end() : i - 1]
            for m in decl_re.finditer(body):
                ret, name, params = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
                # Skip typedefs, returns, comments, or inline macros
                if ret.startswith(("typedef", "using", "return", "struct", "class")):
                    continue
                if name in CALLBACK_DEFAULTS or name.startswith("Movie"):
                    found[name] = (ret, name, params)

    return list(found.values())


def write_callbacks_cpp(out_dir: Path, engine_dir: Path) -> None:
    decls = find_game_declarations(engine_dir)
    by_name = {name: (ret, name, params) for ret, name, params in decls}

    # Guarantee required core callbacks exist even if header parsing misses one
    fallback_sigs = {
        "HudUsesDepthTest": ("bool", ""),
        "StencilShadowsBroken": ("bool", ""),
        "StencilDarkenHalfWidth": ("bool", ""),
        "SkyClearColor": ("uint32_t", ""),
        "WidenAspect": ("float", ""),
        "MovieFlag": ("bool", ""),
        "MoviePlaying": ("bool", ""),
    }
    for name, (ret, params) in fallback_sigs.items():
        if name not in by_name:
            by_name[name] = (ret, name, params)

    core_lines = [
        "#include <cstdint>",
        "",
        "// Neutral PrdnXBE callbacks for FarCry Instincts.",
        "// Signatures are matched from decrypted prdnxbe/ headers when present.",
        "namespace game {",
        "",
    ]
    movie_lines = [
        "#include <cstdint>",
        "",
        "// Neutral movie stubs for FarCry Instincts (Bink .bik detection TODO in Fase 5).",
        "namespace game {",
        "",
    ]

    for name in sorted(by_name.keys()):
        ret, _, params = by_name[name]
        # Strip default arguments in definitions
        clean_params = re.sub(r"\s*=\s*[^,]+", "", params).strip()
        # Ensure unnamed params don't break anything; unused named params are fine
        body = default_return_body(ret, name)
        fn_def = f"{ret} {name}({clean_params}) {{ {body} }}" if body else f"{ret} {name}({clean_params}) {{ }}"
        if name.startswith("Movie") or name == "NoteMovieRead":
            movie_lines.append(fn_def)
        else:
            core_lines.append(fn_def)

    core_lines.extend(["", "} // namespace game", ""])
    movie_lines.extend(["", "} // namespace game", ""])

    (out_dir / "game_callbacks.cpp").write_text("\n".join(core_lines), encoding="utf-8")
    (out_dir / "movie_stub.cpp").write_text("\n".join(movie_lines), encoding="utf-8")
    print(f"[fci-patch] wrote {out_dir / 'game_callbacks.cpp'} and {out_dir / 'movie_stub.cpp'} ({len(by_name)} callbacks)")


def update_cmake_patch_dir(root: Path, patch_name: str) -> None:
    cmake = root / "CMakeLists.txt"
    if not cmake.is_file():
        return
    original = cmake.read_text(encoding="utf-8")
    updated = re.sub(
        r"(set\(\s*PATCH\s+[^\n\)]*?)patchprdn_spiderman2",
        rf"\1{patch_name}",
        original,
    )
    if updated != original:
        cmake.write_text(updated, encoding="utf-8")
        print(f"[fci-patch] updated {cmake} PATCH -> {patch_name}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate clean patchprdn_farcryinstincts/ from prdnxbe/ headers.")
    parser.add_argument("--root", default=".", help="Repository root directory")
    parser.add_argument("--patch-name", default="patchprdn_farcryinstincts", help="Target patch folder name")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    engine_dir = root / "prdnxbe"
    old_patch_dir = root / "patchprdn_spiderman2"
    out_dir = root / args.patch_name

    if not engine_dir.is_dir():
        print("[fci-patch] INFO: prdnxbe/ tidak ditemukan, melewati pembuatan patch otomatis.")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    write_patch_identity_h(out_dir, engine_dir, old_patch_dir if old_patch_dir.is_dir() else None)
    write_callbacks_cpp(out_dir, engine_dir)
    update_cmake_patch_dir(root, args.patch_name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
