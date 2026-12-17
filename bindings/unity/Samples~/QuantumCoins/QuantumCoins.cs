// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Quantum coins: put this script on any GameObject (an empty one will do) and press Play.
//   Space: toss two entangled coins. Each lands heads or tails at random, yet the two always land the same way.
//   Q:     toss one quantum coin: a qubit in superposition, measured.
// The tosses run off the main thread (Quantum.Run); the screen is drawn with OnGUI, so no other package is needed.
using System.Collections.Generic;
using QNative;
using UnityEngine;

public class QuantumCoins : MonoBehaviour
{
    string version = "";
    string left = "?", right = "?", single = "?";
    int tosses, same;
    bool busy;
    readonly List<string> log = new List<string>();

    async void Start()
    {
        version = await Quantum.Run(() => Quantum.Info());
    }

    async void Update()
    {
        if (busy) return;
        if (Input.GetKeyDown(KeyCode.Space))
        {
            busy = true;
            // one shot of a Bell pair: h 0 puts qubit 0 in superposition, cx 0 1 entangles qubit 1 with it
            var counts = await Quantum.Run(() => Quantum.Counts("h 0; cx 0 1", 1, "simulator"));
            foreach (var outcome in counts.Keys)                   // one outcome: "00" or "11" (qubit 0 last)
            {
                left = outcome[1] == '0' ? "Heads" : "Tails";
                right = outcome[0] == '0' ? "Heads" : "Tails";
            }
            tosses++;
            if (left == right) same++;
            log.Insert(0, $"{left} / {right}");
            if (log.Count > 8) log.RemoveAt(8);
            busy = false;
        }
        else if (Input.GetKeyDown(KeyCode.Q))
        {
            busy = true;
            var r = await Quantum.Run(() => Quantum.Random(1, "simulator"));
            single = r[0] < 0.5 ? "Heads" : "Tails";
            busy = false;
        }
    }

    void OnGUI()
    {
        GUILayout.BeginArea(new Rect(20, 20, 520, 420), GUI.skin.box);
        GUILayout.Label(version);
        GUILayout.Space(8);
        GUILayout.Label($"Entangled coins (Space): {left} / {right}");
        GUILayout.Label($"Tosses: {tosses}, landed the same way: {same}");
        foreach (var line in log) GUILayout.Label("   " + line);
        GUILayout.Space(8);
        GUILayout.Label($"Quantum coin (Q): {single}");
        GUILayout.EndArea();
    }
}
