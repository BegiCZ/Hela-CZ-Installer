package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"os"
	"path/filepath"
	"testing"
)

func TestOverlayRead(t *testing.T) {
	p := filepath.Join(t.TempDir(), "self.exe")
	b := []byte("fixture zip")
	tail := make([]byte, 56)
	h := sha256.Sum256(b)
	copy(tail, h[:])
	binary.LittleEndian.PutUint64(tail[32:40], uint64(len(b)))
	copy(tail[40:], overlayMagic)
	all := append(append([]byte("MZstub"), b...), tail...)
	os.WriteFile(p, all, 0600)
	got, e := overlay(p)
	if e != nil || !bytes.Equal(got, b) {
		t.Fatal(got, e)
	}
	all[6] ^= 1
	os.WriteFile(p, all, 0600)
	if _, e = overlay(p); e == nil {
		t.Fatal("corruption accepted")
	}
	os.WriteFile(p, []byte("MZstub"), 0600)
	if _, e = overlay(p); e == nil {
		t.Fatal("missing accepted")
	}
}
