"""Right-to-left pages (Arabic): keep formulas written in running text left to right.

In an Arabic paragraph the Unicode bidi algorithm reorders a run such as "(1, 0, 0, 1)/√2" or "ad = 0" around
its spaces and commas, so the formula reads backwards. ltr_formulas() wraps every such run of the HTML text in
<bdi dir="ltr">, leaving alone tags, attributes, and elements that are already left to right (pre, code, svg,
.eq, .math, .mx, textarea). Used by edu/build.py and learn/build.py for the pages under /ar/.
"""
import re

ARABIC = "\u0600-\u06FF\u0750-\u077F\u0870-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF"
SKIP_TAGS = {"pre", "code", "svg", "textarea", "script", "style", "kbd", "bdi", "title"}
SKIP_CLASSES = {"eq", "math", "mx"}
VOID = {"br", "img", "input", "hr", "meta", "link", "source", "wbr", "col", "area", "base", "embed", "param", "track"}
RUN = re.compile(f"[^{ARABIC}]+")   # <sup> and <sub> stay inside a run: e<sup>iφ</sup> is one formula
# a run is a formula when it has a space, a comma or an operator between its pieces
FORMULA = re.compile(r"[\s,=+−×·/→←≈≤≥<>±⊗|]|&lt;|&gt;")
EDGE_PUNCT = ".,:;!?،؛«»“”\"' \t\n\u00a0\u200e\u200f"


def _wrap_runs(text):
    def one(m):
        s = m.group(0)
        start = len(s) - len(s.lstrip(EDGE_PUNCT))
        core = s[start:].rstrip(EDGE_PUNCT)
        while core and core.count("(") != core.count(")") and (core[-1] in "( " or core[0] in ") "):
            if core[-1] in "( ":
                core = core[:-1]
            else:
                core, start = core[1:], start + 1
        end = start + len(core)
        if not core or core.count("(") != core.count(")") or not FORMULA.search(core) or not re.search(r"[0-9A-Za-zα-ωΑ-Ω⟨⟩|√∑Σ½¼⅛²³⁰-⁹₀-₉]", core):
            return s
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9 .&;'’-]*", core) and not re.search(r"[0-9=+]", core):
            return s       # plain words such as "Google Analytics" are left to right already
        return s[:start] + '<bdi dir="ltr">' + core + "</bdi>" + s[end:]
    return RUN.sub(one, text)


def ltr_formulas(body):
    out, stack, pos = [], [], 0
    for m in re.finditer(r"<!--.*?-->|<(?!/?su[bp]>)[^>]+>", body, flags=re.S):
        text = body[pos:m.start()]
        out.append(text if any(sk for _, sk in stack) else _wrap_runs(text))
        tag = m.group(0)
        out.append(tag)
        pos = m.end()
        t = re.match(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)", tag)
        if not t:
            continue
        closing, name = t.group(1) == "/", t.group(2).lower()
        if name in VOID or tag.endswith("/>"):
            continue
        if closing:
            # pop to the matching element (the pages are well formed)
            for i in range(len(stack) - 1, -1, -1):
                if stack[i][0] == name:
                    del stack[i:]
                    break
            continue
        cls = re.search(r'class="([^"]*)"', tag)
        skip = name in SKIP_TAGS or 'dir="ltr"' in tag or bool(cls and SKIP_CLASSES & set(cls.group(1).split()))
        stack.append((name, skip))
    out.append(body[pos:] if any(s for _, s in stack) else _wrap_runs(body[pos:]))
    return "".join(out)
