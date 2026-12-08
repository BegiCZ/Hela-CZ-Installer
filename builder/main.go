package main

import (
	"bufio"
	_ "embed"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"unsafe"
)

//go:embed launcher.bin
var launcher []byte

func msg(text string, kind uintptr) uintptr {
	u := syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW")
	a, _ := syscall.UTF16PtrFromString(text)
	b, _ := syscall.UTF16PtrFromString("Hela CZ | sestavení offline vydání")
	r, _, _ := u.Call(0, uintptr(unsafe.Pointer(a)), uintptr(unsafe.Pointer(b)), kind|0x10000)
	return r
}
func run() error {
	syscall.NewLazyDLL("kernel32.dll").NewProc("SetConsoleOutputCP").Call(65001)
	syscall.NewLazyDLL("kernel32.dll").NewProc("SetConsoleCP").Call(65001)
	fmt.Println("Hela CZ v0.9 Beta - sestavení offline EXE\nMartin Begi Beck a ChatGPT (OpenAI)\nTento nástroj pouze čte mezipaměť RC5, nemění hru a nic nestahuje.")
	if msg("Vytvořit jediný offline EXE z dat předchozí čisté instalace RC5?\n\nPokračuj pouze, pokud souhlas s distribucí zahrnuje i přibalení původního fontu Quentin.\n\nHerní soubory nebudou změněny.", 0x24) != 6 {
		return nil
	}
	cache, e := os.UserCacheDir()
	if e != nil {
		return e
	}
	runtime := filepath.Join(cache, "HelaCZ", "RuntimeCache")
	for n := range runtimeFiles {
		if _, e := os.Stat(filepath.Join(runtime, n)); e != nil {
			return fmt.Errorf("Chybí %s v %s. Spusť sestavení na PC, kde proběhla instalace RC5. %w", n, runtime, e)
		}
	}
	var candidates []string
	seen := map[string]bool{}
	mask, _, _ := syscall.NewLazyDLL("kernel32.dll").NewProc("GetLogicalDrives").Call()
	for i := 0; i < 26; i++ {
		if mask&(1<<i) == 0 {
			continue
		}
		drive := fmt.Sprintf("%c:\\", 'A'+i)
		dt, _ := syscall.UTF16PtrFromString(drive)
		typ, _, _ := syscall.NewLazyDLL("kernel32.dll").NewProc("GetDriveTypeW").Call(uintptr(unsafe.Pointer(dt)))
		if typ != 3 {
			continue
		}
		for _, sub := range []string{"XboxGames/Hela", "Games/Hela", "Program Files/XboxGames/Hela", "SteamLibrary/steamapps/common/Hela", "Steam/steamapps/common/Hela"} {
			for _, p := range searchFonts(filepath.Join(drive, filepath.FromSlash(sub))) {
				if !seen[p] {
					seen[p] = true
					candidates = append(candidates, p)
				}
			}
		}
	}
	fonts := ""
	for _, p := range candidates {
		if msg("Nalezena kompletní mezipaměť fontů:\n"+p+"\n\nPoužít tuto složku?", 0x24) == 6 {
			fonts = p
			break
		}
	}
	if fonts == "" {
		fmt.Println("Kompletní mezipaměť nebyla automaticky nalezena.\nVlož cestu ke složce hry Hela, Paks nebo přímo font-cache.\nNapříklad D:\\Games\\Hela.\nPokud chybí fonty na tomto PC, spusť nástroj na druhém PC, kde proběhla čistá instalace RC5.")
		sc := bufio.NewScanner(os.Stdin)
		if !sc.Scan() {
			return fmt.Errorf("Nebyla zadána složka")
		}
		ps := searchFonts(sc.Text())
		if len(ps) == 0 {
			return fmt.Errorf("Kompletní font-cache nenalezena; žádné herní soubory nebyly změněny")
		}
		fonts = ps[0]
	}
	fmt.Println("Kontroluji data:", fonts)
	files, e := collect(runtime, fonts)
	if e != nil {
		return e
	}
	overlay, e := makeOverlay(files)
	if e != nil {
		return e
	}
	self, e := os.Executable()
	if e != nil {
		return e
	}
	out := filepath.Join(filepath.Dir(self), "Hela_CZ_Setup_v09_Beta.exe")
	h, e := writeOutput(out, launcher, overlay)
	if e != nil {
		return e
	}
	hashPath := out + ".sha256.txt"
	if e = os.WriteFile(hashPath, []byte(h+"  "+filepath.Base(out)+"\r\n"), 0600); e != nil {
		fmt.Println("Kontrolní součet:", h)
		return fmt.Errorf("EXE vznikl, ale soubor s kontrolním součtem nelze zapsat: %w", e)
	}
	fmt.Println("Hotovo:", out, "\nSHA-256:", h)
	msg("Offline EXE vytvořen:\n"+out+"\n\nSHA-256 je v samostatném souboru vedle EXE.\nPřed zveřejněním proveď čistý test bez internetu.", 0x40)
	return nil
}
func main() {
	if e := run(); e != nil {
		fmt.Fprintln(os.Stderr, e)
		msg("Sestavení se nezdařilo:\n"+strings.TrimSpace(e.Error())+"\n\nHerní soubory nebyly změněny.", 0x10)
		os.Exit(1)
	}
}
