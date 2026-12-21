<div align="center">

<img src="graphics/dastavez/dastavez-scanner-icon.png" width="96" alt="Dastavez Scanner icon"> <img src="graphics/dastavez/dastavez-wallet-icon.png" width="96" alt="Dastavez Wallet icon">

# Dastavez (दस्तावेज़)

**Dastavez Scanner** and **Dastavez Wallet**: open-source document scanner and card wallet for Android and iOS.

</div>

This repository builds 2 apps from one codebase:

- **Dastavez Scanner**: scan, enhance, OCR, organize, sync and export documents as PDF or images.
- **Dastavez Wallet**: scan and store cards, barcodes, QR codes and passes.

Dastavez is a rebranded replica of [OSS-DocumentScanner](https://github.com/ossappscollective/OSS-DocumentScanner)
by Martin Guillon (Akylas) and contributors, released under the MIT License (see `LICENSE`). All upstream features
and modules are kept. See `REPLICA.md` for the exact upstream commits.

Open Source app to scan your documents.

## Screenshots

| <img src="fastlane/metadata/com.akylas.documentscanner/android/en-US/images/phoneScreenshots/1_en-US.jpg" width=30%> | <img src="fastlane/metadata/com.akylas.documentscanner/android/en-US/images/phoneScreenshots/2_en-US.jpg" width=30%> | <img src="fastlane/metadata/com.akylas.documentscanner/android/en-US/images/phoneScreenshots/3_en-US.jpg" width=30%> |

| <img src="fastlane/metadata/com.akylas.cardwallet/android/en-US/images/phoneScreenshots/2_en-US.jpg" width=30%> | <img src="fastlane/metadata/com.akylas.cardwallet/android/en-US/images/phoneScreenshots/5_en-US.jpg" width=30%> | <img src="fastlane/metadata/com.akylas.cardwallet/android/en-US/images/phoneScreenshots/3_en-US.jpg" width=30%> |

## Having issues, suggestions and feedback?

You can,

- [Create an issue here](https://github.com/itechroar/Dastavez-Scanner-and-Dastavez-Wallet/issues)

## Languages: [<img align="right" src="https://hosted.weblate.org/widgets/oss-document-scanner/-/287x66-white.png" alt="Übersetzungsstatus" />](https://hosted.weblate.org/engage/oss-document-scanner/?utm_source=widget)

[<img src="https://hosted.weblate.org/widgets/oss-document-scanner/-/multi-auto.svg" alt="Übersetzungsstatus" />](https://hosted.weblate.org/engage/oss-document-scanner/)

The Translations are hosted by [Weblate.org](https://hosted.weblate.org/engage/oss-document-scanner/).

<p align="center">
  <a href="https://raw.githubusercontent.com/farfromrefug/sponsorkit/main/sponsors.svg">
	<img src='https://raw.githubusercontent.com/farfromrefug/sponsorkit/main/sponsors.svg'/>
  </a>
</p>

Feature Graphic generated with [hotpot.ai](https://hotpot.ai/design/google-play-feature-graphic)

## Building Setup

This repo can be used to build 2 different apps: `Dastavez Scanner` and `Dastavez Wallet`

Those apps are using [Nativescript](https://github.com/NativeScript/NativeScript) which is a cross platform framework to build apps for iOS/Android

### Setup / Environment

This project uses a few environment variables. While most are for publishing and thus not necessary for most, some are used to decide which app to build:

- `APP_ID`: `com.akylas.documentscanner` or `com.akylas.cardwallet`
- `APP_BUILD_PATH`: `build/documentscanner` or `build/cardwallet`
- `APP_RESOURCES`: `App_Resources/documentscanner` or `App_Resources/cardwallet`

You can either define them yourself. If you are using vscode the `vscode/settings.json` of this repo defines different custom shells which will try to source `.env.documentscanner` and `.env.cardwallet`. To do this it use the plugin `dotenv` from omzsh [here](https://github.com/ohmyzsh/ohmyzsh/tree/master/plugins/dotenv)
If those variables are not define the project will default to variables for `Dastavez Scanner`

### Nativescript

First [setup Nativescript](https://docs.nativescript.org/setup/linux)

This project is optimized to be built with [Akylas Fork](https://github.com/Akylas/NativeScript). Though it would work with main it is best to use this fork. The `package.json` defines a resolution to `../NativeScript/dist/packages/core` so clone the fork and build it using `npm run setup:yarn && npm run ui-mobile-base:build && npm run core:build`

Another change is that this project uses new features of the Nativescript [cli](https://github.com/farfromrefug/nativescript-cli) which were not released yet.
So for now you need to clone [it](https://github.com/farfromrefug/nativescript-cli), build with `npm run setup` then use it with `PATH_TO_CLI_FOLDER/bin/ns`

### dotenv

The app uses `.env` file to set up needed environment variables. `.env` is not commited as it contains sensitive data
Simply create a `.env` file with:

```
source .env.ci
```

Then "source" the file in the terminal so that variable are exported and available to nativescript cli.
I use dotenv plugin for zsh which automatically loads the `.env` file

### 3rd parties

This app also uses opencv and tesseract. I did not include the libraries in git because there are huge and would make the github repo too big.
There are 3 ways to install them:

- reproducible, selected by version (Android, iOS and Mac Catalyst): `scripts/native-libs/fetch.sh <opencv_version> <tesseract_version> all` downloads a build of the `build-native-libs` workflow, or build locally with `scripts/native-libs/build.sh`. See [scripts/native-libs/README.md](scripts/native-libs/README.md)
- download from [here](https://github.com/itechroar/Dastavez-Scanner-and-Dastavez-Wallet/releases/tag/dev_resources) and uncompress them at the root
- build them yourself:

#### OpenCV

- **Android**:
  You can download Opencv 4.12.0 for android [here](https://github.com/nihui/opencv-mobile/releases/download/v35/opencv-mobile-4.13.0-android.zip).
  Then place the necessary libs/includes in the `opencv/android` at the root of this repo like shown here:
  ![opencv directory structure](images/opencv_structure.png)

- **iOS** :
  You can download Opencv 4.12.0 for iOS [here](https://github.com/opencv/opencv/releases/download/4.13.0/opencv-4.13.0-ios-framework.zip).
  Then place the `opencv2.xcframework` in the `opencv/ios` at the root of this repo

This should be enough. Android and iOS build will use it using symlinks

#### Tesseract

It is a bit trickier for Tesseract as we need to compile it

- **Android**: - clone [https://github.com/Akylas/Tesseract4Android](https://github.com/Akylas/Tesseract4Android) - build with `./gradlew assembleRelease` - search for the built static libs (search for `libtesseract.a`) in `tesseract4android/build/intermediates/cxx/*/obj` - copy the static libs and the includes(in `tesseract4android/src/main/cpp/tesseract/src/include`) in the `tesseract/android` at the root of this repo like shown here:
  ![opencv directory structure](images/tesseract_structure.png)

- **iOS**:
    - clone [https://github.com/Akylas/TesseractBuild](https://github.com/Akylas/TesseractBuild)
    - build with `./Scripts/Build_All.sh`
    - copy everything from `Root` to the `tesseract/ios` at the root of this repo

### Yarn

You need to use yarn with this project as it uses the `portal:` protocol for some dependencies.
Note that the project has some `yarn link` for easy local dev for me. The best is for you to remove the `resolutions` part of the `package.json`

### Building

Now that all is setup and that you prepared the 3rd party libraries you can actually build and run the app:

- `yarn`
- `ns run android --no-hmr --env.devlog` (replace by `ios` for iOS...)

This should run the app on the first discovered device or emulator.
