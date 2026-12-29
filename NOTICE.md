# Third-party notices and provenance

Pandora SaveLab is an independent research tool. It does not redistribute game content, game binaries or user saves.

| Upstream | Revision | License | Reuse |
|---|---|---|---|
| [Xbox Cloud Save Downloader](https://github.com/ardax12/xbox-cloud-save-downloader/tree/22a115878fec89010f3fd988666d2f5b2bcd273b) | 22a115878fec89010f3fd988666d2f5b2bcd273b | MIT, Arda Günaydın | Optional pinned dependency; invoked through its existing CLI, never imported automatically on offline commands. |
| [LoozyEditor](https://github.com/Kl3tuS-X/loozy-editor/tree/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a) | 2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a | MIT, LoozyEditor Contributors | Two pure functions from engine/xbox_cloud/common.py: sha and canonical. Other modules are research references only. |
| [WillowTree Enhanced fork](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced/tree/8382be2368de2fc7119707d7ae5e856965912eee) | 8382be2368de2fc7119707d7ae5e856965912eee | GPL-3.0-or-later parser source header | The raw WSG parser is adapted in engines/willowtree-headless under GPL-3.0-or-later; its source and COPYING text are included. No editor binary or game assets bundled. |
| [WillowTree community fork](https://github.com/LiquidDeath911/WillowTree/tree/370aefa969bcb802130121f7a1517487a5dcd9a6) | 370aefa969bcb802130121f7a1517487a5dcd9a6 | GPL-3.0-or-later parser and gear plugin headers | External candidate, no code or binary bundled. |

| [BL3 CLI](https://github.com/apocalyptech/bl3-cli-saveedit/tree/d459b28a7e88f1a5ae0f16118272d8a5383b8b04) | d459b28a7e88f1a5ae0f16118272d8a5383b8b04 | Zlib, CJ Kucera | Optional isolated user-installed dependency; no code or databases copied. |
| [Gibbed BL2](https://github.com/gibbed/Gibbed.Borderlands2/tree/e7afdaf45265024725d55d9d19dfee5ce077ff2b) | e7afdaf45265024725d55d9d19dfee5ce077ff2b | Zlib, Rick | Original bridge only; externally supplied compatible libraries, no upstream code or databases copied. |

Exact license texts are preserved in third_party/. The main project license covers original project code, not third-party trademarks and data. Upstream transitive dependencies must be reviewed separately.

The separately licensed GPL headless component is explicitly excluded from the root MIT license. It is a standalone executable, not linked to the Python package. See engines/willowtree-headless/LICENSE and README.md.
