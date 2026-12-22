# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""MR(O) to QISA 2.0, draft: the text form of MR(O) (mrolang.org, the language specification, section 3) compiled
into one text of the reference runtime (qisa2.py).

    import mro
    p = mro.compile('''
        qubits a, b
        mix on a
        link(pi/2) on a, b            # the CNOT, to a phase
        m = read_all
    ''')
    print(p.run(shots=10))            # [{'m': 0}, {'m': 3}, ...]

    python3 mro.py PROGRAM.mro [--data DATA.py] [--shots N] [--seed S] [--out TEXT.bin] [--cost]

A program takes its data from the host as a dictionary: a function for each `lift`, a Hamiltonian as a list of
(coefficient, Pauli string) for `evolve`, numbers for names in angles, host functions for the lines of a
condition. A letter stays a letter: R(P, t) and M(P) become entries R and M. A word of the MR(O) vocabulary becomes
the vocabulary word of QISA 2.0 with the same normative expansion (spread, read_all, zero_mark, reflect, evolve),
an entry O (mark(O), O.bit), or the letters of its expansion (mix, mark, had, link, check, parity). inv, ctrl
and powers become the flags and powers of entries; a named word becomes a word of the text; `for` unrolls;
`if` becomes an entry IF. A line of a condition that computes on the host (E = energy_of(m)) is kept and
evaluated on the bits of each run.

What this version takes: phrases. A `task` is a dialogue of the host; the tasks of the vocabulary are in
tasks.py. iqft and qft are the words IQFT and QFT of QISA 2.0, whose phase and bit order the draft fixes.
"""
import builtins
import math
import re
import sys

import qisa2 as q
from qisa2 import Entry, Text, Oracle, R, M, O, W, IF, CTRL, INV, STD, PHASE, BIT, EQ, RULE, NOT

PI = math.pi


class MroError(Exception):
    """The program is outside the text form, with the line."""


TOKEN = re.compile(r"\s*(?:(#[^\n]*)|(\d+(?:\.\d+)?)|([A-Za-z_][A-Za-z0-9_.]*)|(\.\.|->|<=|>=|[()\[\],;:=^+\-*/])|(\S))")
ASK = "an asking text runs forward: it stands in the main text"


def logical_lines(src):
    """(line number, [tokens]) for each statement line; an indented line continues the line above, behind '\\n'."""
    out = []
    for no, raw in enumerate(src.splitlines(), 1):
        toks = []
        for m in TOKEN.finditer(raw):
            com, num, name, sym, bad = m.groups()
            if bad:
                raise MroError("line %d: the sign %r" % (no, bad))
            if com is None and (num or name or sym):
                toks.append(num or name or sym)
        if not toks:
            continue
        if raw[:1] in " \t" and out:
            out[-1][1].extend(["\n"] + toks)
        else:
            out.append((no, toks))
    return out


def dedent(src):
    lines = [l for l in src.splitlines() if l.strip() and not l.strip().startswith("#")]
    pad = min((len(l) - len(l.lstrip()) for l in lines), default=0)
    return "\n".join(l[pad:] if len(l) - len(l.lstrip()) >= pad else l for l in src.splitlines())


class Program:
    """The compiled program: text (a qisa2.Text), registers (name -> qubits), bits (name -> classical bits),
    host (the lines the host evaluates after a run)."""

    def __init__(self, text, registers, bits, host, data):
        self.text, self.registers, self.bits, self.host, self.data = text, registers, bits, host, data

    def values(self, word):
        """The named values of one run from its classical bits."""
        res = {}
        for name, cl in self.bits.items():
            if not name.startswith("."):
                res[name] = sum((word >> c & 1) << i for i, c in enumerate(cl))
        for tests, name, fn in self.host:
            if all(t(res) for t in tests):
                res[name] = fn(res)
        return res

    def run(self, shots=1, seed=None, engine="fast"):
        return [self.values(int(w)) for w in q.QRUN(self.text, shots, seed=seed, engine=engine)[0]]

    def cost(self):
        return q.QCOST(self.text)


class Compiler:
    def __init__(self, data):
        self.data = dict(data or {})
        self.reg, self.order = {}, []            # registers, qubits in the order of declaration
        self.bits, self.clbits = {}, 0
        self.oracles, self.oracle_id = [], {}
        self.words = [[]]                        # words[0]: the main text
        self.same = {}                           # a word's entries -> its number
        self.named, self.templates = {}, {}      # word name -> (word id | None, entries, asking); name -> (param, tokens)
        self.vars = {}
        self.host = []
        self.t, self.i, self.line = [], 0, 0

    # ------------------------------------------------------------ tokens
    def fail(self, msg):
        raise MroError("line %d: %s" % (self.line, msg))

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else None

    def take(self, want=None):
        tok = self.peek()
        if tok is None or (want is not None and tok != want):
            self.fail("%s expected, %s found" % (want or "more text", "the end of the line" if tok is None else repr(tok)))
        self.i += 1
        return tok

    def skip_nl(self):
        while self.peek() == "\n":
            self.i += 1

    @staticmethod
    def is_name(tok):
        return tok is not None and re.match(r"[A-Za-z_]", tok) is not None

    # ------------------------------------------------------------ expressions
    def expr(self):
        v = self.sum()
        return v

    def sum(self):
        v = self.product()
        while self.peek() in ("+", "-"):
            op = self.take()
            w = self.product()
            v = v + w if op == "+" else v - w
        return v

    def product(self):
        v = self.unary()
        while self.peek() in ("*", "/"):
            op = self.take()
            w = self.unary()
            v = v * w if op == "*" else v / w
        return v

    def unary(self):
        if self.peek() == "-":
            self.take()
            return -self.unary()
        v = self.atom()
        if self.peek() == "^":
            self.take()
            v = v ** self.unary()
        return v

    def atom(self):
        tok = self.take()
        if tok == "(":
            v = self.sum()
            self.take(")")
            return v
        if tok[0].isdigit():
            return float(tok) if "." in tok else int(tok)
        if tok == "pi":
            return PI
        if tok in self.vars:
            return self.vars[tok]
        fns = {"sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "asin": math.asin, "acos": math.acos,
               "floor": math.floor, "round": round}
        if tok in fns or (callable(self.data.get(tok)) and self.peek() == "("):
            self.take("(")
            v = self.sum()
            self.take(")")
            return (fns.get(tok) or self.data[tok])(v)
        if tok in self.data and isinstance(self.data[tok], (int, float)):
            return self.data[tok]
        self.fail("the name %r stands for a number here: give it in the data" % tok)

    def whole(self, what):
        v = self.unary()
        if abs(v - round(v)) > 1e-9:
            self.fail("%s is a whole number" % what)
        return int(round(v))

    # ------------------------------------------------------------ registers and bits
    def targets(self):
        """targets = target | name[range] | name[list], several after commas: a list of qubits."""
        qs = []
        while True:
            name = self.take()
            if name not in self.reg:
                self.fail("the register %r" % name)
            r = self.reg[name]
            if self.peek() == "[":
                self.take()
                a = self.whole("an index")
                if self.peek() == "..":
                    self.take()
                    b = self.whole("an index")
                    idx = list(range(a, b + 1))
                else:
                    idx = [a]
                    while self.peek() == ",":
                        self.take()
                        idx.append(self.whole("an index"))
                self.take("]")
                if any(not 0 <= k < len(r) for k in idx):
                    self.fail("an index of %s runs from 0 to %d" % (name, len(r) - 1))
                qs += [r[k] for k in idx]
            else:
                qs += r
            if self.peek() == "," and self.peek(1) in self.reg:
                self.take()
                continue
            if len(set(qs)) != len(qs):
                self.fail("a qubit stands once in a target list")
            return qs

    def on(self):
        if self.peek() == "on":
            self.take()
            return self.targets()
        return None

    def mask(self, qs, what):
        if list(qs) != sorted(qs):
            self.fail("%s takes its qubits in rising order" % what)
        return sum(1 << b for b in qs)

    def new_bits(self, name, n, index=None):
        if index is not None:
            if name not in self.bits or not 0 <= index < len(self.bits[name]):
                self.fail("the bit %s[%d]" % (name, index))
            return [self.bits[name][index]]
        if self.clbits + n > 64:
            self.fail("a text holds 64 classical bits")
        self.bits[name] = list(range(self.clbits, self.clbits + n))
        self.clbits += n
        return self.bits[name]

    # ------------------------------------------------------------ words
    def support(self, entries):
        s = 0
        for e in entries:
            if e.flags & CTRL:
                s |= 1 << e.c
            if e.kind in (R, M, O):
                s |= e.x | e.z
            elif e.kind == W and e.flags & STD:
                s |= e.x
                if q.word_arg_is_word(e.n) and e.n != q.EVOLVE:
                    s |= self.support(self.words[e.p])
            elif e.kind == W:
                s |= self.support(self.words[e.n])
        return s

    @staticmethod
    def asking(entries):
        return any(e.kind in (M, IF) or (e.kind == W and e.flags & STD and e.n >= 32) for e in entries)

    def word_of(self, entries):
        if self.asking(entries):
            self.fail(ASK)
        if len(entries) == 1 and entries[0].kind == W and not entries[0].flags and entries[0].t == 1.0:
            return entries[0].n
        key = tuple((e.kind, e.flags, e.n, e.c, e.p, e.t, e.x, e.z) for e in entries)
        if key not in self.same:
            self.words.append(list(entries))
            self.same[key] = len(self.words) - 1
        return self.same[key]

    def inverse(self, entries):
        if self.asking(entries):
            self.fail("inv takes a turning text, made of R alone")
        out = []
        for e in reversed(entries):
            if e.kind == R:
                out.append(Entry(R, e.flags, e.n, e.c, e.p, -e.t, e.x, e.z))
            else:
                out.append(Entry(e.kind, e.flags ^ INV, e.n, e.c, e.p, e.t, e.x, e.z))
        return out

    def control(self, c, entries):
        if self.asking(entries):
            self.fail("ctrl takes a turning text, made of R alone")
        if self.support(entries) >> c & 1:
            self.fail("the control stands outside the text it controls")
        if all(not e.flags & CTRL for e in entries):
            return [Entry(e.kind, e.flags | CTRL, e.n, c, e.p, e.t, e.x, e.z) for e in entries]
        return [Entry(W, CTRL, self.word_of(entries), c, 0, 1.0)]

    def power(self, entries, r):
        if r < 0:
            return self.power(self.inverse(entries), -r)
        if r == 0:
            return []
        if r == 1:
            return entries
        if len(entries) == 1 and entries[0].kind == W and not entries[0].flags & STD:
            e = entries[0]
            return [Entry(W, e.flags, e.n, e.c, e.p, e.t * r, e.x, e.z)]
        return [Entry(W, 0, self.word_of(entries), 0, 0, float(r))]

    # ------------------------------------------------------------ letters
    def pauli(self):
        """The crown of a letter: its symbols, or its sites as (axis, qubits)."""
        tok = self.take()
        if re.fullmatch(r"[IXYZ]+", tok):
            while self.peek() is not None and re.fullmatch(r"[IXYZ]+", self.peek()):
                tok += self.take()
            return tok, None
        sites = []
        while True:
            m = re.fullmatch(r"([XYZ])_(\w+)", tok)
            if not m:
                self.fail("a Pauli string is a word over I, X, Y, Z, or sites such as Z_sys")
            name = m.group(2)
            if name in self.reg:
                qs = self.reg[name]
            elif name in self.vars:
                qs = [self.order[int(self.vars[name])]]
            else:
                self.fail("the site %r names a register or a number of a qubit" % tok)
            sites.append((m.group(1), qs))
            if self.peek() is not None and re.fullmatch(r"[XYZ]_\w+", self.peek()):
                tok = self.take()
            else:
                return None, sites

    def crowns(self, word, sites, qs):
        """The (x, z) masks of the letters a crown gives: one, or one for each target of a single symbol."""
        def xz(axis, b):
            return (b if axis in "XY" else 0, b if axis in "YZ" else 0)
        if sites is not None:
            if qs is not None:
                self.fail("a crown of sites carries its own qubits")
            x = z = 0
            for axis, sq in sites:
                for b in sq:
                    if (x | z) >> b & 1:
                        self.fail("a qubit stands once in a crown")
                    dx, dz = xz(axis, 1 << b)
                    x, z = x | dx, z | dz
            return [(x, z)]
        if qs is None:
            qs = self.order[:len(word)] if len(word) > 1 else self.order
        if len(word) == 1 and word != "I":
            return [xz(word, 1 << b) for b in qs]
        if len(word) == 1:
            return [(0, 0)]
        if len(word) != len(qs):
            self.fail("the crown %s has %d symbols for %d qubits" % (word, len(word), len(qs)))
        x = z = 0
        for axis, b in zip(word, qs):
            if axis != "I":
                dx, dz = xz(axis, 1 << b)
                x, z = x | dx, z | dz
        return [(x, z)]

    def measure(self, dest):
        """M(P) [on targets]: one letter, its bit in dest (a new name, or name[index])."""
        self.take("(")
        word, sites = self.pauli()
        self.take(")")
        cr = self.crowns(word, sites, self.on())
        if len(cr) != 1:
            self.fail("M asks one Pauli string: its bit is one bit")
        return [Entry(M, 0, self.dest(dest, 1)[0], 0, 0, 0.0, cr[0][0], cr[0][1])]

    def dest(self, dest, n):
        if dest is None:
            return self.new_bits(".%d" % self.clbits, n)
        name, index = dest
        return self.new_bits(name, n, index)

    # ------------------------------------------------------------ items
    def seq(self, stop=(")", ",", ";", None)):
        out = []
        while True:
            tok = self.peek()
            if tok in stop:
                return out
            if tok == "\n":
                self.take()
                continue
            out += self.item()

    def seq_arg(self):
        return self.seq(stop=(")", ",", None))

    def item(self):
        tok = self.take()
        if tok == "R" and self.peek() == "(":
            self.take()
            word, sites = self.pauli()
            self.take(",")
            t = float(self.expr())
            self.take(")")
            es = [Entry(R, 0, 0, 0, 0, t, x, z) for x, z in self.crowns(word, sites, self.on())]
        elif tok == "M" and self.peek() == "(":
            es = self.measure(None)
        elif tok == "inv":
            self.take("(")
            es = self.inverse(self.seq_arg())
            self.take(")")
        elif tok == "ctrl":
            self.take("(")
            c = self.targets()
            if len(c) != 1:
                self.fail("ctrl takes one qubit")
            self.take(",")
            es = self.control(c[0], self.seq_arg())
            self.take(")")
        elif tok == "(":
            es = self.seq_arg()
            self.take(")")
        elif tok == "for":
            return self.loop()
        elif self.is_name(tok):
            es = self.call(tok, None)
        else:
            self.fail("%r opens no statement" % tok)
        if self.peek() == "^":
            self.take()
            es = self.power(es, self.whole("a power"))
        return es

    def loop(self):
        name = self.take()
        if self.peek() == "in":
            self.take()
            if self.peek() in self.reg and self.peek(1) == ":":
                values = list(range(len(self.reg[self.take()])))
            else:
                a = self.whole("a bound")
                self.take("..")
                values = list(range(a, self.whole("a bound") + 1))
        else:
            values = list(range(len(self.order)))
        self.take(":")
        start, out, old = self.i, [], self.vars.get(name)
        if self.peek() == "\n":                  # the body is the block of lines that follow
            stop = (")", ",", ";", None)
        else:                                    # the body is the rest of its line
            stop = (")", ",", ";", "\n", None)
        end = start
        for v in values:
            self.i, self.vars[name] = start, v
            out += self.seq(stop)
            end = self.i
        if not values:
            depth = 0
            while self.peek() is not None and not (depth == 0 and self.peek() in stop):
                depth += {"(": 1, ")": -1}.get(self.take(), 0)
            end = self.i
        self.i = end
        if old is None:
            self.vars.pop(name, None)
        else:
            self.vars[name] = old
        return out

    def oracle(self, name):
        if name not in self.oracle_id:
            self.fail("%r is a Seal: O = lift(f, bits = n)" % name)
        return self.oracle_id[name]

    def oracle_reg(self, k, qs):
        n = self.oracles[k].in_bits
        if qs is None:
            fit = [r for r in self.reg.values() if len(r) == n]
            if len(fit) == 1:
                qs = fit[0]
            elif len(self.order) == n:
                qs = self.order
            else:
                self.fail("the Seal reads %d qubits: name them with `on`" % n)
        if len(qs) != n:
            self.fail("the Seal reads %d qubits, %d given" % (n, len(qs)))
        return self.mask(qs, "a Seal")

    def args_open(self):
        if self.peek() == "(":
            self.take()
            return True
        return False

    def reg_arg(self, had_paren, default_all=True):
        """A register as the argument of a word: word(reg), word on reg, or every qubit."""
        qs = None
        if had_paren:
            if self.peek() != ")":
                qs = self.targets()
            self.take(")")
        on = self.on()
        if qs is not None and on is not None:
            self.fail("the register stands once: as the argument or after `on`")
        qs = qs if qs is not None else on
        if qs is None:
            if not default_all:
                self.fail("a register expected")
            qs = list(self.order)
        return qs

    def grover_step(self, k, x, a_entries, zero):
        aw = self.word_of(a_entries)
        return [Entry(O, PHASE, k, 0, 0, PI, x, 0), Entry(W, STD, q.REFLECT, 0, aw, 0.0, zero, 0)]

    def call(self, name, dest):
        """A word of the vocabulary, a Seal's form, or a word of the program."""
        paren = self.args_open
        r = lambda x, z, t: Entry(R, 0, 0, 0, 0, t, x, z)
        std = lambda n, x, p=0, t=0.0, z=0: Entry(W, STD, n, 0, p, t, x, z)
        if name in ("mix", "had", "read", "spread", "read_all", "zero_mark", "iqft", "qft", "reset"):
            qs = self.reg_arg(paren())
            m = lambda what: self.mask(qs, what)
            if name == "mix":
                return [r(1 << b, 1 << b, PI / 4) for b in qs]
            if name == "had":
                return [e for b in qs for e in (r(0, 1 << b, PI / 2), r(1 << b, 1 << b, PI / 4))]
            if name == "spread":
                return [std(q.SPREAD, m("spread"))]
            if name == "zero_mark":
                return [std(q.ZERO_MARK, m("zero_mark"))]
            if name in ("iqft", "qft"):
                return [std(q.IQFT if name == "iqft" else q.QFT, m(name))]
            if name == "reset":
                return [std(q.RESET, m("reset"))]
            if name == "read":
                if len(qs) != 1:
                    self.fail("read asks one qubit; read_all asks a register")
                return [Entry(M, 0, self.dest(dest, 1)[0], 0, 0, 0.0, 0, 1 << qs[0])]
            return [std(q.READ, m("read_all"), p=self.dest(dest, len(qs))[0])]
        if name == "mark" and not (self.peek() == "(" and self.peek(1) in self.oracle_id):
            qs = self.reg_arg(paren())
            return [r(0, 1 << b, PI / 2) for b in qs]
        if name == "mark":
            self.take("(")
            k = self.oracle(self.take())
            self.take(")")
            return [Entry(O, PHASE, k, 0, 0, PI, self.oracle_reg(k, self.on()), 0)]
        if name in ("check", "parity"):
            qs = self.reg_arg(paren())
            if name == "check" and len(qs) != 2:
                self.fail("check asks the parity of two qubits")
            return [Entry(M, 0, self.dest(dest, 1)[0], 0, 0, 0.0, 0, sum(1 << b for b in qs))]
        if name == "link":
            self.take("(")
            t = float(self.expr())
            self.take(")")
            qs = self.on() or (self.order if len(self.order) == 2 else None)
            if qs is None or len(qs) != 2:
                self.fail("link takes two qubits: the control, then the target")
            c, x = 1 << qs[0], 1 << qs[1]
            return [r(x, 0, t / 2), r(x, c, -t / 2)]
        if name.endswith(".bit") or name.endswith(".bits"):
            k = self.oracle(name.rsplit(".", 1)[0])
            self.take("(")
            first = self.targets()
            ys = None
            if self.peek() == ",":
                self.take()
                ys = self.targets()
            self.take(")")
            xs = self.on() if ys is None else first
            ys = first if ys is None else ys
            if len(ys) != self.oracles[k].out_bits:
                self.fail("the Seal writes %d bits" % self.oracles[k].out_bits)
            return [Entry(O, BIT, k, 0, 0, 0.0, self.oracle_reg(k, xs), self.mask(ys, "a Seal"))]
        if name == "reflect":
            self.take("(")
            a = self.seq_arg()
            self.take(")")
            zero = self.support(a)
            return [std(q.REFLECT, zero, p=self.word_of(a))]
        if name == "evolve":
            self.take("(")
            terms = self.hamiltonian()
            self.take(",")
            tau = float(self.expr())
            steps = 1
            if self.peek() == ",":
                self.take()
                steps = self.whole("the number of steps")
            self.take(")")
            qs = self.on() or self.order
            h = []
            for c, word in terms:
                if len(word) > len(qs):
                    self.fail("the term %s is wider than its register" % word)
                x = z = 0
                for axis, b in zip(word, qs):
                    x |= (1 << b) if axis in "XY" else 0
                    z |= (1 << b) if axis in "YZ" else 0
                h.append(r(x, z, float(c)))
            if not h or steps < 1:
                self.fail("evolve takes a Hamiltonian of at least one term and a number of steps")
            self.words.append(h)
            return [std(q.EVOLVE, self.support(h), p=len(self.words) - 1, t=tau, z=steps)]
        if name == "grover":
            self.take("(")
            k = self.oracle(self.take())
            self.take(",")
            rounds = self.whole("the number of rounds")
            self.take(")")
            x = self.oracle_reg(k, self.on())
            sp = [std(q.SPREAD, x)]
            n = self.oracles[k].in_bits
            return sp + self.power(self.grover_step(k, x, sp, x), rounds) + [std(q.READ, x, p=self.dest(dest, n)[0])]
        if name == "amplify":
            self.take("(")
            a = self.seq_arg()
            self.take(",")
            k = self.oracle(self.take())
            self.take(",")
            rounds = self.whole("the number of rounds")
            self.take(")")
            x = self.oracle_reg(k, self.on())
            return a + self.power(self.grover_step(k, x, a, self.support(a)), rounds)
        if name == "qpe":
            self.take("(")
            u = self.seq_arg()
            self.take(",")
            ks = self.targets()
            self.take(")")
            x = self.mask(ks, "qpe")
            return [std(q.QPE, x, p=self.word_of(u)), std(q.READ, x, p=self.dest(dest, len(ks))[0])]
        if name in self.templates:
            param, toks = self.templates[name]
            self.take("(")
            if self.peek() in self.reg:
                self.fail("a word with a parameter takes a number")
            v = self.expr()
            self.take(")")
            save = (self.t, self.i, self.vars.get(param))
            self.t, self.i, self.vars[param] = toks, 0, v
            es = self.seq()
            if self.peek() is not None:
                self.fail("the word %s ends at %r" % (name, self.peek()))
            self.t, self.i = save[0], save[1]
            if save[2] is None:
                self.vars.pop(param, None)
            else:
                self.vars[param] = save[2]
            return es
        if name in self.named:
            wid, es, asking = self.named[name]
            if self.peek() == "on":
                self.fail("the word %s carries its own qubits" % name)
            if asking:
                return list(es)
            if wid is None:
                wid = self.word_of(es) if len(es) > 3 else -1
                self.named[name] = (wid, es, asking)
            return [Entry(W, 0, wid, 0, 0, 1.0)] if wid >= 0 else list(es)
        self.fail("the word %r: define it with `word %s = ...`" % (name, name))

    def hamiltonian(self):
        """H, or H - cI and H + cI with c a number of the data: the terms (coefficient, Pauli string)."""
        name = self.take()
        h = self.data.get(name)
        if not isinstance(h, (list, tuple)):
            self.fail("the Hamiltonian %r: give it in the data as a list of (coefficient, Pauli string)" % name)
        terms = [(float(c), str(p)) for c, p in h]
        if self.peek() in ("+", "-"):
            sign = 1.0 if self.take() == "+" else -1.0
            tok = self.take()
            if not tok.endswith("I") or tok[:-1] not in self.data:
                self.fail("a shift of the Hamiltonian reads cI, with the number c in the data")
            terms.append((sign * float(self.data[tok[:-1]]), "I"))
        return terms

    # ------------------------------------------------------------ conditions
    def cond(self):
        """Tests joined by `and`: the entries IF that open the body, and the same tests for the host."""
        eq_x = eq_z = 0
        rules, tests = [], []
        while True:
            if self.peek() == "(":
                self.take()
                names = [self.take()]
                while self.peek() == ",":
                    self.take()
                    names.append(self.take())
                self.take(")")
                self.take("=")
                self.take("(")
                vals = [self.whole("a value")]
                while self.peek() == ",":
                    self.take()
                    vals.append(self.whole("a value"))
                self.take(")")
                if len(names) != len(vals):
                    self.fail("as many values as names")
                pairs = list(zip(names, vals))
            else:
                name = self.take()
                if name in self.oracle_id:
                    self.take("(")
                    arg = self.take()
                    self.take(")")
                    if arg not in self.bits:
                        self.fail("the bits %r" % arg)
                    k = self.oracle_id[name]
                    if len(self.bits[arg]) != self.oracles[k].in_bits:
                        self.fail("the Seal reads %d bits" % self.oracles[k].in_bits)
                    rules.append((k, self.mask(self.bits[arg], "a Seal on bits")))
                    f = self.oracles[k].f
                    tests.append(lambda res, f=f, arg=arg: int(f(res[arg])) == 1)
                    pairs = []
                else:
                    v = 1
                    if self.peek() == "=":
                        self.take()
                        v = self.whole("a value")
                    pairs = [(name, v)]
            for name, v in pairs:
                if name not in self.bits:
                    self.fail("the bits %r" % name)
                cl = self.bits[name]
                if not 0 <= v < 1 << len(cl):
                    self.fail("%s holds %d bits" % (name, len(cl)))
                for i, c in enumerate(cl):
                    eq_x |= 1 << c
                    eq_z |= (v >> i & 1) << c
                tests.append(lambda res, name=name, v=v: res.get(name) == v)
            if self.peek() == "and":
                self.take()
                continue
            break
        heads = [Entry(IF, EQ, 0, 0, 0, 0.0, eq_x, eq_z)] if eq_x else []
        heads += [Entry(IF, RULE, 0, 0, k, 0.0, x, 0) for k, x in rules]
        return heads, tests

    def host_line(self):
        """name = host expression, to the end of the statement: kept for the host."""
        name = self.take()
        self.take("=")
        toks = []
        while self.peek() not in (";", "\n", None):
            toks.append(self.take())
        src = " ".join("**" if t == "^" else t for t in toks)
        env = {"pi": PI, "sqrt": math.sqrt, "min": min, "max": max, "abs": abs}
        env.update({k: v for k, v in self.data.items() if isinstance(k, str) and k.isidentifier()})
        try:
            code = builtins.compile(src, "<mro>", "eval")
        except SyntaxError:
            self.fail("the host line %s = %s" % (name, src))
        return name, lambda res, code=code, env=env: eval(code, {"__builtins__": {}}, dict(env, **res))

    def is_host_line(self):
        """name = expression of the host: the name on the right is a function of the data or a value of a run."""
        if not (self.is_name(self.peek()) and self.peek(1) == "="):
            return False
        nxt = self.peek(2)
        if nxt in ("M", "lift"):
            return False
        if self.is_name(nxt):
            base = nxt.rsplit(".", 1)[0]
            known = (nxt in self.named or nxt in self.templates or base in self.oracle_id or nxt in VOCABULARY)
            return not known
        return True

    def simple(self):
        """One statement of a body or of the main text: a sequence, or an assignment of a measurement or a call."""
        if self.is_name(self.peek()) and (self.peek(1) == "=" or (self.peek(1) == "[" and "=" in self.t[self.i:])):
            save = self.i
            name = self.take()
            index = None
            if self.peek() == "[":
                self.take()
                index = self.whole("an index")
                self.take("]")
            if self.peek() == "=":
                self.take()
                if index is None and name in self.bits:
                    self.fail("the bits %r are named once" % name)
                tok = self.take()
                if tok == "M":
                    return self.measure((name, index))
                if self.is_name(tok):
                    before = self.clbits
                    es = self.call(tok, (name, index))
                    if self.clbits == before and index is None and name not in self.bits:
                        self.fail("%s returns its state: a name takes bits, from M, read, read_all, parity, check, "
                                  "grover or qpe" % tok)
                    return es
                self.fail("a name takes the bits of M or of a word that asks")
            self.i = save
        return self.seq()

    def conditional(self):
        heads, tests = self.cond()
        self.take(":")
        body = []
        while True:
            self.skip_nl()
            if self.peek() is None:
                break
            if self.is_host_line():
                name, fn = self.host_line()
                self.host.append((tests, name, fn))
            else:
                body += self.simple()
            if self.peek() in (";", "\n"):
                self.take()
                continue
            break
        if not body:
            return []
        if any(e.kind == W and e.flags & STD and e.n >= 32 for e in body):
            self.fail("read_all stands in the main text, outside a condition; M asks inside one")
        out = body
        for h in reversed(heads):
            out = [Entry(IF, h.flags, len(out), 0, h.p, 0.0, h.x, h.z)] + out
        return out

    # ------------------------------------------------------------ statements
    def statement(self):
        tok = self.peek()
        main = self.words[0]
        if tok == "qubits":
            self.take()
            while True:
                name = self.take()
                if not self.is_name(name) or name in self.reg or name in VOCABULARY:
                    self.fail("the register name %r" % name)
                n = 1
                if self.peek() not in (",", ";", "\n", None):
                    n = self.whole("the size of a register")
                if n < 1 or len(self.order) + n > 64:
                    self.fail("a text of this draft holds 64 qubits")
                self.reg[name] = list(range(len(self.order), len(self.order) + n))
                self.order += self.reg[name]
                if self.peek() == ",":
                    self.take()
                    continue
                return
        if tok == "word":
            self.take()
            name = self.take()
            param = None
            if self.peek() == "(":
                self.take()
                param = self.take()
                self.take(")")
            self.take("=")
            if name in self.named or name in self.templates or name in VOCABULARY:
                self.fail("the word %r is defined once" % name)
            if param is not None:
                self.templates[name] = (param, self.t[self.i:])
                self.i = len(self.t)
                return
            es = self.seq(stop=(";", None))
            self.named[name] = (None, es, self.asking(es))
            return
        if tok == "task":
            self.fail("a task is a dialogue of the host: this compiler takes its phrases, and tasks.py runs the "
                      "tasks of the vocabulary")
        if tok == "if":
            self.take()
            main += self.conditional()
            return
        if self.is_name(tok) and self.peek(1) == "=" and self.peek(2) == "lift":
            name = self.take()
            self.i += 2
            self.take("(")
            fname = self.take()
            self.take(",")
            self.take("bits")
            self.take("=")
            n = self.whole("bits")
            out_bits = 1
            if self.peek() == ",":
                self.take()
                self.take("out")
                self.take("=")
                out_bits = self.whole("out")
            self.take(")")
            f = self.data.get(fname)
            if not callable(f):
                self.fail("the rule %r: give it in the data as a function" % fname)
            if name in self.oracle_id:
                self.fail("the Seal %r is lifted once" % name)
            self.oracle_id[name] = len(self.oracles)
            self.oracles.append(Oracle(f, n, out_bits, q.LIFT_CODE))
            return
        if self.is_host_line():
            name, fn = self.host_line()
            self.host.append(([], name, fn))
            return
        main += self.simple()

    def compile(self, src):
        for no, toks in logical_lines(dedent(src)):
            self.t, self.i, self.line = toks, 0, no
            while True:
                self.skip_nl()
                if self.peek() is None:
                    break
                self.statement()
                self.skip_nl()
                if self.peek() == ";":
                    self.take()
                    continue
                if self.peek() is not None:
                    self.fail("%r after the end of the statement" % self.peek())
        if not self.order:
            self.line = 0
            self.fail("a program opens with `qubits`")
        return Program(self.finish(), dict(self.reg), dict(self.bits), self.host, self.data)

    def finish(self):
        """The words in an order where each calls only words after it: the main text first."""
        calls = lambda es: [e.p if e.flags & STD else e.n for e in es
                            if e.kind == W and (not e.flags & STD or q.word_arg_is_word(e.n))]
        order, seen = [], set()

        def visit(w):                            # callees first
            if w in seen:
                return
            seen.add(w)
            for c in calls(self.words[w]):
                visit(c)
            order.append(w)
        visit(0)
        order.reverse()                          # main first, each caller before its callees
        new = {w: i for i, w in enumerate(order)}
        words = []
        for w in order:
            es = []
            for e in self.words[w]:
                if e.kind == W and not e.flags & STD:
                    e = Entry(W, e.flags, new[e.n], e.c, e.p, e.t, e.x, e.z)
                elif e.kind == W and q.word_arg_is_word(e.n):
                    e = Entry(W, e.flags, e.n, e.c, new[e.p], e.t, e.x, e.z)
                es.append(e)
            words.append(es)
        text = Text(len(self.order), self.clbits, words, list(self.oracles))
        q.validate(text)
        return text


VOCABULARY = ("mix", "mark", "had", "link", "read", "check", "spread", "read_all", "parity", "zero_mark", "reflect",
              "evolve", "iqft", "qft", "grover", "qpe", "amplify", "reset", "inv", "ctrl", "for", "if", "word", "task",
              "qubits", "R", "M", "on", "in", "and", "pi", "lift")


def compile(src, data=None):                     # noqa: A001 (the module's verb)
    """The program as a Program: its text, registers and bits."""
    try:
        return Compiler(data).compile(src)
    except q.Refused as ex:
        raise MroError("the text: %s" % ex)


def main(argv):
    import argparse
    import runpy
    ap = argparse.ArgumentParser(description="MR(O) to QISA 2.0 (draft)")
    ap.add_argument("program")
    ap.add_argument("--data", help="a Python file: its names are the program's data")
    ap.add_argument("--shots", type=int, default=0)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--out", help="write the text for a runtime in C")
    ap.add_argument("--cost", action="store_true")
    a = ap.parse_args(argv)
    data = {k: v for k, v in runpy.run_path(a.data).items() if not k.startswith("_")} if a.data else {}
    try:
        p = compile(open(a.program, encoding="utf-8").read(), data)
    except MroError as ex:
        print("mro: %s" % ex)
        return 2
    t = p.text
    print("text: %d qubits, %d classical bits, %d words, %d entries, %d bytes" %
          (t.qubits, t.clbits, len(t.words), t.entries(), t.table_bytes()))
    if a.out:
        q.write_binary(t, a.out)
    if a.cost:
        print("cost:", p.cost())
    for res in p.run(a.shots, a.seed) if a.shots else []:
        print(" ".join("%s=%s" % kv for kv in res.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
