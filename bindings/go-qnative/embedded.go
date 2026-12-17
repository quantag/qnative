// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH

// The module's library for this system: none in the sources. packaging/build_go.py writes embedded_<system>.go for
// each system it has a library for, and puts on this file the build constraint that leaves those systems out.

package qnative

import "runtime"

var embeddedLibrary []byte

const embeddedSystem = runtime.GOOS + "-" + runtime.GOARCH

const embeddedFile = "libqarm"
