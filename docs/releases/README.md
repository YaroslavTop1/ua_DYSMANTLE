# 📦 Local installer archive

This inventory records **18 local installer builds** and their matching mod ZIPs. The table comes from the actual packages in `dist/`. See [GitHub Releases](https://github.com/YaroslavTop1/ua_DYSMANTLE/releases) for published downloads.

| File stem | Mod version | Ukrainian OGGs | Text pack | Voice slider controller |
| --- | --- | ---: | --- | --- |
| `DYSMANTLE-UA-0.1.0-cinematics` | 0.1.0 | 16 | — | — |
| `DYSMANTLE-UA-0.2.0` | 0.2.0 | 136 | — | — |
| `DYSMANTLE-UA-0.3.0` | 0.3.0 | 170 | — | — |
| `DYSMANTLE-UA-0.4.0` | 0.4.0 | 267 | — | — |
| `DYSMANTLE-UA-0.5.0` | 0.5.0 | 284 | — | — |
| `DYSMANTLE-UA-1.0.0` | 1.0.0 | 542 | — | — |
| `DYSMANTLE-UA-1.1.0-text-preview` | 1.1.0 | 542 | Yes | — |
| `DYSMANTLE-UA-1.1.1-text-preview` | 1.1.1 | 542 | Yes | — |
| `DYSMANTLE-UA-1.2.0-text-review` | 1.2.0 | 542 | Yes | — |
| `DYSMANTLE-UA-1.2.1` | 1.2.1 | 542 | Yes | — |
| `DYSMANTLE-UA-1.2.2` | 1.2.2 | 542 | Yes | — |
| `DYSMANTLE-UA-1.2.3` | 1.2.3 | 542 | Yes | — |
| `DYSMANTLE-UA-1.2.4-text-review` | 1.2.4 | 542 | Yes | — |
| `DYSMANTLE-UA-1.3.0-voice-slider-test` | 1.3.0-test | 542 | Yes | External |
| `DYSMANTLE-UA-1.3.1` | 1.3.1 | 542 | Yes | Bundled |
| `DYSMANTLE-UA-1.3.2` | 1.3.2 | 542 | Yes | Bundled |
| `DYSMANTLE-UA-1.3.3` | 1.3.3 | 542 | Yes | Bundled |
| `DYSMANTLE-UA-1.3.4` | 1.3.4 | 542 | Yes | Bundled |

Each stem has an `.exe` and a `.mod.zip`. **External** means the test UI requires a separately started controller. **Bundled** means the package contains the standalone controller.

The local `dist/SHA256SUMS.txt` covers all 36 files. Public releases start at [v1.3.4](v1.3.4.md).

## Publishing a new version

1. Add an entry to [CHANGELOG.md](../../CHANGELOG.md) and write release notes for that version. Use **Added**, **Changed** and **Fixed** where applicable. Include tested game versions and known limitations.
2. Verify the installer and record its SHA-256 in the release notes.
3. Tag the matching commit as `vX.Y.Z`, attach the versioned EXE in GitHub Releases and verify the download metadata after publishing.
