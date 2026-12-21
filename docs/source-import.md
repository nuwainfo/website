# 官網範本、資料與資源維護

日常發布不需下載、還原或清理外部網站快照。新的文章、封面與既有內容修改請依[文章發布指南](content-authoring.md)。

| 位置 | 用途 |
| --- | --- |
| `templates/corporate/page.html`、`header.html`、`footer.html` | 共用文件版型、頁首與頁尾。既有頁型的少量顯示差異以同一範本的條件維持，例如 Blog 頁首選單內容。 |
| `templates/corporate/` Blog、轉址元件 | 文章、卡片、列表、鄰文連結、分頁、搜尋和舊網址相容頁面。 |
| `content/corporate/homepage.json`、`templates/corporate/homepage*.html` | 官網首頁文字、輪播與合作方式；沿用 TopTen 插畫，與舊服務頁分開維護。 |
| `content/corporate/` | 分批的 JSON Lines 路由、歷史正文及片段、既有分類及標籤對照。歷史正文不是從 Markdown 重新推算；保留與現行網站相同的富文字、媒體、日期和旁欄。 |
| `resources/legacy-media/`、`.assets/` | 資源分割包及授權版型（保留既有 Git 內容）。媒體包有獨立驗證資訊，不含 HTML 頁面壓縮檔。 |
| `baseline-assets/`、`vendor/roboto/` | 既有 CSS／JS 修補後檔案、字型及原有授權。 |
| `data/legacy-routes.json`、`data/public-route-policy.json` | 舊網址、既有分頁與公開政策來源。 |
| `data/markdown-baseline.json` | 辨識既有歷史文章和企業 Markdown 有無修訂；一般發文不必更新。 |

共用頁首或頁尾變更時，不要批次改寫各頁內容資料。先確認原 TopTen 版型與期望行為，再修改對應的共用範本並檢查代表性頁型。舊分頁記錄與 HTML 片段是仍可開啟的相容內容，不是新的頁型來源；新增文章及列表依目前的目錄與範本直接產生。

## 來源與回查

階段 1.2 的已驗證來源保留在 [Git 歷史](https://github.com/nuwainfo/website/tree/cbfae6889e103e4d69f861a9f3c66dce171f8d4e)。原始擷取與授權資料仍受私人 repository 存取及原授權限制；正式輸出不包含來源包、分割檔、JSON Lines 原始內容或授權版型原始包。

依 [測試指南](../TESTING.md) 從乾淨 checkout 建置。比對歷史來源與候選輸出時，分開驗證預覽、正式模式及重導向；部署流程見[部署與還原](cutover-checklist.md)。
