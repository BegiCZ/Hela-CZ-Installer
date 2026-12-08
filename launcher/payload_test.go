package main

import (
	"bytes"
	"crypto/sha256"
	"fmt"
	"os"
	"path/filepath"
	"testing"
)

func TestExtractExactPayload(t *testing.T) {
	root := t.TempDir()
	if err := os.Mkdir(filepath.Join(root, "fontTools"), 0700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(root, "fontTools", "fixture.py"), []byte("fixture"), 0600); err != nil {
		t.Fatal(err)
	}
	if err := extractPayload(root); err != nil {
		t.Fatal(err)
	}
	for _, name := range payloadNames {
		actual, err := os.ReadFile(filepath.Join(root, name))
		if err != nil {
			t.Fatal(err)
		}
		expected, err := os.ReadFile(filepath.Join("payload", name))
		if err != nil {
			t.Fatal(err)
		}
		if !bytes.Equal(actual, expected) {
			t.Fatalf("Mismatch: %s", name)
		}
	}
	entries, err := os.ReadDir(root)
	if err != nil {
		t.Fatal(err)
	}
	if len(entries) != 15 {
		t.Fatalf("Unexpected entries: %d", len(entries))
	}
	loc, err := os.ReadFile(filepath.Join(root, "Hela_CS_v09.locres"))
	if err != nil {
		t.Fatal(err)
	}
	if fmt.Sprintf("%x", sha256.Sum256(loc)) != "95a94e04aceed262f4b3befa336d8af4c9bfeb0c404718cd333dca1a9c724714" {
		t.Fatal("Translation changed")
	}
}
func TestPayloadCacheExcluded(t *testing.T) {
	if _, err := assets.ReadDir("payload/__pycache__"); err == nil {
		t.Fatal("Python cache embedded")
	}
	entries, err := assets.ReadDir("payload")
	if err != nil {
		t.Fatal(err)
	}
	for _, en := range entries {
		if en.IsDir() {
			t.Fatal("Unexpected directory", en.Name())
		}
	}
}
func TestPayloadCollisionRefused(t *testing.T) {
	root := t.TempDir()
	p := filepath.Join(root, "GO-LICENSE.txt")
	if err := os.WriteFile(p, []byte("sentinel"), 0600); err != nil {
		t.Fatal(err)
	}
	if err := extractPayload(root); err == nil {
		t.Fatal("Collision accepted")
	}
	b, err := os.ReadFile(p)
	if err != nil || string(b) != "sentinel" {
		t.Fatal("Existing file changed")
	}
}
