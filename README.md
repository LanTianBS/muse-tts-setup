# Muse TTS Setup｜Muse 語音部署教學

把一段自己有權使用的錄音放進資料夾，Windows 就能用 GPT-SoVITS 建立 TTS 服務，再透過 Tailscale Serve 讓 Muse 呼叫。**Tsukuyomi 是下方的日文接線範例**，可換成你自己的聲音。

本專案由 **OpenAI Codex 輔助**開發、檢查與撰寫教學。

## 1. 準備語音檔案

### 啟動環境

- **作業系統**：Windows 10 或 Windows 11，64 位元。建議把專案解壓到可寫入的資料夾，例如 `C:\TTS\muse-tts-setup`。
- **Python 版本**：本專案使用 **Python 3.12（64 位元）**。雙擊 `Deploy.cmd` 後，uv 會準備對應的 Python 環境。電腦已裝其他版本的 Python 也可以照常操作。
- **首次安裝**：需要網路與 WinGet（Windows 的應用程式安裝工具）。若已安裝 uv，可直接使用。建議 CPU 版預留 6 GB 磁碟空間，GPU 版預留 15 GB。
- **在哪裡執行**：一般啟動可雙擊 `Deploy.cmd`。執行帶參數的指令時，在專案資料夾的檔案總管地址列輸入 `cmd` 後按 Enter。連接 Muse 時再依 [Tailscale 教學](#3-安裝-tailscale)設定；本機試聽可以先做。

1. 從 GitHub 按 **Code → Download ZIP**。完整解壓，開啟看得到 `Deploy.cmd` 的那一層。想先使用內附範例，可以直接前往第 2 步啟動。
2. 選 **一段 5–8 秒**、只有一個人說話、沒有背景音樂的錄音。程式接受 **3–10 秒、單聲道 WAV**。若手上是 MP3，用 Audacity 等音訊編輯器裁切並匯出為單聲道 WAV，建議選 16-bit PCM。
3. 開啟專案內的 **`voice`** 資料夾，把那一段錄音命名為 **`reference.wav`**。用記事本把錄音中說的原句完整打出來，以 UTF-8 儲存為同一資料夾的 **`reference.txt`**。保留原語言，日文音檔就寫日文原句。檔案總管可開啟「檢視 → 顯示 → 副檔名」，確認檔名沒有變成 `reference.wav.wav` 或 `reference.txt.txt`。

```text
Muse TTS Setup 專案資料夾
├─ Deploy.cmd
└─ voice/
   ├─ reference.wav   ← 一段錄音
   └─ reference.txt   ← 這段錄音的逐字稿
```

### 內附日文示範聲音

專案內附一段約 3.8 秒的日文參考音與逐字稿。第一次啟動時，若 `voice/` 裡尚未放入參考音和逐字稿，程式會自動準備這組範例，可直接雙擊 `Deploy.cmd` 試聽。要換成自己的聲音，請將 `voice/reference.wav` 和 `voice/reference.txt` 一起替換。

範例來自 Kokoro Speech Dataset，朗讀者為 LibriVox 的 ekzemplaro。資料集將錄音標示為美國公有領域，其他地區請確認當地適用的權利。 [範例來源與授權](examples/ATTRIBUTION.md)

### 訓練資料格式範例

專案也提供一筆 WAV 和逐字稿轉成 GPT-SoVITS 標註檔的範例，步驟見 [訓練資料說明](training/README.md)。

### 聲音授權與 Tsukuyomi 範例

建議選用自己有權使用的錄音。使用第三方聲庫時，建議先核對官方授權與署名方式。

Tsukuyomi 範例來自 **つくよみちゃんコーパス Vol.1（CV：夢前黎／Rei Yumesaki，© Rei Yumesaki）**。若要自行重做，可從官方下載，在 ZIP 的 `02 WAV…` 資料夾取出 `VOICEACTRESS100_011.wav` 一個檔案，再從 `01 補足なし台本…txt` 找到同編號，將冒號後的日文存為 `reference.txt`。範例約 6.13 秒。如果錄音工具輸出為其他格式，請匯出成上述 WAV 再放入。原始聲庫與擷取片段原則上不得再散布。若要讓第三方透過 Muse 或 API 使用該聲音，請依官方第③節讓使用者看得到署名與適用條款。 [官方下載與規約](https://tyc.rei-yumesaki.net/material/corpus/) · [Tsukuyomi 範例授權細節](TERMS.md)

## 2. 啟動並確認本機服務

1. **日文參考音**雙擊 `Deploy.cmd`。程式會下載並驗證基礎模型，支援的 NVIDIA GPU 優先，其餘使用 CPU。首次執行需要下載至少約 1.31 GB 模型，再加上 Python 與推理套件。
2. 使用 Tsukuyomi 參考音並想依照下方 Tsukuyomi 範例設定時，在檔案總管上方的**地址列**輸入 `cmd` 並按 Enter。在出現的黑色視窗輸入這一行：

   ```cmd
   Deploy.cmd -VoiceId tsukuyomi
   ```

   這兩種啟動方式選一種。只雙擊啟動的聲音 ID 為 `custom`。中文參考音可在同一個 CMD 執行 `Deploy.cmd -ReferenceLanguage zh-TW`。
3. 啟動視窗會問你要不要自訂試聽文字。**建議輸入一句日文**，例如「こんばんは。今日もおつかれさまでした。」。直接按 Enter 就會使用內建試聽句。若使用中文參考音並以 `-ReferenceLanguage zh-TW` 啟動，內建試聽句會改用中文。
4. 看到 **Ready** 時，程式已自動產生一個**測試語音檔**，啟動視窗的 `Test WAV:` 會顯示完整路徑。
   - **試聽方式**：回到有 `Deploy.cmd` 的資料夾，開啟 **`.local`**，再雙擊 **`test-output.wav`**。也可以把 `Test WAV:` 後面的路徑貼到檔案總管的地址列，按 Enter 開啟。
   - 若自訂連接埠，檔名會帶上連接埠。例如 `-Port 9891` 會產生 `.local\test-output-9891.wav`。
   - 也可開啟 [本機健康檢查](http://127.0.0.1:9890/health)，確認 `model_loaded` 是 `true`。
5. 服務運行期間保留視窗。要關閉時按 **Ctrl+C**，或雙擊 `Stop-Server.cmd`。再次啟動會沿用已下載的模型和 token。

### 建議配置與運行時間

#### 建議配置

| 項目 | CPU 使用 | NVIDIA GPU 使用 |
| --- | --- | --- |
| 作業系統 | Windows 10/11 x64 | Windows 10/11 x64 |
| CPU | 建議近代 6 核以上 | 建議近代 6 核以上 |
| 記憶體 | 建議 16 GB 以上 | 建議 16 GB 以上，多工可選 32 GB |
| GPU | 可用 `Deploy.cmd -Device cpu` | 建議 8 GB 以上 VRAM，驅動須支援 CUDA 13.2，實測顯示卡為 12 GB |
| 可用磁碟空間 | 建議 6 GB 以上 | 建議 15 GB 以上，含模型、套件及安裝快取 |

這些是部署參考值。首次執行需下載約 1.31 GB 的基礎模型，另有 Python 和推理套件。首次下載與安裝時間會隨網路、快取及選用的裝置而變動。

#### 測試配置與結果

Windows x64、Intel Core i5-13600K（14 核／20 執行緒）、32 GB RAM、NVIDIA GeForce RTX 4070（12 GB VRAM，驅動 610.88）。測試先備好套件與模型，用同一段約 6.13 秒的日文參考音，每種裝置各透過同一台電腦的 HTTP API 合成同一句日文「こんばんは。今日もおつかれさまでした。」4 次。

| 運行方式 | 啟動至模型就緒 | 第一次合成 | 後續 3 次合成 |
| --- | ---: | ---: | ---: |
| RTX 4070（CUDA） | 13.34 秒 | 2.48 秒 | 0.71–0.95 秒 |
| i5-13600K（CPU） | 67.88 秒 | 27.26 秒 | 7.01–8.35 秒 |

輸出的 WAV 約 2.80–3.56 秒。合成時間從送出請求算到收到完整 WAV。測試透過同一台電腦的 HTTP API 進行，Muse 實際使用時還會加上 Tailscale 傳輸與客戶端播放準備時間。

### 取得 token 和呼叫

雙擊 **Copy-Token.cmd** 可把 token 複製到剪貼簿，貼給自己的客戶端設定。預設 token 只有第一次生成，使用 Windows DPAPI 加密存於 `.local\token.dpapi`，同 Windows 帳號再啟動會沿用。已設定 `VOICE_API_TOKEN` 的進階使用者會優先使用環境中的 token。

本機 API 是 `http://127.0.0.1:9890`。瀏覽器開啟 `/health` 可確認 `model_loaded`。另可查 `/terms` 取得聲庫來源和官方條款網址。合成端點是 `POST /tts`，請加上 Bearer token。以下 PowerShell 範例會讀取剛複製的 token 並寫出 WAV。

```powershell
$token = Get-Clipboard -Raw
$payload = @{ text = 'こんばんは。'; language = 'ja'; voice = 'custom' } | ConvertTo-Json -Compress
Invoke-WebRequest -Uri 'http://127.0.0.1:9890/tts' -Method Post `
  -Headers @{ Authorization = "Bearer $token"; Accept = 'audio/wav' } `
  -ContentType 'application/json; charset=utf-8' `
  -Body ([Text.Encoding]::UTF8.GetBytes($payload)) -OutFile './sample.wav'
Remove-Variable token
```

| JSON 欄位 | 用途 |
| --- | --- |
| `text` | 必填，1–500 字。羅馬字請改寫成假名或中文讀音 |
| `language` | 日文選 `ja`。也可用 `auto` 或 `zh-TW` |
| `voice` | 選填，填 `/health` 顯示的聲音 ID；預設 `custom` |
| `speed` | 選填，預設 1.0，限定在 0.8–1.2 |
| `format` | 選填，`wav` |

成功回傳 16-bit 單聲道 PCM WAV。401 請檢查 token，429 請等候並依 `Retry-After` 重試，503 表示模型尚未就緒。服務同時間只處理一筆合成。部署使用 9890，能與常用 9888 的既有 TTS 並存。

### 自訂啟動及排錯

```powershell
.\Deploy.cmd -Device cpu -Port 9891
.\Deploy.cmd -ReferenceLanguage zh-TW
```

- 啟動器找不到 WinGet 時，可先透過 Windows 的 **App Installer** 安裝 WinGet，或依 [uv 官方安裝指引](https://docs.astral.sh/uv/getting-started/installation/) 裝好 uv，重開部署視窗。
- 若下載中斷，重跑部署會核對已下載檔案並完成其餘工作。若校驗失敗，先停止程式並確認官方來源。把 `.local\voice-assets` 和 `.local\voice-asset-digest.txt` 一起移至備份位置，再重跑部署。
- 沒有相容 NVIDIA 驅動或顯示記憶體不足，請用 `-Device cpu`。啟動錯誤或合成失敗請先看 `.local\server.log`。

## 3. 安裝 Tailscale

1. 前往 [Tailscale 官方下載頁](https://tailscale.com/download)，在 **部署 TTS 的桌機**及 **實際執行 MUSE API 請求的裝置或主機**安裝 Tailscale，登入同一個 tailnet。若由雲端後端發出請求，該後端也需要能連到你的 tailnet。
2. 在桌機開啟 [本機健康檢查](http://127.0.0.1:9890/health)，確認顯示 `"model_loaded": true`。
3. 用系統管理員身分開啟命令提示字元（CMD）。先查看目前的代理，確認 `8443` 空著，再執行下列指令。若 Tailscale 顯示啟用 HTTPS 的連結，請由有權限的 tailnet 管理員依畫面完成，然後重跑。此例在 `8443` 加一個代理，可與原本使用 `443` 的服務各自運行。 [Tailscale Serve 指令](https://tailscale.com/docs/reference/tailscale-cli/serve)

```cmd
tailscale serve status
tailscale serve --bg --https=8443 http://127.0.0.1:9890
tailscale serve status
```

4. 在最後一次輸出中找到指向 `http://127.0.0.1:9890` 的那一段，複製其上方的 **HTTPS 網址**，保留 `:8443`。下列 **EXAMPLE** 的主機名請換成你看到的實際名稱。

| MUSE 接線資訊 | EXAMPLE |
| --- | --- |
| 基礎網址 | `https://EXAMPLE-DESKTOP.EXAMPLE-TAILNET.ts.net:8443` |
| 健康檢查 | `GET https://EXAMPLE-DESKTOP.EXAMPLE-TAILNET.ts.net:8443/health` |
| 完整合成端點 | `POST https://EXAMPLE-DESKTOP.EXAMPLE-TAILNET.ts.net:8443/tts` |
| 驗證標頭 | `Authorization: Bearer EXAMPLE_TOKEN` |
| 請求標頭 | `Content-Type: application/json`、`Accept: audio/wav` |
| 聲音 ID | 從 `/health` 的 `voice` 欄位取得，例如 `custom` 或 `tsukuyomi` |

5. 從 **MUSE 所在的主機**先測試 `/health`。在 MUSE 的 HTTP 或自訂 TTS 整合設定中，如果欄位收完整端點就填 `/tts` 網址，如果欄位分成基礎網址與路徑就分別填寫。用 `Copy-Token.cmd` 取得 token，再存到 MUSE 的祕密設定。若欄位會自行附加 `Bearer`，只貼 token 本身。合成請求範例如下，回應本文是 WAV 的二進位資料。

```json
{"text":"こんばんは。","language":"ja","voice":"tsukuyomi","format":"wav"}
```

如果 MUSE 端連線逾時，先確認發出請求的主機可連到 tailnet，並在存取規則中只允許對應的 MUSE 主機或身分連至桌機 TCP `8443`。若 `/health` 正常而 `/tts` 回 `401`，請檢查 Bearer token。Serve 適用於 tailnet 內部連線。若只想停用此例的 `8443`，執行 `tailscale serve --https=8443 off` 後再查看狀態。若要讓第三方使用，請先確認官方第③節的署名與展示條件。 [Tailscale 存取規則](https://tailscale.com/docs/features/access-control) · [聲庫官方規約](https://tyc.rei-yumesaki.net/material/corpus/)

## 4. 貼給 Muse

先看 `/health` 的 `voice`。如果你照上方以 `-VoiceId tsukuyomi` 啟動，下面提示詞可以直接使用；如果你使用自己的錄音，請將提示詞裡的聲音 ID（包括 JSON 內的 `voice`）換成實際值，並把聲音來源、條款和測試語言改成自己的設定。

1. 在部署主機開啟 **命令提示字元（CMD）**，執行 `tailscale serve status`。
2. 找到下方寫著 `proxy http://127.0.0.1:9890` 的區塊，複製它上方的完整 HTTPS 網址。用這個網址替換提示詞的 **TTS 基礎網址**，保留 `:8443` 或你實際使用的連接埠。
3. 同一個 CMD 貼上下列指令並按 Enter。看到 `Paste HTTPS URL` 時，貼上剛複製的網址，再按 Enter。

   ```cmd
   powershell -NoProfile -Command "([uri](Read-Host 'Paste HTTPS URL')).Host"
   ```

   如果貼入 `https://example-desktop.example-tailnet.ts.net:8443`，CMD 會輸出 `example-desktop.example-tailnet.ts.net`。把這行輸出貼到提示詞的 **api_hosts**，只填主機名稱。
4. 確認提示詞內的網址和 `api_hosts` 兩處都已替換，再貼給 Muse。需要 token 時，用 `Copy-Token.cmd` 複製，並填入 Muse 的安全輸入卡。

### 以下內容整段複製給 Muse

```
# 設定 Tsukuyomi TTS

## 聲音選用規則

請新增一個可手動選擇的 TTS 配置，名稱為 tsukuyomi，並保留目前的預設聲音和所有既有配置。不要把 tsukuyomi 設為預設；只有我明確指定 tsukuyomi 時才使用它，服務失敗時不要默默改用其他聲音，請回報錯誤。

## Tailscale 連線方式

此 TTS 服務透過 Tailscale Serve 提供 HTTPS。請從 Muse 實際發送請求的環境，經 Muse 的 Tailscale proxy 路徑連到同一個 tailnet，不要用一般網路或 ping 判斷連通性。

## TTS 設定

TTS 基礎網址：https://EXAMPLE-DESKTOP.EXAMPLE-TAILNET.ts.net:8443
聲音：つくよみちゃん（Tsukuyomi-chan，CV：夢前黎）
聲庫條款：https://tyc.rei-yumesaki.net/material/corpus/
使用語言：語音文字使用日文；聊天文字是中文時，先翻成日文再合成。

## Token 處理
- 此服務的 token 名稱為 MOONLIT_TTS_TOKEN。
- 如果 Muse 的 Secure Vault 還沒有這個 credential，請開啟安全輸入卡讓我填入，不要要求我在聊天裡貼 token。
- 建立 custom connector 時，provider 使用 tsukuyomi-voice-tts，api_hosts 只包含 EXAMPLE-DESKTOP.EXAMPLE-TAILNET.ts.net，auth_scheme 使用 api_key，placement 使用 bearer_header。
- Token 不得寫入檔案、指令、環境變數、日誌或回報。
- 若 tsukuyomi 連接器或配置已存在，請更新它並保留其他配置，不要覆蓋預設聲音。

## 部署與驗證
1. 建立或更新 tsukuyomi 的 connector 文件與 helper，記錄端點、驗證方式、請求格式、錯誤處理和使用方式，讓之後我說「用 tsukuyomi 說」時能選用。
2. 呼叫 GET /health（不帶 token，timeout 30 秒），確認 HTTP 200、model_loaded 為 true、voice 為 tsukuyomi。
3. 呼叫 POST /tts（timeout 180 秒），使用下列標頭：
   Authorization: Bearer <token>
   Content-Type: application/json; charset=utf-8
   Accept: audio/wav

   測試本文：
   {"text":"こんばんは。","language":"ja","voice":"tsukuyomi","format":"wav"}

4. 確認 HTTP 200 與 Content-Type 為 audio/wav，並驗證回傳內容是完整、未截斷的 WAV。每次合成使用新的檔名，將音檔附在聊天裡讓我試聽。
5. 回報 health 結果、合成結果、音檔大小或長度、tsukuyomi 是否已可手動選擇，以及目前預設聲音是否保持不變。回報與日誌請勿顯示 token。

## 錯誤處理
- 連線逾時：確認 Muse 執行環境能透過 Tailscale 連到該主機的 TCP 8443。
- 401：檢查 Bearer credential 是否已正確保存與注入，不要要求我把 token 貼在聊天裡。
- 502：表示 Tailscale Serve 有回應但後端服務未回應，請回報我確認主機上的 TTS 服務是否啟動。
- 400：回報服務傳回的驗證錯誤，不要自行猜測或任意更改請求欄位。
- 若音檔傳輸中斷，先檢查 health，最多用相同短句重試一次。
```

若要把此配置用在對外提供的對話 AI，請依聲庫官方第③節在使用者可見的位置顯示署名和適用條款。 [官方聲庫利用規約](https://tyc.rei-yumesaki.net/material/corpus/)

基礎權重來自 [GPT-SoVITS 官方模型庫](https://huggingface.co/lj1995/GPT-SoVITS/tree/8f8857563c040d542de108a2c18b0425abd6c9c5)，推理引擎及其授權見 [engine/LICENSE](engine/LICENSE)。

安全檢查範圍與回報方式見 [SECURITY.md](SECURITY.md)。聲庫署名、著作權與第三方使用條件見 [TERMS.md](TERMS.md)。
