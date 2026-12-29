# Third-party notices and provenance

Pandora SaveLab is an independent research tool. It does not redistribute game content, game binaries or user saves.

| Upstream | Revision | License | Reuse |
|---|---|---|---|
| [Xbox Cloud Save Downloader](https://github.com/ardax12/xbox-cloud-save-downloader/tree/22a115878fec89010f3fd988666d2f5b2bcd273b) | 22a115878fec89010f3fd988666d2f5b2bcd273b | MIT, Arda Günaydın | Optional pinned dependency; invoked through its existing CLI, never imported automatically on offline commands. |
| [LoozyEditor](https://github.com/Kl3tuS-X/loozy-editor/tree/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a) | 2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a | MIT, LoozyEditor Contributors | Two pure functions from engine/xbox_cloud/common.py: sha and canonical. Other modules are research references only. |
| [WillowTree](https://sourceforge.net/projects/willowtree/) | Not pinned | Verify before reuse | Reference only; no WillowTree code or data vendored. |

Exact license texts are preserved in third_party/. The main project license covers original project code, not third-party trademarks and data. Upstream transitive dependencies must be reviewed separately.
