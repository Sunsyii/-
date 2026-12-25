<script setup>
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from './Icon.vue'
import { auth, clearAuth, updateUser } from '../store/auth'
import { toast } from '../utils/toast'
import { userApi } from '../api'

const route = useRoute()
const router = useRouter()

const navs = [
  { name: 'chat', label: '智能问答', desc: '对话 · 可选资料增强', icon: 'chat' },
  { name: 'docs', label: '我的资料库', desc: '个人资料 · 共享资料库', icon: 'doc' },
  { name: 'community', label: '学习社区', desc: '提问 · 回答 · 资料分享', icon: 'chat' },
  { name: 'generate', label: '学习工具', desc: '出题 · 总结 · 建议', icon: 'sparkles' },
  { name: 'analytics', label: '学习分析', desc: '趋势 · 薄弱知识点', icon: 'chart' },
  { name: 'me', label: '个人主页', desc: '资料库 · 提问 · 学习记录', icon: 'user' },
  { name: 'settings', label: '模型设置', desc: '模型 · API · 密钥', icon: 'settings' },
  { name: 'profile', label: '账号设置', desc: '头像 · 密码 · 收藏', icon: 'lock' }
]

const adminNavs = [
  { name: 'admin', label: '反馈运营', desc: '问答反馈 · 资料纠错', icon: 'shield' },
  { name: 'adminSharedDocs', label: '共享资料库', desc: '上传 · 维护 · 共享', icon: 'book' },
  { name: 'rag', label: '检索调试台', desc: 'BM25 · 向量 · RRF', icon: 'lab' },
  { name: 'eval', label: '评测与实验', desc: '消融 · 指标 · CSV', icon: 'target' }
]

const visibleAdminNavs = computed(() => auth.user?.role === 'ADMIN' ? adminNavs : [])
const current = computed(() => [...navs, ...visibleAdminNavs.value].find((item) => item.name === route.name))
const title = computed(() => route.meta?.title || '智学伴 StudyMate')
const displayName = computed(() => auth.user?.nickname || auth.user?.username || '同学')
const initial = computed(() => String(displayName.value).slice(0, 1))

function logout() {
  clearAuth()
  toast.info('已退出登录')
  router.replace({ name: 'login' })
}

onMounted(async () => {
  // 兼容升级前保存的登录态：拉一次个人资料，补齐 role 等字段
  try {
    const profile = await userApi.profile()
    updateUser({
      role: profile?.role || auth.user?.role || 'USER',
      nickname: profile?.nickname || auth.user?.nickname,
      avatar: profile?.avatar || auth.user?.avatar
    })
  } catch {
    /* 登录失效由统一拦截器处理 */
  }
})
</script>

<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-logo">智</div>
        <div class="brand-text">
          <div class="brand-name">智学伴</div>
          <div class="brand-sub">StudyMate · 智能学习助手</div>
        </div>
      </div>

      <nav class="col" style="gap: 4px">
        <router-link
          v-for="item in navs"
          :key="item.name"
          :to="{ name: item.name }"
          class="nav-item"
          :class="{ active: current?.name === item.name }"
        >
          <Icon :name="item.icon" :size="19" />
          <span class="nav-label">
            {{ item.label }}
            <span class="nav-desc">{{ item.desc }}</span>
          </span>
        </router-link>
      </nav>
      <template v-if="visibleAdminNavs.length">
        <div class="sidebar-section">
          <Icon name="shield" :size="11" /> 管理后台
        </div>
        <nav class="col" style="gap: 4px">
          <router-link
            v-for="item in visibleAdminNavs"
            :key="item.name"
            :to="{ name: item.name }"
            class="nav-item"
            :class="{ active: current?.name === item.name }"
          >
            <Icon :name="item.icon" :size="19" />
            <span class="nav-label">
              {{ item.label }}
              <span class="nav-desc">{{ item.desc }}</span>
            </span>
          </router-link>
        </nav>
      </template>

      <div class="sidebar-foot">
        <div class="user-card">
          <div class="avatar">
            <img v-if="auth.user?.avatar" :src="auth.user.avatar" alt="头像" @error="auth.user.avatar = ''" />
            <template v-else>{{ initial }}</template>
          </div>
          <div class="u-text" style="min-width: 0">
            <div style="font-size: 13px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">
              {{ displayName }}
            </div>
            <div class="small muted">{{ auth.user?.username }}</div>
          </div>
        </div>
        <button class="btn btn-block" @click="logout">
          <Icon name="logout" :size="16" />
          <span class="nav-label">退出登录</span>
        </button>
      </div>
    </aside>

    <div class="main">
      <header class="topbar">
        <div>
          <h2>{{ title }}</h2>
        </div>
        <div v-if="auth.user?.role === 'ADMIN'" class="row">
          <span v-if="auth.user?.role === 'ADMIN'" class="chip chip-purple" title="当前账号拥有管理端权限">
            <Icon name="shield" :size="13" />
            管理员
          </span>
        </div>
      </header>
      <main class="page">
        <router-view />
      </main>
    </div>
  </div>
</template>

<style scoped>
.sidebar { overflow-y: auto; }
.sidebar-section { margin-top: 8px; padding: 11px 12px 4px; border-top: 1px dashed var(--line); display: flex; align-items: center; gap: 5px; color: var(--text-3); font-size: 10.5px; font-weight: 750; letter-spacing: .08em; }
</style>
