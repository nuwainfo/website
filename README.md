# 女媧資訊 — 靜態版預覽專案（私有）

本專案以你購買的 ThemeForest **TopTen HTML5 Template** 與 Nuwa.zip 的自訂 CSS 為基礎，保留原版型的外觀、字體、Swiper 與 Bootstrap 等前端依賴，用 Python/Jinja2 取代已停用的 Django CMS 內容渲染。

**這是預覽環境，不會更動 `nuwainfo.com`、Django、購物車或現有 DNS。** 目前所有預覽頁面預設加上 `noindex`，且仍需人工驗收實際視覺、舊站連結、表單與版型授權，才能進入 DNS 切換階段。

## 建置

```bash
python -m pip install -r requirements.txt
python build.py
python -m http.server 8000 --directory site
```

查看 `http://localhost:8000/`，或在 Cloudflare Pages 連接這個**私有 Repo**：

- Build command：`pip install -r requirements.txt && python build.py`
- Build output：`site`
- Root directory：repo root
- 尚未綁定 `nuwainfo.com`；Cloudflare 會提供獨立 `*.pages.dev` 預覽網址。

## 資料來源及內容限制

- `templates/layout.html.j2` 衍生自購買的 TopTen HTML `index.html`，主導視覺結構、CSS、JS 與排版；原 `static/css/MyStyle.css` 保留女媧自己的更動。
- `content/zh-hant/blog/archive/*.md` 由 `Nuwa.zip` 中 `homepage_ArticlesAndImages.zip` 匯出的 **99 篇**文章 JSON 轉換，**原始 HTML 正文直接保留在 Markdown**，避免遺失表格、圖片及連結；舊作者、日期、slug、tag、原分類樹也有保留。
- `/zh/blog/<原slug>/` 為歷史文章的主要網址，維持可讀。部分文章正文仍引用舊站 URL 或第三方圖片，切換前需檢查。
- 封面圖從匯出的 PNG 轉換成 WebP 優化，同圖形、不重畫；1 篇沒有匹配封面，詳見 `data/import-report.json`。
- `content/{lang}/pages/*.md` 為女媧正式服務頁，可直接編輯 Markdown 與 `title` frontmatter。三語頁面都有獨立 URL；**舊文章只有繁中原始內容**，沒有偽造英文翻譯。
- `build.py` 同時生成首頁、服務、產品、關於、聯絡、文章列表、歷史文章頁；中文主頁為 `/`，英文 `/en/`，簡體 `/zh-hans/`。
- 網站首頁的服務文字為根據先前商業定位整理的**待確認文案**；未聲稱 xAI 官方授權代理，也未提供不存在的服務成功案例。
- 目前聯絡表單未啟用，請使用現有女媧網站的聯絡方式。購物車、付款、會員、訂單等**不屬於靜態網站**，不在此專案。
- 正式站頭部與 CMS Placeholder 的部分實際資料並未包含在原始碼中（位於 Django 資料庫），所以視覺由購買版型還原，但不是逐位元組複製當下 CMS 渲染結果。

## 新增 Blog 文章（Markdown）

新文章放在 `content/zh-hant/blog/posts/<name>.md`；有翻譯再另外新增 `content/en/blog/posts/<name>.md` 或 `content/zh-hans/blog/posts/<name>.md`。

文章可用 `title`、`date`、`slug`、`description`、`categories`、`tags`、`featured`、`featured_image`、`status`、`draft` frontmatter。`draft: true` 的文章不發布，文稿應經人工確認後再公開。舊文章歷史封存與新文章會自動按日期排序於 Blog 列表，新文章網址為 `/blog/<slug>/`（翻譯於語系目錄）。參考 `docs/new-article.example.md`。

## 下一步驗收

1. 開啟 `pages.dev` 預覽並比對舊站：首頁輪播、字體、RWD、導覽、頁尾、Blog 封面及文章內圖片。
2. 決定舊 SEO 文章保留、標示過時或重新導向；確認圖片及原網址，並補齊 Django DB 中未輸出的頁面內容。
3. 將聯絡頁串接現有 MailTrigger／Worker，確認電子郵件、電話等真實聯絡資訊。
4. 保留 Django／購物車服務，在**新站完全驗收後**才切換 `www`、根網域，並移植／設定 301 redirect。

**授權**：ThemeForest 付費模板及附帶字體與圖片不可當成開源素材散布；保留此私有 Repo。非上游授權者，不應將這些資源移入公開 Repo。

## 私有版型資源\n\n購買樣板、Nuwa 調整後 CSS／JS、原始圖片及匯出的文章封面以 `.assets/part-*` 的二進位 Git blobs 放在**私有** Repository。`build.py` 首次建置時會將它們還原到 `static/`；`static/` 不需個別 commit。這些是供本網站使用的素材，請勿當作開源模板散布。字體檔沒有包含在資源包中，預覽時使用 CSS 的字體 fallback。\n
## 新文章封面圖片

將自己的新封面放到 `content/assets/`，可直接 commit；frontmatter 使用 `featured_image: /assets/your-image.webp`。購買模板的舊資源仍由私有 `.assets/` 備份包管理。
