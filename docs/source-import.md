# 既有網站來源資料維護

官網建置使用 HTTrack 擷取的既有頁面與資源。HTTrack 是將網站頁面及其資源保存為檔案的工具；專案以分割壓縮檔保存核准的擷取資料。網站整體組成見[網站架構](migration.md)。一般文章發布使用[文章發布指南](content-authoring.md)。

需要更新擷取資料時：

1. 保留核准的 HTTrack 壓縮檔、擷取日期、SHA-256 雜湊與 `hts-cache/new.txt` 網址／狀態紀錄。SHA-256 是用來確認檔案內容一致的摘要。
2. 完成[本機環境設定](../README.md#first-time-setup)，執行：

   ```bash
   python tools/import_httrack.py /absolute/path/to/HTTrack.zip
   python build.py
   python -m tests.AcceptanceSuites
   python -m tests.AcceptanceSuites --maintenance
   ```

3. 審查產生的 `.snapshot/` 檔案、公開網址及頁面資源，確認變更符合預期；以 PR 審查並依[部署與還原](cutover-checklist.md)發布。

匯入工具讀取 `HTTrack/Nuwa Homepage/www.nuwainfo.com/`，產生 HTML、資源分割檔與驗證資訊。`tools/seed_markdown.py` 用於刻意重新產生既有頁面來源及其基準；一般編輯保留現有基準資料。擷取檔和授權資源保留在私人 repository。
