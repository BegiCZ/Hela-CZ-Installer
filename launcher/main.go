// Hela CZ v0.9 Beta offline: Windows x64 bootstrapper. No installed Python required.
package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"errors"
	"fmt"
	"io"
	"io/fs"

	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"

	"unsafe"
)

const title = "Hela CZ v0.9 Beta | offline instalátor"

type artifact struct {
	filename, hash string
	max            int64
}

var artifacts = []artifact{
	{"python-3.14.10-embed-amd64.zip", "90905e64a840557d8c1bc4f5b74db3d7ee85e3ffb217611cac1c7813acea4159", 25 << 20},
	{"fonttools-4.63.0-py3-none-any.whl", "445af2eab030a16b9171ea8bdda7ebf7d96bda2df88ee182a464252f6e05e20d", 8 << 20},
}

func msg(text string, kind uintptr) uintptr {
	u := syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW")
	a, _ := syscall.UTF16PtrFromString(text)
	b, _ := syscall.UTF16PtrFromString(title)
	r, _, _ := u.Call(0, uintptr(unsafe.Pointer(a)), uintptr(unsafe.Pointer(b)), kind|0x10000)
	return r
}
func verified(data []byte, a artifact) bool {
	return int64(len(data)) <= a.max && fmt.Sprintf("%x", sha256.Sum256(data)) == a.hash
}
func readCache(p string, a artifact) ([]byte, bool) {
	s, e := os.Stat(p)
	if e != nil || s.Size() > a.max {
		return nil, false
	}
	b, e := os.ReadFile(p)
	return b, e == nil && verified(b, a)
}
func unzip(data []byte, root string) error {
	z, e := zip.NewReader(bytes.NewReader(data), int64(len(data)))
	if e != nil {
		return e
	}
	var sum uint64
	for _, f := range z.File {
		n := f.Name
		if strings.ContainsAny(n, "\\:") || !fs.ValidPath(strings.TrimSuffix(n, "/")) || f.Mode()&os.ModeSymlink != 0 {
			return fmt.Errorf("Nepovolená cesta v archivu: %s", n)
		}
		target := filepath.Join(root, filepath.FromSlash(n))
		rel, e := filepath.Rel(root, target)
		if e != nil || rel == ".." || strings.HasPrefix(rel, ".."+string(os.PathSeparator)) {
			return errors.New("Cesta mimo dočasnou složku")
		}
		if f.FileInfo().IsDir() {
			if e = os.MkdirAll(target, 0700); e != nil {
				return e
			}
			continue
		}
		sum += f.UncompressedSize64
		if sum > 150<<20 {
			return errors.New("Archiv je příliš velký")
		}
		if e = os.MkdirAll(filepath.Dir(target), 0700); e != nil {
			return e
		}
		src, e := f.Open()
		if e != nil {
			return e
		}
		out, e := os.OpenFile(target, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			src.Close()
			return e
		}
		written, e := io.Copy(out, io.LimitReader(src, int64(f.UncompressedSize64)+1))
		ce := out.Close()
		src.Close()
		if e != nil {
			return e
		}
		if ce != nil {
			return ce
		}
		if uint64(written) != f.UncompressedSize64 {
			return errors.New("Neplatná délka souboru v archivu")
		}
	}
	return nil
}
func run() error {
	syscall.NewLazyDLL("kernel32.dll").NewProc("SetConsoleOutputCP").Call(65001)
	fmt.Println(title)
	if len(os.Args) == 2 && os.Args[1] == "--readme" {
		b, e := assets.ReadFile("payload/README_CZ.txt")
		if e != nil {
			return e
		}
		msg(string(b), 0x40)
		return nil
	}
	fmt.Println("Offline instalátor. Autoři: Martin Begi Beck a ChatGPT (OpenAI).")
	self, e := os.Executable()
	if e != nil {
		return e
	}
	blob, e := overlay(self)
	if e != nil {
		return e
	}
	temp, e := os.MkdirTemp("", "HelaCZ-Offline-")
	if e != nil {
		return e
	}
	defer os.RemoveAll(temp)
	offline := filepath.Join(temp, "offline")
	if e = os.MkdirAll(offline, 0700); e != nil {
		return e
	}
	if e = unzip(blob, offline); e != nil {
		return e
	}
	app := filepath.Join(temp, "app")
	if e = os.MkdirAll(app, 0700); e != nil {
		return e
	}
	for i, a := range artifacts {
		b, ok := readCache(filepath.Join(offline, a.filename), a)
		if !ok {
			return fmt.Errorf("Chybí nebo je poškozená offline závislost: %s", a.filename)
		}
		root := temp
		if i == 1 {
			root = app
		}
		if e = unzip(b, root); e != nil {
			return e
		}
	}
	if e = extractPayload(app); e != nil {
		return e
	}
	fmt.Println("Instalační data rozbalena a ověřena.")
	// Embedded CPython runs in isolated mode; only trusted local app and its stdlib are visible.
	if e = os.WriteFile(filepath.Join(temp, "python314._pth"), []byte("python314.zip\r\n.\r\napp\r\n"), 0600); e != nil {
		return e
	}
	args := []string{"-X", "utf8", "-u", filepath.Join(app, "ui.py")}
	if len(os.Args) == 2 && os.Args[1] == "--diagnose" {
		args = append(args, "--diagnose")
	}
	cmd := exec.Command(filepath.Join(temp, "python.exe"), args...)
	cmd.Dir = temp
	cmd.Env = append(os.Environ(), "HELA_CZ_OFFLINE_DIR="+filepath.Join(offline, "fonts"))
	cmd.Stdin = os.Stdin
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	return cmd.Run()
}
func main() {
	if e := run(); e != nil {
		fmt.Fprintln(os.Stderr, e)
		msg("Instalátor skončil chybou:\n"+e.Error()+"\n\nPokud byla zahájena instalace, zachovej zálohy. Zkus znovu po vypnutí hry.", 0x10)
		os.Exit(1)
	}
}
