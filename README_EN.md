# Edge Gallery NPU (Qualcomm Snapdragon NPU build)

**English** | [繁體中文](README.md)

[![Build NPU APK](https://github.com/terrydada-art/gallery/actions/workflows/release_npu_apk.yml/badge.svg?branch=snapdragon-npu)](https://github.com/terrydada-art/gallery/actions/workflows/release_npu_apk.yml)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

An **unofficial** modified build of [Google AI Edge Gallery](https://github.com/google-ai-edge/gallery). It bundles the Qualcomm Hexagon NPU (QNN HTP) runtime so that LiteRT-LM `.litertlm` models can run on the NPU of Snapdragon phones.

> This project is not affiliated with Google or Qualcomm. It is a personal build provided as is, with no warranty. The original project README is kept in [README_UPSTREAM.md](README_UPSTREAM.md).

## Download

Get the latest `edge-gallery-npu-*.apk` from [Releases](https://github.com/terrydada-art/gallery/releases).

- App name: **Edge Gallery NPU**
- Package name: `com.google.aiedge.gallery.npu`. It installs **side by side** with the official Google AI Edge Gallery.
- arm64-v8a only, Android 12 (API 31) or newer

## Supported chips

| Hexagon generation | Example chips | Status |
|---|---|---|
| **v69** | SM8450 (Snapdragon 8 Gen 1), SM8475 (8+ Gen 1) | ✅ Tested on SM8475 |
| **v79** | SM8750 (Snapdragon 8 Elite) | Libraries bundled, not tested yet |

NPU models are **compiled ahead of time for one specific chip**, so download the `.litertlm` that matches your phone. To check your chip:

```
adb shell getprop ro.soc.model
```

## Changes from upstream

| Area | Change |
|---|---|
| NPU runtime | Adds `com.google.ai.edge.litert:litert-npu-runtime-qualcomm:2.3.2` (dispatch library) and `com.qualcomm.qti:qnn-runtime:2.50.0` (QNN HTP runtime) |
| Native libraries | `useLegacyPackaging = true`, so the Skel files are extracted to `nativeLibraryDir`, where the Hexagon DSP loads them by path |
| Size | arm64 only. QNN keeps only HTP v69 / v79 and drops the DSP and GPU backends and the on-device compiler (`libQnnHtpPrepare`). The APK goes from 250 MB to about 135 MB |
| Package name | `com.google.aiedge.gallery.npu`, app name "Edge Gallery NPU" |
| Deep links | Notification and download-complete intents stay inside this app, so no app chooser appears when the official app is also installed |
| CI/CD | GitHub Actions builds and publishes consistently signed APKs |

Files changed:
- [Android/src/gradle/libs.versions.toml](Android/src/gradle/libs.versions.toml)
- [Android/src/app/build.gradle.kts](Android/src/app/build.gradle.kts)
- [AndroidManifest.xml](Android/src/app/src/main/AndroidManifest.xml), [strings.xml](Android/src/app/src/main/res/values/strings.xml)
- [DownloadRepository.kt](Android/src/app/src/main/java/com/google/ai/edge/gallery/data/DownloadRepository.kt), [NotificationReceiver.kt](Android/src/app/src/main/java/com/google/ai/edge/gallery/notifications/NotificationReceiver.kt)

## How to use

1. Install the APK. On Xiaomi / HyperOS phones, installing over adb needs "Install via USB" turned on in Developer options.
2. Download an NPU model (`.litertlm`) built for your chip and put it in the phone's `Download` folder.
3. In the app: "Models" → "Import model" (bottom right) → "Import model from local file" → pick the model.
4. In the import dialog, **scroll to the bottom** to "Compatible accelerators": **select NPU and deselect CPU**.
5. For text-only models, turn off "Support image" and "Support audio". For models with the vision and audio encoders added (see below), turn them on.
6. After the import, pick the model in AI Chat or Benchmark. The screen shows "Model on NPU".

## Recommended models (SM8450 / SM8475)

Google publishes NPU models only for SM8550 and newer. These models were compiled for SM8450 (Hexagon v69) by the community author [assassinshadow](https://huggingface.co/assassinshadow) and **work in this app as is**:

| Model | File | Size | Notes |
|---|---|---|---|
| **Gemma 4 E2B QAT (recommended)** | [`gemma4-e2b-qat_sm8450.litertlm`](https://huggingface.co/assassinshadow/Gemma-4-E2B-it-text-SM8450-LiteRT-LM-NPU) | 2.97 GB | Fastest, Google's QAT weights, 4K context, text only |
| Qwen 3.5 2B | [`qwen35-2b_sm8450.litertlm`](https://huggingface.co/assassinshadow/Qwen3.5-2B-SM8450-LiteRT-LM-NPU) | 2.16 GB | Stronger Chinese, thinking mode |
| Granite 4.2 3B | [`granite42-3b-ctx2048_sm8450.litertlm`](https://huggingface.co/assassinshadow/Granite-4.2-3B-SM8450-LiteRT-LM-NPU) | 2.01 GB | 3B parameters, GPTQ 4-bit, mostly English |

### Adding image and audio input (photo and speech translation)

The SM8450 Gemma 4 E2B above is a text-only model. [tools/add_multimodal_encoders.py](tools/add_multimodal_encoders.py) downloads only the vision and audio encoders (6 sections, about 332 MB) of Google's [`gemma-4-E2B-it.litertlm`](https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm) and packs them with the sections of the original file into a new file:

```
pip install litert-lm-builder
python tools/add_multimodal_encoders.py gemma4-e2b-qat_sm8450.litertlm gemma4-e2b-qat-multimodal_sm8450.litertlm
```

- The new file is about 3.30 GB. Every section is a byte-for-byte copy of its source; the script checks them with SHA-256 before it finishes.
- The text model still runs on the NPU, images on the GPU and audio on the CPU. The app needs no change.
- On import, select NPU and turn on "Support image" and "Support audio".
- The context is still 4096 tokens; one image takes about 280 tokens.
- The model author verified the same approach on their Snapdragon 888 build. The SM8450 build has not been tested on a phone yet.

On SM8750 (8 Elite), use Google's official [litert-community](https://huggingface.co/litert-community) `*_sm8750.litertlm` models.

**Not usable yet**: models that need a patched multi-process dispatch library (the SM8450 Gemma 4 E4B builds, LFM2.5-8B-A1B), and models whose main graph is not precompiled for the NPU (those fall back to the CPU).

### Measured results

POCO F5 Pro / Redmi K60 (SM8475, 12 GB RAM), `gemma4-e2b-qat_sm8450.litertlm`, Benchmark with prefill 256 / decode 256, average of 3 runs:

| Metric | Result |
|---|---|
| Decode | **28.74 tok/s** |
| Prefill | **1,839.8 tok/s** |
| Time to first token | 0.17 s |
| Load time | about 1.5 s |

## Known issues

- **Fully close the app before switching models.** When LiteRT unloads an NPU model it leaves its buffers registered on the DSP (the log shows `Failed to deregister memHandles`). Loading a different NPU model in the same process can then fail with `Failed to create QNN context: 1002`. Reloading the same model is fine.
- **The NPU path always picks the most likely token.** Temperature and top-k have no effect.
- **The online model list returns 404.** The app fetches `model_allowlists/1_0_25.json`, which upstream has not published yet. Importing models by hand is not affected.
- **Gemma tends to answer in Simplified Chinese.** That comes from the model itself; ask for Traditional Chinese in the prompt.

## Building it yourself

Needs JDK 21 or newer and the Android SDK (platform 37).

```
cd Android/src
./gradlew assembleRelease
```

Output: `Android/src/app/build/outputs/apk/release/app-release.apk`. Without the signing environment variables, the APK is signed with the local debug key.

## CI/CD release flow

Workflow: [.github/workflows/release_npu_apk.yml](.github/workflows/release_npu_apk.yml)

| Trigger | What it does |
|---|---|
| Push to the `snapdragon-npu` branch (changes under `Android/**`) | Builds the APK and uploads it as an Actions artifact |
| Push a `v*-npu*` tag (for example `v1.0.25-npu.1`) | Builds the APK and creates a GitHub Release |
| Manual run (workflow_dispatch) | Builds the APK and uploads it as an artifact |

To publish a new version:

```
git tag v1.0.25-npu.2
git push origin v1.0.25-npu.2
```

Signing uses repository secrets, so every CI build is signed with the same key and installs over the previous one:

| Secret | Content |
|---|---|
| `SIGNING_KEYSTORE_BASE64` | base64 of the keystore file |
| `SIGNING_STORE_PASSWORD` | keystore password |
| `SIGNING_KEY_ALIAS` | key alias |
| `SIGNING_KEY_PASSWORD` | key password |

## License

[Apache License 2.0](LICENSE), as in the original project. The QNN runtime libraries belong to Qualcomm and are fetched from Maven Central under Qualcomm's terms. Each model has its own license.
