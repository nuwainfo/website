# 官網基底與來源查核

日常建置直接取用目前版本的基底。不需要匯入 HTTrack、執行舊網站的程式或重新擷取網頁。文章、封面與一般內容修改請依[文章發布指南](content-authoring.md)操作。

| 檔案 | 用途 |
| --- | --- |
| `.snapshot/html-*.part` | 已整理的 TopTen HTML 頁面，不含本次新文章、語系補頁、導覽、RSS 或正式索引輸出。 |
| `.snapshot/assets-*.part`、`.assets/part-*` | 現有的擷取資源與私人授權版型，沿用原有 Git 檔案。 |
| `baseline-assets/`、`vendor/roboto/` | 已整理的既有腳本及 CSS、保留字型與授權說明。 |
| `data/legacy-routes.json` | 舊網址別名、擷取分頁路徑與連結對照；本次分頁由文章目錄重新建立。 |
| `data/markdown-baseline.json` | 比對既有 Markdown 有無修訂；一般編輯不需刷新此檔。 |

分割頁面包與資源包的順序和 SHA-256 在 `.snapshot/manifest.json`。網站輸出只含公開頁面與所需資源，並不包含原始壓縮包、路由來源資料或授權版型原始包。私人來源的存取和原授權條件仍適用。

## 重現階段 1.2 的基底

原始擷取、歷史匯入紀錄及整理程式仍可由 [階段 1.1 的版本](https://github.com/nuwainfo/website/tree/c65fe0f6cda9833d20057fda1fd921e0348fcd8b) 追溯，無須保留第二條建置路徑。這是重現本次遷移的命令，不是日常發文或更新基底的操作。

1. 使用上述版本準備獨立 checkout，並依[本機設定](../README.md#first-time-setup)安裝該版本的依賴。此次凍結使用 Python 3.12.16、Beautiful Soup 4.15.0 與 lxml 6.2.1。
2. 準備另一份目前版本的 checkout，再**從階段 1.1 checkout 根目錄**執行：
   ```bash
   PYTHONPATH=. python /path/to/current/tools/freeze_corporate_baseline.py /path/to/current
   ```
3. 比對新包的 SHA-256、`baseline-assets/` 和 `data/legacy-routes.json`，並依[測試指南](../TESTING.md)驗證乾淨建置、讀者路由與發布流程。不得直接放回未整理的擷取資料。需變更頁面殼或歷史路由時，將變更及輸出比較一起審查。

過去的 HTTrack 匯入與 Markdown 重種操作僅對應舊版基底；請勿在目前的發布流程重新執行。
