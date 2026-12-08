package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"os"
	"path/filepath"
	"testing"
)

func TestOverlay(t *testing.T) {
	b, e := makeOverlay(map[string][]byte{"fonts/test.ttf": []byte("fixture"), "runtime.zip": []byte("zip")})
	if e != nil {
		t.Fatal(e)
	}
	tail := b[len(b)-56:]
	if string(tail[40:]) != magic || binary.LittleEndian.Uint64(tail[32:40]) != uint64(len(b)-56) {
		t.Fatal("footer")
	}
	h := sha256.Sum256(b[:len(b)-56])
	if !bytes.Equal(h[:], tail[:32]) {
		t.Fatal("hash")
	}
	z, e := zip.NewReader(bytes.NewReader(b[:len(b)-56]), int64(len(b)-56))
	if e != nil || len(z.File) != 2 {
		t.Fatal("zip", e)
	}
}
func TestOutputCollision(t *testing.T) {
	p := filepath.Join(t.TempDir(), "final.exe")
	h, e := writeOutput(p, []byte("MZstub"), []byte("overlay"))
	if e != nil {
		t.Fatal(e)
	}
	b, _ := os.ReadFile(p)
	if h != hexsum(b) {
		t.Fatal("hash")
	}
	if _, e = writeOutput(p, []byte("MZstub"), []byte("changed")); e == nil {
		t.Fatal("overwrote existing")
	}
	b2, _ := os.ReadFile(p)
	if !bytes.Equal(b, b2) {
		t.Fatal("changed")
	}
}
func TestMissingAndBadRuntime(t *testing.T) {
	p := t.TempDir()
	if _, e := collect(p, p); e == nil {
		t.Fatal("missing accepted")
	}
	for n := range runtimeFiles {
		os.WriteFile(filepath.Join(p, n), []byte("bad"), 0600)
	}
	if _, e := collect(p, p); e == nil {
		t.Fatal("bad accepted")
	}
}
