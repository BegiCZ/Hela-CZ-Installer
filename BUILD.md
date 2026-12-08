# Build and verification instructions

## 1. Exact release reproduction (recommended for moderators)

The shipped executable was compiled with **Go 1.23.2**, Windows amd64 target, `CGO_ENABLED=0`, `GOAMD64=v1`, `-trimpath` and `-ldflags="-s -w"`. It has no external Go module dependencies. The release executable is a Go PE launcher followed by a ZIP overlay and a 56-byte footer.

Requirements: Python 3 (standard library only), Go 1.23.2 already installed, and a local copy of the exact submitted executable. Linux was used for the successful reproduction; the helper also uses portable Python/Go commands. It never executes the Windows release file. Use a clean review environment without writable untrusted source directories.

```sh
python review/verify_release.py /path/to/Hela_CZ_Setup_v09_Beta.exe --rebuild
```

To retain the regenerated file (optional; target must not exist):

```sh
python review/verify_release.py /path/to/Hela_CZ_Setup_v09_Beta.exe --rebuild --output Hela_CZ_rebuilt.exe
```

Expected SHA-256:

```
4b66a38370fe8dc64c30c4929c2182b41f998c803509e840f002c82423e20403
```

The helper first verifies the exact submitted EXE hash and every one of its 13 offline dependency entries against `release-manifest.json`. It compiles the original launcher sources independently, checks exact equality of the resulting PE prefix, then calls the original `collect`, `makeOverlay` and `writeOutput` routines from `builder/build.go` through a review-only command-line driver. All ZIP inputs are reassembled with the original Go standard-library writer; the new complete EXE must match byte for byte. Go module proxy/checksum service and automatic toolchain download are disabled for the helper. No original game installation or FModel is required for reproduction. This verifies build correspondence using the supplied release as a source of third-party input bytes; it is not an independent upstream verification of those bytes.

## 2. Original author-side two-stage build

The source commands below match the original `BUILD.txt`. Run from the repository root in a POSIX-compatible shell, using Go 1.23.2. They produce the launcher and author-only Windows assembly tool; the latter does not need to be distributed to players.

```sh
export GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off CGO_ENABLED=0 GOAMD64=v1
cd launcher
GOOS=windows GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o ../builder/launcher.bin main.go payload.go overlay.go
cd ../builder
GOOS=windows GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o Vytvorit_Hela_CZ_Offline.exe main.go build.go
```

The launcher alone is not a functional complete installer. The author-side builder embeds `launcher.bin` and reads the dependency cache of an earlier successful RC5 installation (without downloading anything). It reads the runtime ZIP and wheel from `%LOCALAPPDATA%/HelaCZ/RuntimeCache` (Go `os.UserCacheDir`), and the fonts and OFL notices from the selected game's `Hela_CZ_Installer_Backup/font-cache` directory. The precise file list is in `builder/build.go` and `release-manifest.json`.

On Windows, run `Vytvorit_Hela_CZ_Offline.exe` only with the relevant distribution rights confirmed, select the matching complete cache, and let it create `Hela_CZ_Setup_v09_Beta.exe` and its `.sha256.txt` alongside itself. It refuses to overwrite an existing output. For byte-identical reproduction the cache files must match the release manifest. This is the original workflow; it does not require the review driver.

### Overlay format

```
[Windows PE launcher][ZIP archive][32-byte SHA-256 of ZIP][8-byte LE ZIP length][16-byte HELACZ-OFFLINE1!]
```

ZIP entries are sorted by name; the Python ZIP and FontTools wheel are stored, other entries are deflated. Footer length: 56 bytes. Exact launcher prefix, overlay and dependency hashes are in `release-manifest.json`.

## 3. Original regression tests

From the repository root, using native host Go (do not set GOOS=windows for these tests):

```sh
(cd launcher && go test -v payload.go overlay.go payload_test.go overlay_test.go)
(cd builder && go test -v build.go build_test.go)
```

The original Python tests require locally supplied, exact game export fixtures and a suitable local TrueType font. They run only in temporary test directories. Install FontTools 4.63.0 in a separate review environment. No original game file is included here. Example from the Linux verification environment:

```sh
PYTHONDONTWRITEBYTECODE=1 python test_beta_offline.py /path/to/Game.locres /path/to/Quentin.ufont /usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf
```

Fixture SHA-256 values are in `release-manifest.json`. The script writes a new `QA.json` and may emit harmless historical font timestamp warnings. It tests synthetic archive handling and rollback, not the actual Windows launcher or Unreal Engine. The original script replaces `socket.create_connection` with a failing stub; this is not a comprehensive network sandbox. The Go tests cover exact payload extraction, cache exclusion, collision refusal, overlay integrity and missing/corrupt build inputs.

Fresh logs in `docs/` are evidence of tests performed for this repository; they are not bundled in the original executable.
