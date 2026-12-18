// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// QNative.Quantum: quantum circuits computed on board by the QNative library (Quantum.fpp).
//
// The library (libqnative.a, C) is not thread-safe. Every call to it is made from a command handler, and the
// commands are async: they run on the component's own thread, one at a time. A long computation keeps only this
// thread busy.

#include "QNative/Quantum/Quantum.hpp"

#include <cstdio>
#include <cstring>

#include "Fw/Time/Time.hpp"
#include "Os/RawTime.hpp"
#include "qnative_fprime.h"

namespace QNative {

namespace {

//! The library's reports are not printed: what matters comes back as a result or a refusal's reason
void quiet(const char*, void*) {}

//! One argument of one text value, or of one number
qn_arg text(qn_cell& c, const char* s) {
    c = {QN_TEXT, 0, s};
    return {&c, 1, 1, 0};
}

qn_arg number(qn_cell& c, double v) {
    c = {QN_NUM, v, nullptr};
    return {&c, 1, 1, 0};
}

//! Milliseconds since a time
U32 since(const Os::RawTime& start) {
    Os::RawTime now;
    now.now();
    U32 us = 0;
    if (now.getDiffUsec(start, us) != Os::RawTime::OP_OK) {
        return 0;
    }
    return us / 1000;
}

}  // namespace

// ----------------------------------------------------------------------
// Component construction and destruction
// ----------------------------------------------------------------------

Quantum::Quantum(const char* const compName) : QuantumComponentBase(compName) {}

Quantum::~Quantum() {}

// ----------------------------------------------------------------------
// Helpers
// ----------------------------------------------------------------------

void Quantum::prepare() {
    if (!this->m_ready) {
        qarm_lib_on_message(quiet, nullptr);
        qn_init("F Prime", nullptr, nullptr);
        this->m_ready = true;
        this->m_maxQubits = static_cast<U8>(qnative_max_qubits(0));
        qn_result r;
        const qn_arg* none[QN_MAX_ARGS] = {};
        if (qn_call(QN_F_NATIVE, none, &r) && r.rows > 0 && r.c[0].kind == QN_TEXT) {
            this->log_ACTIVITY_LO_Ready(Fw::String(r.c[0].text), this->m_maxQubits);
        }
        qn_free(&r);
    }
    Fw::ParamValid valid;
    const U8 wanted = this->paramGet_MAX_QUBITS(valid);
    if ((valid == Fw::ParamValid::VALID || valid == Fw::ParamValid::DEFAULT) && wanted != this->m_maxQubits &&
        wanted >= 2 && wanted <= 24) {
        this->m_maxQubits = static_cast<U8>(qnative_max_qubits(wanted));
        this->log_ACTIVITY_LO_MaxQubitsSet(this->m_maxQubits);
    }
    this->tlmWrite_MaxQubits(this->m_maxQubits);
}

void Quantum::refuse(const char* what, const char* why) {
    this->m_refusals++;
    this->log_WARNING_LO_Refused(Fw::String(what), Fw::String(why));
    this->tlmWrite_Refusals(this->m_refusals);
}

bool Quantum::measure(const char* what, const char* circuit, U32 shots) {
    this->prepare();
    if (shots < 1 || shots > 100000) {
        this->refuse(what, "shots, 1 to 100000");
        return false;
    }
    Os::RawTime start;
    start.now();
    qn_cell c[3];
    const qn_arg a[3] = {text(c[0], circuit), number(c[1], shots), text(c[2], "simulator")};
    const qn_arg* args[QN_MAX_ARGS] = {&a[0], &a[1], &a[2]};
    qn_result r;
    if (!qn_call(QN_F_COUNTS, args, &r)) {
        this->refuse(what, r.error[0] ? r.error : "out of memory");
        qn_free(&r);
        return false;
    }
    const U32 ms = since(start);

    // the rows are outcome, count: the OUTCOME_EVENTS most frequent, the most frequent first
    int best[OUTCOME_EVENTS];
    U32 found = 0;
    for (int row = 0; row < r.rows; row++) {
        const double count = r.c[2 * row + 1].num;
        U32 at = found;
        while (at > 0 && r.c[2 * best[at - 1] + 1].num < count) {
            at--;
        }
        if (at >= OUTCOME_EVENTS) {
            continue;
        }
        if (found < OUTCOME_EVENTS) {
            found++;
        }
        for (U32 i = found - 1; i > at; i--) {
            best[i] = best[i - 1];
        }
        best[at] = row;
    }
    FW_ASSERT(found > 0);
    const char* top = r.c[2 * best[0]].text;
    const U32 topCount = static_cast<U32>(r.c[2 * best[0] + 1].num);
    const U8 qubits = static_cast<U8>(std::strlen(top));
    this->m_runs++;
    this->log_ACTIVITY_HI_CircuitResult(qubits, shots, static_cast<U32>(r.rows), Fw::String(top), topCount, ms);
    for (U32 i = 0; i < found; i++) {
        this->log_ACTIVITY_LO_CircuitOutcome(Fw::String(r.c[2 * best[i]].text),
                                             static_cast<U32>(r.c[2 * best[i] + 1].num));
    }
    this->tlmWrite_Runs(this->m_runs);
    this->tlmWrite_LastQubits(qubits);
    this->tlmWrite_LastShots(shots);
    this->tlmWrite_LastOutcomes(static_cast<U32>(r.rows));
    this->tlmWrite_LastTopOutcome(Fw::TlmString(top));
    this->tlmWrite_LastTopCount(topCount);
    this->tlmWrite_LastMilliseconds(ms);
    qn_free(&r);
    return true;
}

// ----------------------------------------------------------------------
// Handler implementations for commands
// ----------------------------------------------------------------------

void Quantum::RUN_CIRCUIT_cmdHandler(FwOpcodeType opCode, U32 cmdSeq, const Fw::CmdStringArg& circuit, U32 shots) {
    const bool ok = this->measure("RUN_CIRCUIT", circuit.toChar(), shots);
    this->cmdResponse_out(opCode, cmdSeq, ok ? Fw::CmdResponse::OK : Fw::CmdResponse::EXECUTION_ERROR);
}

void Quantum::GHZ_cmdHandler(FwOpcodeType opCode, U32 cmdSeq, U8 qubits, U32 shots) {
    bool ok = false;
    if (qubits < 2 || qubits > 24) {
        this->prepare();
        this->refuse("GHZ", "qubits, 2 to the limit (MAX_QUBITS)");
    } else {
        char circuit[24 * 12];
        int at = std::snprintf(circuit, sizeof circuit, "h 0");
        for (int q = 1; q < qubits; q++) {
            at += std::snprintf(circuit + at, sizeof circuit - static_cast<size_t>(at), "; cx %d %d", q - 1, q);
        }
        ok = this->measure("GHZ", circuit, shots);
    }
    this->cmdResponse_out(opCode, cmdSeq, ok ? Fw::CmdResponse::OK : Fw::CmdResponse::EXECUTION_ERROR);
}

void Quantum::QAOA_cmdHandler(FwOpcodeType opCode, U32 cmdSeq, const Fw::CmdStringArg& cost) {
    this->prepare();
    Os::RawTime start;
    start.now();
    qn_cell c;
    const qn_arg a = text(c, cost.toChar());
    const qn_arg* args[QN_MAX_ARGS] = {&a};
    qn_result r;
    bool ok = false;
    if (qn_call(QN_F_QAOA, args, &r)) {
        const U32 ms = since(start);
        this->m_runs++;
        this->log_ACTIVITY_HI_QaoaResult(Fw::String(r.c[0].text), r.c[1].num, ms);
        this->tlmWrite_Runs(this->m_runs);
        this->tlmWrite_LastQaoaBits(Fw::TlmString(r.c[0].text));
        this->tlmWrite_LastQaoaCost(r.c[1].num);
        this->tlmWrite_LastMilliseconds(ms);
        ok = true;
    } else {
        this->refuse("QAOA", r.error[0] ? r.error : "out of memory");
    }
    qn_free(&r);
    this->cmdResponse_out(opCode, cmdSeq, ok ? Fw::CmdResponse::OK : Fw::CmdResponse::EXECUTION_ERROR);
}

void Quantum::SELF_CHECK_cmdHandler(FwOpcodeType opCode, U32 cmdSeq) {
    this->prepare();
    Os::RawTime start;
    start.now();
    (void)qarm_lib_set("QARM_BACKEND", "exact");  // the check starts from the backend a program starts with
    const bool passed = qnative_check() == 0;
    std::fflush(stdout);
    qarm_lib_on_message(quiet, nullptr);
    this->log_ACTIVITY_HI_SelfCheck(passed, since(start));
    this->cmdResponse_out(opCode, cmdSeq, passed ? Fw::CmdResponse::OK : Fw::CmdResponse::EXECUTION_ERROR);
}

void Quantum::REQUEST_GROUND_RUN_cmdHandler(FwOpcodeType opCode,
                                            U32 cmdSeq,
                                            const Fw::CmdStringArg& circuit,
                                            U32 shots) {
    U32 place = GROUND_REQUESTS;
    U32 waiting = 0;
    for (U32 i = 0; i < GROUND_REQUESTS; i++) {
        if (this->m_pending[i] != 0) {
            waiting++;
        } else if (place == GROUND_REQUESTS) {
            place = i;
        }
    }
    if (place == GROUND_REQUESTS) {
        this->refuse("REQUEST_GROUND_RUN", "8 requests wait for the ground already");
        this->cmdResponse_out(opCode, cmdSeq, Fw::CmdResponse::EXECUTION_ERROR);
        return;
    }
    const U32 request = this->m_nextRequest++;
    this->m_pending[place] = request;
    this->log_ACTIVITY_HI_GroundRunRequested(request, shots, circuit);
    this->tlmWrite_GroundPending(waiting + 1);
    this->cmdResponse_out(opCode, cmdSeq, Fw::CmdResponse::OK);
}

void Quantum::GROUND_RESULT_cmdHandler(FwOpcodeType opCode,
                                       U32 cmdSeq,
                                       U32 request,
                                       const Fw::CmdStringArg& device,
                                       const Fw::CmdStringArg& job,
                                       U32 shots,
                                       const Fw::CmdStringArg& outcome,
                                       U32 count) {
    bool found = false;
    U32 waiting = 0;
    for (U32 i = 0; i < GROUND_REQUESTS; i++) {
        if (request != 0 && this->m_pending[i] == request) {
            this->m_pending[i] = 0;
            found = true;
        } else if (this->m_pending[i] != 0) {
            waiting++;
        }
    }
    if (!found) {
        this->log_WARNING_LO_GroundResultUnknown(request);
        this->cmdResponse_out(opCode, cmdSeq, Fw::CmdResponse::VALIDATION_ERROR);
        return;
    }
    this->log_ACTIVITY_HI_GroundResult(request, device, job, shots, outcome, count);
    this->tlmWrite_GroundPending(waiting);
    this->tlmWrite_GroundTopOutcome(Fw::TlmString(outcome.toChar()));
    this->tlmWrite_GroundTopCount(count);
    this->tlmWrite_GroundDevice(Fw::TlmString(device.toChar()));
    this->cmdResponse_out(opCode, cmdSeq, Fw::CmdResponse::OK);
}

}  // namespace QNative
