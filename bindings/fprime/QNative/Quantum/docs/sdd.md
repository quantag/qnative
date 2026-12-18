# QNative::Quantum

Quantum circuits computed on board by the QNative library: a state-vector simulator on the flight computer.

## Design

`Quantum` is an active component. Every command is asynchronous: it is queued and handled on the component's own
thread, one at a time. The QNative library (`libqnative.a`, C) is not thread-safe, and only this thread calls it. A
long computation keeps this thread busy and nothing else; give the thread a priority below the deployment's control
tasks.

The library computes on the computer it runs on. It has no HTTP client and loads no other library: the component
opens no connection. Its memory is the heap: the state vector of n qubits takes 2^n × 16 bytes while a circuit runs,
and is freed after it. `MAX_QUBITS` bounds it. A circuit with more qubits is refused before memory is asked for.

The library is made ready at the first command (the event `Ready`). The parameter `MAX_QUBITS` is read at each
command, on the component's thread, so a new value holds from the next command on.

## Commands

| Command | Arguments | Description |
|---|---|---|
| `RUN_CIRCUIT` | `circuit: string size 200`, `shots: U32` | Runs the circuit on the simulator, measures every qubit `shots` times (1 to 100000) |
| `GHZ` | `qubits: U8`, `shots: U32` | `h 0`, then `cx` along the chain, measured |
| `QAOA` | `cost: string size 200` | QAOA for a QUBO cost on the simulator |
| `SELF_CHECK` | | Every QNative function against the result it must give; the lines go to the console |
| `REQUEST_GROUND_RUN` | `circuit: string size 200`, `shots: U32` | Emits `GroundRunRequested` with a new ticket; up to 8 tickets wait at once |
| `GROUND_RESULT` | `ticket: U32`, `device: string size 40`, `job: string size 40`, `shots: U32`, `outcome: string size 40`, `count: U32` | The answer to a waiting ticket; any other ticket is a validation error |

A command the library refuses ends with `EXECUTION_ERROR` after the event `Refused`.

## Events

| Event | Severity | Description |
|---|---|---|
| `Ready` | activity low | The library and its backend, the most qubits |
| `CircuitResult` | activity high | Qubits, shots, how many different outcomes, the most frequent outcome and its count, milliseconds |
| `CircuitOutcome` | activity low | One outcome and its count; the eight most frequent, the most frequent first |
| `QaoaResult` | activity high | The bits, their cost, milliseconds |
| `Refused` | warning low | The command and the library's reason |
| `SelfCheck` | activity high | Passed or not, milliseconds |
| `GroundRunRequested` | activity high | Ticket, shots, circuit |
| `GroundResult` | activity high | Ticket, device, job, shots, outcome, count |
| `GroundResultUnknown` | warning low | `GROUND_RESULT` named a ticket that is not waiting |
| `MaxQubitsSet` | activity low | The simulator's limit changed |

The last character of an outcome is qubit 0.

## Telemetry

| Channel | Type | Description |
|---|---|---|
| `Runs` | `U32` | Circuits and QAOA runs computed |
| `Refusals` | `U32` | Requests the library refused |
| `LastQubits`, `LastShots`, `LastOutcomes` | `U8`, `U32`, `U32` | The last circuit |
| `LastTopOutcome`, `LastTopCount` | `string size 32`, `U32` | Its most frequent outcome |
| `LastMilliseconds` | `U32` | The time of the last computation |
| `LastQaoaBits`, `LastQaoaCost` | `string size 32`, `F64` | The last QAOA |
| `MaxQubits` | `U8` | The simulator's limit in use |
| `GroundPending` | `U32` | Tickets without an answer |
| `GroundTopOutcome`, `GroundTopCount`, `GroundDevice` | `string size 40`, `U32`, `string size 40` | The last ground run |

## Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `MAX_QUBITS` | `U8` | 16 | The most qubits of the simulator, 2 to 24 |

## Requirements

| Requirement | Description | Verification |
|---|---|---|
| QN-001 | The component shall run a circuit given as text on the on-board simulator and report the measured outcomes | Integration test |
| QN-002 | The component shall refuse what the library refuses, with its reason, and fail the command | Integration test |
| QN-003 | The component shall not use more qubits than `MAX_QUBITS` | Integration test |
| QN-004 | The component shall call the library from one thread only | Inspection |
| QN-005 | The component shall open no network connection | Inspection |
| QN-006 | The component shall hand a circuit to the ground and accept one answer for each ticket | Integration test |
