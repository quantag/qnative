# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""QNative's commands for gdb and lldb: the quantum state of a program, gate by gate.

    gdb:   source qnative_debug.py                 lldb:  command script import qnative_debug.py
    (qarm-debug ./program does it for you)

The program is one built with qarm-cc --native (qarm-cc --debug adds -g -O0): it is linked to libqarm, and the
commands call the library's qarm_lib_debug_* functions in the stopped program. They show the ideal state vector of
the circuit, whatever backend the program runs on.

    qbreak             stop at every circuit the program runs (QCIRC, QDCIRC, a VQE problem's ansatz)
    qwhere             the circuit the program is stopped at, and the next gate
    qstep [N]          apply the next gate, or N gates; qback [N] goes back
    qgoto N | end      to before gate N, or to the end
    qstate [N]         the amplitudes, the N largest (16)
    qprobs [N]         the probabilities, as bars
    qqubits            each qubit alone: P(1), its Bloch vector, entangled or not
    qgates [N]         the gates, the next one marked (N: only N around it)
    qopen EXPR [THETA] a circuit of the program by its name, anywhere it is stopped: a qarm_circuit, a
                       qarm_dcircuit, or a qarm_ansatz with its parameters (qopen -d EXPR, -a EXPR THETA: when the
                       debugger does not know the type)
    qseed N            other random numbers for a dynamic circuit's measurements
    qreturn            let the run finish and stop in the program's own code again
    qclose             end the session

gdb only, for IDEs that simulate OpenQASM themselves (Quantag Studio's Debug Circuit; qarm-debug --qasm runs it):
    qtrace OUT SOURCE [RUNS]   run the program to its end (or to RUNS circuits, 64), and write to OUT, as JSON,
                       every circuit it ran as one OpenQASM 2.0 program with the line of SOURCE of every statement
"""
import json, os, re, shlex

KINDS = {"qarm_circuit": 0, "qarm_dcircuit": 1, "qarm_ansatz": 2}
STATE, PROBS, QUBITS, GATES, WHERE, LAST, ERROR, QASM = range(8)
BREAK = "qarm_lib_debug_break"
HEADER = "qarm.h"                              # its inline functions (qarm_run, ...) are not the program's own code
NO_LIB = ("no libqarm in this program: build it with qarm-cc --native (or --debug), and start it first "
          "(the library is loaded when the program runs)")


class Failed(Exception):
    pass


class Commands:
    """The commands, over what a debugger gives: number(expr), text(expr), kind_of(expr), address(expr),
    set_break(), caller(), finish_run()."""

    def __init__(self, dbg):
        self.dbg = dbg

    # the library's functions, called in the program; they have no debug information, so each call names its type
    def _text(self, what, limit=0):
        if what != ERROR:
            self._move("step", 0)                 # no circuit: the reason, as a failure
        return self.dbg.text("((const char *(*)(int, long))qarm_lib_debug_text)(%d, %d)" % (what, limit))

    def _move(self, fn, n):
        r = self.dbg.number("((long (*)(long))qarm_lib_debug_%s)(%d)" % (fn, n))
        if r < 0:
            raise Failed(self._text(ERROR).strip())
        return r

    @staticmethod
    def _int(args, default, what="a number"):
        if not args:
            return default
        try:
            return int(args[0], 0)
        except ValueError:
            raise Failed("%s: %s expected" % (args[0], what))

    def _after_move(self):
        return self._text(LAST) + self._text(STATE, 8)

    def qbreak(self, args):
        self.dbg.set_break()
        return "QNative: the program will stop at every circuit it runs (qstep, qstate, qgates; qreturn to go on)\n"

    def qwhere(self, args):
        out = self._text(WHERE)
        c = self.dbg.caller()
        return out + ("called from %s\n" % c if c else "")

    def qstep(self, args):
        self._move("step", self._int(args, 1))
        return self._after_move()

    def qback(self, args):
        self._move("step", -self._int(args, 1))
        return self._after_move()

    def qgoto(self, args):
        if not args:
            raise Failed("qgoto N, or qgoto end")
        self._move("goto", 1 << 40 if args[0] == "end" else self._int(args, 0))
        return self._after_move()

    def qstate(self, args):
        return self._text(STATE, self._int(args, 0))

    def qprobs(self, args):
        return self._text(PROBS, self._int(args, 0))

    def qqubits(self, args):
        return self._text(QUBITS)

    def qgates(self, args):
        return self._text(GATES, self._int(args, 0))

    def qopen(self, args):
        kind = None
        if args and args[0] in ("-c", "-d", "-a"):
            kind = "cda".index(args[0][1])
            args = args[1:]
        if not args:
            raise Failed("qopen EXPR [THETA]: a qarm_circuit, a qarm_dcircuit, or a qarm_ansatz and its parameters")
        if kind is None:
            kind = self.dbg.kind_of(args[0])
        if kind is None:
            raise Failed("%s: not a qarm_circuit, qarm_dcircuit or qarm_ansatz that the debugger knows the type of "
                         "(qopen -c, -d or -a EXPR says which)" % args[0])
        if kind == 2 and len(args) < 2:
            raise Failed("an ansatz needs its parameters: qopen %s THETA (an array of double)" % args[0])
        table = self.dbg.address(args[0])
        theta = self.dbg.address(args[1], pointer=True) if len(args) > 1 else 0
        r = self.dbg.number("((int (*)(int, const void *, const double *))qarm_lib_debug_open)(%d, (const void *)%d, "
                            "(const double *)%d)" % (kind, table, theta))
        if r < 0:
            raise Failed(self._text(ERROR).strip())
        return self._text(WHERE)

    def qseed(self, args):
        if not args:
            raise Failed("qseed N")
        self.dbg.number("((int (*)(unsigned long long))qarm_lib_debug_seed)(%dULL)" % (self._int(args, 0) & (2**64 - 1)))
        return "the measurements' random numbers: seed %s\n" % args[0]

    def qclose(self, args):
        self.dbg.number("((int (*)(void))qarm_lib_debug_close)()")
        return ""

    def qreturn(self, args):
        return self.dbg.finish_run() or ""

    NAMES = ("qbreak", "qwhere", "qstep", "qback", "qgoto", "qstate", "qprobs", "qqubits", "qgates", "qopen", "qseed",
             "qclose", "qreturn")
    HELP = {line.split()[0]: line.strip() for line in __doc__.splitlines() if line.startswith("    q")}

    def run(self, name, line):
        try:
            return getattr(self, name)(shlex.split(line or ""))
        except Failed as e:
            return "QNative: %s\n" % e


# ---------------------------------------------------------------- qtrace: the program's circuits as OpenQASM
QASM_HEAD = re.compile(r"^// (\S+)\s+qubits=(\d+) clbits=(\d+) gates=(\d+) unsupported=(\d+)\s+table=(\S+) gate-table=(\S+)")
GATE_TAIL = re.compile(r"\s*// (?:gate (\d+)|init)$")
MAX_LINES = 20000                                 # OpenQASM statements in all


def element_lines(path, decl_line, count):
    """The line of each element of the array whose definition starts at decl_line of path (1-based), when it has
    `count` of them: the table a circuit's gates come from, so a step shows the gate's own line. None otherwise."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            src = f.read().split("\n")
    except OSError:
        return None
    text = "\n".join(src[decl_line - 1:])
    out, depth, line, i, n, started, item = [], 0, decl_line, 0, len(text), False, True
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
        elif text.startswith("//", i):
            i = text.find("\n", i)
            if i < 0:
                break
            continue
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            if j < 0:
                break
            line += text.count("\n", i, j)
            i = j + 2
            continue
        elif c in "\"'":
            j = i + 1
            while j < n and text[j] != c:
                j += 2 if text[j] == "\\" else 1
            i = j + 1
            continue
        elif not started:
            if c == ";":
                return None                          # a declaration without elements
            if c == "{":
                started, depth = True, 1
        elif c in "{(":
            if depth == 1 and item:
                out.append(line)
                item = False
            depth += 1
        elif c in "})":
            depth -= 1
            if depth == 0:
                break
        elif c == "," and depth == 1:
            item = True
        elif not c.isspace() and depth == 1 and item:
            out.append(line)                         # an element that is not in braces: a macro, a name
            item = False
        i += 1
    return out if len(out) == count else None


def combine(runs, notes):
    """One OpenQASM 2.0 program from the runs: their gates in order, every qubit reset between two runs. The
    statement lines, and the source line of each line (0: a declaration or a comment)."""
    nq = max([r["qubits"] for r in runs] + [1])
    regs = list(dict.fromkeys(d for r in runs for d in r["cregs"]))     # each run's, once, in order
    qasm, lines = ["OPENQASM 2.0;", 'include "qelib1.inc";', "qreg q[%d];" % nq] + regs, [0] * (3 + len(regs))
    for n, r in enumerate(runs):
        qasm.append("// run %d: %s %s, %d qubit%s%s" % (n + 1, r["kind"], r["name"] or "", r["qubits"],
                    "" if r["qubits"] == 1 else "s", " (%s:%d)" % (r["file"], r["line"]) if r["line"] else ""))
        lines.append(0)
        if n:
            for q in range(runs[n - 1]["qubits"]):           # the qubits the run before used
                qasm.append("reset q[%d];" % q)
                lines.append(r["line"])
        for text, gate in r["body"]:
            qasm.append(text)
            if gate is None:
                lines.append(0)
            else:                                    # a gate: its line in the table, else the line that ran it
                lines.append(r["gate_lines"][gate] if r["gate_lines"] and gate >= 0 else r["line"])
    return "\n".join(qasm) + "\n", lines


def qtrace(out, source, max_runs):
    import gdb
    src_name = os.path.basename(source)
    runs, notes, total = [], [], 0
    gdb.execute("set pagination off", to_string=True)
    gdb.execute("set confirm off", to_string=True)
    gdb.execute("set breakpoint pending on", to_string=True)
    gdb.execute("set disable-randomization off", to_string=True)   # in a container personality() may be refused
    gdb.Breakpoint(BREAK, internal=True)
    output = out + ".out"
    gdb.execute("run > %s 2>&1 < /dev/null" % shlex.quote(output), to_string=True)
    stopped_early = False
    while gdb.selected_inferior().pid:
        try:
            frame = gdb.newest_frame()
        except gdb.error:
            break
        if frame.name() != BREAK:
            notes.append("the program stopped outside a circuit run (%s): a signal?" % (frame.name() or "?"))
            break
        if len(runs) >= max_runs or total >= MAX_LINES:
            notes.append("only the first %d circuit runs are shown" % len(runs))
            stopped_early = True
            break
        text = gdb.parse_and_eval("((const char *(*)(int, long))qarm_lib_debug_text)(%d, 0)" % QASM).string()
        head = QASM_HEAD.match(text)
        if not head:
            notes.append("run %d: %s" % (len(runs) + 1, text.strip()))
        else:
            kind, qubits, clbits, gates, unsupported, table, gate_table = head.groups()
            run = {"kind": kind, "qubits": int(qubits), "clbits": int(clbits), "gates": int(gates),
                   "unsupported": int(unsupported), "name": None, "file": src_name, "line": 0, "gate_lines": None,
                   "body": [], "cregs": []}
            # the line of the program that ran it: the newest frame of the program's own source file
            f = frame
            while f is not None:
                sal = f.find_sal()
                if sal.symtab is not None and os.path.basename(sal.symtab.filename) == src_name:
                    run["line"] = sal.line
                    break
                f = f.older()
            # the table of the gates: a variable of the program (static or global, else a local of that frame)
            sym = None
            addr = int(gate_table, 16) if gate_table.startswith("0x") else 0
            if addr:
                try:
                    info = gdb.execute("info symbol %d" % addr, to_string=True)
                    m = re.match(r"^(\S+) in section", info)
                    if m:
                        sym = gdb.lookup_static_symbol(m.group(1)) or gdb.lookup_global_symbol(m.group(1))
                except gdb.error:
                    pass
                if sym is None and f is not None:
                    try:
                        block = f.block()
                        while block is not None and sym is None:
                            for s_ in block:
                                if s_.is_variable and s_.type.strip_typedefs().code == gdb.TYPE_CODE_ARRAY:
                                    v = s_.value(f)
                                    if v.address is not None and int(v.address) == addr:
                                        sym = s_
                                        break
                            if block.function is not None:
                                break
                            block = block.superblock
                    except (gdb.error, RuntimeError):
                        pass
            if sym is not None:
                run["name"] = sym.name
                if sym.symtab is not None and os.path.basename(sym.symtab.filename) == src_name and sym.line:
                    run["gate_lines"] = element_lines(source, sym.line, run["gates"])
            for ln in text.split("\n")[1:]:
                if not ln.strip():
                    continue
                m = GATE_TAIL.search(ln)
                if m:
                    run["body"].append((ln[:m.start()], int(m.group(1)) if m.group(1) else -1))
                else:
                    if ln.startswith("creg "):
                        run["cregs"].append(ln)
                    else:
                        run["body"].append((ln, None))
            if run["unsupported"]:
                notes.append("run %d (%s, line %d): %d gate%s no OpenQASM 2.0 statement and %s left out (shown "
                             "as comments)" % (len(runs) + 1, kind, run["line"], run["unsupported"],
                                               " has" if run["unsupported"] == 1 else "s have",
                                               "is" if run["unsupported"] == 1 else "are"))
            total += len(run["body"])
            runs.append(run)
        gdb.execute("continue", to_string=True)
    if stopped_early or gdb.selected_inferior().pid:
        gdb.execute("kill", to_string=True)
    try:
        with open(output, encoding="utf-8", errors="replace") as f:
            program_output = f.read()[:20000]
        os.unlink(output)
    except OSError:
        program_output = ""
    if not runs:
        result = {"status": 1, "error": "the program ran no circuit (QCIRC, QDCIRC or a VQE ansatz)" +
                  ("; " + "; ".join(notes) if notes else ""), "output": program_output}
    else:
        qasm, lines = combine(runs, notes)
        named = [r["name"] for r in runs if r["name"]]
        result = {"status": 0, "qasm": qasm, "lines": lines, "kernel": ", ".join(dict.fromkeys(named)) or "main",
                  "runs": [{k: r[k] for k in ("kind", "name", "qubits", "clbits", "gates", "line", "unsupported")}
                           for r in runs], "notes": notes, "output": program_output}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)


# ---------------------------------------------------------------- gdb
def _gdb():
    import gdb

    class Gdb:
        @staticmethod
        def _eval(expr):
            if not gdb.selected_inferior().pid:
                raise Failed("the program is not running: qbreak, then run")
            try:
                gdb.parse_and_eval("(void *)qarm_lib_debug_text")
            except gdb.error:
                raise Failed(NO_LIB)
            try:
                return gdb.parse_and_eval(expr)
            except gdb.error as e:
                raise Failed(str(e))

        def number(self, expr):
            return int(self._eval(expr))

        def text(self, expr):
            return self._eval(expr).string()

        @staticmethod
        def _value(expr):
            try:
                return gdb.parse_and_eval(expr)
            except gdb.error as e:
                raise Failed("%s: %s" % (expr, e))

        def kind_of(self, expr):
            v = self._value(expr)
            t = v.type
            if t.strip_typedefs().code == gdb.TYPE_CODE_PTR:
                t = t.strip_typedefs().target()
            return KINDS.get(str(t.unqualified()))

        def address(self, expr, pointer=False):
            v = self._value(expr)
            code = v.type.strip_typedefs().code
            if code == gdb.TYPE_CODE_PTR:
                return int(v)
            if code == gdb.TYPE_CODE_ARRAY or not pointer:
                if v.address is None:
                    raise Failed("%s has no address" % expr)
                return int(v.address)
            raise Failed("%s: an array or a pointer expected" % expr)

        @staticmethod
        def set_break():
            gdb.execute("set breakpoint pending on", to_string=True)
            for b in gdb.breakpoints() or ():
                if b.location == BREAK:
                    return
            b = gdb.Breakpoint(BREAK)
            b.commands = "silent\nqwhere"

        @staticmethod
        def _user_frame():
            """The newest frame of the program's own code (one with source lines), and the frame it called."""
            f, below = gdb.newest_frame(), None
            while f is not None:
                sal = f.find_sal()
                if sal.symtab is not None and f.name() != BREAK and not sal.symtab.filename.endswith(HEADER):
                    return f, below
                f, below = f.older(), f
            return None, None

        def caller(self):
            f, _ = self._user_frame()
            if f is None:
                return None
            sal = f.find_sal()
            return "%s (%s:%d)" % (f.name(), sal.symtab.filename, sal.line)

        def finish_run(self):
            if not gdb.selected_inferior().pid:
                raise Failed("the program is not running")
            f, below = self._user_frame()
            if below is None:
                raise Failed("the program is in its own code already")
            below.select()
            gdb.execute("finish")

    commands = Commands(Gdb())

    def make(name):
        class C(gdb.Command):
            __doc__ = Commands.HELP.get(name, name)

            def __init__(self):
                super().__init__(name, gdb.COMMAND_DATA)

            def invoke(self, arg, from_tty):
                gdb.write(commands.run(name, arg))
        C()

    for n in Commands.NAMES:
        make(n)

    class QTrace(gdb.Command):
        """qtrace OUT SOURCE [RUNS]: the program's circuits as one OpenQASM 2.0 program, with source lines (JSON)"""

        def __init__(self):
            super().__init__("qtrace", gdb.COMMAND_RUNNING)

        def invoke(self, arg, from_tty):
            a = shlex.split(arg or "")
            if len(a) < 2:
                raise gdb.GdbError("qtrace OUT SOURCE [RUNS]")
            qtrace(a[0], a[1], int(a[2]) if len(a) > 2 else 64)
    QTrace()
    gdb.write("QNative commands: qbreak, qwhere, qstep, qback, qgoto, qstate, qprobs, qqubits, qgates, qopen, qseed, "
              "qreturn, qclose (help qstate, ...)\n")


# ---------------------------------------------------------------- lldb
_lldb_commands = None


def _lldb_make(debugger):
    import lldb

    class Lldb:
        @staticmethod
        def _frame():
            p = debugger.GetSelectedTarget().GetProcess()
            if not p.IsValid() or p.GetState() != lldb.eStateStopped:
                raise Failed("the program is not running: qbreak, then run")
            return p.GetSelectedThread().GetSelectedFrame()

        def _eval(self, expr, check=True):
            f = self._frame()
            if check and not debugger.GetSelectedTarget().FindFunctions("qarm_lib_debug_text").GetSize():
                raise Failed(NO_LIB)
            v = f.EvaluateExpression(expr)
            if not v.IsValid() or v.GetError().Fail():
                raise Failed("%s: %s" % (expr, v.GetError().GetCString()))
            return v

        def number(self, expr):
            return self._eval(expr).GetValueAsSigned()

        def text(self, expr):
            addr = self._eval(expr).GetValueAsUnsigned()
            err = lldb.SBError()
            out, proc = [], debugger.GetSelectedTarget().GetProcess()
            while True:                                           # in pieces: a long listing
                piece = proc.ReadMemory(addr, 4096, err)
                if err.Fail() or not piece:
                    break
                end = piece.find(b"\0")
                out.append(piece if end < 0 else piece[:end])
                if end >= 0:
                    break
                addr += len(piece)
            return b"".join(out).decode("utf-8", "replace")

        def kind_of(self, expr):
            t = self._eval(expr, check=False).GetType()
            if t.IsPointerType():
                t = t.GetPointeeType()
            return KINDS.get(t.GetUnqualifiedType().GetName())

        def address(self, expr, pointer=False):
            v = self._eval(expr, check=False)
            t = v.GetType()
            if t.IsPointerType():
                return v.GetValueAsUnsigned()
            if t.IsArrayType() or not pointer:
                a = v.GetLoadAddress()
                if a == lldb.LLDB_INVALID_ADDRESS:
                    raise Failed("%s has no address" % expr)
                return a
            raise Failed("%s: an array or a pointer expected" % expr)

        @staticmethod
        def set_break():
            t = debugger.GetSelectedTarget()
            for i in range(t.GetNumBreakpoints()):
                names = lldb.SBStringList()
                t.GetBreakpointAtIndex(i).GetNames(names)
                if "qnative" in [names.GetStringAtIndex(k) for k in range(names.GetSize())]:
                    return
            b = t.BreakpointCreateByName(BREAK)
            b.AddName("qnative")
            debugger.HandleCommand("breakpoint command add -o qwhere %d" % b.GetID())

        def _user_frame(self):
            th = self._frame().GetThread()
            below = None
            for f in th:
                le = f.GetLineEntry()
                if le.IsValid() and f.GetFunctionName() != BREAK and le.GetFileSpec().GetFilename() != HEADER:
                    return f, below
                below = f
            return None, None

        def caller(self):
            f, _ = self._user_frame()
            if f is None:
                return None
            le = f.GetLineEntry()
            return "%s (%s:%d)" % (f.GetFunctionName(), le.GetFileSpec().GetFilename(), le.GetLine())

        def finish_run(self):
            f, below = self._user_frame()
            if below is None:
                raise Failed("the program is in its own code already")
            was = debugger.GetAsync()
            debugger.SetAsync(False)
            th = f.GetThread()
            th.StepOutOfFrame(below)
            debugger.SetAsync(was)
            le = th.GetFrameAtIndex(0).GetLineEntry()
            return "back in %s (%s:%d)\n" % (th.GetFrameAtIndex(0).GetFunctionName(), le.GetFileSpec().GetFilename(),
                                             le.GetLine())

    return Commands(Lldb())


def _lldb_command(name):
    def run(debugger, command, result, internal_dict):
        global _lldb_commands
        if _lldb_commands is None:
            _lldb_commands = _lldb_make(debugger)
        result.AppendMessage(_lldb_commands.run(name, command).rstrip("\n"))
    run.__doc__ = Commands.HELP.get(name, name)
    return run


for _n in Commands.NAMES:
    globals()["_cmd_" + _n] = _lldb_command(_n)


def __lldb_init_module(debugger, internal_dict):
    for n in Commands.NAMES:
        debugger.HandleCommand("command script add -o -f %s._cmd_%s %s" % (__name__, n, n))
    print("QNative commands: qbreak, qwhere, qstep, qback, qgoto, qstate, qprobs, qqubits, qgates, qopen, qseed, "
          "qreturn, qclose (help qstate, ...)")


try:
    import gdb as _gdb_module                     # inside gdb
    _gdb()
except ImportError:
    pass
