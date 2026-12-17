// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH

//go:build windows

package qnative

import (
	"fmt"
	"syscall"
	"unsafe"

	"github.com/ebitengine/purego"
)

var loadLibraryEx = syscall.NewLazyDLL("kernel32.dll").NewProc("LoadLibraryExW")

const loadWithAlteredSearchPath = 0x8 // the DLL's own folder for its dependencies

func open(path string) (uintptr, error) {
	p, err := syscall.UTF16PtrFromString(path)
	if err != nil {
		return 0, err
	}
	h, _, e := loadLibraryEx.Call(uintptr(unsafe.Pointer(p)), 0, loadWithAlteredSearchPath)
	if h == 0 {
		return 0, fmt.Errorf("cannot load %s: %v", path, e)
	}
	return h, nil
}

func bind(h uintptr, name string, fn any) error {
	p, err := syscall.GetProcAddress(syscall.Handle(h), name)
	if err != nil {
		return err
	}
	purego.RegisterFunc(fn, p)
	return nil
}
