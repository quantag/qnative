// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH

package qnative

import (
	"fmt"
	"math"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"unsafe"
)

// Call is a QNative function by name (QCOUNTS, QENERGY, ...), with its arguments in its order (at most 6): its
// result's rows of cells, as Excel and SQL get them. An argument is nil (left out: the function's default), a number
// (int, float64, ...), a string, []float64 (one row), [][]float64 (rows), []string (one column) or [][]Cell.
func Call(name string, args ...any) ([][]Cell, error) {
	f := -1
	for k, n := range Functions {
		if strings.EqualFold(n, name) {
			f = k
		}
	}
	if f < 0 {
		return nil, errorf("unknown function %s (one of %s)", name, strings.Join(Functions, ", "))
	}
	if len(args) > 6 {
		return nil, errorf("at most 6 arguments")
	}
	lib, err := library()
	if err != nil {
		return nil, err
	}

	// the arguments as the core's structures, in Go memory pinned until the call returns
	var pin runtime.Pinner
	defer pin.Unpin()
	var qargs [6]qnArg
	var argv [6]*qnArg
	for k, a := range args {
		rows, grid, err := cells(a)
		if err != nil {
			return nil, errorf("argument %d: %v", k+1, err)
		}
		if rows == nil {
			continue
		}
		ncols := 1
		for _, r := range rows {
			if len(r) > ncols {
				ncols = len(r)
			}
		}
		c := make([]qnCell, len(rows)*ncols+1) // one more: never empty
		for i, r := range rows {
			for j := 0; j < ncols && j < len(r); j++ {
				cell := &c[i*ncols+j]
				switch r[j].Kind {
				case Number:
					cell.kind, cell.num = 1, r[j].Num
				case Text:
					if r[j].Text != "" {
						b := append([]byte(strings.ReplaceAll(r[j].Text, "\x00", "?")), 0)
						pin.Pin(&b[0])
						cell.kind, cell.text = 2, &b[0]
					}
				}
			}
		}
		pin.Pin(&c[0])
		qargs[k] = qnArg{c: &c[0], rows: int32(len(rows)), cols: int32(ncols), grid: grid}
		argv[k] = &qargs[k]
	}
	pin.Pin(&qargs[0])
	pin.Pin(&argv[0])

	gate.Lock()
	defer gate.Unlock()
	res := new(qnResult)
	pin.Pin(res)
	ok := lib.call(int32(f), unsafe.Pointer(&argv[0]), unsafe.Pointer(res))
	defer lib.free(unsafe.Pointer(res))
	if ok == 0 {
		why := cstring(&res.err[0])
		if why == "" {
			why = "out of memory"
		}
		return nil, &Error{why}
	}
	rows, cols := int(res.rows), int(res.cols)
	if rows <= 0 || cols <= 0 || res.c == nil {
		return [][]Cell{}, nil
	}
	src := unsafe.Slice((*qnCell)(res.c), rows*cols)
	out := make([][]Cell, rows)
	for i := range out {
		out[i] = make([]Cell, cols)
		for j := range out[i] {
			c := src[i*cols+j]
			switch c.kind {
			case 1:
				out[i][j] = Cell{Kind: Number, Num: c.num}
			case 2:
				if c.text != nil {
					out[i][j] = Cell{Kind: Text, Text: cstring(c.text)}
				}
			case 3:
				why := "a value that cannot be used"
				if c.num == 1 {
					why = "no memory"
				}
				out[i][j] = Cell{Kind: Bad, Text: why}
			}
		}
	}
	return out, nil
}

// cells is an argument as rows of cells, and whether it is a grid (a range in Excel: never "left out", even empty);
// nil rows: left out.
func cells(a any) ([][]Cell, int32, error) {
	one := func(c Cell) ([][]Cell, int32, error) { return [][]Cell{{c}}, 0, nil }
	switch v := a.(type) {
	case nil:
		return nil, 0, nil
	case string:
		return one(Text1(v))
	case float64:
		return one(Num1(v))
	case float32:
		return one(Num1(float64(v)))
	case int:
		return one(Num1(float64(v)))
	case int32:
		return one(Num1(float64(v)))
	case int64:
		return one(Num1(float64(v)))
	case uint:
		return one(Num1(float64(v)))
	case uint32:
		return one(Num1(float64(v)))
	case Cell:
		return one(v)
	case []float64:
		row := make([]Cell, len(v))
		for k, x := range v {
			row[k] = Num1(x)
		}
		return [][]Cell{row}, 1, nil
	case [][]float64:
		rows := make([][]Cell, len(v))
		for i, r := range v {
			rows[i] = make([]Cell, len(r))
			for j, x := range r {
				rows[i][j] = Num1(x)
			}
		}
		return rows, 1, nil
	case []string:
		rows := make([][]Cell, len(v))
		for i, s := range v {
			rows[i] = []Cell{Text1(s)}
		}
		return rows, 1, nil
	case [][]Cell:
		return v, 1, nil
	}
	return nil, 0, fmt.Errorf("a %T cannot be an argument", a)
}

// Runtime is the version of libqarm and of QISA that the program carries: "1.0.0 (QISA 1.6)".
func Runtime() (string, error) {
	lib, err := library()
	if err != nil {
		return "", err
	}
	gate.Lock()
	defer gate.Unlock()
	v, i := lib.version(), lib.isa()
	return fmt.Sprintf("%d.%d.%d (QISA %d.%d)", v>>16, (v>>8)&255, v&255, i>>8, i&255), nil
}

// ------------------------------------------------------------------------------------------------ libqarm

// qn_cell   { int kind; double num; const char *text; }        kind: 0 none, 1 number, 2 text, 3 error
// qn_arg    { const qn_cell *c; int rows, cols, grid; }
// qn_result { int rows, cols; qn_cell *c; char error[592]; }
type qnCell struct {
	kind int32
	_    int32
	num  float64
	text *byte
}

type qnArg struct {
	c                *qnCell
	rows, cols, grid int32
	_                int32
}

type qnResult struct {
	rows, cols int32
	c          unsafe.Pointer
	err        [592]byte
}

type lib struct {
	call    func(f int32, argv, res unsafe.Pointer) int32
	free    func(res unsafe.Pointer)
	version func() uint32
	isa     func() uint32
	init    func(host, config, report unsafe.Pointer)
}

var (
	gate     sync.Mutex
	loadOnce sync.Once
	loaded   *lib
	loadErr  error
	hostName = [3]byte{'G', 'o', 0}
)

func library() (*lib, error) {
	loadOnce.Do(func() {
		loaded, loadErr = load()
		if loadErr != nil {
			loadErr = &Error{loadErr.Error()}
		}
	})
	return loaded, loadErr
}

func load() (*lib, error) {
	path := os.Getenv("QNATIVE_LIBRARY")
	if path == "" {
		if len(embeddedLibrary) == 0 {
			return nil, fmt.Errorf("QNative for Go has no library for %s (it has linux-x64, linux-arm64, osx-arm64, "+
				"osx-x64 and win-x64); set QNATIVE_LIBRARY to a libqarm built with -DQARM_QNATIVE=ON", embeddedSystem)
		}
		var err error
		if path, err = extract(embeddedLibrary); err != nil {
			return nil, err
		}
	}
	h, err := open(path)
	if err != nil {
		return nil, err
	}
	l := &lib{}
	for _, s := range []struct {
		name string
		fn   any
	}{{"qn_init", &l.init}, {"qn_call", &l.call}, {"qn_free", &l.free}, {"qarm_lib_version", &l.version},
		{"qarm_lib_isa", &l.isa}} {
		if err := bind(h, s.name, s.fn); err != nil {
			return nil, fmt.Errorf("%s: no %s (%v)", path, s.name, err)
		}
	}
	l.init(unsafe.Pointer(&hostName[0]), nil, nil)
	return l, nil
}

// extract writes the program's library to qnative-<version>-<system>-<user>-<hash> in the temporary directory, once,
// and reuses it after.
func extract(b []byte) (string, error) {
	hash := uint32(0x811c9dc5)
	for _, c := range b {
		hash = (hash ^ uint32(c)) * 0x01000193
	}
	user := os.Getenv("USER")
	if user == "" {
		user = os.Getenv("USERNAME")
	}
	if user == "" {
		user = "user"
	}
	user = strings.Map(func(r rune) rune {
		if r < 128 && (r >= 'a' && r <= 'z' || r >= 'A' && r <= 'Z' || r >= '0' && r <= '9' || strings.ContainsRune("_.-", r)) {
			return r
		}
		return '_'
	}, user)
	dir := filepath.Join(os.TempDir(), fmt.Sprintf("qnative-%s-%s-%s-%08x", Version, embeddedSystem, user, hash))
	file := filepath.Join(dir, embeddedFile)
	if st, err := os.Stat(file); err == nil && st.Size() == int64(len(b)) {
		return file, nil
	}
	fail := func(err error) (string, error) {
		return "", fmt.Errorf("QNative for Go: cannot copy its library to %s: %v", dir, err)
	}
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return fail(err)
	}
	// another process may be writing it too: a file of our own, then renamed into place
	part := fmt.Sprintf("%s.%d.part", file, os.Getpid())
	if err := os.WriteFile(part, b, 0o755); err != nil {
		return fail(err)
	}
	if err := os.Rename(part, file); err != nil {
		os.Remove(part)
		if st, e := os.Stat(file); e != nil || st.Size() != int64(len(b)) {
			return fail(err)
		}
	}
	return file, nil
}

func cstring(p *byte) string {
	if p == nil {
		return ""
	}
	n := 0
	for *(*byte)(unsafe.Add(unsafe.Pointer(p), n)) != 0 {
		n++
	}
	return string(unsafe.Slice(p, n))
}

func nan() float64 { return math.NaN() }
