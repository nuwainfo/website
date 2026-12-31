# 官網測試指南

測試的目的，是確認讀者可以瀏覽官網，編輯者可以發布、修改及下架文章，且建置失敗時保留上次成功的網站。程式與測試遵循共用的 [CODE_PRINCIPLES.md](https://github.com/company-notes/agent-address/blob/main/CODE_PRINCIPLES.md) 和[測試原則](https://github.com/company-notes/agent-address/blob/main/docs/TestingPrinciples.md)。本機安裝及標準命令見[專案首頁](README.md#first-time-setup)。

```mermaid
flowchart LR
    A["完整官網建置"] --> C["發布情境驗收"]
    B["共用 CMS 相容性"] --> C
    C --> D["正式站驗證"]
```

## 標準驗收

每次變更執行 `Private CMS release gate`：GitHub Actions 會驗證指定版本的 Nuwa CMS、Company Notes、官網及另一套編輯介面。官網的完整建置涵蓋資源、讀者導覽、索引設定與公開路由。瀏覽器驗收透過實際網站建置程式，在暫存目錄使用測試文章，檢查發布、修訂、下架、搜尋、分頁、分類、RSS、語言切換及失敗復原。測試資料獨立於現有文章數量、標題與正文。

文章下架後，確認各語言的相關頁面、列表和 RSS 符合發布狀態。空文章列表仍能建置與發布新文章。公開網址依 `data/public-route-policy.json` 維持相容。變更範本、渲染器或歷史內容來源時，使用兩個乾淨 checkout 建置預覽與正式版本，在同一環境安裝相同版本的依賴，並以 `python tools/compare_website.py <原版 site 目錄> <新版 site 目錄>` 逐檔比對。比對應含正文、路由、圖片、搜尋、RSS 與索引資料。修正可見內容或行為應另案審查，不得混入架構移轉。清理靜態資源時，另外驗證編輯預覽的輸出與完整建置；如果刻意移除不再使用的檔案，須列出差異並確認實際頁面與其依賴仍能載入。

## 部署驗收

正式建置檢查標準網址、網站地圖、搜尋引擎規則、RSS、網站分析設定及預覽隔離。部署後檢查正式網域、HTTPS、讀者導覽、文章及可用的分頁；網站分析另檢查實際請求。PR 記錄候選版本、檢查網址、結果和限制。文章的詳細檢查項目以[文章發布指南](docs/content-authoring.md)為準。

修正缺陷時保留能重現問題的情境測試，以及修正前失敗、修正後通過的證據。邏輯測試通過後，依 CODE_PRINCIPLES.md Rule 20 檢查語意間距，並重新執行相關測試。一般測試維持既有 DNS 與代管設定。

## 聯絡表單驗收

`python -m unittest tests.ContactFormTest -v` 開啟真實瀏覽器，從服務內頁填寫三語表單、完成隔離的驗證情境與寄信流程，觀察收件資料與回覆地址；寄信失敗時確認內容保留、其他聯絡途徑仍可用。測試使用實際建置的 Worker 與 Nuwa CMS，外部 Turnstile 和 SMTP 服務使用隔離的測試邊界。正式啟用前另以獨立測試訊息驗證真實 Turnstile 與收件信箱，設定方式以 [Nuwa CMS 的共用表單文件](https://github.com/nuwainfo/nuwa-cms#website-contact-form) 為準。
