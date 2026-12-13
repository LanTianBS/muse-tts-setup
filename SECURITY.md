# 安全性

如發現漏洞，請私下向儲存庫維護者通報。提供受影響版本、操作條件與結果，移除 token、內部網址與私人音檔。有啟用 GitHub 私人通報時，可使用儲存庫的 **Security → Report a vulnerability**。

## 2026-12-13 審查紀錄

- 審查了 HTTP API、Windows 部署、依賴來源、模型與語料讀取、GitHub Actions，以及 vendored GPT-SoVITS 推理程式的靜態掃描結果。CPU 與 CUDA 環境各有 121 個 Python 套件版本，該次 OSV 掃描均無匹配公告。部署及 CI 使用 Windows CPython 3.12 的版本約束。 [OSV 查詢方式](https://google.github.io/osv.dev/post-v1-querybatch/)
- HTTP 先檢查 Bearer token，再讀取本文。本文限制為 16 KiB 與 5 秒，格式為 UTF-8 JSON。明確拒絕深層 JSON 解析錯誤、非法 Unicode、重複或缺失的授權標頭。API 僅綁定本機介面，一次處理一筆合成請求。
- 部署自檢關閉 HTTP 重新導向，並檢查 WAV 內容及長度。只讀取指定的本機 WAV 與逐字稿，並限制檔案和 WAV 長度。基礎權重來自固定上游版本並驗證 SHA-256。資產目錄與部署狀態應放在只有部署帳號可寫入的位置。
- Bandit 掃描約 2.35 萬行 Python，修補後無高嚴重度標記，仍有 22 筆中等及 172 筆低度提示。已檢查掃描指出的雜湊、YAML、Python 表達式及模型反序列化位置。實際部署使用驗證後的固定模型權重、限制權重反序列化，且關閉遠端模型程式碼。上游目錄仍包含未由 HTTP 服務使用的訓練及語言支援程式，當中有讀取舊版 pickle 快取的路徑。不要把不明字典快取或第三方權重放入部署目錄。
- 靜態分析及 OSV 無法證明不存在漏洞。這次範圍未包含 OS、GPU 驅動、原生套件的完整二進位審查、Tailscale ACL 或 Muse 本身。Tailscale Serve 的存取應限制至需要的裝置與帳號，並保留 Bearer 驗證。 [Tailscale Serve 文件](https://tailscale.com/docs/features/tailscale-serve)
