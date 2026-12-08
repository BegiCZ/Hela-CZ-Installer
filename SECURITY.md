# Security review notes

## Scope and reporting

This repository is supplied to assist manual review of the Nexus Mods submission https://www.nexusmods.com/helaofmiceandmagic/mods/8. Contact the maintainer (BegiCZ) privately through Nexus Mods if you identify a vulnerability; avoid disclosing exploit details in public comments. For the quarantined submission, contact `support@nexusmods.com` with the mod URL and the executable hash in `SHA256SUMS.txt`.

No independent security certification, malware clearance or digital signature is asserted. The review is a source inspection, static artifact verification and local simulation; no executable was launched in the review environment.

## Runtime actions visible in the source

| Location / operation | Purpose |
|---|---|
| Self executable | Reads its appended ZIP/footer, checks SHA-256 and extracts known data |
| OS temporary directory `HelaCZ-Offline-*` | Extracted dependencies and application; removed on normal launcher exit (best effort) |
| Bundled `python.exe` | Single child process with explicit path, isolated embedded module search path and local font data directory |
| Windows `user32`, `kernel32`, `shell32`, `ole32` | Console encoding, user dialogs, folder selection and COM cleanup |
| Windows `tasklist /FO CSV /NH` | Process listing to refuse writes when Hela or FModel is running |
| Steam registry install keys and `steamapps/libraryfolders.vdf`/appmanifest | Read-only discovery of possible installations, then explicit user selection |
| Original `Hela-WinGDK.pak` or `Hela-Windows.pak` | Reads known localization for compatibility checking; no original game archive writes |
| `Paks/~mods/pakchunk99-HelaCZ_P.{pak,ucas,utoc}` | Created, updated or removed by the installer |
| `Paks/~mods/pakchunk99-HelaThai_P.{pak,ucas,utoc}` | Only a verified recognized legacy installation is migrated/backed up/restored |
| Adjacent `Hela_CZ_Installer_Backup/` | Journals, lock, staged files, prior mod backups and update recovery |
| Older `Hela_CZ_backups/v090-known.json` | Read-only recognition of a prior development installation |

No code path in the shipped application implements HTTP requests, telemetry, credential collection, service registration, auto-start, remote execution or automatic network updates. Windows and dependencies have not been independently monitored for network activity. Selecting a network path or using OS filesystem facilities could involve network I/O; no absolute network-sandbox guarantee is claimed.

## Integrity and rollback controls

- Fixed embedded-payload allowlist, ZIP path checks (including traversal and symlink rejection), size limits, exclusive output creation and length checks.
- SHA-256 validation of the offline overlay, pinned runtime/wheel/Quentin hashes, translation hashes and install/backup records. The review manifest additionally pins every actual release dependency.
- Original PAK reader uses bounded input lengths and checks index hashes; encrypted entries and unsupported compression (including Oodle) are refused. No encryption keys are included.
- New PAK is round-trip checked; installed payload is revalidated. Font glyph coverage and original advances are checked by the font logic.
- Install/update uses a lock, staged writes, verified backups and recovery journals. Unknown/modified mod files are refused; unrelated mods and save files are not targeted.
- The UI can explicitly permit experimental installation when the original localization cannot be read/verified, but a known mismatching localization hash is refused. Steam requires explicit experimental confirmation. This is not universal game-version verification.

## Known limitations and areas for further review

- The Go EXE is unsigned and the embedded overlay SHA-256 is integrity checking, not an authenticated signature. The full-release hash should be obtained through a trusted channel.
- The installer contains nested executable/runtime archives by design. It uses standard Go/Python libraries rather than an obfuscation layer. Do not circumvent Nexus quarantine or antivirus review.
- Lora and Averia cached inputs were not individually pinned to independent upstream hashes by the original launcher. The review manifest identifies the exact bundled bytes, not upstream authenticity.
- The `tasklist` subprocess is invoked by name rather than an explicit absolute system path. Filesystem trust, path/junction handling, permissions, concurrent external modification and crash recovery warrant further Windows sandbox review. The source has not undergone a full adversarial security audit.
- Backups are retained intentionally; uninstall may restore a previous recognized mod instead of English. A pending update can require recovery followed by a second uninstall. Abnormal process termination can leave temporary/staged data. Do not delete backups while resolving an error.
- The original regression tests use synthetic PAKs and a substitute font, and do not prove all real Windows filesystem and game-launch behavior. Additional local tests processed the actual font inputs but did not render them in Unreal Engine.
- No independent VirusTotal/antivirus result, signature, CVE audit of dependencies, or Nexus approval is included. This repository does not change or attempt to evade the submitted binary's security checks.
