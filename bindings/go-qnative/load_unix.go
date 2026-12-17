// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH

//go:build darwin || linux

package qnative

import "github.com/ebitengine/purego"

func open(path string) (uintptr, error) {
	return purego.Dlopen(path, purego.RTLD_NOW|purego.RTLD_LOCAL)
}

func bind(h uintptr, name string, fn any) error {
	p, err := purego.Dlsym(h, name)
	if err != nil {
		return err
	}
	purego.RegisterFunc(fn, p)
	return nil
}
