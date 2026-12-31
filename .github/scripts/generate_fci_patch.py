#!/usr/bin/env python3
"""Generate a clean, neutral patchprdn_farcryinstincts/ directory from decrypted prdnxbe/ headers.

Runs inside GitHub Actions right after `buka.sh` decrypts `prdnxbe.enc` when
`patchprdn_farcryinstincts.enc` is not yet available.

- Never copies Spider-Man 2 gameplay patches (unlock_all, text_patch, camera_widen, etc.).
- Automatically stubs EVERY undefined `namespace game` function declared in `prdnxbe/` headers
  by including the declaring headers directly so all custom types and signatures match 100%.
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
SOURCE_EXTS = {".c", ".cpp", ".cc", ".cxx"}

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


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"//[^\n]*", "", text)
    return text


def default_return_body(ret_type: str, func_name: str) -> str:
    if func_name in CALLBACK_DEFAULTS:
        body = CALLBACK_DEFAULTS[func_name]
        if ret_type.strip() == "void":
            return ""
        return body

    rt = re.sub(r"\s+", " ", ret_type).strip()
    rt = re.sub(r"^(?:inline|extern|static|constexpr|const)\s+", "", rt).strip()
    if rt == "void":
        return ""
    if rt == "bool":
        return "return false;"
    if rt.endswith("*"):
        return "return nullptr;"
    if rt in ("float", "double"):
        return "return 0.0f;" if rt == "float" else "return 0.0;"
    if rt.endswith("&"):
        return "static thread_local " + rt[:-1].strip() + " dummy{}; return dummy;"
    if any(k in rt for k in ("std::", "vector", "string", "pair", "map", "optional", "span", "array", "FontImage")):
        return "return {};"
    if rt in ("int", "unsigned", "unsigned int", "long", "short", "char", "uint8_t", "uint16_t", "uint32_t", "uint64_t", "int8_t", "int16_t", "int32_t", "int64_t", "size_t", "uintptr_t", "intptr_t"):
        return "return 0;"
    return "return {};"


def collect_engine_defined_macros(engine_dir: Path) -> set[str]:
    defined: set[str] = set(ENGINE_OWNED_MACROS)
    for f in engine_dir.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in (HEADER_EXTS | SOURCE_EXTS):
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
            p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in (HEADER_EXTS | SOURCE_EXTS)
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


def extract_namespace_game_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    for ns in re.finditer(r"namespace\s+game\s*\{", text):
        depth = 1
        i = ns.end()
        while i < len(text) and depth > 0:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        if depth == 0:
            blocks.append(text[ns.end() : i - 1])
    return blocks


def collect_defined_game_funcs(engine_dir: Path) -> set[str]:
    """Find `game::Func(...) { ... }` definitions already implemented inside prdnxbe/."""
    defined: set[str] = set()
    def_in_ns_re = re.compile(
        r"([A-Za-z_][A-Za-z0-9_:*&\s<>]*?)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\([^;{}]*\)\s*(?:const\s*)?(?:noexcept\s*)?\{"
    )
    def_qual_re = re.compile(
        r"\bgame::([A-Za-z_][A-Za-z0-9_]*)\s*\([^;{}]*\)\s*(?:const\s*)?(?:noexcept\s*)?\{"
    )
    skip_words = {"if", "for", "while", "switch", "catch", "namespace", "struct", "class", "enum"}

    for p in sorted(engine_dir.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in (HEADER_EXTS | SOURCE_EXTS):
            continue
        try:
            raw = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if "game" not in raw:
            continue
        text = strip_comments(raw)
        for m in def_qual_re.finditer(text):
            defined.add(m.group(1))
        for body in extract_namespace_game_blocks(text):
            for m in def_in_ns_re.finditer(body):
                name = m.group(2)
                if name not in skip_words:
                    defined.add(name)
    return defined


def strip_nested_braces(text: str) -> str:
    """Keep only brace-depth-0 text inside a namespace body, replacing `{ ... }` with `{}`."""
    out: list[str] = []
    depth = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in ('"', "'") and depth == 0:
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                out.append(text[i])
                if text[i] == "\\" and i + 1 < n:
                    i += 1
                    out.append(text[i])
                elif text[i] == quote:
                    i += 1
                    break
                i += 1
            continue
        if ch == "{":
            if depth == 0:
                out.append(" {}\n")
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
        elif depth == 0:
            out.append(ch)
        i += 1
    return "".join(out)


def find_all_game_declarations(root: Path, engine_dir: Path) -> tuple[list[str], dict[str, tuple[str, str, str]]]:
    """Return (relative_header_includes, {func_name: (ret, name, params)}) for all declared game:: funcs.

    Generated stubs are marked weak (`PRDN_WEAK`) so any real strong definition in `prdnxbe/`
    overrides them cleanly at link time, avoiding false-positive skips from regex matching.
    """
    found: dict[str, tuple[str, str, str]] = {}
    includes: list[str] = []
    seen_inc: set[str] = set()

    decl_re = re.compile(
        r"^\s*(?:extern\s+)?([A-Za-z_][A-Za-z0-9_:*&\s<>]*?)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^;{}]*)\)\s*(?:noexcept\s*)?;",
        re.MULTILINE,
    )
    skip_ret_prefix = ("typedef", "using", "return", "struct", "class", "enum", "friend", "static_assert")
    skip_names = {"if", "for", "while", "switch", "return", "sizeof", "alignof"}

    for p in sorted(engine_dir.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in HEADER_EXTS:
            continue
        try:
            raw = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if "namespace game" not in raw:
            continue
        text = strip_comments(raw)
        matched_this_header = False
        for body in extract_namespace_game_blocks(text):
            top_level = strip_nested_braces(body)
            for m in decl_re.finditer(top_level):
                ret = re.sub(r"\s+", " ", m.group(1)).strip()
                name = m.group(2).strip()
                params = re.sub(r"\s+", " ", m.group(3)).strip()
                if ret.startswith(skip_ret_prefix) or name in skip_names:
                    continue
                if "inline " in f"{ret} ":
                    continue
                if name not in found:
                    found[name] = (ret, name, params)
                    matched_this_header = True
        if matched_this_header:
            rel = f"../{p.relative_to(root).as_posix()}"
            if rel not in seen_inc:
                seen_inc.add(rel)
                includes.append(rel)

    return includes, found


def sanitize_params(params: str) -> str:
    """Strip default arguments from parameter list."""
    if not params or params == "void":
        return ""
    return re.sub(r"\s*=\s*[^,]+", "", params).strip()


def write_callbacks_cpp(root: Path, out_dir: Path, engine_dir: Path) -> None:
    includes, by_name = find_all_game_declarations(root, engine_dir)

    # Guarantee required core callbacks exist even if header parsing misses one
    fallback_sigs = {
        "HudUsesDepthTest": ("bool", ""),
        "StencilShadowsBroken": ("bool", ""),
        "StencilDarkenHalfWidth": ("bool", ""),
        "SkyClearColor": ("uint32_t", ""),
        "WidenAspect": ("float", ""),
        "MovieFlag": ("bool", ""),
        "MoviePlaying": ("bool", ""),
        "FeProbeTick": ("void", ""),
        "NotePadA": ("void", "bool"),
    }
    for name, (ret, params) in fallback_sigs.items():
        if name not in by_name:
            by_name[name] = (ret, name, params)

    header_lines = [
        "#include <cstdint>",
        "#include <string>",
        "#include <vector>",
    ]
    for inc in includes:
        header_lines.append(f'#include "{inc}"')

    weak_lines = [
        "",
        "#if defined(__GNUC__) || defined(__clang__)",
        "#define PRDN_WEAK __attribute__((weak))",
        "#else",
        "#define PRDN_WEAK",
        "#endif",
    ]

    core_lines = list(header_lines) + weak_lines + [
        "",
        "// Auto-generated neutral PrdnXBE callbacks for FarCry Instincts.",
        "namespace game {",
        "",
    ]
    movie_lines = list(header_lines) + weak_lines + [
        "",
        "// Auto-generated neutral movie stubs for FarCry Instincts (Bink .bik TODO in Fase 5).",
        "namespace game {",
        "",
    ]

    for name in sorted(by_name.keys()):
        ret, _, params = by_name[name]
        clean_params = sanitize_params(params)
        body = default_return_body(ret, name)
        fn_def = (
            f"PRDN_WEAK {ret} {name}({clean_params}) {{ {body} }}"
            if body
            else f"PRDN_WEAK {ret} {name}({clean_params}) {{ }}"
        )
        if name.startswith("Movie") or name == "NoteMovieRead":
            movie_lines.append(fn_def)
        else:
            core_lines.append(fn_def)

    core_lines.extend(["", "} // namespace game", ""])
    movie_lines.extend(["", "} // namespace game", ""])

    (out_dir / "game_callbacks.cpp").write_text("\n".join(core_lines), encoding="utf-8")
    (out_dir / "movie_stub.cpp").write_text("\n".join(movie_lines), encoding="utf-8")
    print(f"[fci-patch] wrote {out_dir / 'game_callbacks.cpp'} and {out_dir / 'movie_stub.cpp'} ({len(by_name)} weak callbacks from {len(includes)} headers)")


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
    write_callbacks_cpp(root, out_dir, engine_dir)
    update_cmake_patch_dir(root, args.patch_name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
