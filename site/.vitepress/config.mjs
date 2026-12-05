import { defineConfig } from 'vitepress'

const onGitHubPages = process.env.GITHUB_ACTIONS === 'true'

export default defineConfig({
  title: 'Ng1okHub-DIR',
  description: 'Ng1okHub public catalog of Android reverse engineering articles and research tools.',
  base: onGitHubPages ? '/Ng1okHub-DIR/' : '/',
  cleanUrls: true,
  lastUpdated: true,
  locales: {
    root: {
      label: '繁體中文（澳門）',
      lang: 'zh-MO',
      description: 'Ng1okHub 付費知識平台的公開目錄，展示 Android 逆向分析文章簡介與研究工具資訊。',
      themeConfig: {
        nav: [
          { text: '文章', link: '/articles/' },
          { text: '工具', link: '/tools/' },
        ],
        outline: { label: '本頁目錄' },
        docFooter: { prev: '上一篇', next: '下一篇' },
        footer: {
          message: '完整付費內容請至 Ng1okHub 平台閱讀。',
          copyright: 'Ng1okHub',
        },
      },
    },
    'zh-cn': {
      label: '简体中文',
      lang: 'zh-CN',
      link: '/zh-cn/',
      description: 'Ng1okHub 付费知识平台的公开目录，展示 Android 逆向分析文章简介与研究工具信息。',
      themeConfig: {
        nav: [
          { text: '文章', link: '/zh-cn/articles/' },
          { text: '工具', link: '/zh-cn/tools/' },
        ],
        outline: { label: '本页目录' },
        docFooter: { prev: '上一篇', next: '下一篇' },
        footer: {
          message: '完整付费内容请前往 Ng1okHub 平台阅读。',
          copyright: 'Ng1okHub',
        },
      },
    },
  },
  themeConfig: {
    siteTitle: 'Ng1okHub-DIR',
    search: { provider: 'local' },
    socialLinks: [
      { icon: 'github', link: 'https://github.com/Ng1okHub/Ng1okHub-DIR' },
    ],
    footer: { copyright: 'Ng1okHub' },
  },
})
