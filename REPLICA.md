# Replica notes

This tree is a full replica of **OSS-DocumentScanner** (OSS Document Scanner + OSS CardWallet),
https://github.com/ossappscollective/OSS-DocumentScanner

| Item | Value |
| --- | --- |
| Upstream commit | `16d460ae8d8bb2c6cc9fd5b321f26bb6be4596b7` |
| `tools` submodule (Akylas/app-tools) | `affa5838b57830cba9488e594e4168dda627efab`, inlined |
| `zxingcpp` submodule (Akylas/zxing-cpp) | `ce980f702f96ce20dd8b988fd116a2ef40b6890f`, inlined |
| `zxingcpp/zint` nested submodule (zint/zint) | `55541e139e62b9209b71cd9b0ba9010cec28b1d9`, inlined |
| License | MIT, see `LICENSE` (Copyright (c) 2022 Martin Guillon, (c) 2026 itechroar). Keep both notices in all copies. |

## What is included

Everything tracked in the upstream repo: both apps (`documentscanner`, `cardwallet`), all of `app/`
(components, services, db, sync, webdav, workers, i18n, themes), the native plugins
(`plugin-nativeprocessor`, `plugin-shared`, `plugin-zip`), shared C++ (`cpp/`), `App_Resources`,
`fastlane` store metadata, `docs-site`, `e2e`, `graphics`, CI workflows, and the `.claude` agent docs.

The two git submodules were copied in as plain folders, so the replica has no `.gitmodules` and
`yarn install` no longer needs a submodule fetch.

## What upstream also does not ship in git

These are build-time native libraries, not source. Get them as described in `Readme.md`
("3rd parties") or `scripts/native-libs/README.md`:

- OpenCV (`opencv/android`, `opencv/ios`)
- Tesseract (`tesseract/android`, `tesseract/ios`)
- Git LFS objects, if any (the clone skipped LFS downloads)

Without them the JS/TS code, unit tests and type checks work, but the Android/iOS apps cannot be built.

## Build

See `Readme.md` (Building Setup). Use **yarn 4**, not npm.
