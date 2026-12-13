# GPT-SoVITS 訓練資料範例

範例使用 examples/kokoro-reference.wav 和對應逐字稿。在專案根目錄執行 python training/prepare_example.py，可產生 training/example.list，包含 WAV 完整路徑、說話者、語言及逐字稿。

本專案啟動後的 GPU 環境可以使用 .venv\Scripts\python.exe training\prepare_example.py。CPU 環境使用 .venv-cpu\Scripts\python.exe training\prepare_example.py。

一筆錄音適合檢查訓練資料格式，實際微調還需更多同一說話者的錄音及逐字稿。本專案提供語音推理與 API 部署，訓練需另行使用完整的 GPT-SoVITS 訓練工具。 [GPT-SoVITS 官方標註格式](https://github.com/RVC-Boss/GPT-SoVITS#dataset-format)

範例錄音及逐字稿的來源、權利資訊見 [範例授權](../examples/ATTRIBUTION.md)。
