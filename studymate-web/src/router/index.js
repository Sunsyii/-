import { createRouter, createWebHistory } from 'vue-router'
import { auth } from '../store/auth'
import AppShell from '../components/AppShell.vue'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
    meta: { public: true, title: '登录' }
  },
  {
    path: '/',
    component: AppShell,
    children: [
      { path: '', redirect: '/chat' },
      {
        path: 'chat',
        name: 'chat',
        component: () => import('../views/ChatView.vue'),
        meta: { title: '智能问答', subtitle: '统一对话 · 可选个人或默认资料增强回答' }
      },
      {
        path: 'docs',
        name: 'docs',
        component: () => import('../views/DocsView.vue'),
        meta: { title: '我的资料库', subtitle: '个人资料与默认共享资料库；管理员可维护共享资料' }
      },
      {
        path: 'community',
        name: 'community',
        component: () => import('../views/CommunityView.vue'),
        meta: { title: '学习社区', subtitle: '提出学习问题 · 互相解答 · 分享个人资料库' }
      },
      {
        path: 'generate',
        name: 'generate',
        component: () => import('../views/GenerateView.vue'),
        meta: { title: '学习工具', subtitle: '生成练习题、知识点总结与学习建议' }
      },
      {
        path: 'analytics',
        name: 'analytics',
        component: () => import('../views/AnalyticsView.vue'),
        meta: { title: '学习分析', subtitle: '学习数据总览 · 趋势 · 高频与薄弱知识点' }
      },
      {
        path: 'me',
        name: 'me',
        component: () => import('../views/MeView.vue'),
        meta: { title: '个人主页', subtitle: '我的数据库 · 默认数据库 · 提问与学习记录' }
      },
      {
        path: 'rag',
        name: 'rag',
        component: () => import('../views/RagDebugView.vue'),
        meta: { title: '检索调试台', subtitle: 'BM25 / 向量 / RRF 三路对照 · 分块预览 · 参数实验', admin: true }
      },
      {
        path: 'eval',
        name: 'eval',
        component: () => import('../views/EvalView.vue'),
        meta: { title: '评测与实验', subtitle: '课程问答评测集 · 检索指标 · 引用评测 · 消融实验', admin: true }
      },
      {
        path: 'admin',
        name: 'admin',
        component: () => import('../views/AdminView.vue'),
        meta: { title: '反馈运营', subtitle: 'badcase 池 · 用户与权限 · 模型服务状态', admin: true }
      },
      {
        path: 'admin/doc-feedback',
        redirect: { name: 'admin', query: { tab: 'docFeedback' } },
        meta: { admin: true }
      },
      {
        path: 'admin/shared-library',
        name: 'adminSharedDocs',
        component: () => import('../views/DocsView.vue'),
        props: { adminMode: true },
        meta: { title: '共享资料库管理', admin: true }
      },
      {
        path: 'settings',
        name: 'settings',
        component: () => import('../views/SettingsView.vue'),
        meta: { title: '模型设置', subtitle: '填写自己的模型名 · API 地址 · 密钥' }
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('../views/ProfileView.vue'),
        meta: { title: '账号设置', subtitle: '头像 · 个人资料 · 密码 · 我的收藏' }
      }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/chat' }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

router.beforeEach((to) => {
  if (!to.meta.public && !auth.token) {
    const redirect = to.fullPath && to.fullPath !== '/' ? to.fullPath : undefined
    return { name: 'login', query: redirect ? { redirect } : {} }
  }
  if (to.name === 'login' && auth.token) {
    return { name: 'chat' }
  }
  if (to.meta.admin && auth.user?.role !== 'ADMIN') {
    return { name: 'chat' }
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta?.title ? `${to.meta.title} · 智学伴 StudyMate` : '智学伴 StudyMate · 智能学习助手'
})

export default router
