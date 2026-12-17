// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// QNative in the Unity Editor (Window > General > Test Runner > EditMode): the native library loads, and the
// functions give what they give in every other host.
using System;
using System.Linq;
using NUnit.Framework;
using QNative;

namespace QNative.Tests
{
    public class QNativeTests
    {
        const string H2 = "II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312";

        [Test] public void Info() => StringAssert.StartsWith("QNative for Unity ", Quantum.Info());

        [Test]
        public void BellPair()
        {
            var counts = Quantum.Counts("h 0; cx 0 1", 1000);
            CollectionAssert.AreEquivalent(new[] { "00", "11" }, counts.Keys);
            Assert.AreEqual(1000, counts.Values.Sum());
        }

        [Test]
        public void RandomNumbers()
        {
            var r = Quantum.Random(5);
            Assert.AreEqual(5, r.Length);
            Assert.IsTrue(r.All(x => x >= 0 && x < 1));
        }

        [Test] public void Vqe() => Assert.AreEqual(-1.137306, Quantum.Vqe(H2, "ry 0 p0; x 1; cx 0 1").Energy, 1e-5);

        [Test]
        public void Qaoa()
        {
            var best = Quantum.Qaoa("0 0 -1; 1 1 -1; 0 1 3");
            Assert.AreEqual(-1, best.Cost, 1e-9);
        }

        [Test]
        public void OffTheMainThread()
        {
            var tasks = Enumerable.Range(0, 4).Select(_ => Quantum.Run(() => Quantum.Counts("x 0", 10))).ToArray();
            foreach (var t in tasks) Assert.AreEqual(10, t.Result["1"]);
        }

        [Test] public void Refusal() => Assert.Throws<QNativeException>(() => Quantum.Counts("frobnicate 0"));
    }
}
