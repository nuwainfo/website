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

**預覽網址供審查使用，知道網址的人可能開啟；搜尋引擎不索引不代表需要登入。** 只把已獲准供預覽的人員與外部訪客看到的內容放進預覽。合併至 `main` 會自動部署正式站，請在合併前完成內容核准。

## 發布前準備

準備已核准的標題、正文、摘要、作者、分類、標籤，以及有使用權的封面圖片。發布者需要私人 `nuwainfo/website` repository 的讀取及建立分支、PR 權限；合併者需要合併權限，並能查看 PR 的測試結果和 Pages 預覽。權限由專案管理員開通。

以下以繁體中文文章為例。英文使用 `content/en/blog/posts/`，簡體中文使用 `content/zh-hans/blog/posts/`；各語言的譯文各有一個檔案，共用相同的 `slug`。沒有譯文時，語言切換會前往該語言的文章列表。

## 1. 建立文章與封面

1. 從最新的 `main` 建立分支，例如 `content/my-article`。
2. 把封面圖片加入 `content/assets/my-article.webp`；這個路徑會與文章一同提交到 GitHub。使用適合網頁的 JPG、PNG 或 WebP，並確認圖片授權。
3. 建立 `content/zh-hant/blog/posts/2026-12-19-my-article.md`，以[文章範本](new-article.example.md)填入資料和正文。檔名中的日期有助於辨識；文章網址由 `slug` 決定。
4. 將 `featured_image` 設為 `/assets/my-article.webp`，並以 `featured_image_alt` 簡述圖片，供無法看見圖片的讀者理解。
5. 以空白行分隔段落，並檢查標題、連結和圖片。圖片的 repository 路徑與網址的對應方式是：

   | GitHub 中的檔案 | 文章中的網址 |
   | --- | --- |
   | `content/assets/my-article.webp` | `/assets/my-article.webp` |

使用 GitHub 網頁時，可在 `content/assets/` 選擇 **Add file → Upload files** 上傳封面，在 `content/zh-hant/blog/posts/` 選擇 **Add file → Create new file** 建立文章，兩者都提交到同一分支。提交後可在分支的檔案列表確認圖片和 Markdown 檔都存在。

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

1. 在分支提交文章檔和圖片，建立指向 `main` 的 PR。GitHub 網頁或本機 Git 都可以使用；本機環境及命令見[專案首頁](../README.md#first-time-setup)。
2. 在 PR 的檢查結果等待 `Private CMS release gate` 成功。這個檢查彙整網站建置、瀏覽器驗收與共用 CMS 相容性測試。查看 Cloudflare Pages 的預覽部署，等它成功後打開該次部署網址。
3. 在預覽站的 Blog 列表打開文章。以桌機和手機寬度核對標題、作者、日期、分類與標籤的排列，確認封面已載入、替代文字正確、段落有間距、正文及連結可讀可用。確認列表與 RSS 包含這篇文章，並核對文章網址。
4. 請內容負責人核准 PR。測試失敗時，查看 PR 中失敗項目的紀錄；修正後等待新一輪檢查和預覽完成。

## 3. 正式發布及確認

1. 合併已核准、檢查通過的 PR 至 `main`。Cloudflare Pages 自動建置正式網站；在部署紀錄確認此次部署成功並對應合併後的版本。
2. 開啟 `https://www.nuwainfo.com/zh-hant/blog/my-article/`，再次檢查正文、封面、資訊欄及桌機／手機版面。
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
