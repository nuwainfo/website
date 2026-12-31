# 文章發布指南

## 從文章到官網

女媧官網使用 Markdown 文章檔與圖片產生網頁。網站會依文章資料建立文章頁、文章列表、分類與標籤頁，以及 RSS 訂閱。RSS 是提供讀者和訂閱工具取得最新文章的資料格式。

```mermaid
flowchart TD
    A["準備文章與封面"] --> B["建立文章檔和圖片"]
    B --> C["提交 PR"]
    C --> D["檢查預覽和測試"]
    D --> E["合併至 main"]
    E --> F["正式站自動部署"]
    F --> G["確認文章與 RSS"]
```

GitHub repository 是保存官網原始檔的專案；分支是隔離一組修改的工作空間。Pull Request（PR）是提交變更供審查的請求。`main` 是正式站使用的主要分支。GitHub Actions 自動執行建置與測試；Cloudflare Pages 根據分支建立預覽，並在 `main` 更新後部署正式站。完整網站組成見[網站架構](migration.md)。

| 環境 | 觸發時機 | 網址 | 搜尋索引 |
| --- | --- | --- | --- |
| PR 預覽站 | 推送至非 `main` 分支或更新 PR | `https://<hash>.website-1w3.pages.dev`（或分支固定預覽網址） | `noindex`（不收錄，但**無須登入**） |
| 正式站 | PR 合併至 `main` | `https://www.nuwainfo.com` | 依[發布狀態](#發布狀態)收錄 |

**預覽網址供審查使用，知道網址的人可能開啟；搜尋引擎不索引不代表需要登入。** 只把已獲准供預覽的人員與外部訪客看到的內容放進預覽。合併至 `main` 會自動部署正式站，請在合併前完成內容核准。

## 發布前準備

準備已核准的標題、正文、摘要、作者、分類、標籤，以及有使用權的封面圖片。發布者需要在公開的 `nuwainfo/website` repository 建立分支與 PR 的權限；合併者需要合併權限，並能查看 PR 的測試結果和 Pages 預覽。權限由專案管理員開通。

以下以繁體中文文章為例。英文使用 `content/en/blog/posts/`，簡體中文使用 `content/zh-hans/blog/posts/`；各語言的譯文各有一個檔案，共用相同的 `slug`。沒有譯文時，語言切換會前往該語言的文章列表。

## 官網企業頁的語言版本

首頁、關於我們和六個服務頁共用相同的版型、圖像、網址規則與品牌聯絡資訊。繁體是內容原稿：首頁與服務頁在 `content/corporate/homepage.json`、`content/corporate/services.json`，關於我們在 `content/zh-hant/pages/about.md`，共用品牌資訊在 `content/corporate/site-brand.json`。

修改企業頁的原稿或版型文案時，同一個 PR 也要更新 `content/en/corporate/phrases.json` 和 `content/zh-hans/corporate/phrases.json`。鍵是完整原文，值是經審閱的譯文。更動原文時請移除失效的鍵，補上兩份新版譯文；建置會回報缺少的中文文字。請不要另抄一份 HTML，或改掉網址、產品名稱、台灣地址、幣別、價格與適用條件。英文按讀者習慣重新表達，簡體採用當地用語（例如文件、信息、系统集成、运维），不要只轉換字形。

合併前以桌機和手機檢查兩種語言的企業頁、語言切換、搜尋結果摘要和聯絡連結，並由內容負責人確認。這份譯文表不適用於歷史文章；文章譯本依下方的文章流程個別發布。

企業頁及共用導覽的諮詢入口使用同一份 `contact-dialog.html`，由頁尾集中載入，聯絡資料取自 `site-brand.json`。諮詢連結使用當頁的 `#contact` 作為停用 JavaScript 時的備援；支援原生 dialog 的瀏覽器會在當頁彈出聯絡視窗，不切換網址或跳頁。實際驗收包含手機及桌機、內頁及首頁、關閉與復原焦點、電子郵件／電話／LINE 連結，以及未變更的共用頁尾下載入口。

## 1. 建立文章與封面

1. 從最新的 `main` 建立分支，例如 `content/my-article`。
2. 把封面圖片加入 `content/assets/my-article.webp`；這個路徑會與文章一同提交到 GitHub。
   - **建議規格**：橫向 **16:9 比例（建議 `800×450` px）**，優先使用 **WebP**（也可使用 JPG 或 PNG），檔案大小盡量壓縮至網頁友善範圍（數十至數百 KB 內），並確認圖片授權。
3. 建立 `content/zh-hant/blog/posts/2026-12-19-my-article.md`，以[文章範本](new-article.example.md)填入資料和正文。檔名中的日期有助於辨識；文章網址由 `slug` 決定。
4. 將 `featured_image` 設為 `/assets/my-article.webp`，並以 `featured_image_alt` 簡述圖片，供無法看見圖片的讀者理解。
5. 以空白行分隔段落，並檢查標題、連結和圖片。圖片的 repository 路徑與網址的對應方式是：

   | GitHub 中的檔案 | 文章中的網址 |
   | --- | --- |
   | `content/assets/my-article.webp` | `/assets/my-article.webp` |

使用 GitHub 網頁時，**請先切換到該次發文的分支**（不要在 Pull Request 頁面尋找上傳按鈕；在分支的 Code 頁面進入目標資料夾即可）：在 `content/assets/` 選擇 **Add file → Upload files** 上傳封面，在 `content/zh-hant/blog/posts/` 選擇 **Add file → Create new file** 建立文章，兩者都選擇 **Commit directly to the `<你的分支>` branch**。只要提交進同一分支，變更就會自動同步出現在對應的 PR 中。提交後可在分支的檔案列表確認圖片和 Markdown 檔都存在。

Markdown 檔案開頭由 `---` 包住的資料稱為 frontmatter（文章資訊區塊），後面是文章正文。以下欄位的完整格式見[文章範本](new-article.example.md)。

| 欄位 | 填寫方式 |
| --- | --- |
| `title`、`description` | 標題與簡短摘要；請填有意義的文字。 |
| `slug` | 唯一的小寫英文字母、數字及連字號，例如 `my-article`。正式網址為 `/zh-hant/blog/my-article/`。發表後保持不變。 |
| `date` | 發表日期，格式 `YYYY-MM-DD`；發表後修訂文章保留原日期。 |
| `author` | 作者名稱。 |
| `categories`、`tags` | 分類和標籤清單，盡量沿用既有名稱。 |
| `featured_image`、`featured_image_alt` | 封面網址及圖片文字說明。 |
| `status`、`draft` | 標準發布使用 `published` 和 `false`。文章會出現在列表與 RSS。 |

準備好的文章在 PR 預覽站會可見；合併前請確認內容適合公開預覽。草稿狀態與搜尋索引規則詳見[發布狀態](#發布狀態)。

## 2. 提交並檢查預覽

1. 在分支備妥文章檔與封面圖片後，建立指向 `main` 的 PR（建議盡量一次整理完再推送，避免短時間內多次零碎提交而造成 Cloudflare Pages 建置排隊）。GitHub 網頁或本機 Git 都可以使用；本機環境及命令見[專案首頁](../README.md#first-time-setup)。
2. 在 PR 的檢查結果等待 `Private CMS release gate` 成功（完整網站建置、瀏覽器驗收與共用 CMS 相容性測試，一般約需 **5–8 分鐘**）。
3. 同時查看 Cloudflare Pages 的預覽部署（時間受依賴安裝、排隊及部署影響，以該次紀錄為準）。在 PR 頁面有兩個位置可以找到預覽網址：
   - **PR 的 Conversation 留言區**：往下捲動找到 `cloudflare-workers-and-pages[bot]` 的自動留言（標題為 *Deploying website with Cloudflare Pages*）；建置中會顯示 `Build in progress...`，完成後會更新出 **Preview URL** 與 **Branch Preview URL**。
   - **PR 底部的 Checks 清單**：找到 **Cloudflare Pages** 項目，出現綠勾後點右側 **Details**（或 **View deployment**）。
4. 在預覽站的 Blog 列表打開文章（例如 `<預覽網址>/zh-hant/blog/my-article/`）。以桌機和手機寬度核對標題、作者、日期、分類與標籤的排列，確認封面已載入、替代文字正確、段落有間距、正文及連結可讀可用。確認列表與 RSS 包含這篇文章，並核對文章網址。
5. 請內容負責人核准 PR。測試失敗時，查看 PR 中失敗項目的紀錄；修正後等待新一輪檢查和預覽完成。

## 3. 正式發布及確認

1. 合併已核准、檢查通過的 PR 至 `main`。Cloudflare Pages 會自動以 `main` 重新建置正式網站（依賴安裝、排隊和部署都需要時間；以此次 Pages 紀錄為準）。在 Cloudflare Pages 部署紀錄確認此次部署成功且對應合併後的 commit 版本。
2. 開啟 `https://www.nuwainfo.com/zh-hant/blog/my-article/`，再次檢查正文、封面、資訊欄及桌機／手機版面。若部署已顯示成功但瀏覽器仍看到舊畫面，請用無痕視窗或強制重新整理（`Ctrl+Shift+R`／`Cmd+Shift+R`）排除快取。
3. 確認[文章列表](https://www.nuwainfo.com/zh-hant/blog/)和 [RSS](https://www.nuwainfo.com/zh-hant/feed.xml) 出現新文章。文章語言不同時，使用對應語言路徑。

## 修改與下架

修改已發布文章時，沿用同一檔案、`slug` 和日期，走相同 PR、預覽、核准及部署流程。要下架新文章，將該檔的 `draft` 設為 `true`，合併部署後確認文章網址回傳 404，文章已從列表與 RSS 消失。既有歷史文章保留原始網址；其維護方式見[網站架構](migration.md)。

## 發布狀態

| `status` | `draft` | 結果 |
| --- | --- | --- |
| `review` | `true` | 草稿不產生文章頁，也不進 RSS。 |
| `review` | `false` | 可見的審查文章；不進 RSS 和正式站搜尋索引。 |
| `published` | `false` | 文章可見，並進入 RSS 和正式站索引。 |

版本和文章內容仍存在於有權存取的 repository；部署的可見頁面可透過網址開啟。內容保密應使用公司核准的私密工作空間。

### 聯絡表單

訪客可從任一頁開啟聯絡視窗並展開「填寫聯絡表單」，也可從頁尾直接進入表單。欄位、三語文案與版型由官網維護，驗證及寄信由 [Nuwa CMS 聯絡表單模組](https://github.com/nuwainfo/nuwa-cms#website-contact-form) 共用。寄件採用站點授權的 SMTP 帳號，回覆地址為訪客填寫的電子郵件。收信名稱、台北時區與內容標籤由 `data/contact-mail.json` 維護，信件會標記來源網站、提交頁面及提交時間。正式站與預覽各有自己的執行環境設定；未配置的環境仍提供電子郵件、電話及 LINE 聯絡方式。
