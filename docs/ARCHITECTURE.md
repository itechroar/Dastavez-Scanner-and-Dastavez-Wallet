# Architecture and Stack Analysis

Analysis of the upstream project this code base is derived from (OSS-DocumentScanner, MIT). Everything below was read from the source tree, not from marketing text. Items marked *(inferred)* come from naming and structure and were not traced line by line.

## 1. Design in one paragraph

One TypeScript + Svelte code base, run by the NativeScript runtime, produces two apps: a document scanner and a card wallet. The scan engine (edge detection, perspective crop, colour clean-up, OCR, barcode read/write) is written once in C++ on top of OpenCV, Tesseract and zxing-cpp, and wrapped by a thin native plugin per platform (Kotlin + JNI on Android, Swift/Objective-C++ on iOS). Everything else (UI, SQLite storage, sync, PDF export, security) is TypeScript. The Wallet is not a separate project: it is the same code with a build flag (`CARD_APP`) that turns on QR/barcode support, the `PKPass` table and card-specific UI.

## 2. Stack

| Layer | Technology |
|---|---|
| Runtime | NativeScript 9 (forked core `@akylas/nativescript`), QuickJS-ng on Android, custom iOS runtime |
| UI | Svelte via `@nativescript-community/svelte-native`, SCSS, a CSS theme engine with per-app themes (`app/themes/<app id>/default.json`, `eink.json`) |
| Native UI widgets | `@nativescript-community/ui-*` family: collectionview, pager, bottomsheet, canvas, canvaslabel, image, cameraview, zoomimage, lottie, svg, and others |
| Storage | SQLite via `@nativescript-community/sqlite`, wrapped by a small `NSQLDatabase` adapter for the `kiss-orm` repository layer |
| Image/scan engine | C++17 in `cpp/`: OpenCV (imgproc, photo, core), Tesseract + Leptonica, zxing-cpp (submodule `zxingcpp/`), jsoncons for the JSON bridge |
| Android native | Kotlin, camera frames delivered to an image-analysis callback (`CustomImageAnalysisCallback`), JNI (`document_detector.cpp`), CMake, Gradle 9, iText for PDF generation and import (`PDFUtils.kt`), Yuv-to-RGB conversion |
| iOS native | Swift + Objective-C++ (`OpencvDocumentProcessDelegate.mm`), auto-scan handler in Swift, CoreGraphics PDF utilities (`PDFUtils.swift`), CocoaPods, opencv2.xcframework |
| Bundling | Webpack 5 through `@akylas/nativescript-webpack`, Fontmin for icon-font subsetting, Sentry plugin for source maps |
| Package manager | Yarn 4 workspaces (`./`, `./plugin-nativeprocessor`) |
| Tests | Vitest (47 test files in `app/`), Appium + Mocha end-to-end config in `e2e/` |
| CI/release | GitHub Actions (`test`, `unit-tests`, `build-native-libs`, `release`, `deploy`, `typings`), Fastlane for stores |
| Shared code | `tools/` submodule (published as `@akylas/nativescript-app-tools`, imported as `@shared/*`): base worker, error classes, preferences, sentry, window helpers, common components |

## 3. Repository map

```
app/                    TypeScript + Svelte application
  app.ts, bootstrap.ts  startup: gesture root, mixins, services, theme, Sentry
  components/           Svelte UI, grouped by feature (see 5)
  models/               OCRDocument (document + pages), PKPass
  services/             documents (DB), ocr, security, sync, backup, api, qrcode, shortcuts, pdf/
  services/sync/        provider-agnostic base classes + gdrive, onedrive, webdav, local, paperless
  webdav/               in-house WebDAV client (auth, operations, compat layers)
  workers/              BackupWorker, PDFExportWorker, SyncWorker, notification managers
  utils/                colour matrices, page layout, pkpass, barcode formats, camera helpers, constants
  i18n/                 one JSON per language (42 files)
  themes/               per-app theme JSON
cpp/src, cpp/tests      shared C++ scan engine and tests
plugin-nativeprocessor/ JS API + Android (Kotlin/JNI/CMake) + iOS (Swift/ObjC++) wrappers
plugin-zip/             zip/unzip (needed for .pkpass and backups)
plugin-shared/          small shared Android helpers
zxingcpp/               barcode library (submodule)
tools/                  shared NativeScript app tooling (submodule)
App_Resources/<app>/    per-app Android/iOS/Catalyst native config (gradle, plist, entitlements)
scripts/                CI prepare, icon generation, native-lib build/fetch scripts
typings/                generated native typings (Android, iOS, PDFBox, SSZipArchive)
```

## 4. How the two apps share one code base

- `nativescript.config.js` reads `APP_ID`, `APP_BUILD_PATH`, `APP_RESOURCES` from the environment and defaults to the Scanner.
- `CARD_APP` is a compile-time constant. Webpack replaces it so the Scanner build drops card-only code.
- Android builds the native plugin twice (`-PwithQRCode` for the Wallet) and filters the `.aar` by suffix (`-dastavezscanner` / `-dastavezwallet`), because the QR library makes the binary larger.
- iOS adds the `zxing-cpp` pod and `-DWITH_QRCODE` only when `APP_ID` is the Wallet.
- The database schema adds `qrcode`, `colors` and `pkpass_id` columns to `Page`, and the `PKPass` table, only when `CARD_APP` is true.
- i18n files carry per-app overrides under `$<app id>` keys (app name, iOS permission strings).

## 5. Modules and features (all kept in this copy)

**Capture** (`components/camera`): live camera preview, real-time document edge detection with an overlay, auto-scan handler (fires when the quad is stable), batch mode, flash, zoom/magnifier, front-camera mirroring, start-on-camera setting, camera-to-PDF flow, image import from the gallery, PDF import (pages or embedded images), quick-toggle service and app shortcuts on Android.

**Detect and crop** (`DocumentDetector.cpp`, `CropEditView`, `CropView`): contour search on a downscaled copy, median/bilateral filtering, polygon approximation, cosine and area checks to choose the best quadrilateral, user-adjustable corners with a magnifier, perspective warp on the full-resolution image. All thresholds are options (`CornersOptions`) so they can be tuned without recompiling.

**Enhance** (`CleanColorTransform.cpp`, `ColorSimplificationTransform.cpp`, `utils/color_matrix.ts`): colour types such as normal, grayscale, bw, sepia, invert (list in `ColorMatricesTypes`) plus native clean-up transforms; brightness, contrast and colour-matrix adjustments done as GPU/colour-filter operations in the UI and baked in on export; rotation; palette extraction (used for card colours).

**OCR** (`DocumentOCR.cpp`, `services/ocr.ts`, `components/ocr`): Tesseract with downloadable language data (129 entries in `OCRLanguages`), page-segmentation and engine options, block boxes with font hints, a selectable text overlay on the page, copy options, an OCR settings sheet and language picker. Search uses the stored OCR text.

**Barcode and QR** (`QRCode.cpp`, `services/qrcode.ts`, `BarcodeEditor`): read from camera frames or images, generate as bitmap or SVG, format list in `utils/barcodeFormats.ts`, ISO-8859-1/UTF-8 control. Wallet only.

**Wallet cards** (`components/list/Card*`, `components/view/Card*`, `models/PKPass.ts`, `utils/pkpass*.ts`): photo cards (front/back), barcode cards, Apple `.pkpass` import and rendering, card colours, status chips, extra fields, badges.

**Library** (`components/list`, `services/documents.ts`): list/tile/grid views, column counts, sort orders, folders (nested, with folder management view), tags, favourites, use counts, selection toolbar, move-to-folder, rename, reorder pages, search, grouped rows, trash with restore and remembered delete mode.

**Export** (`services/pdf`, `PDFExportWorker`, `ExportPDFOptionsSheet`, `PDFLayoutSheet`): PDF generation per platform (iText on Android, CoreGraphics on iOS, driven from `PDFExporter.ts`), page size and layout options, compression, preview, share sheet, image export with format and quality, print.

**Sync and backup** (`services/sync*`, `webdav/`, `components/settings/sync`): see 7.

**Security** (`services/security.ts`, `PasscodeWindow`): passcode plus biometrics, app-background tracking for re-locking, and an allow-screenshot setting.

**Settings and system**: theme (light, dark, plus an e-ink theme file per app), language, storage overview and management, data-folder choice, crash-report opt-in (Sentry), in-app purchase plumbing (store builds only), third-party licences sheet.

## 6. Native bridge (`plugin-nativeprocessor`)

The JS facade (`index.android.ts`, `index.ios.ts`, `index.d.ts`) exposes the same functions on both platforms: `cropDocument[FromFile]`, `getJSONDocumentCorners[FromFile]`, `processFromFile`, `getColorPalette[FromFile]`, `ocrDocument[FromFile]`, `detectQRCode[FromFile]`, `generateQRCodeImage`, `getSVGFromQRCode`, `createAutoScanHandler`, `createQRCodeCallback`, `importPdfToTempImages`, `generatePDFASync`, `printPDF`, `getImageSize`.

Techniques worth copying:
- **JSON as the wire format.** Options and results cross the JS/native line as JSON strings (jsoncons in C++), so adding a tuning parameter touches only the TypeScript type and the C++ parser.
- **One C++ core, two thin shells.** Android reaches it through JNI (`Java_..._CustomImageAnalysisCallback_00024Companion_native*`), iOS through an Objective-C++ delegate. Platform code only does I/O: camera frames, bitmap conversion, file access.
- **Downscale to detect, full-res to crop.** Detection runs on a `resizeThreshold` copy (300 px by default) and the resulting quad is scaled back for the final warp.
- **Streaming camera frames.** On Android, camera frames go through a YUV converter (`Yuv.kt`, `YuvToRgbConverter.kt`) into the native scanner via buffer entry points; no JPEG round trip *(inferred from the native method names)*.
- **Heavy work off the UI thread.** PDF export, backup and sync run in NativeScript workers (`app/workers`) with a typed message protocol from the shared `BaseWorker`.
- **Static native libs.** OpenCV and Tesseract are built per ABI by `scripts/native-libs/*.sh`, packaged and fetched in CI, with size flags (`-Os`, thin LTO) on zxing-cpp only.

## 7. Data and sync design

**Schema** (created in `services/documents.ts`): `Document`, `Page`, `Tag`, `Folder`, `DocumentsTags`, `DocumentsFolders`, `PKPass` (Wallet), `Migrations`. Pages hold the crop quad, colour type and matrix, transforms, rotation, brightness, contrast, sizes, image paths, `ocrData` JSON and an `extra` JSON column for forward-compatible fields. Documents carry `_synced`, `favorite`, `useCount`, `trashedDate`, `pagesOrder` and `nameSearch`. A `Migrations` table records applied named migrations, and a fresh database is flagged as fully migrated so ALTERs are skipped.

**Non-destructive editing.** The original image is kept (`sourceImagePath`) beside the processed one; edits are stored as parameters and re-applied, so crop and colour can be changed later.

**Repositories.** `BaseRepository` extends the `kiss-orm` CRUD repository; `DocumentRepository`, `PageRepository`, `FolderRepository`, `TagRepository`, `PKPassRepository` each own their table and queries. `OCRDocument` is the in-memory aggregate that emits events (`EVENT_DOCUMENT_PAGE_UPDATED` and others) the UI observes.

**Sync architecture** (`services/sync/`): an abstract `BaseSyncService` with three flavours, each implemented per provider:
- *Data* sync (whole database + images, for restoring on another device)
- *Image* sync (original page images per document folder)
- *PDF* sync (one exported PDF per document)

Providers: WebDAV (own client in `app/webdav`), Google Drive, OneDrive (both through a shared OAuth PKCE helper with an in-app web view), a local folder (storage access), and Paperless-ngx (PDF only). Services are toggled by a bit mask (`SERVICES_SYNC_MASK`), tracked deletions are queued per service so remote copies are removed later (`deletedDocuments.ts`), folder filters limit what each service syncs, and sync can run on start or automatically.

**Backup** (`services/backup.ts`, `BackupWorker`): zip export/import of database plus images through `plugin-zip`.

## 8. Build, tooling and quality

- Webpack config is split in `webpack.config.js` (bootstrap) and `app.webpack.config.js` (defines such as `CARD_APP`, OAuth ids, sponsor/git URLs, Sentry, font subsetting, Svelte warning filters).
- Many build scripts in `package.json` for Android (APK, AAB, F-Droid with ABI split, Sentry, timeline, baseline profile), iOS and Mac Catalyst.
- Pure logic is split into small modules with sibling `*.test.ts` files (colour matrices, page fill, grouped rows, PDF layout, import order, sync types, trash, backup, WebDAV, and so on), which is why 47 test files exist without a device.
- Platform variants use NativeScript file suffixes (`.android.ts`, `.ios.ts`, `.common.ts`, `.d.ts` for the shared signature).

## 9. What this copy changes

- Names: Dastavez Scanner / Dastavez Wallet, ids `com.itechroar.dastavezscanner` / `com.itechroar.dastavezwallet`; Android package path, JNI symbol names, module map, App_Resources folders, theme folders, env files and localized app names all renamed together.
- Not copied: upstream image files (png, jpg, webp, svg, icons, store graphics, screenshots, Lottie animations, test images) and the upstream vector logo drawables, store metadata and descriptions (`fastlane/`), the documentation site, design mock-up HTML, upstream README and code of conduct, AI-agent instruction files.
- Replaced with placeholders: Apple team id, App Store ids, Sentry/match settings, sponsor links, contact address.
- Kept as dependencies on purpose: the `@akylas/*` npm packages, the Akylas NativeScript forks, the `tools` and `zxingcpp` submodules, and the prebuilt native-library release URL in `scripts/`. Without those the app does not build.
- Upstream bug noticed and fixed: the Finnish locale had a misspelled app-id key (`carwallet`).

## 10. Known gaps in this copy

- Artwork is original and generated by `scripts/generate-brand-assets.py` (Pillow + rsvg-convert): launcher icons (adaptive foreground, night variant, Android 13 monochrome, legacy round/square PNGs per density), iOS 1024 light/dark icons and splash logos, splash vector, quick-settings tile, shortcut icons, filter-preview photo, sponsor icons, the two Lottie animations (layer names `background/full/lines/scanner` and `front/back` are kept because the app recolours them by those names), and Play Store icon + feature graphic under `branding/store/`. Edit the glyph functions and re-run to change the brand.
- Store screenshots are not generated: real ones need the app running on a device.
- Not built or run here (no Android/iOS toolchain in this workspace); the checks done were text-level: file inventory against upstream and a scan for leftover upstream names.
- Licence: dual Apache-2.0 / MIT, see `LICENSE`. The upstream MIT notice must stay with the code derived from it.
