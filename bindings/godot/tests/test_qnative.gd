# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# QNative in Godot, run headless in a project that has the addon (tests/test_godot.py makes it):
#   godot --headless --path <project> -s res://test_qnative.gd
# Each check prints "ok <name>"; the last line is "PASS", or "FAIL <name>: <what>" and the exit code is 1.
extends SceneTree

const H2 = "II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312"
var failed := false


func check(name: String, good: bool, what = "") -> void:
	if good:
		print("ok ", name)
	else:
		failed = true
		print("FAIL ", name, ": ", what)


func _init() -> void:
	await process_frame
	await run_checks()
	print("FAIL" if failed else "PASS")
	quit(1 if failed else 0)


func run_checks() -> void:
	check("class", ClassDB.class_exists("QNative") and ClassDB.class_exists("QNativeTask"))
	var info := QNative.info()
	check("info", info.begins_with("QNative for Godot "), info)
	check("info simulator", QNative.info("simulator").contains("simulator"), QNative.info("simulator"))

	var names := []
	for f in QNative.functions():
		names.append(f["name"])
	check("functions", names == ["QNATIVE", "QRAND", "QCOUNTS", "QENERGY", "QVQE", "QEVOLVE", "QAOA", "QMOLECULE",
								 "QUCCSD", "QEC", "QANNEAL", "QRESULT", "QLATTICE", "QSEARCH", "QMIN", "QCOUNT", "QPERIOD", "QAMPEST", "QCOLLISION", "QSIMON", "QBV"], str(names))

	var counts := QNative.counts("h 0; cx 0 1", 1000)
	var keys := counts.keys()
	keys.sort()
	check("counts", keys == ["00", "11"] and counts["00"] + counts["11"] == 1000, str(counts))
	var asked := QNative.counts_of("x 0; h 1; h 1", PackedStringArray(["01", "10", "00"]), 10)
	check("counts_of", asked == PackedInt64Array([10, 0, 0]), str(asked))

	var r := QNative.random(5)
	var in_range := r.size() == 5
	for x in r:
		in_range = in_range and x >= 0.0 and x < 1.0
	check("random", in_range, str(r))

	var e := QNative.energy(H2, "ry 0 p0; x 1; cx 0 1", PackedFloat64Array([0.0]))
	check("energy", absf(e - (-0.33240425 + 0.39793742 + 0.39793742 + 0.0112801)) < 1e-6, str(e))
	var es := QNative.energies(H2, "ry 0 p0; x 1; cx 0 1", [[0.0], [0.5]])
	check("energies", es.size() == 2 and absf(es[0] - e) < 1e-9, str(es))

	var v := QNative.vqe(H2, "ry 0 p0; x 1; cx 0 1")
	check("vqe", absf(v["energy"] - (-1.137306)) < 1e-5 and v["parameters"].size() == 1, str(v))

	var ev := QNative.evolve("X 1", "Z 1", PackedFloat64Array([0.0, PI / 4, PI / 2]))
	check("evolve", ev.size() == 3 and absf(ev[0] - 1) < 1e-9 and absf(ev[1]) < 1e-9 and absf(ev[2] + 1) < 1e-9, str(ev))

	var q := QNative.qaoa("0 0 -1; 1 1 -1; 0 1 3")
	check("qaoa text", q.has("bits") and absf(q["cost"] - (-1)) < 1e-9 and q["ones"].size() == 1, str(q))
	var q2 := QNative.qaoa([[0, 0, -1], [1, 1, -1], [0, 1, 3]])
	check("qaoa rows", absf(q2["cost"] - (-1)) < 1e-9, str(q2))

	var m := QNative.molecule("H 0 0 0; H 0 0 0.735")
	check("molecule", m.get("qubits") == 4.0 and m["terms"] > 4 and absf(m["hartree_fock_energy"] - (-1.1167)) < 1e-3, str(m))
	var ansatz := QNative.uccsd(2, 2)
	var hm := QNative.vqe(m["hamiltonian"], ansatz)
	check("molecule vqe", absf(hm["energy"] - (-1.1373)) < 1e-3, str(hm))

	var qec := QNative.qec("repetition", 3, 0.01, 0, 50000)
	check("qec", qec.has("rate") and qec["rate"] < 0.02 and qec["standard_error"] > 0, str(qec))

	var rows := QNative.call_function("QCOUNTS", ["x 0; x 1", 5])
	check("call_function", rows.size() == 1 and rows[0][0] == "11" and rows[0][1] == 5.0, str(rows))

	# a refusal: an empty value, push_error, the reason in last_error; "" again after a call that ran
	var bad := QNative.counts("frobnicate 0")
	check("refusal", bad.is_empty() and QNative.last_error() != "", QNative.last_error())
	QNative.info()
	check("last_error cleared", QNative.last_error() == "", QNative.last_error())
	QNative.call_function("NOSUCH", [])
	check("no such function", QNative.last_error().contains("no such function"), QNative.last_error())

	# off the main thread: several tasks, each done on the main thread with its result
	var main_id := OS.get_thread_caller_id()
	var tasks := []
	for i in 4:
		tasks.append(QNative.run(func(): return QNative.counts("x 0", 10 + i)))
	var done_on_main := true
	for i in 4:
		var t: QNativeTask = tasks[i]
		var got = await t.done
		done_on_main = done_on_main and OS.get_thread_caller_id() == main_id
		check("task %d" % i, t.is_done() and got == {"1": 10 + i} and t.get_result() == got, str(got))
	check("task on main thread", done_on_main)
	var failing := QNative.run(func(): return QNative.counts("frobnicate 0"))
	await failing.done
	check("task error", failing.get_error() != "", failing.get_error())

	# the demo's scene, if the project has it: tosses that land the same way, a quantum coin
	if ResourceLoader.exists("res://quantum_coins.tscn"):
		var scene: Control = load("res://quantum_coins.tscn").instantiate()
		root.add_child(scene)
		await process_frame
		check("demo version", scene.version_label.text.begins_with("QNative for Godot "), scene.version_label.text)
		for i in 5:
			await scene.toss_entangled()
		var faces: PackedStringArray = scene.coins_label.text.split(" / ")
		check("demo entangled", scene.tosses == 5 and scene.same == 5 and faces.size() == 2 and faces[0] == faces[1],
			  scene.coins_label.text + ", " + scene.tally_label.text)
		await scene.toss_single()
		check("demo quantum coin", scene.single_label.text in ["Heads", "Tails"], scene.single_label.text)
		scene.queue_free()
