# QNative — QISA, the open quantum instruction set

**QISA** puts quantum work into ordinary AArch64, x86-64 and RISC-V (RV64) programs. A program is compiled once, with clang or gcc:

- on any CPU, every quantum instruction is skipped and the program computes the answer classically;
- under a **QISA runtime**, the same instructions run on a quantum computer or a simulator.

The program's own C functions and tables are the instructions' operands. There is no circuit language in the program.

This repository holds the open part of [QNative](https://qnative.site/): the specification and what a program or a
runtime needs to implement it, and the source code of QNative's bindings for languages, hosts and devices, and of its
examples.

| | |
|---|---|
| [`docs/qarm_isa.md`](docs/qarm_isa.md) | **The specification** (QISA 1.8): the instructions, their encoding on AArch64, x86-64 and RV64, operands, results and refusals, and the profiles. QNative's own runtimes implement 1.8 from release v1.20.0; v1.19.0 and earlier implement 1.5 |
| [`include/qarm_isa.h`](include/qarm_isa.h) | The constants and layouts of the specification, normative and self-contained (C99) |
| [`include/qarm.h`](include/qarm.h) | The C interface for programs: one function per instruction, with the classical fallbacks a CPU runs |
| `include/qarm_rt.h`, `qarm_lib.h`, `qarm_sv.h`, `qarm.inc` | The runtime interface, the library interface, the fallbacks' state vector, the assembly macros |
| [`tests/conformance`](tests/conformance) | **The conformance program**: issues every instruction's raw packets and checks what a runtime does |
| [`docs/qarm_runtime_guide.md`](docs/qarm_runtime_guide.md) | How to write a runtime |
| [`docs/qisa2_draft.md`](docs/qisa2_draft.md) | **The draft of QISA 2.0**, the instruction set derived from [MR(O)](https://mrolang.org): one table format, two letters R(P, t) and M(P), a numbered vocabulary, oracles lifted from the program's own functions |
| `include/qisa2.h`, `qisa2_packet.h`, `qisa2_rt.h` | The draft's layouts, the packets of a C program, the interface of a library that runs texts |
| [`runtime/qisa2`](runtime/qisa2) | The draft's reference runtime in Python: a text executed letter by letter |
| `runtime/minimal/qisa2_letters.h`, `qisa2_run.c`, `qisa2_minimal.c` | The draft's minimal runtime in C: the engine in one header, a program that runs a text file, and a QEMU plugin for QAVAIL, QCAPS, QRUN and QMEAN |
| [`runtime/minimal`](runtime/minimal) | A conforming runtime of about 200 lines (Core and Circuit profiles), as a QEMU plugin |
| [`examples/qarm`](examples/qarm) | Programs to start from: GHZ and Toffoli, Grover's search, VQE for H2 |

## Bindings and examples

| | |
|---|---|
| [`bindings/`](bindings) | QNative for Excel (desktop and web), PostgreSQL, Python, JavaScript, C# and .NET, Unity, Java, Rust, Go, MATLAB, Godot, Android, iOS, AI agents (MCP), ESP32, STM32 and Flipper Zero |
| [`bindings/core/qnative_core.h`](bindings/core/qnative_core.h) | The interface of the QNative functions that every binding calls |
| [`examples/`](examples) | Programs and workbooks: C, C#, Java, Rust, PostgreSQL, Excel, the codebreaker game, Roblox |

The bindings are thin layers over QNative's engine (libqarm and the core of the QNative functions). The engine is
not in this repository: it comes as binaries, under the QNative License, in every
[release](https://github.com/quantag/qnative-releases/releases/latest), inside the packages for each language and
host. The build files of the bindings expect the engine's sources beside them, so build on a release's package, as
the binding's page on [docs.qnative.site](https://docs.qnative.site/) describes. `bindings/js/libqarm.wasm` is not
here either; it is at [docs.qnative.site/assets/qarm/](https://docs.qnative.site/runtimes/webassembly.html).

## Try it

On any machine, the classical path:

```bash
gcc -O1 -Iinclude examples/qarm/ghz.c -o ghz -lm && ./ghz
gcc -O1 -Iinclude tests/conformance/qarm_conformance.c -o conformance -lm && ./conformance   # every test skipped: no runtime
```

With the QNative runtime, the same binaries run their quantum instructions on a simulator or a quantum computer:

```bash
qarm-run ./ghz                              # the exact simulator
qarm-run -b simulator ./ghz                 # shots sampled
qarm-run -b ibm -c config.json ./ghz        # IBM Quantum; a QDMI or QRMI device is chosen in config.json too
qarm-run ./conformance
```

NVIDIA CUDA-Q is a backend of `qarm_exec.py` (`--backend cudaq`). See
[Backends](https://docs.qnative.site/runtimes/backends.html).

`qarm-run`, `qarm-cc`, libqarm and the integrations for Excel, PostgreSQL, Android, iOS and AI agents are in the
[releases](https://github.com/quantag/qnative-releases/releases/latest). The JavaScript module (WebAssembly) is at
[docs.qnative.site/assets/qarm/](https://docs.qnative.site/runtimes/webassembly.html).

- **Documentation:** [docs.qnative.site](https://docs.qnative.site/) — the QISA reference is at
  [docs.qnative.site/reference/isa.html](https://docs.qnative.site/reference/isa.html)
- **Website:** [qnative.site](https://qnative.site/)
- **Contact:** info@quantag-it.com

Some sections of the specification and the runtime guide mention parts of QNative that are not in this repository
(the QEMU plugin, libqarm, the oracle tools). They are distributed as binaries in the releases.

## License

Copyright 2026 Quantag IT Solutions GmbH. Everything in this repository is licensed under the Apache License,
Version 2.0 (`LICENSE`); see `NOTICE`. The QNative engine, distributed as binaries in the releases, is under the
[QNative License](https://docs.qnative.site/reference/license.html): free for personal use, teaching, non-commercial
research and a 90-day evaluation by companies.
