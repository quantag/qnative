// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// QNative.Quantum: quantum circuits computed on board by the QNative library (Quantum.fpp).

#ifndef QNative_Quantum_HPP
#define QNative_Quantum_HPP

#include "QNative/Quantum/QuantumComponentAc.hpp"

namespace QNative {

class Quantum final : public QuantumComponentBase {
  public:
    //! Requests to the ground that may wait for an answer at once
    static constexpr U32 GROUND_REQUESTS = 8;

    //! The outcomes of a circuit reported as events, the most frequent first
    static constexpr U32 OUTCOME_EVENTS = 8;

    //! Construct Quantum object
    explicit Quantum(const char* const compName);

    //! Destroy Quantum object
    ~Quantum();

  private:
    // ----------------------------------------------------------------------
    // Handler implementations for commands
    // ----------------------------------------------------------------------

    void RUN_CIRCUIT_cmdHandler(FwOpcodeType opCode, U32 cmdSeq, const Fw::CmdStringArg& circuit, U32 shots) override;

    void GHZ_cmdHandler(FwOpcodeType opCode, U32 cmdSeq, U8 qubits, U32 shots) override;

    void QAOA_cmdHandler(FwOpcodeType opCode, U32 cmdSeq, const Fw::CmdStringArg& cost) override;

    void SELF_CHECK_cmdHandler(FwOpcodeType opCode, U32 cmdSeq) override;

    void REQUEST_GROUND_RUN_cmdHandler(FwOpcodeType opCode,
                                       U32 cmdSeq,
                                       const Fw::CmdStringArg& circuit,
                                       U32 shots) override;

    void GROUND_RESULT_cmdHandler(FwOpcodeType opCode,
                                  U32 cmdSeq,
                                  U32 request,
                                  const Fw::CmdStringArg& device,
                                  const Fw::CmdStringArg& job,
                                  U32 shots,
                                  const Fw::CmdStringArg& outcome,
                                  U32 count) override;

    // ----------------------------------------------------------------------
    // Helpers: all of them run on the component's thread, the only one that calls the library
    // ----------------------------------------------------------------------

    //! The library made ready at the first command, and the parameter MAX_QUBITS applied
    void prepare();

    //! A circuit measured on the on-board simulator, its result as events and telemetry
    bool measure(const char* what, const char* circuit, U32 shots);

    //! A refusal: the event, the counter
    void refuse(const char* what, const char* why);

    bool m_ready = false;                    //!< qn_init was called
    U8 m_maxQubits = 0;                      //!< the limit in use
    U32 m_runs = 0;                          //!< circuits and QAOA runs computed
    U32 m_refusals = 0;                      //!< requests the library refused
    U32 m_nextRequest = 1;                   //!< the number of the next request to the ground
    U32 m_pending[GROUND_REQUESTS] = {};     //!< the requests that wait (0: a free place)
};

}  // namespace QNative

#endif
