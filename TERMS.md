# Muse TTS Setup｜Tsukuyomi 範例使用條款

本專案的 Tsukuyomi 範例使用免費素材角色 **つくよみちゃん（Tsukuyomi-chan，CV：夢前黎 / Rei Yumesaki）** 的公開聲庫 **つくよみちゃんコーパス Vol.1**（© Rei Yumesaki）。本專案為非官方工具。 [聲庫來源與官方利用規約](https://tyc.rei-yumesaki.net/material/corpus/)

## 合成語音的使用

依官方規約，本工具的合成音聲不得用來：

- 批判或攻擊他人，定義依角色授權。
- 呼籲支持或反對特定政治立場、宗教或思想。
- 未做好適齡分區或相應內容提示就公開刺激性較強的內容。
- 以允許他人二次利用的形式公開，例如將合成聲音當成素材包散布或出售，或用生成音聲製作其他人可使用的語音合成工具。

依官方條款，合成語音可以用於供觀賞的作品。發表作品時建議標示「Muse TTS Setup／つくよみちゃん（CV：夢前黎）」。其他角色素材另依其授權。 [官方規約第②、③節及角色授權](https://tyc.rei-yumesaki.net/material/corpus/)

改作或轉發本軟體時，須保留聲明與對應限制，並要求下游使用者依聲庫官方規約處理衍生部分。請提供官方下載頁給其他使用者。上傳原始 ZIP、拆出的參考 WAV 或把輸出當成供他人重用的素材，須依官方規約取得許可。若計畫公開提供 API、對話 AI 或其他衍生服務，請先核對官方第③節適用的展示方式、文字範本及需事前聯絡的情形。 [官方規約及範本](https://tyc.rei-yumesaki.net/material/corpus/)

## 署名、著作權與對外使用

Tsukuyomi 範例以 **つくよみちゃんコーパス Vol.1（CV：夢前黎／Rei Yumesaki）** 的錄音作為 GPT-SoVITS 參考音。著作權標示為 **つくよみちゃん © Rei Yumesaki**。建議從官方頁面取得聲庫，並依該頁規約處理錄音與台本。推理引擎的 MIT 授權與聲庫條款分開適用。 [聲庫官方下載與規約](https://tyc.rei-yumesaki.net/material/corpus/) · [推理引擎授權](engine/LICENSE)

| 使用情境 | 如何處理 |
| --- | --- |
| 自己部署、自己使用 | 依官方規約使用本機合成。可使用私人 tailnet 接入自己的 Muse |
| 將 API、語音工具或 Muse 配置供第三方使用 | 依官方第③節，讓使用者在介面上看得到聲庫來源、署名及限制。即使 API 經由私人 tailnet 提供，只要讓第三方使用，也需核對第③節 |
| 公開聲庫或合成音檔 | 原始聲庫與擷取素材原則上不得再散布。合成音檔可依條款放入供觀賞的作品。以語音素材供他人再次利用，原則上須先取得個別許可 |

本專案在 README 提供範例來源。以 `-VoiceId tsukuyomi` 啟動的範例也可從 API 的 `/terms` 查到來源。若由第三方操作 Muse，請在他們會看到的介面顯示適用的官方模板。對外收費時，也要在付款前可見的地方標示。官方有免事前聯絡的條件。若涉及官方列出的「要相談案件」，請先取得回覆。 [第③節與公開條件](https://tyc.rei-yumesaki.net/material/corpus/)

- [會話 AI 官方模板（允許公開擷取內容）](https://tyc.rei-yumesaki.net/wp-content/uploads/tsukuyomi-chan_credit_template4.html)
- [會話 AI 官方模板（不允許公開擷取內容）](https://tyc.rei-yumesaki.net/wp-content/uploads/tsukuyomi-chan_credit_template5.html)
- [角色授權](https://tyc.rei-yumesaki.net/about/terms/)

若使用其他角色的外觀作為會話 AI 化身，且允許使用者公開擷取內容，請按官方規定在會話畫面持續顯示署名。獨立的角色圖像、3D 模型等素材各有自己的授權。
