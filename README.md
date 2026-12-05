# Ng1okHub

<p align="center">
  <a href="https://ng1okhub.github.io/Ng1okHub-DIR/">繁體中文</a>
  ｜
  <a href="https://ng1okhub.github.io/Ng1okHub-DIR/zh-cn/">简体中文</a>
</p>

Ng1okHub 是我的個人付費知識平台，主要分享 Android 逆向分析文章與工具。這個倉庫提供公開目錄和閱讀入口；完整付費內容仍以 Ng1okHub 平台的權限設定為準。

## 維護內容

- 繁體中文（澳門，`zh-MO`）是唯一編輯來源：文章放在 `content/zh-mo/articles/<slug>/index.md`，工具放在 `content/zh-mo/tools/<slug>/index.md`。
- 簡體中文由建置流程使用 OpenCC 自動產生，請勿手動編輯 `site/zh-cn/`。
- 新增頁面時，在 Markdown frontmatter 設定 `title` 和 `order`；文章與工具索引會自動整理。
- 之後增加人工翻譯語系時，沿用相同 slug 放在 `content/<locale>/`，並在 `site/.vitepress/config.mjs` 登記語系。
- 本機預覽：執行 `npm ci`、`python -m venv .venv`，啟用虛擬環境並執行 `pip install -r requirements-docs.txt`，再執行 `npm run docs:dev`。

網站使用 VitePress 建置，GitHub Actions 會檢查 Pull Request，並在 `main` 更新後部署至 GitHub Pages。

首次部署前，請到倉庫的 **Settings → Pages → Build and deployment**，將 **Source** 設為 **GitHub Actions**。GitHub Actions 的 `GITHUB_TOKEN` 無法替倉庫首次啟用 Pages。
