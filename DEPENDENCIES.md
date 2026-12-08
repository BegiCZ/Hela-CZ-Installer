# Dependencies and provenance

The supplied executable contains exactly 13 ZIP overlay entries. The exact filenames, byte lengths and SHA-256 values are recorded in [release-manifest.json](release-manifest.json). No raw fonts or runtime binaries are separately distributed by this repository.

| Component | Release input | Upstream / license notice |
|---|---|---|
| Go | 1.23.2 toolchain, statically built launcher (stdlib only) | https://go.dev/ ; Go BSD-style notice in `launcher/payload/GO-LICENSE.txt` |
| CPython | 3.14.10 embeddable Windows amd64 ZIP | https://www.python.org/ ; archive `LICENSE.txt` (Python license and notices) |
| FontTools | 4.63.0 pure Python wheel (`py3-none-any`) | https://pypi.org/project/fonttools/ ; wheel `fonttools-4.63.0.dist-info/licenses/LICENSE` and `LICENSE.external` |
| Lora | Two variable TrueType files, upright and italic | https://github.com/google/fonts/tree/main/ofl/lora ; supplied `OFL.txt` |
| Averia Serif Libre | Six static TrueType reference files, for vertical metrics | https://github.com/google/fonts/tree/main/ofl/averiaseriflibre ; supplied `OFL.txt` |
| Quentin | Exact original OTF (Hermansyah / Get Studio), verified against the game font export | https://www.dafont.com/quentin-2.font ; redistribution/modification permission must be confirmed separately |

The installer checks Python and FontTools against fixed SHA-256 constants and verifies Quentin against a fixed SHA-256 and expected wrapper hash. The original builder validates font file headers and presence of OFL notices for Lora/Averia; it does **not** pin independent upstream hashes for them. The review manifest newly records hashes of all actual release entries. These identify what is in the reviewed EXE, not a third-party attestation of upstream provenance. The two nested dependency archives passed ZIP CRC tests in the review. Their license paths were identified in the archives, not independently audited for completeness.

The release does not use Oodle DLLs, external FModel, an installed Python, a downloader, an online updater, or the Thai mod as a required dependency. It can reuse a recognized legacy mod only when its journal, hash and payload checks pass. The original source includes historical local helper functions for reading a font export or a ZIP; the offline installation path uses its embedded OTF.

## Source of non-code payload files

- `Hela_CS_v09.locres`: exact Czech translation data shipped in v0.9 Beta, SHA-256 `95a94e04aceed262f4b3befa336d8af4c9bfeb0c404718cd333dca1a9c724714`.
- `empty.ucas`, `empty.utoc`: exact minimal companion archive files, 64 and 244 bytes respectively; hashes are also checked in `core.py`.
- `README_CZ.txt` and `GO-LICENSE.txt`: exact notices embedded in the executable.

All original payload files remain unmodified. Upstream URLs above identify projects, not a claim that the current downloadable files are identical to the release cache.
