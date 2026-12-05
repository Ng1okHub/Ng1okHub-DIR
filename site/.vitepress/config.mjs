import { defineConfig } from 'vitepress'

const onGitHubPages = process.env.GITHUB_ACTIONS === 'true'

export default defineConfig({
  title: 'Ng1okHub',
  description: 'Android 逆向分析文章與工具',
  base: onGitHubPages ? '/Ng1okHub-DIR/' : '/',
  cleanUrls: true,
  lastUpdated: true,
  locales: {
    root: {
      label: '繁體中文（澳門）',
      lang: 'zh-MO',
      themeConfig: {
        nav: [
          { text: '文章', link: '/articles/' },
          { text: '工具', link: '/tools/' },
        ],
        outline: { label: '本頁目錄' },
        docFooter: { prev: '上一篇', next: '下一篇' },
      },
    },
    'zh-cn': {
      label: '简体中文',
      lang: 'zh-CN',
      link: '/zh-cn/',
      themeConfig: {
        nav: [
          { text: '文章', link: '/zh-cn/articles/' },
          { text: '工具', link: '/zh-cn/tools/' },
        ],
        outline: { label: '本页目录' },
        docFooter: { prev: '上一篇', next: '下一篇' },
        footer: {
          message: '简体中文内容由 OpenCC 从繁体中文转换。',
          copyright: 'Ng1okHub',
        },
      },
    },
  },
  themeConfig: {
    logo: '/images/ng1ok_hub_blank.webp',
    siteTitle: 'Ng1okHub',
    search: { provider: 'local' },
    socialLinks: [
      { icon: 'github', link: 'https://github.com/Ng1okHub/Ng1okHub-DIR' },
    ],
    footer: {
      message: '簡體中文內容由 OpenCC 從繁體中文轉換。',
      copyright: 'Ng1okHub',
    },
  },
})
