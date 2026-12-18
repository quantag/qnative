# QNative for F Prime (__VERSION__)

An [F Prime](https://github.com/nasa/fprime) component that computes quantum circuits on the flight computer: the
QNative functions (circuits measured, QAOA) on a state-vector simulator, commanded and reported through F Prime's
commands, events, telemetry and parameters. The computer needs no network and no account: nothing leaves it.

Built for F Prime 4.4 on Linux, x86-64 and AArch64. It has been run in F Prime's simulation on Linux with the F Prime
ground system (GDS). It has not flown and has not been run on flight hardware.

    library.cmake                         the F Prime library: name this folder in a project's settings.ini
    QNative/Quantum/                      the component QNative.Quantum (FPP model, C++), docs/sdd.md
    QNative/include/                      the headers of the QNative library
    QNative/lib/linux-x86_64/libqnative.a the QNative library, built (no sources)
    QNative/lib/linux-aarch64/libqnative.a
    example/                              an F Prime project with the deployment QNativeDemo and its test

## Run the example

It needs what F Prime needs: Linux, git, a C++ compiler, CMake and Python 3.

    cd example
    git clone --branch v4.4.2 --recurse-submodules --depth 1 https://github.com/nasa/fprime lib/fprime
    python3 -m venv fprime-venv && . fprime-venv/bin/activate
    pip install -r lib/fprime/requirements.txt
    fprime-util generate
    cd QNativeDemo
    fprime-util build
    fprime-gds

`fprime-gds` starts the deployment and the ground system and opens it in the browser (http://127.0.0.1:5000). In
Commanding, send `QNativeDemo.qnative.GHZ` with 5 qubits and 1000 shots. Events shows

    QNative: QNative for F Prime ... backend exact ...; up to 16 qubits
    Circuit on 5 qubits, 1000 shots: 2 outcomes, most often 11111 (526 times), 0 ms
    Outcome 11111: 526
    Outcome 00000: 474

and Channels the telemetry (`LastTopOutcome`, `LastTopCount`, `Runs`, ...).

The test of the example sends every command and compares events and telemetry, with the ground system running
without its browser window:

    fprime-gds -g none &
    pytest test/int

## Add the component to your own deployment

1. Put the folder `qnative-fprime` beside or inside the project and name it in the project's `settings.ini`:

       [fprime]
       library_locations: ./lib/qnative-fprime

2. In the deployment's `Top/instances.fpp`, add an instance. The component is active: its computations run on its own
   thread.

       instance qnative: QNative.Quantum base id 0x10005000 \
         queue size 10 \
         stack size 256 * 1024 \
         priority 30

3. In `Top/topology.fpp`, add `instance qnative` to the topology. The pattern connections of a standard deployment
   (commands, events, telemetry, parameters, time) connect it.

4. `fprime-util generate` again, then `fprime-util build`.

## Commands

| Command | Arguments | What it does |
|---|---|---|
| `RUN_CIRCUIT` | circuit, shots | Runs the circuit on the on-board simulator and measures every qubit. The circuit is text: `h 0; cx 0 1; ry 1 pi/2` |
| `GHZ` | qubits, shots | Prepares and measures a GHZ state |
| `QAOA` | cost | Finds the bits with a small cost. The cost is text: `0 1 2; 0 -2; 1 -1` is 2·x0·x1 − 2·x0 − x1 |
| `SELF_CHECK` | | Runs every QNative function and compares with the result it must give |
| `REQUEST_GROUND_RUN` | circuit, shots | Hands a circuit to the ground as the event `GroundRunRequested`, with a ticket number |
| `GROUND_RESULT` | ticket, device, job, shots, outcome, count | The ground's answer to a ticket |

A circuit's gates: x y z h s sdg t tdg sx rx ry rz cx cz swap ccx qft iqft; `h 0-4` is h on each of qubits 0 to 4.
Up to 200 characters, 1 to 100000 shots. What the library refuses (an unknown gate, too many qubits) comes back as the
event `Refused` with the reason, and the command fails.

The parameter `MAX_QUBITS` (2 to 24, 16 until it is set) is the most qubits of the simulator: the state vector of n
qubits takes 2^n × 16 bytes of heap, 1 MB for 16 and 256 MB for 24.

Events, telemetry channels and the design are in `QNative/Quantum/docs/sdd.md`.

## A quantum computer on the ground

The flight computer simulates; it does not reach a quantum computer. `REQUEST_GROUND_RUN` is the on-board half of a
relay: the circuit leaves as an event, the ground runs it where it chooses, for example on IBM Quantum with QNative
for Linux, and sends `GROUND_RESULT` with the ticket. This package has no ground program for it: an operator, or a
script on the ground system, answers the ticket.

## Other processors

`-DQNATIVE_LIBRARY=/path/to/libqnative.a` at `fprime-util generate` names another build of the library.

QNative is licensed under the terms of LICENSE.md. F Prime is NASA's, under its own license; this package does not
contain it.
