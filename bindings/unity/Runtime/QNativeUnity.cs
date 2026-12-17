// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// What Unity needs beside QNative.cs (the same file as in the NuGet package): the type that C# 9 records need on
// .NET Standard 2.1, and Quantum.Run, to call a function off the main thread so that a frame is not held up:
//
//   async void Start()
//   {
//       var counts = await Quantum.Run(() => Quantum.Counts("h 0; cx 0 1", 1000));
//       label.text = string.Join(", ", counts);          // back on the main thread: Unity's objects can be used
//   }
#nullable enable
using System;
using System.Threading.Tasks;

namespace QNative
{
    public static partial class Quantum
    {
        /// <summary>Runs a QNative call on a thread of the thread pool. Awaited in a MonoBehaviour, the code after the
        /// await runs on the main thread again. The calls take turns: libqarm runs one at a time.</summary>
        public static Task<T> Run<T>(Func<T> call) => Task.Run(call);
    }
}

#if !NET5_0_OR_GREATER
namespace System.Runtime.CompilerServices
{
    /// <summary>For the records of QNative.cs (init accessors), which .NET Standard 2.1 has not.</summary>
    internal static class IsExternalInit { }
}
#endif
