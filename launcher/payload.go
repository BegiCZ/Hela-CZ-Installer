package main

import (
	"embed"
	"fmt"
	"os"
	"path/filepath"
)

// Explicit file list: never embed interpreter caches, local font data or subdirectories.
//
//go:embed payload/GO-LICENSE.txt payload/Hela_CS_v09.locres payload/README_CZ.txt payload/beta.py payload/core.py payload/discovery.py payload/empty.ucas payload/empty.utoc payload/fontops.py payload/gamepak.py payload/pakformat.py payload/quentin.py payload/quentin_source.py payload/ui.py
var assets embed.FS

var payloadNames = []string{"GO-LICENSE.txt", "Hela_CS_v09.locres", "README_CZ.txt", "beta.py", "core.py", "discovery.py", "empty.ucas", "empty.utoc", "fontops.py", "gamepak.py", "pakformat.py", "quentin.py", "quentin_source.py", "ui.py"}

func extractPayload(app string) error {
	entries, err := assets.ReadDir("payload")
	if err != nil {
		return err
	}
	if len(entries) != len(payloadNames) {
		return fmt.Errorf("Neočekávaný počet souborů v datech EXE: %d", len(entries))
	}
	for i, en := range entries {
		if en.IsDir() || en.Name() != payloadNames[i] {
			return fmt.Errorf("Neočekávaná položka v datech EXE: %s", en.Name())
		}
	}
	for _, name := range payloadNames {
		b, err := assets.ReadFile("payload/" + name)
		if err != nil {
			return err
		}
		if len(b) == 0 {
			return fmt.Errorf("Prázdný instalační soubor: %s", name)
		}
		f, err := os.OpenFile(filepath.Join(app, name), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if err != nil {
			return err
		}
		n, err := f.Write(b)
		ce := f.Close()
		if err != nil {
			return err
		}
		if ce != nil {
			return ce
		}
		if n != len(b) {
			return fmt.Errorf("Neúplný zápis: %s", name)
		}
	}
	return nil
}
