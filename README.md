# Universal Translator Builder

Public automation repository for building, verifying, and publishing signed Android releases of Universal Translator.

The application source is maintained privately in [Universal-Translator](https://github.com/loudply0-eng/Universal-Translator). This repository checks out that source, prepares Android files, runs Flutter analysis and tests, builds the APK, verifies its production signature and bundled OCR assets, and publishes the official release when the exact version marker is present.

## Current official release

- Published version: **0.5.5+21**
- Previous official release: **0.5.4+20**
- Application ID: `com.loudply.universaltranslator.universal_translator`
- Published APK: `universal-translator.apk`
- Release: [Universal Translator 0.5.5+21](https://github.com/loudply0-eng/Universal-Translator-Builder/releases/tag/v0.5.5%2B21)

## Current features

- Arabic-first translation with online and on-device offline modes, including automatic fallback to the local engine.
- Voice input, spoken translation, two-person conversation and live lecture translation.
- Live screen translation with user-approved Android MediaProjection capture and a compact floating overlay.
- Image text recognition with language-specific OCR models for Arabic, Persian and Urdu, image-orientation handling, and editable text review.
- Translation of searchable and scanned PDF documents, with local OCR processing capped at 30 scanned pages per document.
- Package-preserving translation for DOCX, PPTX and XLSX documents, plus TXT and Markdown.
- SRT and VTT subtitle translation while preserving cue identifiers and timestamps.
- Personal translation glossary, phrasebook, history, favorites and Iraqi Arabic localization.
- Image export that preserves the original picture and adds a translated-text panel; it is shared only after the user presses the share action.
- In-app update checking against GitHub Releases, resumable APK downloads, SHA-256 verification, and explicit Android installer confirmation.
- Android background update checks every 12 hours when network connectivity is available, with deduplicated system notifications and a user setting to enable or disable them.

Android may defer periodic background work because of battery optimization or manufacturer restrictions. A force-stopped app will not run its background task again until the user opens it.

## OCR asset verification

The workflow fetches and verifies pinned OCR model assets and their declared configuration before building. It checks that the required Arabic, Persian and Urdu model files are present and included in the application package. The OCR processing path uses a separate working image for orientation and image enhancement, preserving the original image bytes for the image translation/export flow.

## Private source and secrets

The build workflow uses the `SOURCE_REPO_TOKEN` Actions secret to check out the private source. It must be a fine-grained, read-only token scoped only to the `Universal-Translator` repository.

The persistent Android JKS keystore and its passwords remain exclusively in Actions secrets and the user's secure backups. Never commit or print the signing key, passwords, tokens, or Oracle credentials. The workflow refuses to publish if persistent signing is unavailable.

## Build and release procedure

Every push to `main` runs the build and security workflows. To publish a new official release:

1. Increment `version` in the private source `pubspec.yaml`.
2. Add a matching Arabic release-notes section at the top of the private source `CHANGELOG.md`.
3. Update the exact version marker and the guarded private-source branch selection in `.github/workflows/build-android.yml`.
4. Update the matching private-source branch/version routing in `.github/workflows/security-checks.yml`.
5. Commit the builder change with a message containing the new marker, for example `[official-release:v0.5.6+22]`.

The release workflow runs dependency resolution, Flutter analysis, tests, APK build, production-signature verification, OCR asset checks, SHA-256 generation and GitHub Release publication. The app's updater checks this public Builder repository's latest non-draft, non-prerelease release.

