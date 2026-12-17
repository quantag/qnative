# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# Quantum coins: two entangled coins that land heads or tails at random, yet always the same way, and one quantum
# coin. Each toss is a circuit run on QNative's simulator, off the main thread (QNative.run), so no frame waits.
#   Space, or the first button: toss the entangled coins (h 0; cx 0 1: a Bell pair, measured once)
#   Q, or the second button:    toss the quantum coin (a qubit in superposition, measured)
extends Control

var version_label := Label.new()
var coins_label := Label.new()
var tally_label := Label.new()
var history_label := Label.new()
var single_label := Label.new()
var tosses := 0
var same := 0
var history: Array[String] = []
var busy := false


func _ready() -> void:
	var box := VBoxContainer.new()
	box.position = Vector2(32, 24)
	box.add_theme_constant_override("separation", 10)
	add_child(box)
	coins_label.add_theme_font_size_override("font_size", 32)
	var toss := Button.new()
	toss.text = "Toss the entangled coins (Space)"
	toss.pressed.connect(toss_entangled)
	var single := Button.new()
	single.text = "Toss a quantum coin (Q)"
	single.pressed.connect(toss_single)
	for node in [version_label, toss, coins_label, tally_label, history_label, single, single_label]:
		box.add_child(node)
	version_label.text = QNative.info()
	coins_label.text = "? / ?"
	single_label.text = "?"
	print("Quantum coins: ", version_label.text)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_SPACE:
			toss_entangled()
		elif event.keycode == KEY_Q:
			toss_single()


func toss_entangled() -> void:
	if busy:
		return
	busy = true
	var counts: Dictionary = await QNative.run(func(): return QNative.counts("h 0; cx 0 1", 1, "simulator")).done
	busy = false
	if counts.is_empty():
		coins_label.text = QNative.last_error()
		return
	var outcome: String = counts.keys()[0]          # "00" or "11": qubit 0 is the last character
	var left := "Heads" if outcome[1] == "0" else "Tails"
	var right := "Heads" if outcome[0] == "0" else "Tails"
	coins_label.text = left + " / " + right
	tosses += 1
	if left == right:
		same += 1
	tally_label.text = "Tosses: %d, landed the same way: %d" % [tosses, same]
	history.push_front(left + " / " + right)
	history = history.slice(0, 8)
	history_label.text = "\n".join(history)


func toss_single() -> void:
	if busy:
		return
	busy = true
	var r: PackedFloat64Array = await QNative.run(func(): return QNative.random(1, "simulator")).done
	busy = false
	single_label.text = "Heads" if r.size() and r[0] < 0.5 else "Tails"
