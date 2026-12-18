# libqarm from other languages

libqarm, the QISA runtime in C, is also built as a shared library. Any language that can call C can then
use it. Run circuits, get quantum random bytes, do VQE, time evolution and the oracle instructions on the
same backends as a QISA program: `exact`, `simulator`, `ibm` (IBM Quantum) and `qdmi` (a device behind QDMI).
At run time you need nothing but the library itself: no Python, no Qiskit.

| system | library | link with |
|---|---|---|
| Windows | `qarm.dll` | `qarm_imp.lib` (`qarm.lib` is the static library) |
| Linux | `libqarm.so` | `-lqarm` |
| macOS | `libqarm.dylib` | `-lqarm` |

Take it from a [release](https://github.com/quantag/qnative-releases/releases/latest): `lib/qarm` in the Linux
tarball and in the Windows zip.

The interface is `include/qarm_lib.h`. Its functions are the `qarm_rt_*` of `qarm_rt.h` and a few `qarm_lib_*`
for the library itself. Its data are the tables of `qarm_isa.h`, whose layouts the QISA specification fixes
(`docs/qarm_isa.md`, section 5): a gate is 16 bytes, a Pauli term 24, an ansatz operation 32. Only those
functions are exported.

| | |
|---|---|
| `qarm_rt_circuit`, `qarm_rt_dcircuit` | a circuit's shots (QCIRC); with mid-circuit measurements, resets, conditions and parity (QDCIRC) |
| `qarm_rt_circuit_bits` | a circuit's shots on a device with more than 64 qubits: (qubits + 63) / 64 words per shot |
| `qarm_rt_rand`, `qarm_rt_caps` | random bytes (QRAND, measured on a QPU); the runtime's capabilities (QCAPS) |
| `qarm_rt_load`, `_expect_n`, `_grad`, `_vsample`, `_submit`/`_poll`/`_wait`, `_session`, `_free` | VQE: energies in batches (one job each on a QPU), gradients, samples, asynchronous jobs |
| `qarm_rt_evolve`, `qarm_rt_lindblad` | time evolution with an error bound, closed and open systems |
| `qarm_rt_oracle_parse`, `_search`, `_min`, `_count`, `_period`, `_simon`, `_bv`, ... | the oracle instructions on an oracle from `tools/qarm_oracle.py` |
| `qarm_lib_version`, `qarm_lib_isa` | the library's version (1.0.0) and the QISA version it implements |
| `qarm_lib_set`, `qarm_lib_get`, `qarm_lib_backend` | settings, by their environment variables' names: `QARM_BACKEND`, `QARM_CONFIG`, `QARM_SEED`, ... |
| `qarm_lib_on_message`, `qarm_lib_last_message` | the runtime's reports (and the reasons it refuses a call) to your function instead of stderr |
| `qarm_lib_debug_open`, `_step`, `_goto`, `_text`, `_state`, `_seed`, `_close`, `_break` | a circuit walked gate by gate on a state vector, for debuggers (`qarm-debug`) |

The settings matter for a DLL. On Windows the library has its own C runtime, so a variable that a host sets in
its environment after starting, such as `os.environ` in Python, does not reach it. `qarm_lib_set` does.
`QARM_BACKEND` and `QARM_CONFIG` change only while no VQE problem is loaded. The library is not thread-safe, so
call it from one thread at a time.

## Python: `python/libqarm.py`

ctypes, one file, no dependencies. The library is found through `QARM_LIB`, then beside the file or in the
installation's `lib/qarm`, then in the system's paths.

```python
import libqarm
q = libqarm.Library()
print(q.version, q.isa, q.backend)                                 # 1.0.0 1.4 exact
print(q.counts(2, [("h", 0), ("cx", 0, 1)], shots=1000))           # {'00': 507, '11': 493}

h2 = libqarm.Hamiltonian(2, [("II", -1.0524), ("IZ", 0.3979), ("ZI", -0.3979), ("ZZ", -0.0113), ("XX", 0.1809)],
                         constant=0.7200)
with q.vqe(h2, libqarm.Ansatz(2, 1, [("ry", 0, 0), ("x", 1), ("cx", 0, 1)])) as v:
    print(v.energy([-2.9184]))                                     # (-1.1373..., 0.0)

q.set("QARM_BACKEND", "simulator")                                 # or "ibm" with q.set("QARM_CONFIG", "config.json")
q.on_message(print)                                                # the runtime's reports
```

## JavaScript: `js/`

libqarm compiled to WebAssembly, for browsers and Node.js 18+: an ES module (`libqarm.js`, `wasi.js`) and the
260 KB `libqarm.wasm`, with no native library and nothing to install. It has the QNative functions of Excel and
PostgreSQL too (`q.QCOUNTS("h 0; cx 0 1", 1000)`). It has the exact and simulator backends; IBM
Quantum and QDMI need the native library. `node bindings/js/examples/demo.mjs` runs the demo, and the documentation's
playground runs it in the browser. Details: `js/README.md`.

```js
import { Library } from "./libqarm.js";
const q = await Library.load();
console.log(q.counts(2, [["h", 0], ["cx", 0, 1]], { shots: 1000 }));   // { '00': 507, '11': 493 }
```

## Android: `android/`

libqarm as a native library for Android apps and games: `libqarm.so` for arm64-v8a, armeabi-v7a and x86_64, with
the QNative functions in it (`qn_call` of `core/qnative_core.h` beside the `qarm_rt_*` functions). It has the exact
and simulator backends: everything is computed on the device. `python3 packaging/build_android.py` builds every ABI
with the Android NDK and makes `qnative-android.zip`; `core/check.c` is a program that calls every function and checks
its result, for a device (`adb`). Details: the documentation's Android page.

## iOS: `ios/`

libqarm as a static library for iPhone, iPad and the simulator, with the QNative functions in it, packaged as
`QNative.xcframework` with its headers and a module map (`import QNative` in Swift). Only the library's interface
is visible in it. It has the exact and simulator backends: everything is computed on the device.
`python3 packaging/build_ios.py` builds it on a Mac with Xcode and makes `qnative-ios.zip`; `check.swift` calls
the functions from Swift. Details: the documentation's iOS page.

## Godot: `godot/`

The Godot addon: `godot/src/qnative_godot.cpp` is a GDExtension (built against godot-cpp at godot-4.3-stable) with the
class `QNative` (the functions as static methods) and `QNativeTask` (a call on Godot's worker threads), linked with the
core and libqarm. `godot/addons/qnative/qnative.gdextension` names the library for each platform; `godot/demo` is the
project *Quantum coins*. `packaging/build_godot.py` builds the libraries and makes `qnative-godot.zip`;
`tests/test_godot.py` runs `godot/tests/test_qnative.gd` in Godot 4.3 and 4.8, headless. See the documentation's
Godot page.

## Unity: `unity/`

The Unity package `com.quantag.qnative`: `csharp/QNative.cs` (copied in when the package is made), `unity/Runtime/
QNativeUnity.cs` (`Quantum.Run`, and the type C# 9 records need on .NET Standard 2.1), the editor tests and the sample
*Quantum coins*. `packaging/build_unity.py` puts libqarm for Windows, macOS, Linux, Android and iOS under
`Runtime/Plugins` with a `.meta` for each file, and makes the tarball that Unity's Package Manager installs;
`tests/test_unity.py` checks it without Unity. See the documentation's Unity page.

## ESP32: `esp32/`

libqarm and the QNative functions as an ESP-IDF component (`esp32/components/qnative`, ESP-IDF 5.5) for ESP32
microcontrollers: ESP32, ESP32-S3, ESP32-C3, with or without PSRAM. Users get it built, without sources:
`packaging/build_esp32.py` makes `qnative-esp32.zip`, the component with `libqnative.a` for each chip, its two headers
and the projects `esp32/check` (every function and the chip's limits) and `esp32/hello` (the smallest program). The
exact and simulator backends run on the chip; the most qubits is set when the program runs (`qnative_max_qubits`: 12
in internal RAM, 17 by itself with 4 MB PSRAM). `tests/test_esp32.py` builds the zip's projects against the zip's
libraries and runs them in Espressif's QEMU. Details: the documentation's ESP32 page.

## STM32: `stm32/`

libqarm and the QNative functions for STM32 microcontrollers. Users get them built, without sources:
`packaging/build_stm32.py` makes `qnative-stm32.zip`, `libqnative.a` for Cortex-M0+, M4F and M7 with two headers and
an example for QEMU's STM32F405 (`packaging/stm32`). The library is the folder `stm32/make_folder.py` makes (each C
file with the settings of `qnative_config.h` first), compiled with the GNU Arm toolchain. The exact and simulator
backends run on the chip; the most qubits is set when the program runs (`qnative_max_qubits`: 11 with 128 KB of RAM,
14 with 512 KB). `qnative_stm32_check()` runs `core/check.c` and the chip's limits; `tests/test_stm32.py` links the
zip's example with the zip's libraries and runs it in QEMU on each core. Details: the documentation's STM32 page.

## Arduino

`packaging/build_arduino.py` makes `qnative-arduino.zip`, the Arduino library QNative, of the two zips above: it
compiles nothing, and puts their `libqnative.a` where the Arduino builder looks for a precompiled library
(`src/<build.mcu>`), with `QNative.h`, `QNative.cpp` and the example GHZ of `packaging/arduino`. For boards of the
cores esp32 (Espressif) and STM32 (STMicroelectronics). `tests/test_arduino.py` compiles the example with arduino-cli
for a board of each folder and runs it in Espressif's QEMU on the ESP32 and the ESP32-C3. Details: the
documentation's Arduino page.

## F Prime: `fprime/`

A component for NASA's flight software framework F Prime: `QNative.Quantum` (`fprime/QNative/Quantum`: the FPP model
and C++), an active component that runs circuits and QAOA on the on-board simulator, with commands, events,
telemetry and the parameter `MAX_QUBITS`. Users get `qnative-fprime.zip` (`packaging/build_fprime.py`): the folder as
an F Prime library, `libqnative.a` for Linux x86-64 and AArch64 without sources (the same C files as STM32, with the
settings of `fprime/library/qnative_config.h`: no HTTP client, nothing loaded at run time), and `fprime/example`, an
F Prime project with the deployment `QNativeDemo`. `tests/test_fprime.py` builds the example with F Prime 4.4.2 and
runs the example's test through the F Prime ground system. Run in simulation only: nothing here has flown.
Details: the documentation's F Prime page.

## Flipper Zero: `flipper/`

An app for the Flipper Zero (an STM32WB55): a circuit of up to 12 qubits and 32 columns on the screen (4 and 8 of them at a time), its gates placed with
the buttons and run on the Flipper, a menu of eight algorithms as examples, and each run's circuit written to the SD
card as the text of `QCOUNTS`, to run it on a quantum computer from Excel. With the Flipper's WiFi Developer Board the
app sends a circuit to IBM Quantum itself (`qnative_ibm.c`, lines over the UART): the board's firmware is `flipper/wifi`,
an ESP-IDF project for the ESP32-S2 (`idf.py build`), whose `main/qfw.c` (the compiler to the device's gates on a chain
of its qubits, and IBM's REST API) has no board in it and is checked by `tests/test_flipper_wifi.py`. `cd bindings/flipper && ufbt` (pip install ufbt) builds `dist/qnative.fap`. A
Flipper app is loaded into RAM, where libqarm does not fit, so the app has a simulator of its own (`qflip_sim.c`, no
Flipper in it); `tests/test_flipper.py` compares it with a second simulator and with `QCOUNTS` of libqarm. Details:
the documentation's page Flipper Zero.

## C#: `csharp/`

`Qarm.cs` holds the binding (P/Invoke, .NET 6 or newer) and `Program.cs` is the demo: a Bell pair, QRAND, and H2
by VQE. `dotnet run --project bindings/csharp` runs it. The library goes beside the program, or `QARM_LIB` names
it.

```csharp
var q = new Quantag.Qarm.Runtime();
var bell = q.Counts(2, new[] { Gate.H(0), Gate.CX(0, 1) }, 1000);
using var vqe = q.Vqe(h2, new Ansatz(2, 1).RY(0, 0).X(1).CX(0, 1));
var (e, err) = vqe.Energy(new[] { -2.9184 });
```

## Rust: `rust/`

A crate named `qarm`, with no dependencies. `build.rs` links the library from `QARM_LIB_DIR`. On Windows, `qarm.dll`
must be on `PATH` at run time.

```
QARM_LIB_DIR=build/libqarm cargo run --example demo
```

## Python for PyPI: `python-qnative/`

The Python package `qnative` (`pip install qnative`): the QNative functions for Python (`qnative.qaoa`,
`qnative.vqe`, `qnative.molecule`, ...) on ctypes, with no dependencies, and `python/libqarm.py` in it as
`qnative.libqarm`. `packaging/build_pypi.py` makes a wheel for each system with libqarm in it (built with
`QARM_QNATIVE=ON` and `QARM_CURL_DLOPEN=ON`); `tests/test_pypi.py` installs one with pip and uses it. See
`python-qnative/README.md`.

The npm package `qnative` is `js/`: `packaging/build_npm.py`, `tests/test_npm.py`.

## Go: `go-qnative/`

The Go module `github.com/quantag/qnative-go`: the QNative functions for Go (`qnative.QAOA`, `qnative.VQE`, ...), with
libqarm for each system embedded and loaded with no cgo. `packaging/build_go.py` makes the module, `tests/test_go.py`
uses it from a new program. Without a packed module, `QNATIVE_LIBRARY` names a libqarm built with `-DQARM_QNATIVE=ON`.

## MATLAB: `matlab/`

The package `+qnative` for MATLAB and GNU Octave: the QNative functions in MATLAB code alone (`qnative.vqe`,
`qnative.molecule`, `qnative.qaoa`, ...), which call the Java package (`java/`) through MATLAB's Java interface, so
nothing is compiled for MATLAB. `packaging/build_matlab.py` makes `qnative-matlab.zip` from that code and the jar;
`tests/test_matlab.py` runs `matlab/tests/test_qnative.m` in GNU Octave.
See the documentation's MATLAB page.

## Excel: `excel/`

`qnative.xll` is an add-in for 64-bit Excel on Windows, with libqarm built in: `=QRAND()`,
`=QCOUNTS("h 0; cx 0 1", 1000)`, `=QENERGY(...)`, `=QVQE(...)`, `=QEVOLVE(...)` and `=QAOA(...)` in worksheet cells. Circuits and
Hamiltonians are ranges or text, and the backend is an argument. `QNative-demo.xlsx` is a demo workbook with
charts, and `examples/excel/QNative-usecases.xlsx` answers six business questions with `QAOA`. See [excel/README.md](excel/README.md).

## Excel on the web and on Mac: `excel-web/`

An Office add-in with the same functions as custom functions, with the same formulas (`=QCOUNTS("h 0; cx 0 1", 1000)`), running
libqarm in WebAssembly in the browser: for Excel on the web, on Mac, and on Windows without `qnative.xll`. Install it
from its `manifest.xml` (Upload My Add-in). See [excel-web/README.md](excel-web/README.md).

## DuckDB: `duckdb/`

The same functions as an extension of DuckDB (1.3 and later), one file with libqarm in it: `FROM qcounts(...)`,
`SELECT qvqe(...)`, `SELECT qaoa_agg(i, j, w) FROM cost`. See [duckdb/README.md](duckdb/README.md).

## PostgreSQL: `postgres/`

The extension `qnative` has the same functions in SQL: `SELECT * FROM qcounts('h 0; cx 0 1', 1000)`,
`SELECT qenergy(...)`, `SELECT * FROM qvqe(...)`, `SELECT (qaoa(i, j, w)).* FROM cost`. See [postgres/README.md](postgres/README.md).

## One core, an adapter for each host: `core/`

`core/qnative_core.c` has the QNative functions themselves (QNATIVE, QRAND, QCOUNTS, QENERGY, QVQE, QEVOLVE, QAOA, and QMOLECULE and
QUCCSD, whose quantum chemistry is in `core/qnative_chem.h`): how
a circuit, a Hamiltonian and an ansatz are written, which backend a call runs on, the limits and the messages.
It knows no host. `excel/qnative_xll.c` and `postgres/qnative_pg.c` are adapters: each turns its host's values
into the core's (`qn_arg`), calls `qn_call`, and turns the result (`qn_result`) into what the host returns. A new
host is a new adapter; a new function is added to the core once and each adapter gives it its host's form.

## C and C++

`#include "qarm_lib.h"` and link the shared library. With CMake, use `target_link_libraries(prog qarm_shared)`,
which defines `QARM_DLL`. A QISA program in C built with `-DQARM_RUNTIME` also runs against the shared library:

```
cc -O2 -DQARM_RUNTIME -DQARM_DLL -iquote include examples/qarm/ghz.c -Lbuild/libqarm -lqarm -o ghz
```

`tests/test_libqarm_shared.py` checks the exports, the C program, and the Python, C# and Rust bindings, on Linux,
macOS and Windows.
