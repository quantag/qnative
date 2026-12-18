# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH

module QNative {

  @ Quantum circuits computed on board by the QNative library: a state-vector simulator on the flight computer.
  @ Nothing leaves the computer; a circuit for a quantum computer on the ground is handed to the ground as an event
  @ (REQUEST_GROUND_RUN) and its result comes back as a command (GROUND_RESULT).
  active component Quantum {

    # ----------------------------------------------------------------------
    # Commands
    # ----------------------------------------------------------------------

    @ Run a circuit on the on-board simulator and measure every qubit.
    @ The circuit is QNative's text: "h 0; cx 0 1; ry 1 pi/2".
    async command RUN_CIRCUIT(
      circuit: string size 200 @< The circuit: statements separated by ";"
      shots: U32 @< How many times it is measured, 1 to 100000
    )

    @ Prepare and measure a GHZ state: h on qubit 0, then cx along the chain.
    async command GHZ(
      qubits: U8 @< 2 to the limit (parameter MAX_QUBITS)
      shots: U32 @< How many times it is measured, 1 to 100000
    )

    @ Find the bits with a small cost by QAOA on the on-board simulator.
    @ The cost is a QUBO as QNative's text: "0 1 2; 0 -2; 1 -1" is 2*x0*x1 - 2*x0 - x1.
    async command QAOA(
      cost: string size 200 @< The cost: terms separated by ";", each the bits and their coefficient
    )

    @ Run every QNative function and compare with the result it must give. The lines go to the console.
    async command SELF_CHECK

    @ Ask the ground to run a circuit on a quantum computer: the request leaves as the event GroundRunRequested.
    async command REQUEST_GROUND_RUN(
      circuit: string size 200 @< The circuit: statements separated by ";"
      shots: U32 @< How many times it is to be measured
    )

    @ The ground's answer to GroundRunRequested: the outcome that came most often.
    async command GROUND_RESULT(
      ticket: U32 @< The number of the request
      device: string size 40 @< Where it ran: the name of the quantum computer, or "simulator"
      job: string size 40 @< The job's id on that device ("" on a simulator)
      shots: U32 @< How many times it was measured
      outcome: string size 40 @< The outcome that came most often; its last character is qubit 0
      count: U32 @< How often it came
    )

    # ----------------------------------------------------------------------
    # Events
    # ----------------------------------------------------------------------

    @ The library is ready
    event Ready(
      what: string size 120 @< What the library is and which backend it computes on
      maxQubits: U8 @< The most qubits of the simulator
    ) severity activity low format "QNative: {}; up to {} qubits"

    @ A circuit ran on the on-board simulator
    event CircuitResult(
      qubits: U8 @< The qubits measured
      shots: U32 @< How many times
      outcomes: U32 @< How many different outcomes came
      top: string size 32 @< The outcome that came most often; its last character is qubit 0
      count: U32 @< How often it came
      milliseconds: U32 @< The time the computation took
    ) severity activity high format "Circuit on {} qubits, {} shots: {} outcomes, most often {} ({} times), {} ms"

    @ One outcome of the last circuit and its count (the eight that came most often)
    event CircuitOutcome(
      outcome: string size 32 @< The outcome; its last character is qubit 0
      count: U32 @< How often it came
    ) severity activity low format "Outcome {}: {}"

    @ QAOA found the bits
    event QaoaResult(
      bits: string size 32 @< The bits; the first is bit 0
      cost: F64 @< Their cost
      milliseconds: U32 @< The time the computation took
    ) severity activity high format "QAOA: the bits {}, cost {}, {} ms"

    @ The library refused a request, with its reason
    event Refused(
      what: string size 20 @< The command
      why: string size 160 @< The library's message
    ) severity warning low format "{} refused: {}"

    @ The self check ran
    event SelfCheck(
      passed: bool @< Every function gave the result it must give
      milliseconds: U32 @< The time it took
    ) severity activity high format "QNative self check passed: {}, {} ms"

    @ A circuit for a quantum computer on the ground: the ground runs it and answers with GROUND_RESULT
    event GroundRunRequested(
      ticket: U32 @< The number of the request, to give back in GROUND_RESULT
      shots: U32 @< How many times it is to be measured
      circuit: string size 200 @< The circuit
    ) severity activity high format "Ground run {} requested, {} shots: {}"

    @ The ground answered a request
    event GroundResult(
      ticket: U32 @< The number of the request
      device: string size 40 @< Where it ran
      job: string size 40 @< The job's id on that device
      shots: U32 @< How many times it was measured
      outcome: string size 40 @< The outcome that came most often
      count: U32 @< How often it came
    ) severity activity high format "Ground run {} on {} (job {}), {} shots: most often {} ({} times)"

    @ GROUND_RESULT named a request that is not waiting
    event GroundResultUnknown(
      ticket: U32 @< The number given
    ) severity warning low format "Ground result for request {}, which is not waiting"

    @ The limit of the simulator changed
    event MaxQubitsSet(
      maxQubits: U8 @< The most qubits of the simulator from now on
    ) severity activity low format "QNative: up to {} qubits"

    # ----------------------------------------------------------------------
    # Telemetry
    # ----------------------------------------------------------------------

    @ Circuits and QAOA runs computed on board
    telemetry Runs: U32

    @ Requests the library refused
    telemetry Refusals: U32

    @ The qubits of the last circuit
    telemetry LastQubits: U8

    @ The shots of the last circuit
    telemetry LastShots: U32

    @ How many different outcomes the last circuit gave
    telemetry LastOutcomes: U32

    @ The outcome the last circuit gave most often
    telemetry LastTopOutcome: string size 32

    @ How often it came
    telemetry LastTopCount: U32

    @ The time of the last computation in milliseconds
    telemetry LastMilliseconds: U32

    @ The bits QAOA found last
    telemetry LastQaoaBits: string size 32

    @ Their cost
    telemetry LastQaoaCost: F64

    @ The most qubits of the simulator
    telemetry MaxQubits: U8

    @ Requests to the ground that have no answer yet
    telemetry GroundPending: U32

    @ The outcome the last ground run gave most often
    telemetry GroundTopOutcome: string size 40

    @ How often it came
    telemetry GroundTopCount: U32

    @ Where the last ground run ran
    telemetry GroundDevice: string size 40

    # ----------------------------------------------------------------------
    # Parameters
    # ----------------------------------------------------------------------

    @ The most qubits of the on-board simulator, 2 to 24: the state vector of n qubits takes 2^n * 16 bytes
    param MAX_QUBITS: U8 default 16

    # ----------------------------------------------------------------------
    # Standard ports
    # ----------------------------------------------------------------------

    time get port timeCaller
    command reg port cmdRegOut
    command recv port cmdIn
    command resp port cmdResponseOut
    text event port logTextOut
    event port logOut
    telemetry port tlmOut
    param get port prmGetOut
    param set port prmSetOut

  }

}
