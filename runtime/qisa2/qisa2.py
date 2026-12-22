# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""QISA 2.0 draft: reference runtime.

One text, five kinds of entry (R, M, O, W, IF), a numbered vocabulary whose
words expand into the letters R(P, t) = exp(-i t P) and M(P).

Two engines run the same text:

  letters   the normative meaning. Every word, control, power and oracle is
            expanded into letters and each letter is applied to the state.
  fast      the same action, executed the way a runtime would: oracles as
            tables, small words as dense matrices, marks as sign flips.

The engines are checked against each other in test_qisa2.py. Needs numpy only.
"""
import math
import struct
from dataclasses import dataclass, field
import numpy as np

VERSION = 2          # what QAVAIL answers
PACKET_FORMAT = 3    # V in word 2 of a packet; 1.x packets carry 2

# kinds of entry
R, M, O, W, IF = 1, 2, 3, 4, 5
# flags
CTRL, INV, PARAM, NOT = 1, 2, 4, 8
PHASE, BIT, ANGLE = 0x10, 0x20, 0x30       # forms of O
EQ, PARITY, RULE = 0x10, 0x20, 0x30        # forms of IF
FORM = 0x30
STD = 0x40                                 # W: n is a word of the vocabulary
# lifts
LIFT_CODE, LIFT_TABLE = 1, 2
# the standard vocabulary
(X, Y, Z, H, S, T, SX, P, SWAP, MCX, MCZ, SPREAD, ZERO_MARK, REFLECT,
 QFT, IQFT, EVOLVE, QPE, LCU) = range(1, 20)
READ, RESET = 32, 33
WORD_NAMES = {1: 'X', 2: 'Y', 3: 'Z', 4: 'H', 5: 'S', 6: 'T', 7: 'SX', 8: 'P', 9: 'SWAP',
              10: 'MCX', 11: 'MCZ', 12: 'SPREAD', 13: 'ZERO_MARK', 14: 'REFLECT', 15: 'QFT',
              16: 'IQFT', 17: 'EVOLVE', 18: 'QPE', 19: 'LCU', 32: 'READ', 33: 'RESET'}
LOWERED = (ZERO_MARK, MCZ, MCX)            # words the fast engine runs natively

PI = math.pi
DENSE_MAX = 12       # a turning word on at most this many qubits may be kept as a matrix
DENSE_MIN = 24       # ... when it stands for at least this many letters


class Refused(Exception):
    """The runtime refuses the text: status 2."""
    status = 2


@dataclass
class Entry:
    kind: int
    flags: int = 0
    n: int = 0
    c: int = 0
    p: int = 0
    t: float = 0.0
    x: int = 0
    z: int = 0

    def pack(self):
        return struct.pack('<BBHHHdQQ', self.kind, self.flags, self.n, self.c, self.p,
                           self.t, self.x, self.z)

    @staticmethod
    def unpack(b):
        return Entry(*struct.unpack('<BBHHHdQQ', b))


@dataclass
class Oracle:
    f: object                 # LIFT_CODE: a function of the host. LIFT_TABLE: its values
    in_bits: int
    out_bits: int = 1
    lift: int = LIFT_CODE
    _table: object = field(default=None, repr=False, compare=False)
    # with LIFT_CODE, for a runtime that takes gates: the function as a reversible circuit, (qubits, first, out_first, gates), a gate
    # (op, a, b, c) with op 0 x, 1 cx, 2 ccx, 3 z. This runtime takes the meaning from f.
    code: object = field(default=None, repr=False, compare=False)

    def table(self):
        if self._table is None:
            if self.lift == LIFT_TABLE:
                limit = 24
                vals = list(self.f)
            else:
                limit = 31
                if self.in_bits > 24:
                    raise Refused('this runtime lifts a function by its values: at most 24 bits')
                vals = [int(self.f(v)) for v in range(1 << self.in_bits)]
            if self.in_bits > limit or len(vals) != 1 << self.in_bits:
                raise Refused('oracle domain')
            self._table = np.array(vals, dtype=np.int64)
        return self._table

    def __call__(self, v):
        return int(self.f[v]) if self.lift == LIFT_TABLE else int(self.f(v))


@dataclass
class Text:
    qubits: int
    clbits: int
    words: list               # words[0] is the main text
    oracles: list = field(default_factory=list)
    theta: object = None      # points rows of params numbers

    def rows(self):
        return 1 if self.theta is None else len(self.theta)

    def entries(self):
        return sum(len(w) for w in self.words)

    def table_bytes(self):
        return 32 * self.entries()

    def pack(self):
        return b''.join(e.pack() for w in self.words for e in w)


# ---------------------------------------------------------------- helpers

def bits_of(mask):
    out, q = [], 0
    while mask:
        if mask & 1:
            out.append(q)
        mask >>= 1
        q += 1
    return out


def popcount(v):
    return bin(v).count('1')


def subsets(mask):
    """Every sub-mask of mask, the empty one included."""
    s = mask
    while True:
        yield s
        if s == 0:
            return
        s = (s - 1) & mask


def pext(value, mask):
    """The bits of value at the places of mask, packed in the order of the qubits."""
    out = 0
    for j, q in enumerate(bits_of(mask)):
        out |= ((value >> q) & 1) << j
    return out


def pdep(value, mask):
    out = 0
    for j, q in enumerate(bits_of(mask)):
        out |= ((value >> j) & 1) << q
    return out


def walsh(values):
    """f(x) = sum over S of fhat[S] * (-1)^(S.x)."""
    f = np.array(values, dtype=float)
    n = len(f)
    h = 1
    while h < n:
        f = f.reshape(-1, 2, h)
        f = np.stack([f[:, 0] + f[:, 1], f[:, 0] - f[:, 1]], 1).reshape(-1)
        h *= 2
    return f / n


def _parity(a):
    return (np.bitwise_count(a) & 1).astype(bool)


def apply_rot(psi, x, z, t, idx):
    """psi <- exp(-i t P(x, z)) psi, P(x, z) = i^popcount(x & z) X^x Z^z. psi is (dim,) or (dim, B)."""
    c, s = math.cos(t), math.sin(t)
    if x == 0:
        if z == 0:
            psi *= complex(c, -s)
            return psi
        ph = np.where(_parity(idx & z), complex(c, s), complex(c, -s))
        psi *= ph if psi.ndim == 1 else ph[:, None]
        return psi
    return c * psi - 1j * s * apply_pauli(psi, x, z, idx)


def apply_pauli(psi, x, z, idx):
    k = popcount(x & z) % 4
    src = idx ^ x
    ph = np.where(_parity(src & z), -(1j ** k), 1j ** k)
    out = psi[src]
    out *= ph if psi.ndim == 1 else ph[:, None]
    return out


# ---------------------------------------------------------------- validation

def word_arg_is_word(n):
    return n in (REFLECT, EVOLVE, QPE, LCU)


def validate(text):
    if not text.words or text.qubits < 1 or text.qubits > 64 or text.clbits > 64:
        raise Refused('shape of the text')
    full = (1 << text.qubits) - 1
    for wi, word in enumerate(text.words):
        main = wi == 0
        for e in word:
            if e.kind not in (R, M, O, W, IF):
                raise Refused('kind of entry')
            if e.kind in (M, IF) and not main:
                raise Refused('M and IF stand in the main text')
            if e.flags & CTRL:
                if e.kind in (M, IF) or e.c >= text.qubits:
                    raise Refused('control')
            if e.kind in (R, M) and ((e.x | e.z) & ~full):
                raise Refused('Pauli string outside the register')
            if e.kind == R and e.flags & CTRL and ((e.x | e.z) >> e.c) & 1:
                raise Refused('the control stands outside the string')
            if e.kind == R and e.flags & PARAM:
                if text.theta is None or e.p >= len(text.theta[0]):
                    raise Refused('parameter')
            if e.kind == M and e.n >= text.clbits:
                raise Refused('classical bit')
            if e.kind == O:
                if e.n >= len(text.oracles) or (e.flags & FORM) == 0:
                    raise Refused('oracle')
                o = text.oracles[e.n]
                if popcount(e.x) != o.in_bits or (e.x & ~full) or (e.z & ~full) or (e.x & e.z):
                    raise Refused('oracle registers')
                form = e.flags & FORM
                if form == BIT and popcount(e.z) != o.out_bits:
                    raise Refused('oracle output register')
                if form == ANGLE and popcount(e.z) != 1:
                    raise Refused('oracle angle qubit')
            if e.kind == W:
                if e.flags & STD:
                    if e.n not in WORD_NAMES:
                        raise Refused('unknown word')
                    if e.n >= 32 and (not main or e.flags & (CTRL | INV)):
                        raise Refused('words from 32 stand in the main text')
                    if word_arg_is_word(e.n) and not (wi < e.p < len(text.words)):
                        raise Refused('a word calls only words with a larger index')
                    if e.x & ~full:
                        raise Refused('register')
                else:
                    if not (wi < e.n < len(text.words)):
                        raise Refused('a word calls only words with a larger index')
                    r = e.t
                    if r != int(r) or not (1 <= r <= 2 ** 31):
                        raise Refused('power')
            if e.kind == IF and (e.flags & FORM) == 0:
                raise Refused('form of the condition')
    return True


# ---------------------------------------------------------------- the vocabulary

def _r(x, z, t):
    return Entry(R, 0, 0, 0, 0, t, x, z)


def _std(n, x=0, z=0, t=0.0, p=0, flags=0, c=0):
    return Entry(W, STD | flags, n, c, p, t, x, z)


def vocabulary(text, e):
    """The normative expansion of a vocabulary word: (entries in time order, extra controls)."""
    n, qs = e.n, bits_of(e.x)
    out = []
    if n in (X, Y, Z):
        for q in qs:
            b = 1 << q
            out += [_r(0, 0, -PI / 2), _r(b if n != Z else 0, b if n != X else 0, PI / 2)]
    elif n == H:
        for q in qs:
            b = 1 << q
            out += [_r(0, 0, -PI / 2), _r(0, b, PI / 2), _r(b, b, PI / 4)]
    elif n in (S, T, P):
        a = {S: PI / 4, T: PI / 8, P: e.t / 2}[n]
        for q in qs:
            out += [_r(0, 0, -a), _r(0, 1 << q, a)]
    elif n == SX:
        for q in qs:
            out += [_r(0, 0, -PI / 4), _r(1 << q, 0, PI / 4)]
    elif n == SWAP:
        if len(qs) != 2:
            raise Refused('SWAP takes two qubits')
        m = e.x
        out += [_r(0, 0, -PI / 4), _r(m, 0, PI / 4), _r(m, m, PI / 4), _r(0, m, PI / 4)]
    elif n == MCX:
        if len(qs) != 1 or (e.z & e.x):
            raise Refused('MCX takes one target and its controls')
        return [_std(X, e.x)], tuple(bits_of(e.z))
    elif n == MCZ:
        k = len(qs)
        for s in subsets(e.x):
            out.append(_r(0, s, (-1) ** popcount(s) * PI / 2 ** k))
    elif n == SPREAD:
        for q in qs:
            out.append(_r(1 << q, 1 << q, PI / 4))
    elif n == ZERO_MARK:
        k = len(qs)
        for s in subsets(e.x):
            out.append(_r(0, s, PI / 2 ** k))
    elif n == REFLECT:
        out += [Entry(W, INV, e.p, 0, 0, 1.0), _std(ZERO_MARK, e.x), Entry(W, 0, e.p, 0, 0, 1.0)]
    elif n == QFT:
        k = len(qs)
        for a in range(k - 1, -1, -1):
            out.append(_std(H, 1 << qs[a]))
            for b in range(a - 1, -1, -1):
                out.append(_std(P, 1 << qs[a], t=PI / 2 ** (a - b), flags=CTRL, c=qs[b]))
        for a in range(k // 2):
            out.append(_std(SWAP, (1 << qs[a]) | (1 << qs[k - 1 - a])))
    elif n == IQFT:
        out.append(_std(QFT, e.x, flags=INV))
    elif n == EVOLVE:
        h, steps = text.words[e.p], int(e.z)
        if steps < 1 or any(t.kind != R or t.flags for t in h):
            raise Refused('EVOLVE takes a word of plain R entries and a number of steps')
        d = e.t / steps
        half = [_r(t.x, t.z, t.t * d / 2) for t in h[:-1]]
        one = half + [_r(h[-1].x, h[-1].z, h[-1].t * d)] + half[::-1]
        out = one * steps
    elif n == QPE:
        out.append(_std(SPREAD, e.x))
        for j, q in enumerate(qs):
            out.append(Entry(W, CTRL, e.p, q, 0, float(2 ** j)))
        out.append(_std(IQFT, e.x))
    elif n == LCU:
        out = lcu(text.words[e.p], e.x)
    elif n == READ:
        for j, q in enumerate(qs):
            out.append(Entry(M, 0, e.p + j, 0, 0, 0.0, 0, 1 << q))
    else:
        raise Refused('word %d' % n)
    return out, ()


def lcu(h, anc):
    """The block encoding U = PREP' SELECT PREP of H = sum c_k P_k, the word h of plain R entries (R(P_k, c_k); a
    pure-phase entry is the constant), with lambda = sum |c_k|: <0|U|0> on the ancillas is H / lambda, and U U = I.
    Term k answers to the ancilla value k, bit i of k on the i-th qubit of anc; a = max(1, ceil(log2 L)) ancillas.
      PREP: for ancilla bit l from a - 1 down to 0, RY(2 atan2(sqrt p1, sqrt p0)) on bit l for each value v of the
            higher bits, p0 and p1 the sums of |c_k| / lambda with those higher bits and bit l = 0, 1. As letters:
            R(Z_S Y_l, w_S / 2) over the subsets S of the higher bits, w the Walsh coefficients of the angles.
      SELECT: sign(c_k) P_k where the ancillas hold k: exp(-i (pi/2) Pi_k (I - s_k P_k)), Pi_k the projector on k.
            As letters: R(Z_S, g) and R(Z_S P_k, -s_k g) over the subsets S of the ancillas, g = (-1)^(S.k) pi / 2^(a+1)."""
    terms = [t for t in h]
    L = len(terms)
    if L < 1 or L > 256 or any(t.kind != R or t.flags for t in terms):
        raise Refused('LCU takes a word of 1 to 256 plain R entries')
    a = max(1, (L - 1).bit_length())
    qa = bits_of(anc)
    lam = sum(abs(t.t) for t in terms)
    if len(qa) != a or lam == 0 or any((t.x | t.z) & anc for t in terms):
        raise Refused('LCU: %d ancilla qubits outside the strings of the word, and a word with a weight' % a)
    w = [abs(t.t) / lam for t in terms] + [0.0] * ((1 << a) - L)
    prep = []
    for l in range(a - 1, -1, -1):
        m = a - 1 - l                                     # the higher bits l + 1 .. a - 1
        angles = []
        for v in range(1 << m):
            p0 = sum(w[k] for k in range(1 << a) if k >> (l + 1) == v and not k >> l & 1)
            p1 = sum(w[k] for k in range(1 << a) if k >> (l + 1) == v and k >> l & 1)
            angles.append(2 * math.atan2(math.sqrt(p1), math.sqrt(p0)) if p0 + p1 > 0 else 0.0)
        y = 1 << qa[l]
        for S, wh in enumerate(walsh(angles)):
            if abs(wh) > 1e-15:
                zs = sum(1 << qa[l + 1 + j] for j in range(m) if S >> j & 1)
                prep.append(_r(y, zs | y, wh / 2))
    select = []
    for k, t in enumerate(terms):
        s = -1.0 if t.t < 0 else 1.0
        for S in range(1 << a):
            g = (-1) ** popcount(S & k) * PI / 2 ** (a + 1)
            zs = sum(1 << qa[j] for j in range(a) if S >> j & 1)
            if (t.x | t.z) == 0:
                if s < 0:
                    select.append(_r(0, zs, 2 * g))
            else:
                select += [_r(0, zs, g), _r(t.x, t.z | zs, -s * g)]
    return prep + select + [_r(e.x, e.z, -e.t) for e in reversed(prep)]


# ---------------------------------------------------------------- the expander

class Expander:
    """Walks a text and hands a sink its letters. The sink may take a whole word,
    oracle or local word instead (methods std, oracle, local return True)."""

    def __init__(self, text, sink, row=0):
        self.text, self.sink, self.row = text, sink, row

    def run(self):
        self.main(self.text.words[0])

    def main(self, entries):
        i = 0
        while i < len(entries):
            e = entries[i]
            if e.kind == IF:
                body = entries[i + 1:i + 1 + e.n]
                if len(body) != e.n:
                    raise Refused('body of the condition')
                if self.sink.condition(self.text, e):
                    self.main(body)
                i += 1 + e.n
            else:
                self.entry(e, (), False)
                i += 1

    def entries(self, entries, ctrls, inv):
        for e in (reversed(entries) if inv else entries):
            self.entry(e, ctrls, inv)

    def entry(self, e, ctrls, inv):
        if e.flags & CTRL:
            if e.c in ctrls:
                raise Refused('a qubit controls twice')
            ctrls = ctrls + (e.c,)
        if e.kind == R:
            t = e.t
            if e.flags & PARAM:
                t *= self.text.theta[self.row][e.p]
            self.rot(e.x, e.z, -t if inv else t, ctrls)
        elif e.kind == M:
            if ctrls or inv:
                raise Refused('M stands in the main text')
            self.sink.measure(e.x, e.z, e.n)
        elif e.kind == O:
            self.oracle(e, ctrls, inv != bool(e.flags & INV))
        elif e.kind == W:
            inv = inv != bool(e.flags & INV)
            if e.flags & STD:
                if e.n == RESET:
                    for q in bits_of(e.x):
                        self.sink.reset(q)
                    return
                if self.sink.std(self, e, ctrls, inv):
                    return
                body, extra = vocabulary(self.text, e)
                self.entries(body, ctrls + extra, inv)
            else:
                r = int(e.t)
                if self.sink.local(self, e.n, r, ctrls, inv):
                    return
                for _ in range(r):
                    self.entries(self.text.words[e.n], ctrls, inv)
        else:
            raise Refused('IF stands in the main text')

    def rot(self, x, z, t, ctrls):
        """ctrl(c, R(P, t)) = R(P, t/2) R(Z_c P, -t/2)."""
        if not ctrls:
            self.sink.rot(x, z, t)
            return
        c, rest = ctrls[-1], ctrls[:-1]
        if ((x | z) >> c) & 1:
            raise Refused('the control stands outside the string')
        self.rot(x, z, t / 2, rest)
        self.rot(x, z | (1 << c), -t / 2, rest)

    def oracle(self, e, ctrls, inv):
        o = self.text.oracles[e.n]
        if self.sink.oracle(self, e, o, ctrls, inv):
            return
        form, tbl, ins = e.flags & FORM, o.table(), bits_of(e.x)
        sign = -1.0 if inv else 1.0

        def walsh_letters(values, xmask, scale):
            for s, fh in enumerate(walsh(values)):
                if abs(fh) > 1e-15:
                    self.rot(xmask, pdep(s, e.x), sign * scale * fh, ctrls)
        del ins
        if form == PHASE:
            walsh_letters(tbl, 0, e.t)
        elif form == BIT:
            for j, q in enumerate(bits_of(e.z)):
                bit = (tbl >> j) & 1
                for s, fh in enumerate(walsh(bit)):
                    if abs(fh) > 1e-15:
                        zs = pdep(s, e.x)
                        self.rot(0, zs, sign * PI * fh / 2, ctrls)
                        self.rot(1 << q, zs, -sign * PI * fh / 2, ctrls)
        else:
            q = bits_of(e.z)[0]
            for s, fh in enumerate(walsh(tbl)):
                if abs(fh) > 1e-15:
                    self.rot(1 << q, pdep(s, e.x) | (1 << q), sign * e.t * fh / 2, ctrls)


# ---------------------------------------------------------------- sinks

class Sink:
    def std(self, ex, e, ctrls, inv): return False
    def oracle(self, ex, e, o, ctrls, inv): return False
    def local(self, ex, n, r, ctrls, inv): return False


class Letters(Sink):
    """The normative engine: a state vector and the two letters."""

    def __init__(self, qubits, rng=None, psi=None):
        self.n = qubits
        self.idx = np.arange(1 << qubits, dtype=np.int64)
        if psi is None:
            psi = np.zeros(1 << qubits, complex)
            psi[0] = 1
        self.psi, self.bits, self.rng = psi, 0, rng or np.random.default_rng()
        self.count = 0

    def rot(self, x, z, t):
        self.count += 1
        self.psi = apply_rot(self.psi, x, z, t, self.idx)

    def measure(self, x, z, bit):
        pp = apply_pauli(self.psi, x, z, self.idx)
        mean = float(np.real(np.vdot(self.psi, pp)))
        b = 0 if self.rng.random() < (1 + mean) / 2 else 1
        self.psi = self.psi + (pp if b == 0 else -pp)
        self.psi /= np.linalg.norm(self.psi)
        self.bits = (self.bits & ~(1 << bit)) | (b << bit)
        return b

    def reset(self, q):
        scratch = 63
        if self.measure(0, 1 << q, scratch):
            self.rot(0, 0, -PI / 2)
            self.rot(1 << q, 0, PI / 2)
        self.bits &= ~(1 << scratch)

    def condition(self, text, e):
        form = e.flags & FORM
        if form == EQ:
            ok = (self.bits & e.x) == (e.z & e.x)
        elif form == PARITY:
            ok = popcount(self.bits & e.x) % 2 == (e.z & 1)
        else:
            ok = text.oracles[e.p](pext(self.bits, e.x)) == 1
        return ok != bool(e.flags & NOT)


class Collect(Sink):
    """Collects the letters of a turning word."""

    class TooBig(Exception):
        pass

    def __init__(self, cap=4_000_000):
        self.letters, self.cap = [], cap

    def rot(self, x, z, t):
        self.letters.append((x, z, t))
        if len(self.letters) > self.cap:
            raise Collect.TooBig()

    def oracle(self, ex, e, o, ctrls, inv):
        raise Collect.TooBig()           # an oracle runs from its table, so its word stays a text


_BLOCK = {}


def _dense_block(span):
    lo, hi = span
    k, letters = _BLOCK['k'], _BLOCK['letters']
    dim = 1 << k
    idx = np.arange(dim, dtype=np.int64)
    m = np.zeros((dim, hi - lo), complex)
    m[np.arange(lo, hi), np.arange(hi - lo)] = 1
    for x, z, t in letters:
        m = apply_rot(m, x, z, t, idx)
    return m


def dense_matrix(letters, k):
    """The matrix of a sequence of letters on k qubits, columns in parallel when it pays."""
    dim = 1 << k
    _BLOCK['k'], _BLOCK['letters'] = k, letters
    width = max(1, min(dim, 256))
    spans = [(a, min(dim, a + width)) for a in range(0, dim, width)]
    if len(letters) * dim * dim > 2e9 and len(spans) > 1:
        import multiprocessing as mp
        with mp.get_context('fork').Pool(min(4, mp.cpu_count())) as pool:
            parts = pool.map(_dense_block, spans)
    else:
        parts = [_dense_block(s) for s in spans]
    return np.concatenate(parts, axis=1)


class Fast(Letters):
    """Same action as Letters, executed natively where a runtime would."""

    def __init__(self, qubits, rng=None, psi=None, cache=None):
        super().__init__(qubits, rng, psi)
        self.cache = cache if cache is not None else {}

    # -- marks and the controlled X as sign flips and exchanges
    def std(self, ex, e, ctrls, inv):
        if e.n not in LOWERED:
            return False
        cm = sum(1 << c for c in ctrls)
        if e.n == ZERO_MARK:
            sel = ((self.idx & e.x) == 0) & ((self.idx & cm) == cm)
            self.psi[sel] *= -1
        elif e.n == MCZ:
            full = e.x | cm
            self.psi[(self.idx & full) == full] *= -1
        else:
            full, tb = e.z | cm, e.x
            a = self.idx[((self.idx & full) == full) & ((self.idx & tb) == 0)]
            self.psi[a], self.psi[a | tb] = self.psi[a | tb].copy(), self.psi[a].copy()
        return True

    # -- the oracle from its table
    def oracle(self, ex, e, o, ctrls, inv):
        tbl, form = o.table(), e.flags & FORM
        cm = sum(1 << c for c in ctrls)
        sel = (self.idx & cm) == cm
        val = np.zeros_like(self.idx)
        for j, q in enumerate(bits_of(e.x)):
            val |= ((self.idx >> q) & 1) << j
        f = tbl[val]
        sign = -1.0 if inv else 1.0
        if form == PHASE:
            self.psi *= np.where(sel, np.exp(-1j * sign * e.t * f), 1)
        elif form == BIT:
            dep = np.zeros_like(self.idx)
            for j, q in enumerate(bits_of(e.z)):
                dep |= ((f >> j) & 1) << q
            new = self.psi.copy()
            new[(self.idx ^ dep)[sel]] = self.psi[sel]
            self.psi = new
        else:
            zb = e.z
            ia = self.idx[sel & ((self.idx & zb) == 0)]
            th = sign * e.t * f[ia] / 2
            a, b = self.psi[ia], self.psi[ia | zb]
            self.psi[ia] = np.cos(th) * a - np.sin(th) * b
            self.psi[ia | zb] = np.sin(th) * a + np.cos(th) * b
        return True

    # -- a small local word as a matrix
    def _support(self, text, n):
        key = ('support', n)
        if key not in self.cache:
            m = 0
            for e in text.words[n]:
                if e.flags & CTRL:
                    m |= 1 << e.c
                if e.kind == R:
                    m |= e.x | e.z
                elif e.kind == O:
                    m |= e.x | e.z
                elif e.flags & STD:
                    m |= e.x | (e.z if e.n == MCX else 0)
                    if word_arg_is_word(e.n):
                        m |= self._support(text, e.p)
                else:
                    m |= self._support(text, e.n)
            self.cache[key] = m
        return self.cache[key]

    def _dense(self, ex, n):
        key = ('dense', n, ex.row)
        if key not in self.cache:
            text = ex.text
            sup = self._support(text, n)
            val = None
            if 0 < popcount(sup) <= DENSE_MAX and not any(
                    o.in_bits > DENSE_MAX for o in text.oracles):
                col = Collect()
                try:
                    Expander(text, col, ex.row).entries(text.words[n], (), False)
                    if len(col.letters) >= DENSE_MIN:
                        letters = [(pext(x, sup), pext(z, sup), t) for x, z, t in col.letters]
                        val = (sup, {1: dense_matrix(letters, popcount(sup))})
                except Collect.TooBig:
                    val = None
            self.cache[key] = val
        return self.cache[key]

    def local(self, ex, n, r, ctrls, inv):
        d = self._dense(ex, n)
        if d is None:
            return False
        sup, powers = d
        if any((sup >> c) & 1 for c in ctrls):
            raise Refused('the control stands outside the word')
        m = _power(powers, r)
        if inv:
            m = m.conj().T
        self._apply_dense(m, sup, ctrls)
        return True

    def _apply_dense(self, m, sup, ctrls):
        n = self.n
        t = self.psi.reshape([2] * n)
        index = [slice(None)] * n
        for c in ctrls:
            index[n - 1 - c] = 1
        view = t[tuple(index)]
        left = [q for q in range(n - 1, -1, -1) if q not in ctrls]      # axis order of the view
        qs = bits_of(sup)
        src = [left.index(q) for q in reversed(qs)]                     # most significant first
        k = len(qs)
        dst = list(range(len(left) - k, len(left)))
        moved = np.moveaxis(view, src, dst)
        shape = moved.shape
        res = moved.reshape(-1, 1 << k) @ m.T
        view[...] = np.moveaxis(res.reshape(shape), dst, src)
        self.psi = t.reshape(-1)


def _power(powers, r):
    if r not in powers:
        if r % 2 == 0:
            h = _power(powers, r // 2)
            powers[r] = h @ h
        else:
            powers[r] = _power(powers, r - 1) @ powers[1]
    return powers[r]


class Cost(Sink):
    """Counts the normative form of a text in the units of MR(O)."""
    FIELDS = ('turns', 'asks', 'points1', 'points2', 'points3', 'free_angles',
              'phases', 'oracle_calls')

    def __init__(self):
        self.c = dict.fromkeys(self.FIELDS, 0)
        self.max_weight = 0
        self.wide = 0                    # turns on two qubits or more
        self.bits = 0
        self.memo = {}

    def rot(self, x, z, t):
        w = popcount(x | z)
        if w == 0:
            self.c['phases'] += 1
            return
        self.c['turns'] += 1
        self.wide += w > 1
        self.max_weight = max(self.max_weight, w)
        for k, name in ((2, 'points1'), (4, 'points2'), (8, 'points3')):
            q = t / (PI / k)
            if abs(q - round(q)) < 1e-9:
                self.c[name] += 1
                return
        self.c['free_angles'] += 1

    def measure(self, x, z, bit):
        self.c['asks'] += 1
        self.max_weight = max(self.max_weight, popcount(x | z))

    def reset(self, q):
        self.c['asks'] += 1
        self.rot(1 << q, 0, PI / 2)
        self.c['phases'] += 1

    def condition(self, text, e):
        return True                      # the body is counted

    def oracle(self, ex, e, o, ctrls, inv):
        self.c['oracle_calls'] += 1
        return True

    def add(self, other, times=1):
        for k in self.FIELDS:
            self.c[k] += times * other.c[k]
        self.wide += times * other.wide
        self.max_weight = max(self.max_weight, other.max_weight)

    def local(self, ex, n, r, ctrls, inv):
        key = (n, len(ctrls), ex.row)
        if key not in self.memo:
            sub = Cost()
            sub.memo = self.memo
            Expander(ex.text, sub, ex.row).entries(ex.text.words[n], ctrls, False)
            self.memo[key] = sub
        self.add(self.memo[key], r)
        return True


# ---------------------------------------------------------------- instructions

def QAVAIL():
    return VERSION


def QCAPS():
    return dict(version=VERSION, packet_format=PACKET_FORMAT, qubits=26, mask_words=1,
                lowered=[WORD_NAMES[w] for w in LOWERED] + ['local words as matrices'],
                lifts=['table', 'function by its values'], device=False, exact=True,
                profiles=['Core', 'Vocabulary', 'Table oracle', 'Mean'])


def _engine(name, qubits, rng, cache):
    if name == 'letters':
        return Letters(qubits, rng)
    if name == 'fast':
        return Fast(qubits, rng, cache=cache)
    raise ValueError(name)


def _tail(main):
    """The longest suffix of Z measurements: it is sampled from one state."""
    k = len(main)
    while k > 0:
        e = main[k - 1]
        if (e.kind == M and e.x == 0) or (e.kind == W and e.flags & STD and e.n == READ
                                         and not e.flags & (CTRL | INV)):
            k -= 1
        else:
            break
    return k


def _has_ask(entries):
    return any(e.kind in (M, IF) or (e.kind == W and e.flags & STD and e.n >= 32) for e in entries)


def state(text, row=0, engine='fast', cache=None, rng=None):
    """The state after the turning part of the main text (the text up to its closing readout)."""
    validate(text)
    main = text.words[0]
    k = _tail(main)
    if _has_ask(main[:k]):
        raise Refused('state() takes a text whose asks close it')
    s = _engine(engine, text.qubits, rng, cache)
    Expander(text, s, row).main(main[:k])
    return s.psi


def _tail_bits(text, k):
    """For each closing measurement: (classical bit, Z mask)."""
    out = []
    for e in text.words[0][k:]:
        if e.kind == M:
            out.append((e.n, e.z))
        else:
            for j, q in enumerate(bits_of(e.x)):
                out.append((e.p + j, 1 << q))
    return out


def distribution(text, row=0, engine='fast', cache=None):
    """Exact probabilities of the classical register, for a text closed by Z measurements."""
    psi = state(text, row, engine, cache)
    p = np.abs(psi) ** 2
    idx = np.arange(len(psi), dtype=np.int64)
    reg = np.zeros_like(idx)
    for bit, zmask in _tail_bits(text, _tail(text.words[0])):
        reg &= ~(1 << bit)
        reg |= _parity(idx & zmask).astype(np.int64) << bit
    out = {}
    vals, inv = np.unique(reg, return_inverse=True)
    sums = np.bincount(inv, weights=p)
    for v, s in zip(vals, sums):
        out[int(v)] = float(s)
    return out


def QRUN(text, shots=1, seed=None, engine='fast', cache=None):
    """The classical register of every shot, for every row of theta: array [rows][shots]."""
    validate(text)
    rng = np.random.default_rng(seed)
    cache = {} if cache is None else cache
    main = text.words[0]
    k = _tail(main)
    out = np.zeros((text.rows(), shots), dtype=np.uint64)
    for row in range(text.rows()):
        if not _has_ask(main[:k]):
            d = distribution(text, row, engine, cache)
            keys = np.array(list(d.keys()), dtype=np.uint64)
            pr = np.array(list(d.values()))
            out[row] = rng.choice(keys, size=shots, p=pr / pr.sum())
        else:
            for sh in range(shots):
                s = _engine(engine, text.qubits, rng, cache)
                Expander(text, s, row).run()
                out[row, sh] = s.bits
    return out


def QMEAN(text, h, engine='fast', cache=None):
    """For every row of theta: the mean of the word h after the text, and its standard error.
    This runtime is exact, so the standard error is 0."""
    validate(text)
    terms = text.words[h]
    if any(t.kind != R or t.flags for t in terms):
        raise Refused('the observable is a word of plain R entries')
    out = []
    idx = np.arange(1 << text.qubits, dtype=np.int64)
    for row in range(text.rows()):
        psi = state(text, row, engine, cache)
        val = 0.0
        for t in terms:
            val += t.t * float(np.real(np.vdot(psi, apply_pauli(psi, t.x, t.z, idx))))
        out.append((val, 0.0))
    return out


class _Shifted(Expander):
    """The text with its turns that carry a parameter counted as they run: a controlled one as its two letters.
    rec: for each, its parameter and c = d angle / d theta. The turn number at runs with delta added."""

    def __init__(self, text, sink, row=0, at=-1, delta=0.0):
        super().__init__(text, sink, row)
        self.at, self.delta, self.rec = at, delta, []

    def entry(self, e, ctrls, inv):
        if e.kind != R or not e.flags & PARAM:
            return super().entry(e, ctrls, inv)
        if e.flags & CTRL:
            if e.c in ctrls:
                raise Refused('a qubit controls twice')
            ctrls = ctrls + (e.c,)
        c = -e.t if inv else e.t
        self.turn(e.x, e.z, c * self.text.theta[self.row][e.p], c, e.p, ctrls)

    def turn(self, x, z, t, c, p, ctrls):
        if not ctrls:
            if x | z:
                if len(self.rec) == self.at:
                    t += self.delta
                self.rec.append((p, c))
            self.sink.rot(x, z, t)
            return
        q, rest = ctrls[-1], ctrls[:-1]
        if ((x | z) >> q) & 1:
            raise Refused('the control stands outside the string')
        self.turn(x, z, t / 2, c / 2, p, rest)
        self.turn(x, z | (1 << q), -t / 2, -c / 2, p, rest)


def QMEAN_GRAD(text, h):
    """For every row of theta: the mean of the word h, its standard error (0: exact) and the gradient, the list of
    d mean / d theta[row][p]. By the shift rule on the letters: a turn exp(-i a P) with a = c theta gives
    c (mean(a + pi/4) - mean(a - pi/4))."""
    validate(text)
    terms = text.words[h]
    if any(t.kind != R or t.flags for t in terms):
        raise Refused('the observable is a word of plain R entries')
    main = text.words[0]
    k = _tail(main)
    if _has_ask(main[:k]):
        raise Refused('QMEAN takes a text whose asks close it')
    idx = np.arange(1 << text.qubits, dtype=np.int64)
    params = len(text.theta[0]) if text.theta is not None else 0

    def mean(row, at, delta):
        s = Letters(text.qubits)
        ex = _Shifted(text, s, row, at, delta)
        ex.main(main[:k])
        return sum(t.t * float(np.real(np.vdot(s.psi, apply_pauli(s.psi, t.x, t.z, idx)))) for t in terms), ex.rec

    out = []
    for row in range(text.rows()):
        val, rec = mean(row, -1, 0.0)
        grad = [0.0] * params
        for j, (p, c) in enumerate(rec):
            if c:
                grad[p] += c * (mean(row, j, PI / 4)[0] - mean(row, j, -PI / 4)[0])
        out.append((val, 0.0, grad))
    return out


def QCOST(text, row=0):
    """The cost of the normative form of the text, without a run."""
    validate(text)
    c = Cost()
    Expander(text, c, row).run()
    oracles = []
    for o in text.oracles:
        tbl = o.table()
        turns = int(sum(np.count_nonzero(np.abs(walsh((tbl >> j) & 1)) > 1e-15)
                        for j in range(o.out_bits)))
        oracles.append(dict(turns=turns, ancillas=0, lift=o.lift))
    return dict(c.c, max_weight=c.max_weight, ancillas=0, native_two_qubit=0, oracles=oracles)


def unitary(text, row=0, engine='fast'):
    """The matrix of a turning main text (a check tool: one run per basis state)."""
    validate(text)
    dim = 1 << text.qubits
    u = np.zeros((dim, dim), complex)
    cache = {}
    for j in range(dim):
        psi = np.zeros(dim, complex)
        psi[j] = 1
        s = Letters(text.qubits, psi=psi) if engine == 'letters' else Fast(text.qubits, psi=psi, cache=cache)
        Expander(text, s, row).main(text.words[0])
        u[:, j] = s.psi
    return u


def write_binary(text, path, tables=True):
    """The text as a file for a runtime in C: little-endian 32-bit words
    "QIS2", qubits, clbits, words, oracles, params, points; each word as its number of entries and the entries;
    each oracle as in_bits, out_bits and its values, or, when it has a circuit (code), bit 31 of in_bits set and
    the circuit; then theta."""
    validate(text)
    theta = [] if text.theta is None else text.theta
    params = len(theta[0]) if len(theta) else 0
    with open(path, 'wb') as f:
        f.write(struct.pack('<7I', 0x32534951, text.qubits, text.clbits, len(text.words), len(text.oracles),
                            params, len(theta)))
        for w in text.words:
            f.write(struct.pack('<I', len(w)))
            for e in w:
                f.write(e.pack())
        for o in text.oracles:
            if o.code is not None:
                qubits, first, out_first, gates = o.code
                f.write(struct.pack('<6I', o.in_bits | 0x80000000, o.out_bits, qubits, first, out_first, len(gates)))
                for g in gates:
                    f.write(struct.pack('<4I', *(tuple(g) + (0, 0, 0))[:4]))
                continue
            f.write(struct.pack('<2I', o.in_bits, o.out_bits))
            f.write(np.asarray(o.table(), dtype='<u8').tobytes())
        for row in theta:
            f.write(struct.pack('<%dd' % params, *row))


class _Branch(Exception):
    pass


class _Forced(Fast):
    """An engine whose measurements follow a given path of outcomes; it stops at the first one beyond the path."""

    def __init__(self, qubits, path, cache):
        super().__init__(qubits, cache=cache)
        self.path, self.at, self.prob = path, 0, 1.0

    def measure(self, x, z, bit):
        pp = apply_pauli(self.psi, x, z, self.idx)
        p0 = min(1.0, max(0.0, (1 + float(np.real(np.vdot(self.psi, pp)))) / 2))
        if self.at == len(self.path):
            raise _Branch()
        b = self.path[self.at]
        self.at += 1
        self.prob *= p0 if b == 0 else 1 - p0
        if self.prob < 1e-13:
            raise _Branch()
        self.psi = self.psi + (pp if b == 0 else -pp)
        self.psi /= np.linalg.norm(self.psi)
        self.bits = (self.bits & ~(1 << bit)) | (b << bit)
        return b


def branches(text, row=0):
    """Every run of a text with asks: a list of (classical register, probability, final state).
    A check tool: one run of the text per path of outcomes."""
    validate(text)
    out, cache, todo = [], {}, [()]
    while todo:
        path = todo.pop()
        s = _Forced(text.qubits, path, cache)
        try:
            Expander(text, s, row).run()
        except _Branch:
            if s.at == len(path) and s.prob >= 1e-13:
                todo += [path + (0,), path + (1,)]
            continue
        out.append((s.bits, s.prob, s.psi))
    return out
