# 部署與還原

Cloudflare Pages 依 GitHub 的網站版本建置官網，並保留部署紀錄。`main` 是正式分支：合併後自動執行正式建置並更新官網。其他分支產生預覽部署。網站輸出目錄為 `site/`；正式分支使用 `python build.py --production`，預覽使用 `python build.py`。基底與授權資源隨 Git checkout 提供，不需要從舊官網匯入資料或依賴上次的建置產物。

```mermaid
flowchart LR
    A["PR 審查通過"] --> B["合併 main"]
    B --> C["正式部署"]
    C --> D["確認官網"]
    D -->|"發現重大問題"| E["還原已知良好版本"]
```

一般文章發布與檢查步驟以[文章發布指南](content-authoring.md)為準。部署負責人確認 GitHub Actions 的 `Private CMS release gate` 和 Cloudflare Pages 部署均成功，且部署版本對應審查後合併的版本。檢查正式網域、受影響頁面、圖片與互動功能；正式文章也要確認列表和 RSS。

## 還原

在 Cloudflare Pages 的部署紀錄中選擇先前已驗證的正式版本進行還原，記錄故障版本、還原版本及時間。還原後確認正式網域及受影響功能，並在修正問題後透過 PR 重新發布。

若事件涉及網域、DNS、舊伺服器或獨立服務，先辨識實際依賴與影響範圍並準備還原方式；參照[舊系統與服務依賴](legacy-system-audit.md)。一般文章發布只更新網站內容及部署，不需要修改 DNS。
