# Dastavez architecture

How the codebase is designed and built, written from reading the source. One repo builds two apps:

- **Dastavez Scanner** (`com.akylas.documentscanner`, default): scan, enhance, OCR, organize, sync, export documents.
- **Dastavez Wallet** (`com.akylas.cardwallet`): cards, barcodes, QR codes and passes.

## 1. Stack

| Layer | Choice |
| --- | --- |
| UI framework | Svelte 5 via `@nativescript-community/svelte-native`, on the `@akylas/nativescript` 9.x fork of NativeScript. Native views, no WebView UI |
| Language | TypeScript for app code. Kotlin/Java + C++ on Android, Swift + Objective-C++ on iOS |
| Build | Webpack (`app.webpack.config.js`), yarn 4 workspaces (`./`, `plugin-nativeprocessor`), `portal:` local packages |
| Storage | SQLite through `@nativescript-community/sqlite` and the `@akylas/kiss-orm` query layer; settings in `@nativescript-community/preferences` |
| Image / vision | OpenCV (document detection, crop, perspective, enhance), Tesseract (OCR), ZXing-C++ with zint (barcode read and write) |
| Tests | Vitest, `app/**/*.test.ts`, node environment |
| i18n | one JSON per language in `app/i18n` (42 files) |
| Crash reporting | Sentry, off unless built with `NS_SENTRY=1` |

## 2. Two apps from one codebase

`APP_ID` selects the app. `app.webpack.config.js` turns it into the build-time global `CARD_APP` (`appId === 'com.akylas.cardwallet'`) and `__APP_ID__`. About 65 `CARD_APP` branches across roughly 20 files switch behaviour: list screens, the camera, the card view and edit sheet, PDF export, shortcuts, settings, QR handling. Everything else is shared.

Per-app resources live beside each other, not in branches:

- `App_Resources/<app>/` icons, manifests, plists
- `fastlane/metadata/com.akylas.<app>/` store text and images
- `.env.ci.<app>` committed ids and paths, `.env.<app>` secrets (not committed)
- `build/<app>` output

## 3. Startup and runtime flow

1. `app/bootstrap.ts` dynamically imports `./app`, so a crash in any top-level import is caught and logged.
2. `app/app.ts` installs the UI mixins and element registrations (gesture handler, canvas, collection view, pager, bottom sheets, appbar, drawer, image pipeline, `CropView`), then listens to `launch`, `resume` and `exit`.
3. `start()` brings up the singleton services together: network, security, sync, OCR, documents.
4. When they are up it sets `Application.servicesStarted` and emits `servicesStarted`, which screens wait for.
5. On Android, activity-create and new-intent events carry share and open intents into the app.

State is small on purpose: Svelte stores (`app/utils/svelte/store.ts`) plus the service singletons. There is no global state framework.

## 4. Modules

### Screens: `app/components/` (115 files)

| Folder | Purpose |
| --- | --- |
| `camera/` | live camera, document detection overlay, scan-to-PDF flow |
| `edit/` | crop editor and document/page editing |
| `list/` | main list, folders, selection, search, sort, cards and grid |
| `view/` | document viewer, page viewer, card viewer and layout, card edit sheet |
| `ocr/` | OCR text overlay, data view and updater, language picker, OCR settings |
| `pdf/` | PDF preview and layout sheet |
| `pkpass/` | Apple Wallet pass rendering (header, fields, cells) |
| `qrcode/` | barcode editor |
| `security/` | passcode window |
| `settings/` | settings, sync settings, third-party licences |
| `common/`, `widgets/` | shared dialogs, action bars, custom controls |

Platform splits use `.android.ts` / `.ios.ts` suffixes.

### Services: `app/services/`

| Service | Role |
| --- | --- |
| `documents.ts` | database schema, migrations, document / folder / tag repositories, change events |
| `ocr.ts` | Tesseract engine, language list, on-demand download of traineddata in three quality tiers |
| `security.ts` | passcode and biometric lock using `@nativescript/biometrics` |
| `api.ts` | network state and HTTP helpers |
| `backup.ts`, `backupWorker.ts` | export and import of the whole library |
| `trashUtils.ts`, `folderUtils.ts` | trash and folder rules |
| `qrcode.ts` | barcode decode and generate |
| `shortcuts.*.ts` | launcher and home-screen shortcuts |
| `pdf/` | PDF export on a canvas, with Android and iOS implementations |
| `sync/` | see below |

### Sync: `app/services/sync/`

Three base classes split the work: data (database content), image, and PDF. Each provider implements the ones it supports:

| Provider | Data | Images | PDF |
| --- | --- | --- | --- |
| WebDAV | yes | yes | yes |
| Google Drive | yes | yes | yes |
| OneDrive | yes | yes | yes |
| Local folder | - | yes | yes |
| Paperless-ngx | - | - | yes |

OAuth is shared (`OAuthHelper`, `OAuthHelperUI`). `app/webdav/` is a full WebDAV client (auth, compatibility shims, operations). Deleted documents and folder filters have their own tested modules.

### Workers: `app/workers/`

Background `BackupWorker`, `PDFExportWorker`, `SyncWorker`, and per-platform sync notification managers.

### Data: `app/db`, `app/models`

`NSQLDatabase` wraps SQLite. `OCRDocument` is the central model (pages, folders, tags, OCR data) and `PKPass` models passes. The schema is declared in `createTables()`; incremental changes go through a `migrations` map recorded in a `Migrations` table. A fresh database is stamped as already migrated instead of replaying history.

## 5. Native layer

`plugin-nativeprocessor/` is the heart of scanning. Its TypeScript surface (`index.d.ts`) exposes document corner detection, crop and perspective, colour palette, OCR, QR/barcode detect and generate, and PDF import. Android code is Java/Kotlin plus C++ (`platforms/android`), iOS is Swift and Objective-C++ (`platforms/ios`). `cpp/` holds the C++ shared by both. `CropView.ts` is the interactive quad editor.

Other native plugins: `plugin-shared` (shared utilities) and `plugin-zip`.

Third-party native libraries and where they come from:

| Library | In git? |
| --- | --- |
| zxing-cpp and zint | yes (inlined) |
| OpenCV | no, fetched by `scripts/native-libs` |
| Tesseract | no, fetched by `scripts/native-libs` |

Android API use must be declared in `native-api-usage.json`, otherwise the symbol is `undefined` at runtime on device only.

## 6. Design process

`docs/design/` holds the design specs the screens were built from: HTML mock-ups for the Wallet card list, card view states, crop/export, PDF preview and menus, and for the Scanner document list and view, with short design rules in Markdown. `docs-site/` is a Docusaurus documentation site. `fastlane/` plus `store:*` scripts render store screenshots.

## 7. Conventions worth keeping

- Conventional Commits with scopes `ios`, `android`, `documentscanner`, `cardwallet` for per-app release notes.
- Hex colours only, no single-letter variables, tests next to the code (`vi.mock` for NativeScript imports).
- Icons: `sys://` symbols on iOS and `res://` vector drawables on Android, no per-icon bitmaps.
- A new webpack define must be mirrored in `vitest.config.ts`.

## 8. Feature parity

This tree is a replica, not a reduction. All of the above, both apps, all sync providers, OCR, barcode, pass, security, backup, export and the 42 translations are present. See `REPLICA.md` for the upstream commits it was taken from.
