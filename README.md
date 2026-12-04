# Edge Gallery NPU（Qualcomm Snapdragon NPU 加速版）

[English](README_EN.md) | **繁體中文**

[![Build NPU APK](https://github.com/terrydada-art/gallery/actions/workflows/release_npu_apk.yml/badge.svg?branch=snapdragon-npu)](https://github.com/terrydada-art/gallery/actions/workflows/release_npu_apk.yml)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

這是 [Google AI Edge Gallery](https://github.com/google-ai-edge/gallery) 的**非官方**修改版。在 App 中加入 Qualcomm Hexagon NPU（QNN HTP）執行環境，讓 LiteRT-LM 的 `.litertlm` 模型可以在 Snapdragon 手機的 NPU 上執行。

> 本專案與 Google、Qualcomm 無關，是個人修改版本，不提供任何保證。原專案說明請見 [README_UPSTREAM.md](README_UPSTREAM.md)。

## 下載

到 [Releases](https://github.com/terrydada-art/gallery/releases) 下載最新的 `edge-gallery-npu-*.apk`。

- App 名稱：**Edge Gallery NPU**
- 套件名稱：`com.google.aiedge.gallery.npu`，可以和官方 Google AI Edge Gallery **同時安裝**
- 只支援 arm64-v8a、Android 12（API 31）以上

## 支援的晶片

| Hexagon 世代 | 代表晶片 | 狀態 |
|---|---|---|
| **v69** | SM8450（Snapdragon 8 Gen 1）、SM8475（8+ Gen 1） | ✅ 已在 SM8475 實測 |
| **v79** | SM8750（Snapdragon 8 Elite） | 已內建函式庫，尚未實測 |

NPU 模型是**針對特定晶片預先編譯**的，請下載和你手機晶片相符的 `.litertlm`。查詢晶片型號：

```
adb shell getprop ro.soc.model
```

## 與原版的差異

| 項目 | 修改內容 |
|---|---|
| NPU 執行環境 | 加入 `com.google.ai.edge.litert:litert-npu-runtime-qualcomm:2.3.2`（dispatch 函式庫）和 `com.qualcomm.qti:qnn-runtime:2.50.0`（QNN HTP 執行環境） |
| 原生函式庫 | `useLegacyPackaging = true`，讓 Skel 檔案解壓到 `nativeLibraryDir`，Hexagon DSP 才能依路徑載入 |
| 精簡大小 | 只打包 arm64；QNN 只保留 HTP v69 / v79，移除 DSP、GPU 後端和現場編譯器（`libQnnHtpPrepare`），APK 從 250 MB 降到約 135 MB |
| 套件名稱 | `com.google.aiedge.gallery.npu`，App 名稱「Edge Gallery NPU」 |
| 深層連結 | 通知與下載完成的跳轉固定回本 App，和官方版同時安裝時不會跳出選擇視窗 |
| CI/CD | GitHub Actions 自動編譯並發布簽章一致的 APK |

修改的檔案：
- [Android/src/gradle/libs.versions.toml](Android/src/gradle/libs.versions.toml)
- [Android/src/app/build.gradle.kts](Android/src/app/build.gradle.kts)
- [AndroidManifest.xml](Android/src/app/src/main/AndroidManifest.xml)、[strings.xml](Android/src/app/src/main/res/values/strings.xml)
- [DownloadRepository.kt](Android/src/app/src/main/java/com/google/ai/edge/gallery/data/DownloadRepository.kt)、[NotificationReceiver.kt](Android/src/app/src/main/java/com/google/ai/edge/gallery/notifications/NotificationReceiver.kt)

## 使用方式

1. 安裝 APK。小米／HyperOS 手機用 adb 安裝時，需要在開發人員選項打開「USB 安裝」。
2. 下載符合手機晶片的 NPU 模型（`.litertlm`），放到手機的 `Download` 資料夾。
3. App →「Models」→ 右下角「Import model」→「Import model from local file」→ 選擇模型。
4. 在匯入視窗**捲到最底部**的「Compatible accelerators」：**選 NPU，取消 CPU**。
5. 純文字模型請關閉「Support image」和「Support audio」；加上圖片與語音的模型（見下方）請打開。
6. 匯入完成後，在 AI Chat 或 Benchmark 選擇模型，畫面會顯示「Model on NPU」。

## 推薦模型（SM8450 / SM8475）

Google 官方只發布 SM8550 以上晶片的 NPU 模型。以下是社群作者 [assassinshadow](https://huggingface.co/assassinshadow) 為 SM8450（Hexagon v69）編譯的模型，**在這個 App 可以直接使用**：

| 模型 | 檔案 | 大小 | 說明 |
|---|---|---|---|
| **Gemma 4 E2B QAT（推薦）** | [`gemma4-e2b-qat_sm8450.litertlm`](https://huggingface.co/assassinshadow/Gemma-4-E2B-it-text-SM8450-LiteRT-LM-NPU) | 2.97 GB | 最快，Google QAT 權重，4K 上下文，純文字 |
| Qwen 3.5 2B | [`qwen35-2b_sm8450.litertlm`](https://huggingface.co/assassinshadow/Qwen3.5-2B-SM8450-LiteRT-LM-NPU) | 2.16 GB | 中文較強，支援思考模式 |
| Granite 4.2 3B | [`granite42-3b-ctx2048_sm8450.litertlm`](https://huggingface.co/assassinshadow/Granite-4.2-3B-SM8450-LiteRT-LM-NPU) | 2.01 GB | 3B 參數、GPTQ 4-bit，偏英文 |

### 加上圖片與語音（拍照翻譯、語音翻譯）

上面的 SM8450 Gemma 4 E2B 只有文字模型。[tools/add_multimodal_encoders.py](tools/add_multimodal_encoders.py) 會從 Google 官方的 [`gemma-4-E2B-it.litertlm`](https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm) 只下載視覺與音訊編碼器（6 個區段，約 332 MB），和原檔的區段一起重新打包成新檔：

```
pip install litert-lm-builder
python tools/add_multimodal_encoders.py gemma4-e2b-qat_sm8450.litertlm gemma4-e2b-qat-multimodal_sm8450.litertlm
```

- 新檔約 3.30 GB。每個區段都和來源逐位元組相同，腳本結束前會用 SHA-256 檢查。
- 文字模型照樣在 NPU 執行，圖片走 GPU、語音走 CPU，App 不用改。
- 匯入時選 NPU，並打開「Support image」和「Support audio」。
- 上下文仍是 4096 token，一張圖約佔 280 token。
- 同樣的作法已由原作者在 Snapdragon 888 版驗證過；SM8450 版尚未實機測試。

SM8750（8 Elite）可以使用 Google 官方的 [litert-community](https://huggingface.co/litert-community) `*_sm8750.litertlm` 模型。

**目前無法使用**：需要修改版多程序 dispatch 函式庫的模型（Gemma 4 E4B SM8450 版、LFM2.5-8B-A1B），以及主體沒有預先編譯成 NPU 格式的模型（這類模型會退回 CPU 執行）。

### 實測結果

POCO F5 Pro / Redmi K60（SM8475，12 GB RAM），`gemma4-e2b-qat_sm8450.litertlm`，Benchmark prefill 256 / decode 256，3 次平均：

| 項目 | 結果 |
|---|---|
| Decode（生成） | **28.74 tok/s** |
| Prefill（讀提示） | **1,839.8 tok/s** |
| 首字延遲 | 0.17 秒 |
| 載入時間 | 約 1.5 秒 |

## 已知問題

- **換模型前要完全關閉 App**：LiteRT 卸載 NPU 模型時不會釋放 DSP 上的緩衝區（log 出現 `Failed to deregister memHandles`），直接載入另一個 NPU 模型可能出現 `Failed to create QNN context: 1002`。重新載入同一個模型沒有問題。
- **NPU 模式固定選機率最高的字**：temperature、top-k 調整無效。
- **線上模型清單 404**：原專案會讀取 `model_allowlists/1_0_25.json`，但上游還沒有這個檔案。不影響手動匯入模型。
- **Gemma 會用簡體中文回答**：這是模型本身的習慣，可以在提問時要求用繁體中文回答。

## 自行編譯

需要 JDK 21 以上和 Android SDK（platform 37）。

```
cd Android/src
./gradlew assembleRelease
```

產出檔案：`Android/src/app/build/outputs/apk/release/app-release.apk`。沒有設定簽章環境變數時，會用本機的 debug 金鑰簽章。

## CI/CD 發布流程

工作流程：[.github/workflows/release_npu_apk.yml](.github/workflows/release_npu_apk.yml)

| 觸發方式 | 動作 |
|---|---|
| 推送到 `snapdragon-npu` 分支（`Android/**` 有變更） | 編譯 APK，上傳為 Actions Artifact |
| 推送 `v*-npu*` 標籤（例如 `v1.0.25-npu.1`） | 編譯 APK 並建立 GitHub Release |
| 手動執行（workflow_dispatch） | 編譯 APK，上傳為 Artifact |

發布新版本：

```
git tag v1.0.25-npu.2
git push origin v1.0.25-npu.2
```

簽章使用 repository secrets，CI 每次產出的 APK 簽章都一致，可以直接覆蓋安裝：

| Secret | 內容 |
|---|---|
| `SIGNING_KEYSTORE_BASE64` | keystore 檔案的 base64 |
| `SIGNING_STORE_PASSWORD` | keystore 密碼 |
| `SIGNING_KEY_ALIAS` | 金鑰別名 |
| `SIGNING_KEY_PASSWORD` | 金鑰密碼 |

## 授權

依原專案採用 [Apache License 2.0](LICENSE)。QNN 執行環境函式庫屬於 Qualcomm，依其授權條款從 Maven Central 取得。各模型請遵守其各自的授權。
