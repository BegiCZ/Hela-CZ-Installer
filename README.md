# Hela CZ Installer — v0.9 Beta

Source review package for the published, unofficial Czech text localization of **Hela: Of Mice & Magic**. Prepared for the Nexus Mods manual file review, not a new installer release.

- Mod page: https://www.nexusmods.com/helaofmiceandmagic/mods/8
- Maintainer: **Martin Begi Beck** (Nexus Mods: BegiCZ)
- Translation and installer created by Martin Begi Beck with ChatGPT (OpenAI), with human review and in-game testing. This is not an official release by the game developers or OpenAI.
- Release file: `Hela_CZ_Setup_v09_Beta.exe` (Windows x64, 17,424,057 bytes)
- SHA-256: `4b66a38370fe8dc64c30c4929c2182b41f998c803509e840f002c82423e20403`

## Review result

The supplied release EXE was parsed without executing it. The launcher was independently compiled from the unmodified Go sources here using Go 1.23.2. Its bytes matched the launcher in the supplied executable. The offline overlay was verified and reconstructed using the original builder implementation and the exact dependency inputs from the supplied release file. **The complete rebuilt EXE was byte-for-byte identical.** See [reproduction log](docs/reproduction-test.log) and [release manifest](release-manifest.json).

This confirms the correspondence of the supplied sources and supplied executable, not an independent security certification or approval by Nexus Mods. It does not independently establish the provenance of every third-party binary or that the file on the Nexus server is identical. Compare the downloadable artifact against the hashes when available.

## Quick review

Obtain the original submitted EXE from Nexus Mods (or privately from the maintainer). From the repository root, using an installed Python 3 interpreter:

```sh
python review/verify_release.py /path/to/Hela_CZ_Setup_v09_Beta.exe
```

For full bit-identical reconstruction, install Go **1.23.2** locally first, then run:

```sh
python review/verify_release.py /path/to/Hela_CZ_Setup_v09_Beta.exe --rebuild
```

The review script does not launch the installer, download dependencies or access installed game files. It extracts the already hash-verified input files to a temporary directory, builds from the source here and compares the output. The original EXE is never overwritten. The verification helper is new review tooling, not code contained in the published installer.

## What the installer does

1. A Go Windows launcher checks and expands its embedded offline ZIP overlay into a temporary directory, verifies the pinned Python and FontTools archive hashes, and extracts the embedded application files.
2. The launcher runs only its bundled `python.exe` with `ui.py`, using an explicit embedded-Python module search path.
3. Native Windows dialogs ask the user to select a game installation and choose install/update, uninstall/recover, or cancel.
4. Python checks the game processes and selects the known localization payload, prepares six Lora-derived font faces and the local Czech modification of Quentin, and writes a separate `pakchunk99-HelaCZ_P` mod set in `Paks/~mods`. The original game archives are read-only inputs.
5. The installer stores SHA-256 records and backups in `Hela_CZ_Installer_Backup` adjacent to `Paks`; uninstall uses the records to remove the installed mod and restore any verified previous legacy mod.

The release does not implement downloading, telemetry, remote commands or network updates. The self-contained EXE includes compressed dependencies, which is why the package contains nested archives. The prior RC builds downloaded dependencies; the published offline release does not. No administrator elevation is requested by the source. Normal Windows filesystem permissions still apply.

## Repository map

| Path | Purpose |
|---|---|
| `launcher/*.go` | Exact Go source of the shipped launcher, embedded payload selection and overlay verification |
| `launcher/payload/*.py` | Exact shipped installer, UI, discovery, archive and font logic |
| `launcher/payload/Hela_CS_v09.locres` | Exact Czech localization payload already included in the release |
| `launcher/payload/empty.*` | Exact minimal companion archive inputs shipped in the release |
| `builder/*.go` | Original author-side offline executable assembly tool |
| `review/` | Additional review-only helper for verification and deterministic rebuild |
| `BUILD.md` / `BUILD.txt` | Reproduction instructions and original build notes |
| `DEPENDENCIES.md` / `release-manifest.json` | Dependency inventory, hashes, upstream references and limitations |
| `SECURITY.md` | Intended behavior, filesystem footprint, controls and security limitations |
| `test_beta_offline.py` / `QA.json` / `docs/` | Original regression suite, fresh test results and reproduction evidence |
| `SHA256SUMS.txt` / `SOURCE_SHA256SUMS.txt` | Hashes of the supplied distribution and exact original source/payload files |
| `RIGHTS.md` | Authorship, third-party notices and scope of publication |

## Tests and compatibility

- Fresh Linux run: 18 installer simulation checks and 7 Go tests passed. The original regression suite substitutes a locally available DejaVu Serif for Lora and uses synthetic PAK fixtures, not a full game installation.
- Additional review: actual bundled Lora/Averia font inputs were processed locally, Quentin conversion succeeded, and the resulting PAK round-tripped. See `docs/actual-font-inputs-test.json`.
- Maintainer reported successful install/uninstall and correct in-game Quentin rendering on the primary PC for the offline installer. RC5 (the earlier online installer) installed successfully on two PCs. A fully disconnected second-PC test has not been confirmed. Steam and console editions are not verified/supported respectively.
- The EXE is unsigned. No independent malware scan or Windows sandbox execution was performed as part of this source review. No claim is made that quarantine is a false positive; please review normally.

## Third-party materials

This repository intentionally does not distribute raw font files, the embedded Python runtime, the FontTools wheel, the original game exports, the Thai mod, or the compiled EXE. The exact already-distributed Czech LOCRES and minimal companion files are retained because they are required to reproduce the launcher. Exact third-party inputs can be verified and read from the submitted release using the review script. See [RIGHTS.md](RIGHTS.md).

For questions about the Nexus submission, contact the maintainer via the mod page above. For private security reporting see [SECURITY.md](SECURITY.md).
