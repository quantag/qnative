# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""QNativeDemo with the F Prime ground system: the commands of QNative.Quantum, their events and telemetry.

Start the deployment and the ground system first, then run this from the deployment's folder:

    fprime-gds -g none &
    pytest test/int
"""
from fprime_gds.common.testing_fw import predicates

Q = "QNativeDemo.qnative."


def args(event):
    return [a.val for a in event.get_args()]


def send(api, command, arguments, events, timeout=60):
    """the command sent, its events awaited in their order: the events found"""
    api.clear_histories()
    found = api.send_and_assert_event(Q + command, arguments, events=[Q + e for e in events], timeout=timeout)
    api.assert_event("CdhCore.cmdDisp.OpCodeCompleted", timeout=timeout)
    return found


def refused(api, command, arguments, why):
    api.clear_histories()
    api.send_command(Q + command, arguments)
    event = api.assert_event(Q + "Refused", timeout=30)
    assert args(event)[0] == command and why in args(event)[1], args(event)
    api.assert_event("CdhCore.cmdDisp.OpCodeError", timeout=30)


def test_ghz(fprime_test_api):
    """GHZ on 5 qubits: only 00000 and 11111 come, about half of the shots each"""
    api = fprime_test_api
    result = send(api, "GHZ", [5, 1000], ["CircuitResult", "CircuitOutcome", "CircuitOutcome"])
    qubits, shots, outcomes, top, count, _ = args(result[0])
    assert (qubits, shots, outcomes) == (5, 1000, 2), args(result[0])
    counts = {args(e)[0]: args(e)[1] for e in result[1:]}
    assert set(counts) == {"00000", "11111"} and sum(counts.values()) == 1000, counts
    assert 400 < counts["00000"] < 600, counts
    assert top in counts and count == max(counts.values())
    api.assert_telemetry(Q + "LastQubits", value=5, timeout=10)
    api.assert_telemetry(Q + "LastOutcomes", value=2, timeout=10)
    api.assert_telemetry(Q + "LastTopOutcome", value=top, timeout=10)
    api.assert_telemetry(Q + "MaxQubits", value=16, timeout=10)


def test_run_circuit(fprime_test_api):
    """x on qubit 0 and a Bell pair on qubits 1 and 2: 001 or 111"""
    api = fprime_test_api
    result = send(api, "RUN_CIRCUIT", ["x 0; h 1; cx 1 2", 500], ["CircuitResult", "CircuitOutcome", "CircuitOutcome"])
    assert args(result[0])[:3] == [3, 500, 2], args(result[0])
    assert {args(e)[0] for e in result[1:]} == {"001", "111"}
    api.assert_telemetry(Q + "LastShots", value=500, timeout=10)
    runs = api.assert_telemetry(Q + "Runs", timeout=10).get_val()
    send(api, "RUN_CIRCUIT", ["x 1", 10], ["CircuitResult", "CircuitOutcome"])
    api.assert_telemetry(Q + "Runs", value=runs + 1, timeout=10)
    api.assert_telemetry(Q + "LastTopOutcome", value="10", timeout=10)
    api.assert_telemetry(Q + "LastTopCount", value=10, timeout=10)


def test_refusals(fprime_test_api):
    """what the library refuses comes back with its reason, and the command fails"""
    api = fprime_test_api
    refused(api, "RUN_CIRCUIT", ["h 0; warp 1", 100], "warp")
    refused(api, "RUN_CIRCUIT", ["h 0", 0], "shots")
    refused(api, "GHZ", [17, 100], "17 qubits")
    refused(api, "GHZ", [1, 100], "qubits")
    api.assert_telemetry(Q + "Refusals", value=predicates.greater_than_or_equal_to(4), timeout=10)


def test_qaoa(fprime_test_api):
    """the cost 2*x0*x1 - 2*x0 - x1 is lowest, -2, at x0 = 1, x1 = 0"""
    api = fprime_test_api
    result = send(api, "QAOA", ["0 1 2; 0 -2; 1 -1"], ["QaoaResult"])
    bits, cost, _ = args(result[0])
    assert bits == "01" and cost == -2, args(result[0])       # the last character is bit 0
    api.assert_telemetry(Q + "LastQaoaBits", value="01", timeout=10)
    api.assert_telemetry(Q + "LastQaoaCost", value=-2, timeout=10)


def test_max_qubits(fprime_test_api):
    """the parameter MAX_QUBITS is the simulator's limit from the next command on"""
    api = fprime_test_api
    api.send_and_assert_command(Q + "MAX_QUBITS_PRM_SET", [6], timeout=30)
    try:
        api.clear_histories()
        api.send_command(Q + "GHZ", [6, 100])
        assert args(api.assert_event(Q + "MaxQubitsSet", timeout=30)) == [6]
        assert args(api.assert_event(Q + "CircuitResult", timeout=30))[0] == 6
        refused(api, "GHZ", [7, 100], "7 qubits")
    finally:
        api.send_and_assert_command(Q + "MAX_QUBITS_PRM_SET", [16], timeout=30)
    send(api, "GHZ", [16, 100], ["MaxQubitsSet", "CircuitResult"])
    api.assert_telemetry(Q + "MaxQubits", value=16, timeout=10)


def test_self_check(fprime_test_api):
    """every QNative function gives the result it must give, on this computer"""
    result = send(fprime_test_api, "SELF_CHECK", [], ["SelfCheck"], timeout=300)
    assert args(result[0])[0] is True, args(result[0])


def test_ground_run(fprime_test_api):
    """a circuit for the ground leaves as an event with its number; the answer with that number is taken once"""
    api = fprime_test_api
    result = send(api, "REQUEST_GROUND_RUN", ["h 0; cx 0 1", 4000], ["GroundRunRequested"])
    ticket, shots, circuit = args(result[0])
    assert (shots, circuit) == (4000, "h 0; cx 0 1"), args(result[0])
    pending = api.assert_telemetry(Q + "GroundPending", timeout=10).get_val()
    assert pending >= 1
    answer = [ticket, "ibm_fez", "d5abc", 4000, "11", 1990]
    result = send(api, "GROUND_RESULT", answer, ["GroundResult"])
    assert args(result[0]) == answer, args(result[0])
    api.assert_telemetry(Q + "GroundPending", value=pending - 1, timeout=10)
    api.assert_telemetry(Q + "GroundTopOutcome", value="11", timeout=10)
    api.assert_telemetry(Q + "GroundDevice", value="ibm_fez", timeout=10)
    api.clear_histories()
    api.send_command(Q + "GROUND_RESULT", answer)
    assert args(api.assert_event(Q + "GroundResultUnknown", timeout=30)) == [ticket]
