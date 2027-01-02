# 官網架構與維護

女媧資訊官網提供公司資訊、服務說明和文章。專案把文章與網站資源建置成靜態網站：瀏覽器收到的是已準備好的網頁、樣式、程式與圖片。日常內容透過 GitHub 審查及發布，完整步驟見[文章發布指南](content-authoring.md)。

```mermaid
flowchart TD
    A["Markdown 內容與圖片"] --> D["官網建置程式"]
    B["Jinja2 範本、歷史內容與資源"] --> D
    C["Nuwa CMS 發布套件"] --> D
    D --> E["site/ 網站檔案"]
    E --> F["Cloudflare Pages"]
    F --> G["正式網站與預覽"]
```

| 名稱 | 用途 |
| --- | --- |
| Markdown | 以純文字編輯文章與文章資訊的格式。 |
| Nuwa CMS | 共用 Python 套件，檢查文章資訊、管理發布狀態及產生 RSS 訂閱內容。 |
| TopTen | 官網使用的授權網站版型，提供頁面結構與視覺樣式。 |
| 官網範本 | 共用的 TopTen 頁首、頁尾、版型及 Blog 元件，搭配文章、歷史內容及路由資料直接產生官網。原版型授權和既有公開行為不變。 |
| Cloudflare Pages | 建置並提供預覽及正式網站，保留部署版本供還原。 |
| GitHub Actions | 執行自動建置與測試，並彙整發布檢查結果。 |
| Company Notes | 與官網共用 Nuwa CMS 的獨立網站，維護自己的內容及版型。 |

## 程式與資料

| 位置 | 用途 |
| --- | --- |
| `content/` | 文章、可編輯頁面及新文章圖片。內容路徑見[文章發布指南](content-authoring.md)。 |
| `templates/corporate/` | 正式官網共用頁首、頁尾、文件版型，以及文章、列表、卡片、分頁、搜尋與相容轉址範本。 |
| `content/corporate/` | 既有內容片段、歷史文章目錄與列表、以及相容頁面路由記錄；不含組裝好的 HTML 文件。 |
| `static/`、`baseline-assets/`、`vendor/roboto/` | 已公開網站和編輯預覽所需的靜態樣式、腳本、圖片及字型；建置直接複製，正式版再套用補充資源與樣式。 |
| `resources/legacy-media/` | 歷史文章所需媒體；完整來源說明見[範本、資料與資源維護](source-import.md)。 |
| `build.py`、`CorporateRenderer.py`、`CorporatePages.py` | 單一建置入口、官網渲染器及共用頁面元件。 |
| `BlogCatalog.py`、`BlogDiscovery.py`、`BlogSidebar.py`、`BlogSearch.py` | 整合文章並建立列表、分類、標籤、導覽及搜尋。 |
| `data/legacy-routes.json`、`LegacyRoutes.py`、`PublicPolicy.py`、`hosting/` | 既有網址和分頁對照；每次建置再依目前文章及公開政策產生轉址及執行設定。 |
| `ProductionMetadata.py`、`SitePublishing.py` | 產生正式站索引資訊、網站地圖與 RSS。 |
| `site/` | 每次建置產生的網站檔案。 |

`python build.py` 產生預覽網站；`python build.py --production` 產生正式網站所需的網址與索引設定。發布與還原見[部署與還原](cutover-checklist.md)，測試見[測試指南](../TESTING.md)。

## 建置邊界

- **同一個正式入口**：`python build.py` 與 `python build.py --production` 使用同一個網站產生流程；只有索引和部署設定不同。供編輯測試的 `--mode editorial` 保留獨立內容及版型，透過同一入口建置，不是正式網站的替代路線。
- **範本與內容**：共用頁首、頁尾和外殼從範本產生。歷史文章正文、舊路由及仍能開啟的舊分頁保留既有內容資料；新文章、列表與搜尋不從已產出的舊頁擷取版型。
- **共用頁尾**：官方網站有頁尾的各語系公司頁、文章、分類、標籤、列表及搜尋都由 `templates/corporate/footer.html` 和 `content/corporate/site-brand.json` 產生。版權年份按建置當時的台北時間自動產生，部落格側欄的 LINE 聯絡方式也取用同一份品牌設定。服務與應用的頁尾連結指向同語系首頁區段；編輯預覽、轉址和獨立錯誤頁不套用這個頁尾。
- **靜態資源**：網站必要資源按原網址隨版本保存於 `static/`，建置直接複製，不再還原版型資源包。正式版仍疊加 `baseline-assets/` 及既有字型，編輯預覽維持自己的資源行為。
- **當次發布**：以目前的文章及 Markdown 修改、圖片和分類資料建立網站。語系導覽、側欄、分頁、搜尋、RSS、索引和路由政策仍按本次資料更新。HTML 處理只負責當次發布與相容輸出，不再還原或清理整站 HTML 壓縮檔。
- **範圍**：本次不翻修 TopTen，也不保證改善任何既有畫面或互動問題。現有版型的可見差異需另案處理。

## 自動語系與手動切換

- 不含語系的首頁 `/` 由 Cloudflare Pages Worker 以 302 轉址：先採用語言選單儲存的第一方偏好，再依瀏覽器 `Accept-Language` 權重選擇支援語系。繁體中文（含台灣、香港）、簡體中文（含中國大陸、新加坡）和英語各自對應原有語系網址；其他瀏覽器語言使用英文，沒有語言偏好時維持預設繁體中文。
- 語言選單沿用原有頁面及查詢、錨點保留規則，並在同一網站記住手動選擇一年。明確的 `/zh-hant/`、`/en/`、`/zh-hans/` 網址及既有 301 舊網址不受自動語系影響；不猜測不存在的文章或將資源轉址。無語系的歷史入口（如 `/about_us`、`/blog/`）依 `data/public-route-policy.json` 永久轉址到預設語系的對應頁面，保留查詢參數。
- 首頁的個別語系轉址不快取（`Vary: Accept-Language, Cookie`）；各語系本身的 canonical、hreflang、sitemap 和預覽索引規則不變。

## 長期維護規則

- 保持已發布文章的網址及日期；保留既有公開網址的路由與轉址。文章語言及發布規則以[文章發布指南](content-authoring.md)為準。
- 保留既有頁面版型和獲授權資源；內容調整經審查後發布。只保留既有網站需要的已發布資源及授權聲明，不把完整版型原始壓縮檔放進網站專案或輸出。
- 網站樣式、圖片與腳本須能從各層網址載入；不存在的資源回傳 404。
- 文章列表、分類、標籤、搜尋及 RSS 使用同一份文章資料。發文、修改和下架後都要核對讀者能看到的結果。
- 公司網站、商店、郵件與其他服務的依賴各自管理；更動基礎設施前，依[舊系統與服務依賴](legacy-system-audit.md)確認影響範圍。

## 企業 AI 服務頁

- 六個公開頁面由 `content/corporate/services.json` 管理內容；`content/corporate/company/` 提供公司頁外殼與公開路由，`templates/corporate/services/` 使用既有 TopTen 元件。服務下拉選單、服務頁連結和首頁服務入口讀取同一份路由資料。獨立的 `--mode editorial` 預覽仍使用原來的 Markdown 來源。
- 保留 `/service/` 為服務總覽。五個舊行銷服務網址及 `seo-analysis/` 依 `data/public-route-policy.json` 301 到同語系的新服務頁。
- 首頁、關於我們、服務總覽與五個服務內頁的三個語言版本共用 Jinja 模板。繁體提供原稿，英文及簡體載入 `content/<locale>/corporate/phrases.json` 的審閱譯文。正式版每個企業頁以自身網址為 canonical，列出對應 hreflang 並納入 sitemap；預覽仍全部不索引。未翻譯的歷史文章保留原有網址與 fallback canonical／noindex，語言切換前往目標語言文章列表，已有譯本的文章則連到同一篇譯文。
- 導入案例在頁首標示為示意，四項驗收欄位描述資料蒐集方法，不填入客戶成果；助理和團隊頁使用定性能力與責任分工，而非百分比。
