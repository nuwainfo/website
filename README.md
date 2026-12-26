# 女媧資訊官網

這個專案維護 [女媧資訊官網](https://www.nuwainfo.com/) 的公司資訊、服務頁面和文章。編輯者用 Markdown 撰寫內容，專案將內容、圖片和網站版型組合成網頁，再由 Cloudflare Pages 建置並發布。

```mermaid
flowchart LR
    A["文章與圖片"] --> B["網站建置"]
    B --> C["預覽與檢查"]
    C --> D["正式網站"]
```

Markdown 是用純文字寫文章的格式。GitHub 是保存內容與程式碼的地方；Pull Request（PR，變更審查）讓團隊檢查一組修改。Cloudflare Pages 是建置和提供網站的服務。正式網域為 `www.nuwainfo.com`。

| 我要做的事 | 從這裡開始 |
| --- | --- |
| 新增、修改或下架文章 | [文章發布指南](docs/content-authoring.md) |
| 了解網站組成和維護規則 | [網站架構](docs/migration.md) |
| 執行測試或修改程式 | [測試指南](TESTING.md) |
| 查看部署與還原方式 | [部署與還原](docs/cutover-checklist.md) |
| 了解官網基底與來源 | [範本、資料與資源維護](docs/source-import.md) |
| 評估舊系統退役 | [舊系統與服務依賴](docs/legacy-system-audit.md) |

## First-time setup

本機建置需要 Python 3.12 以上、支援 SHA-256 的 Git、Node.js 22 以上，以及執行瀏覽器驗收所需的 Chrome。取得原始碼後，安裝 [Nuwa CMS](https://github.com/nuwainfo/nuwa-cms) 等依賴即可建置；網站使用的靜態資源已隨專案版本保存，不需要解開版型資源包。Nuwa CMS 是共用的 Python 發布套件，負責讀取文章、檢查資料和產生訂閱內容。

在專案根目錄執行：

```bash
python -m pip install -r requirements.txt -r REQUIREMENTS_TEST.txt
python build.py
python -m tests.AcceptanceSuites
python -m http.server --directory site 8000
```

瀏覽 `http://localhost:8000/zh-hant/`。`site/` 是建置產生的網站；內容請在 `content/` 維護。預覽使用 `python build.py`；需要驗證正式環境的索引及網址設定時，使用 `python build.py --production`。完整測試規範見[測試指南](TESTING.md)。

## Cross-repository CMS compatibility gate

GitHub Actions 是 GitHub 上執行建置與測試的服務。每個 PR 執行網站、編輯介面、Nuwa CMS 和 Company Notes 的相容性檢查；`Private CMS release gate` 彙整結果。一般發文依[文章發布指南](docs/content-authoring.md)查看檢查結果；維護共用 CMS 時，先驗證指定版本，再更新使用該套件的專案依賴。
