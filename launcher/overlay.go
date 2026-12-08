package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"fmt"
	"io"
	"os"
)

const overlayMagic = "HELACZ-OFFLINE1!"
const footerSize = 56
const maxOverlay = 64 << 20

func overlay(path string) ([]byte, error) {
	f, e := os.Open(path)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	s, e := f.Stat()
	if e != nil {
		return nil, e
	}
	if s.Size() < footerSize {
		return nil, fmt.Errorf("Chybí offline data")
	}
	tail := make([]byte, footerSize)
	if _, e = f.ReadAt(tail, s.Size()-footerSize); e != nil {
		return nil, e
	}
	if string(tail[40:]) != overlayMagic {
		return nil, fmt.Errorf("Chybí offline data. Spusť kompletní distribuční EXE.")
	}
	n := binary.LittleEndian.Uint64(tail[32:40])
	if n == 0 || n > maxOverlay || n > uint64(s.Size()-footerSize) {
		return nil, fmt.Errorf("Neplatná velikost offline dat")
	}
	b := make([]byte, int(n))
	if _, e = io.ReadFull(io.NewSectionReader(f, s.Size()-footerSize-int64(n), int64(n)), b); e != nil {
		return nil, e
	}
	h := sha256.Sum256(b)
	if !bytes.Equal(h[:], tail[:32]) {
		return nil, fmt.Errorf("Poškozená offline data (SHA-256)")
	}
	return b, nil
}
