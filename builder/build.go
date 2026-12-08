package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

const magic = "HELACZ-OFFLINE1!"
const maxInput = 25 << 20

var runtimeFiles = map[string]string{"python-3.14.10-embed-amd64.zip": "90905e64a840557d8c1bc4f5b74db3d7ee85e3ffb217611cac1c7813acea4159", "fonttools-4.63.0-py3-none-any.whl": "445af2eab030a16b9171ea8bdda7ebf7d96bda2df88ee182a464252f6e05e20d"}
var fontFiles = []string{"lora/OFL.txt", "lora/Lora[wght].ttf", "lora/Lora-Italic[wght].ttf", "averiaseriflibre/OFL.txt", "averiaseriflibre/AveriaSerifLibre-Regular.ttf", "averiaseriflibre/AveriaSerifLibre-Bold.ttf", "averiaseriflibre/AveriaSerifLibre-Italic.ttf", "averiaseriflibre/AveriaSerifLibre-BoldItalic.ttf", "averiaseriflibre/AveriaSerifLibre-Light.ttf", "averiaseriflibre/AveriaSerifLibre-LightItalic.ttf", "quentin-verified.otf"}

const quentinHash = "c1434773b367323645e4479566c8ea5bb519971495a24273727492b6cedbd2a8"

func hexsum(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }
func readBounded(path string) ([]byte, error) {
	f, e := os.Open(path)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	s, e := f.Stat()
	if e != nil {
		return nil, e
	}
	if !s.Mode().IsRegular() || s.Size() <= 0 || s.Size() > maxInput {
		return nil, fmt.Errorf("Neplatný soubor: %s", path)
	}
	b, e := io.ReadAll(io.LimitReader(f, maxInput+1))
	if e != nil {
		return nil, e
	}
	if len(b) > maxInput {
		return nil, fmt.Errorf("Příliš velký soubor: %s", path)
	}
	return b, nil
}
func collect(runtime, fonts string) (map[string][]byte, error) {
	m := map[string][]byte{}
	for n, h := range runtimeFiles {
		b, e := readBounded(filepath.Join(runtime, n))
		if e != nil {
			return nil, e
		}
		if hexsum(b) != h {
			return nil, fmt.Errorf("SHA-256 nesouhlasí: %s", n)
		}
		m[n] = b
	}
	for _, n := range fontFiles {
		b, e := readBounded(filepath.Join(fonts, filepath.FromSlash(n)))
		if e != nil {
			return nil, e
		}
		if n == "quentin-verified.otf" {
			if len(b) != 447496 || hexsum(b) != quentinHash {
				return nil, fmt.Errorf("Quentin neodpovídá ověřenému originálu")
			}
		} else if strings.HasSuffix(n, ".txt") {
			if !bytes.Contains(bytes.ToUpper(b), []byte("SIL OPEN FONT LICENSE")) {
				return nil, fmt.Errorf("Chybí licence OFL: %s", n)
			}
		} else if len(b) < 12 || !bytes.Equal(b[:4], []byte{0, 1, 0, 0}) {
			return nil, fmt.Errorf("Neplatný TrueType: %s", n)
		}
		m["fonts/"+n] = b
	}
	return m, nil
}
func makeOverlay(m map[string][]byte) ([]byte, error) {
	var buf bytes.Buffer
	z := zip.NewWriter(&buf)
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		method := uint16(zip.Deflate)
		if strings.HasSuffix(k, ".zip") || strings.HasSuffix(k, ".whl") {
			method = zip.Store
		}
		h := &zip.FileHeader{Name: k, Method: method}
		f, e := z.CreateHeader(h)
		if e != nil {
			return nil, e
		}
		if _, e = f.Write(m[k]); e != nil {
			return nil, e
		}
	}
	if e := z.Close(); e != nil {
		return nil, e
	}
	if buf.Len() == 0 || buf.Len() > 64<<20 {
		return nil, fmt.Errorf("Neplatná velikost balíčku")
	}
	b := buf.Bytes()
	h := sha256.Sum256(b)
	tail := make([]byte, 56)
	copy(tail, h[:])
	binary.LittleEndian.PutUint64(tail[32:40], uint64(len(b)))
	copy(tail[40:], magic)
	return append(b, tail...), nil
}
func writeOutput(out string, launcher, overlay []byte) (string, error) {
	if len(launcher) < 2 || string(launcher[:2]) != "MZ" {
		return "", fmt.Errorf("Neplatný Windows spouštěč")
	}
	f, e := os.OpenFile(out, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0700)
	if e != nil {
		return "", e
	}
	ok := false
	defer func() {
		f.Close()
		if !ok {
			os.Remove(out)
		}
	}()
	h := sha256.New()
	w := io.MultiWriter(f, h)
	if _, e = w.Write(launcher); e != nil {
		return "", e
	}
	if _, e = w.Write(overlay); e != nil {
		return "", e
	}
	if e = f.Sync(); e != nil {
		return "", e
	}
	if e = f.Close(); e != nil {
		return "", e
	}
	ok = true
	return hex.EncodeToString(h.Sum(nil)), nil
}
func hasFonts(p string) bool {
	for _, n := range fontFiles {
		if s, e := os.Stat(filepath.Join(p, filepath.FromSlash(n))); e != nil || !s.Mode().IsRegular() {
			return false
		}
	}
	return true
}
func searchFonts(base string) []string {
	base = strings.Trim(strings.TrimSpace(base), "\"")
	var res []string
	for _, p := range []string{base, filepath.Join(base, "font-cache"), filepath.Join(base, "Hela_CZ_Installer_Backup", "font-cache"), filepath.Join(base, "..", "Hela_CZ_Installer_Backup", "font-cache"), filepath.Join(base, "Content", "Hela", "Content", "Hela_CZ_Installer_Backup", "font-cache"), filepath.Join(base, "Hela", "Content", "Hela_CZ_Installer_Backup", "font-cache"), filepath.Join(base, "Content", "Hela_CZ_Installer_Backup", "font-cache")} {
		if hasFonts(p) {
			a, _ := filepath.Abs(p)
			res = append(res, a)
		}
	}
	return res
}
