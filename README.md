# Dastavez Scanner and Dastavez Wallet

One NativeScript + Svelte code base that builds two apps:

| App | App id | Resources |
|---|---|---|
| Dastavez Scanner (default) | `com.itechroar.dastavezscanner` | `App_Resources/dastavezscanner` |
| Dastavez Wallet | `com.itechroar.dastavezwallet` | `App_Resources/dastavezwallet` |

`APP_ID`, `APP_BUILD_PATH` and `APP_RESOURCES` choose the app (see `.env.ci.dastavezscanner` and `.env.ci.dastavezwallet`).
Without `APP_ID` the Scanner is built.

## Before you can build
1. Brand artwork (icons, splash, in-app images, Lottie, store graphics) is already generated and original. To change it, edit and re-run `python3 scripts/generate-brand-assets.py` (needs Pillow and `rsvg-convert`).
2. Fill the placeholders: `YOUR_*` values in `.env.ci*` and `App_Resources/*/iOS`, `SPONSOR_URL`, the sponsor links in `Settings.svelte`, and the contact address in `app/webdav/factory.ts`.
3. Set OAuth client ids (`GOOGLE_OAUTH_CLIENT_ID`, `ONEDRIVE_OAUTH_CLIENT_ID`) in your own `.env`.
4. Prebuilt OpenCV and Tesseract libraries are fetched by `scripts/native-libs/fetch.sh` (defaults to the upstream release assets) or built with `scripts/native-libs/build.sh`.
5. `zxingcpp/` and `tools/` are vendored in this repo as plain files, so skip the submodule step and run `yarn install`.

Licensed under Apache-2.0 or MIT, at your option (see `LICENSE`).

Architecture and module guide: `docs/ARCHITECTURE.md`.
