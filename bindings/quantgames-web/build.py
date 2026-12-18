# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""QuantGames as one web page: the games' C files (bindings/flipper/qgames.c, qg_play.c, qg_draw.c) with this
folder's canvas and shell, built as WebAssembly by clang (no C library, no Emscripten) and put into page.html as
base64: dist/quantgames.html opens from a disk or a web server, with nothing else beside it. index.html in this
folder is the same page for docs.qnative.site, where tools/build_docs_site.py puts it at quantgames/: with the
site's analytics script and its links. It is kept in the repository, as libqarm.wasm is, so that the site builds
without clang.

  python3 bindings/quantgames-web/build.py            the page
  python3 bindings/quantgames-web/build.py site       index.html again, after a change to the games or the page
  python3 bindings/quantgames-web/build.py font DIR   qg_font.h again, from the X fonts 6x10.bdf and 5x7.bdf in DIR
"""
import base64
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAMES = os.path.join(os.path.dirname(HERE), "flipper")
SOURCES = [os.path.join(GAMES, f) for f in ("qgames.c", "qg_play.c", "qg_draw.c")] + \
          [os.path.join(HERE, f) for f in ("qg_canvas.c", "qg_web.c")]


def font(bdf, name, width, height):
    """the glyphs 32 to 126 of a fixed-width BDF font as rows of bits, the leftmost point the highest bit"""
    glyphs, ascent, code, rows = {}, None, None, None
    for line in open(bdf, encoding="latin-1"):
        w = line.split()
        if not w:
            continue
        if w[0] == "FONT_ASCENT":
            ascent = int(w[1])
        elif w[0] == "ENCODING":
            code = int(w[1])
        elif w[0] == "BBX":
            assert (int(w[1]), int(w[2])) == (width, height), line
        elif w[0] == "BITMAP":
            rows = []
        elif w[0] == "ENDCHAR":
            glyphs[code], rows = rows, None
        elif rows is not None:
            rows.append(int(w[0], 16))
    out = [f"static const uint8_t {name}_ROWS[95 * {height}] = {{"]
    for c in range(32, 127):
        assert len(glyphs[c]) == height, c
        out.append("    " + ", ".join(f"0x{r:02x}" for r in glyphs[c]) + f", /* {chr(c)} */".replace("/* \\ */", "/* backslash */"))
    out.append("};")
    out.append(f"static const qg_font {name} = {{{width}, {height}, {ascent}, {name}_ROWS}};")
    return "\n".join(out)


def write_font(directory):
    text = ["/* SPDX-License-" "Identifier: Apache-2.0",
            " * Made by build.py from the X Window System's \"fixed\" fonts 6x10 and 5x7, which are in the public domain",
            " * (\"Public domain font. Share and enjoy.\"): the characters 32 to 126, a byte for each row of points. */",
            "#ifndef QG_FONT_H", "#define QG_FONT_H", "#include <stdint.h>", "",
            "typedef struct {", "    int width, height, ascent;", "    const uint8_t *rows;", "} qg_font;", "",
            font(os.path.join(directory, "6x10.bdf"), "QG_FONT_6X10", 6, 10), "",
            font(os.path.join(directory, "5x7.bdf"), "QG_FONT_5X7", 5, 7), "", "#endif", ""]
    open(os.path.join(HERE, "qg_font.h"), "w").write("\n".join(text))


SITE_HEAD = '<script src="../assets/analytics.js"></script>'
SITE_FOOT = ('<nav class="about" aria-label="About"><a href="../runtimes/quantgames.html">Documentation</a>'
             '<a href="https://github.com/quantag/qnative-releases/releases/latest">Download</a>'
             '<a href="../index.html">QNative</a><a href="../reference/privacy.html">Privacy</a>'
             '<button type="button" data-consent-open>Cookie settings</button></nav>')


def page_of(wasm_base64, site):
    """page.html with the WebAssembly in it; site: with the analytics script and the links of docs.qnative.site"""
    page = open(os.path.join(HERE, "page.html"), encoding="utf-8").read()
    assert page.count("@WASM@") == 1 and page.count("<!--SITE_HEAD-->") == 1 and page.count("<!--SITE_FOOT-->") == 1
    page = page.replace("<!--SITE_HEAD-->", SITE_HEAD if site else "").replace("<!--SITE_FOOT-->", SITE_FOOT if site else "")
    return page.replace("@WASM@", wasm_base64)


def build(out_dir=None, site=False):
    """dist/quantgames.html and dist/quantgames.wasm (site: also index.html in this folder); the page's path, or
    None without clang for WebAssembly"""
    clang = shutil.which("clang")
    if not clang or not (shutil.which("wasm-ld") or any(shutil.which(f"wasm-ld-{v}") for v in range(14, 30))):
        return None
    out_dir = out_dir or os.path.join(HERE, "dist")
    os.makedirs(out_dir, exist_ok=True)
    wasm = os.path.join(out_dir, "quantgames.wasm")
    cmd = [clang, "--target=wasm32", "-O2", "-std=gnu11", "-nostdlib", "-ffreestanding", "-fno-builtin", "-Wall",
           "-Wextra", "-Werror", "-I", HERE, "-I", os.path.join(HERE, "libc"), "-I", GAMES, "-Wl,--no-entry",
           "-Wl,-z,stack-size=65536", "-o", wasm, *SOURCES]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(p.stderr)
    code = base64.b64encode(open(wasm, "rb").read()).decode()
    path = os.path.join(out_dir, "quantgames.html")
    open(path, "w", encoding="utf-8", newline="\n").write(page_of(code, False))
    if site:
        open(os.path.join(HERE, "index.html"), "w", encoding="utf-8", newline="\n").write(page_of(code, True))
    return path


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "font":
        write_font(sys.argv[2])
    else:
        made = build(site=sys.argv[1:] == ["site"])
        print(made or "skipped: clang with the wasm32 target and wasm-ld are needed")
