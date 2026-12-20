# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""The library of the package (libqarm with the QNative functions), loaded with ctypes, and a call of one function."""
import ctypes
import os
import sys
import threading

FUNCTIONS = ("QNATIVE", "QRAND", "QCOUNTS", "QENERGY", "QVQE", "QEVOLVE", "QAOA", "QMOLECULE", "QUCCSD", "QEC",
             "QANNEAL", "QRESULT", "QLATTICE", "QSEARCH", "QMIN", "QCOUNT", "QPERIOD",
             "QAMPEST", "QCOLLISION", "QSIMON", "QBV")
MAX_ARGS = 6


class QNativeError(RuntimeError):
    """A call that could not run; the message is the reason, as the Excel add-in and the SQL extension give it."""


# qn_cell   { int kind; double num; const char *text; }        kind: 0 none, 1 number, 2 text, 3 error
# qn_arg    { const qn_cell *c; int rows, cols, grid; }
# qn_result { int rows, cols; qn_cell *c; char error[592]; }
class _Cell(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_int), ("num", ctypes.c_double), ("text", ctypes.c_char_p)]


class _Arg(ctypes.Structure):
    _fields_ = [("c", ctypes.POINTER(_Cell)), ("rows", ctypes.c_int), ("cols", ctypes.c_int), ("grid", ctypes.c_int)]


class _Result(ctypes.Structure):
    _fields_ = [("rows", ctypes.c_int), ("cols", ctypes.c_int), ("c", ctypes.POINTER(_Cell)),
                ("error", ctypes.c_char * 592)]


_gate = threading.Lock()            # libqarm runs one call at a time: calls from several threads take turns
_lib = None


def library_file():
    """The library file this package loads: the one QNATIVE_LIBRARY names, else the one in the package."""
    named = os.environ.get("QNATIVE_LIBRARY")
    if named:
        return named
    name = "qarm.dll" if os.name == "nt" else "libqarm.dylib" if sys.platform == "darwin" else "libqarm.so"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib", name)


def _open(path):
    try:
        return ctypes.CDLL(path)
    except OSError as first:
        # Linux: libqarm uses OpenMP's runtime, libgomp.so.1. Where the system has none, the package's copy is
        # loaded first, and libqarm finds it loaded
        own = os.path.join(os.path.dirname(os.path.abspath(path)), "libgomp.so.1")
        if sys.platform.startswith("linux") and os.path.isfile(own):
            try:
                ctypes.CDLL(own, mode=ctypes.RTLD_GLOBAL)
                return ctypes.CDLL(path)
            except OSError:
                pass
        raise first


def _library():
    global _lib
    if _lib is None:
        path = library_file()
        if not os.path.isfile(path):
            raise QNativeError(
                f"QNative for Python has no library for this system ({sys.platform}, {_machine()}): {path} is not "
                "there. The package has one for Windows x64, Linux x64 and ARM64, and macOS; elsewhere, set "
                "QNATIVE_LIBRARY to a libqarm with the QNative functions")
        try:
            lib = _open(path)
        except OSError as e:
            raise QNativeError(f"QNative for Python cannot load {path}: {e}") from None
        try:
            lib.qn_init.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p]
            lib.qn_init.restype = None
            lib.qn_call.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.POINTER(_Arg)), ctypes.POINTER(_Result)]
            lib.qn_call.restype = ctypes.c_int
            lib.qn_free.argtypes = [ctypes.POINTER(_Result)]
            lib.qn_free.restype = None
            lib.qarm_lib_version.restype = ctypes.c_uint32
            lib.qarm_lib_isa.restype = ctypes.c_uint32
        except AttributeError as e:
            raise QNativeError(f"{path} is not a libqarm with the QNative functions ({e})") from None
        lib.qn_init(b"Python", None, None)
        _lib = lib
    return _lib


def _machine():
    import platform
    return platform.machine() or "unknown processor"


def _text(s):
    return str(s).replace("\0", "?").encode("ascii", "replace")


def _rows(a):
    """An argument as rows of values, and whether it is a grid (a range in Excel: never "left out", even empty)."""
    if isinstance(a, (str, bytes)) or not hasattr(a, "__iter__"):
        return [[a]], 0
    a = list(a)
    if a and all(hasattr(r, "__iter__") and not isinstance(r, (str, bytes)) for r in a):
        return [list(r) for r in a], 1
    return [a], 1


def call(name, *args):
    """A QNative function by name (QCOUNTS, QENERGY, ...) with its arguments in its order (at most 6): its result's
    rows of cells, as Excel and SQL get them. An argument is None (left out: the function's default), a number, a
    string, a sequence of values (one row) or a sequence of rows. A cell of the result is a float, a str, or None
    (an empty cell)."""
    f = str(name).upper()
    if f not in FUNCTIONS:
        raise QNativeError(f"unknown function {name} (one of {', '.join(FUNCTIONS)})")
    if len(args) > MAX_ARGS:
        raise QNativeError(f"at most {MAX_ARGS} arguments")
    lib = _library()
    keep = []                                       # the arguments' memory, alive until the call returns
    argv = (ctypes.POINTER(_Arg) * MAX_ARGS)()
    for k, a in enumerate(args):
        if a is None:
            continue
        rows, grid = _rows(a)
        ncols = max([len(r) for r in rows] + [1])
        cells = (_Cell * (len(rows) * ncols + 1))()
        for i, r in enumerate(rows):
            for j, x in enumerate(r):
                c = cells[i * ncols + j]
                if x is None or x == "":
                    continue
                if isinstance(x, (str, bytes)):
                    c.kind, c.text = 2, x if isinstance(x, bytes) else _text(x)
                else:
                    try:
                        c.kind, c.num = 1, float(x)
                    except (TypeError, ValueError):
                        raise QNativeError(f"argument {k + 1}: a {type(x).__name__} cannot be a value") from None
        arg = _Arg(cells, len(rows), ncols, grid)
        keep.append((cells, arg))
        argv[k] = ctypes.pointer(arg)
    res = _Result()
    with _gate:
        ok = lib.qn_call(FUNCTIONS.index(f), argv, ctypes.byref(res))
        try:
            if not ok:
                raise QNativeError(res.error.decode("ascii", "replace") or "out of memory")
            out = []
            for i in range(max(res.rows, 0)):
                row = []
                for j in range(max(res.cols, 0)):
                    c = res.c[i * res.cols + j]
                    if c.kind == 1:
                        row.append(c.num)
                    elif c.kind == 2:
                        row.append((c.text or b"").decode("ascii", "replace"))
                    elif c.kind == 3:
                        raise QNativeError("no memory" if c.num == 1 else "a value that cannot be used")
                    else:
                        row.append(None)
                out.append(row)
            return out
        finally:
            lib.qn_free(ctypes.byref(res))


def runtime():
    """The version of libqarm and of QISA in the package: "1.0.0 (QISA 1.8)"."""
    lib = _library()
    with _gate:
        v, i = lib.qarm_lib_version(), lib.qarm_lib_isa()
    return f"{v >> 16}.{(v >> 8) & 255}.{v & 255} (QISA {i >> 8}.{i & 255})"
