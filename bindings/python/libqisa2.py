# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""QISA 2.0, draft: a text on libqarm from Python (include/qisa2_rt.h through ctypes). A draft: names may change.

    import libqarm, libqisa2
    from libqisa2 import Entry, Text, W, STD, CTRL, H, X, READ
    q = libqarm.Library()
    ghz = Text(3, 3, [[Entry(W, STD, H, x=1),                  # H on qubit 0
                       Entry(W, STD | CTRL, X, c=0, x=6),      # X on qubits 1 and 2 where qubit 0 is 1
                       Entry(W, STD, READ, x=7)]])             # read the three qubits into bits 0..2
    with libqisa2.Program(q, ghz) as p:
        print(p.run(shots=10))                                 # values 0 and 7
        print(p.cost())

The text is any object with the fields of the reference runtime's Text (runtime/qisa2/qisa2.py): qubits, clbits,
words (lists of entries, words[0] the main text), oracles and theta (rows of parameters); that runtime's texts
run here as they are. An oracle with lift TABLE gives its values; an oracle with lift CODE and a `code` field
(qubits, first, out_first, gates) gives its circuit; an oracle with lift CODE and a Python function alone is
lifted here by its values, on up to 24 bits. The library runs the text on its configured backend (exact,
simulator, a device); a refusal raises QarmError with the library's reason."""
import ctypes
from collections import namedtuple

from libqarm import QarmError

__all__ = ["Program", "Entry", "Text", "Oracle", "Cost", "QarmError"]

R, M, O, W, IF = 1, 2, 3, 4, 5                                           # kinds of entry
CTRL, INV, PARAM, NOT = 1, 2, 4, 8                                       # flags
PHASE, BIT, ANGLE, STD = 0x10, 0x20, 0x30, 0x40
EQ, PARITY, RULE = 0x10, 0x20, 0x30                                      # forms of IF
LIFT_CODE, LIFT_TABLE = 1, 2
(X, Y, Z, H, S, T, SX, P, SWAP, MCX, MCZ, SPREAD, ZERO_MARK, REFLECT, QFT, IQFT, EVOLVE, QPE,
 LCU) = range(1, 20)                                                     # the vocabulary
READ, RESET = 32, 33


class Entry:
    """One entry of a text: kind, flags, n, c, p, t, x, z, as qisa_entry of qisa2.h."""
    __slots__ = ("kind", "flags", "n", "c", "p", "t", "x", "z")

    def __init__(self, kind, flags=0, n=0, c=0, p=0, t=0.0, x=0, z=0):
        self.kind, self.flags, self.n, self.c, self.p, self.t, self.x, self.z = kind, flags, n, c, p, t, x, z


class Oracle:
    """A rule of the CPU: f is the list of its 2^in_bits values (lift TABLE) or a function (lift CODE)."""

    def __init__(self, f, in_bits, out_bits=1, lift=LIFT_CODE, code=None):
        self.f, self.in_bits, self.out_bits, self.lift, self.code = f, in_bits, out_bits, lift, code


class Text:
    def __init__(self, qubits, clbits, words, oracles=(), theta=None):
        self.qubits, self.clbits, self.words, self.oracles, self.theta = qubits, clbits, words, list(oracles), theta


Cost = namedtuple("Cost", "entries gates two_qubit tables qubits clbits dynamic")


class _Entry(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_uint8), ("flags", ctypes.c_uint8), ("n", ctypes.c_uint16), ("c", ctypes.c_uint16),
                ("p", ctypes.c_uint16), ("t", ctypes.c_double), ("x", ctypes.c_uint64), ("z", ctypes.c_uint64)]


class _Word(ctypes.Structure):
    _fields_ = [("entries", ctypes.c_uint32), ("reserved", ctypes.c_uint32), ("e", ctypes.POINTER(_Entry))]


class _Oracle(ctypes.Structure):
    _fields_ = [("f", ctypes.c_void_p), ("in_bits", ctypes.c_uint32), ("out_bits", ctypes.c_uint32),
                ("lift", ctypes.c_uint32), ("reserved", ctypes.c_uint32)]


class _CodeGate(ctypes.Structure):
    _fields_ = [("op", ctypes.c_uint32), ("a", ctypes.c_uint32), ("b", ctypes.c_uint32), ("c", ctypes.c_uint32)]


class _Code(ctypes.Structure):
    _fields_ = [("qubits", ctypes.c_uint32), ("first", ctypes.c_uint32), ("out_first", ctypes.c_uint32),
                ("gates", ctypes.c_uint32), ("g", ctypes.POINTER(_CodeGate))]


class _Text(ctypes.Structure):
    _fields_ = [("qubits", ctypes.c_uint32), ("clbits", ctypes.c_uint32), ("words", ctypes.c_uint32),
                ("oracles", ctypes.c_uint32), ("params", ctypes.c_uint32), ("points", ctypes.c_uint32),
                ("mask_words", ctypes.c_uint32), ("reserved", ctypes.c_uint32), ("w", ctypes.POINTER(_Word)),
                ("o", ctypes.POINTER(_Oracle)), ("theta", ctypes.POINTER(ctypes.c_double)),
                ("masks", ctypes.POINTER(ctypes.c_uint64))]


class _Cost(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint32) for n in Cost._fields + ("reserved",)]


assert ctypes.sizeof(_Entry) == 32 and ctypes.sizeof(_Cost) == 32


class Program:
    """A text handed to the library: run (QRUN), mean and gradient (QMEAN), cost (QCOST)."""

    def __init__(self, lib, text):
        self._lib, c = lib, lib._c
        if not hasattr(c, "qisa_rt_run"):
            raise QarmError("this libqarm is built without the QISA 2.0 draft")
        I, D, U32, U64 = ctypes.c_int, ctypes.c_double, ctypes.c_uint32, ctypes.c_uint64
        TP, DP = ctypes.POINTER(_Text), ctypes.POINTER(D)
        for name, args in (("qisa_rt_run", [TP, U32, I, ctypes.POINTER(U64)]),
                           ("qisa_rt_mean", [TP, U32, U32, I, DP, DP]),
                           ("qisa_rt_grad", [TP, U32, U32, I, DP, DP, DP, DP]),
                           ("qisa_rt_cost", [TP, U32, ctypes.POINTER(_Cost)])):
            f = getattr(c, name)
            f.restype, f.argtypes = I, args
        self._keep = []                                   # the arrays the text points into
        words = (_Word * len(text.words))()
        for i, w in enumerate(text.words):
            es = (_Entry * max(len(w), 1))(*[(int(e.kind), int(e.flags), int(e.n), int(e.c), int(e.p), float(e.t),
                                              int(e.x), int(e.z)) for e in w])
            self._keep.append(es)
            words[i].entries, words[i].e = len(w), es
        oracles = list(text.oracles or [])
        os_ = (_Oracle * max(len(oracles), 1))()
        for i, o in enumerate(oracles):
            os_[i].in_bits, os_[i].out_bits = o.in_bits, o.out_bits
            code = getattr(o, "code", None)
            if o.lift == LIFT_CODE and code is not None:
                qubits, first, out_first, gates = code
                gs = (_CodeGate * max(len(gates), 1))(*[tuple(int(v) for v in g) for g in gates])
                cd = _Code(qubits, first, out_first, len(gates), gs)
                self._keep += [gs, cd]
                os_[i].lift, os_[i].f = LIFT_CODE, ctypes.cast(ctypes.pointer(cd), ctypes.c_void_p)
                continue
            if o.lift == LIFT_TABLE:
                vals = [int(v) for v in o.f]
            else:
                if o.in_bits > 24:
                    raise QarmError("a Python function is lifted by its values: at most 24 bits")
                vals = [int(o.f(v)) for v in range(1 << o.in_bits)]
            if len(vals) != 1 << o.in_bits:
                raise QarmError(f"oracle {i}: {1 << o.in_bits} values")
            tab = (U64 * len(vals))(*vals)
            self._keep.append(tab)
            os_[i].lift, os_[i].f = LIFT_TABLE, ctypes.cast(tab, ctypes.c_void_p)
        theta = text.theta
        rows = [] if theta is None else [[float(v) for v in row] for row in theta]
        self.params = len(rows[0]) if rows else 0
        self.points = len(rows) if rows else 1
        th = (D * max(self.params * len(rows), 1))(*[v for row in rows for v in row])
        self._keep += [words, os_, th]
        self.clbits = text.clbits
        self._t = _Text(text.qubits, text.clbits, len(text.words), len(oracles), self.params, self.points, 0, 0,
                        words, os_ if oracles else None, th if self.params else None, None)

    def _fail(self, what):
        raise QarmError(f"{what}: {self._lib.last_message or 'refused'}")

    def run(self, shots=1, row=0):
        """QRUN: the classical bits of each of shots runs, as integers."""
        out = (ctypes.c_uint64 * shots)()
        if self._lib._c.qisa_rt_run(ctypes.byref(self._t), row, shots, out) != 1:
            self._fail("QRUN")
        return list(out)

    def counts(self, shots=1000, row=0):
        """QRUN as a dictionary: bitstring (the last character is bit 0) -> number of runs."""
        res = {}
        for v in self.run(shots, row):
            k = format(v, f"0{max(self.clbits, 1)}b")
            res[k] = res.get(k, 0) + 1
        return res

    def mean(self, h, row=0, shots=0):
        """QMEAN: (mean, standard error) of the observable in word h; the error is 0.0 on an exact backend."""
        m, e = ctypes.c_double(), ctypes.c_double()
        if self._lib._c.qisa_rt_mean(ctypes.byref(self._t), row, h, shots, ctypes.byref(m), ctypes.byref(e)) < 0:
            self._fail("QMEAN")
        return m.value, e.value

    def grad(self, h, row=0, shots=0):
        """QMEAN with its gradient: (mean, error, gradient, errors of the gradient)."""
        m, e = ctypes.c_double(), ctypes.c_double()
        g, ge = (ctypes.c_double * max(self.params, 1))(), (ctypes.c_double * max(self.params, 1))()
        if self._lib._c.qisa_rt_grad(ctypes.byref(self._t), row, h, shots, ctypes.byref(m), ctypes.byref(e), g, ge) < 0:
            self._fail("QMEAN")
        return m.value, e.value, list(g)[:self.params], list(ge)[:self.params]

    def cost(self, row=0):
        """QCOST: the text as the backend would run it now."""
        c = _Cost()
        if self._lib._c.qisa_rt_cost(ctypes.byref(self._t), row, ctypes.byref(c)) != 1:
            self._fail("QCOST")
        return Cost(*[getattr(c, n) for n in Cost._fields])

    def close(self):
        self._keep, self._t = [], None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
