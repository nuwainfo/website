# 官網架構與維護

女媧資訊官網提供公司資訊、服務說明和文章。專案把文章與網站資源建置成靜態網站：瀏覽器收到的是已準備好的網頁、樣式、程式與圖片。日常內容透過 GitHub 審查及發布，完整步驟見[文章發布指南](content-authoring.md)。

```mermaid
flowchart TD
    A["Markdown 內容與圖片"] --> D["官網建置程式"]
    B["既有頁面與網站資源"] --> D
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
| 官網基底 | 已整理的既有 TopTen 頁面殼、資源與歷史路由。透過私人 Git repository 隨版本保存；建置不再重新清理最初的 HTTrack 擷取。 |
| Cloudflare Pages | 建置並提供預覽及正式網站，保留部署版本供還原。 |
| GitHub Actions | 執行自動建置與測試，並彙整發布檢查結果。 |
| Company Notes | 與官網共用 Nuwa CMS 的獨立網站，維護自己的內容及版型。 |

## 程式與資料

| 位置 | 用途 |
| --- | --- |
| `content/` | 文章、可編輯頁面及新文章圖片。內容路徑見[文章發布指南](content-authoring.md)。 |
| `.snapshot/`、`.assets/`、`baseline-assets/`、`vendor/roboto/` | 版本化基底、授權資源、已整理的既有資源與字型。來源與順序見[基底與來源查核](source-import.md)。 |
| `build.py`、`build_snapshot.py`、`CorporateBaseline.py` | 建置入口、官網頁面產生與基底還原。 |
| `markdown_overlay.py` | 把可編輯內容放入既有版型並產生新文章頁。 |
| `BlogCatalog.py`、`BlogDiscovery.py`、`BlogSidebar.py`、`BlogSearch.py` | 整合文章並建立列表、分類、標籤、導覽及搜尋。 |
| `data/legacy-routes.json`、`LegacyRoutes.py`、`PublicPolicy.py`、`hosting/` | 基底記錄舊網址；每次建置再依目前文章、分頁與公開政策產生轉址及執行設定。 |
| `ProductionMetadata.py`、`SitePublishing.py` | 產生正式站索引資訊、網站地圖與 RSS。 |
| `site/` | 每次建置產生的網站檔案。 |

`python build.py` 產生預覽網站；`python build.py --production` 產生正式網站所需的網址與索引設定。發布與還原見[部署與還原](cutover-checklist.md)，測試見[測試指南](../TESTING.md)。

## 建置邊界

- **還原基底**：直接解開已整理的頁面及資源，載入既有網址、別名和擷取分頁對照。補入當前的文章樣式並依其內容產生快取版本。
- **產生本次網站**：套用已修改的既有 Markdown 和本次可發布的文章、圖片；只對新建或變更的頁面套用讀者介面整理。語系補頁、導覽、文章目錄、分頁、搜尋、RSS、索引與部署設定仍依目前內容重新計算。
- **階段 2 的切入點**：先把文章頁和文章卡片的 DOM 範本從歷史頁面選取流程中拆出，保留相同文章目錄、路由與驗收。正式網站仍用現行建置；獨立 editorial 建置不是正式站的備援流程。

## 長期維護規則

- 保持已發布文章的網址及日期；保留既有公開網址的路由與轉址。文章語言及發布規則以[文章發布指南](content-authoring.md)為準。
- 保留既有頁面版型和獲授權資源；內容調整經審查後發布。基底及授權套件存放在私人 repository；不把版型原始壓縮檔放進網站輸出。
- 網站樣式、圖片與腳本須能從各層網址載入；不存在的資源回傳 404。
- 文章列表、分類、標籤、搜尋及 RSS 使用同一份文章資料。發文、修改和下架後都要核對讀者能看到的結果。
- 公司網站、商店、郵件與其他服務的依賴各自管理；更動基礎設施前，依[舊系統與服務依賴](legacy-system-audit.md)確認影響範圍。
