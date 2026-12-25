<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import { userApi } from '../api'
import { saveAuth } from '../store/auth'
import { toast } from '../utils/toast'

const route = useRoute()
const router = useRouter()

const tab = ref('login')
const loading = ref(false)

const loginForm = reactive({ username: '', password: '' })
const registerForm = reactive({ username: '', password: '', confirm: '', nickname: '', email: '' })

const features = [
  { icon: 'chat', title: '统一智能问答', desc: '直接提问；选中课程资料后自动增强回答并给出引用' },
  { icon: 'doc', title: '个人与默认资料库', desc: '上传 PDF / Word，个人资料与共享默认资料都可搜索选择' },
  { icon: 'sparkles', title: '内容生成', desc: '练习题、知识点总结、学习建议' },
  { icon: 'chart', title: '学习分析', desc: '提问趋势、高频与薄弱知识点' }
]

async function submitLogin() {
  if (!loginForm.username.trim() || !loginForm.password) {
    toast.error('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    const data = await userApi.login({ username: loginForm.username.trim(), password: loginForm.password })
    saveAuth({
      token: data.token,
      user: { userId: data.userId, username: data.username, nickname: data.nickname, role: data.role || 'USER' }
    })
    toast.success(`欢迎回来，${data.nickname || data.username}`)
    router.replace(typeof route.query.redirect === 'string' ? route.query.redirect : '/chat')
  } catch {
    /* 错误提示已由请求拦截器统一处理 */
  } finally {
    loading.value = false
  }
}

async function submitRegister() {
  const username = registerForm.username.trim()
  if (!/^\w{3,20}$/.test(username)) {
    toast.error('用户名需为 3~20 位字母、数字或下划线')
    return
  }
  if (!/^.{6,20}$/.test(registerForm.password)) {
    toast.error('密码需为 6~20 位')
    return
  }
  if (registerForm.password !== registerForm.confirm) {
    toast.error('两次输入的密码不一致')
    return
  }
  if (registerForm.email && !/^\S+@\S+\.\S+$/.test(registerForm.email)) {
    toast.error('邮箱格式不正确')
    return
  }
  loading.value = true
  try {
    await userApi.register({
      username,
      password: registerForm.password,
      nickname: registerForm.nickname.trim() || undefined,
      email: registerForm.email.trim() || undefined
    })
    toast.success('注册成功，请使用新账号登录')
    loginForm.username = username
    loginForm.password = ''
    registerForm.password = ''
    registerForm.confirm = ''
    tab.value = 'login'
  } catch {
    /* 错误提示已由请求拦截器统一处理 */
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="login-panel">
      <div class="brand" style="padding: 0 0 8px">
        <div class="brand-logo">智</div>
        <div>
          <div class="brand-name" style="color: #fff">智学伴 StudyMate</div>
          <div class="brand-sub" style="color: rgba(255, 255, 255, 0.75)">智能学习助手</div>
        </div>
      </div>
      <h1 style="color: #fff; font-size: 26px; line-height: 1.45; margin-top: 18px">
        你的课程学习，<br />交给 AI 全程陪伴
      </h1>
      <p style="color: rgba(255, 255, 255, 0.78); margin-top: 12px; line-height: 1.9; font-size: 13.5px">
        问答 · 资料库 · 出题 · 总结 · 建议 · 学习分析，六大能力一站式打通。
      </p>
      <div class="feature-list">
        <div v-for="item in features" :key="item.title" class="feature">
          <div class="feature-icon"><Icon :name="item.icon" :size="17" /></div>
          <div>
            <div class="feature-title">{{ item.title }}</div>
            <div class="feature-desc">{{ item.desc }}</div>
          </div>
        </div>
      </div>
    </div>

    <div class="login-form-wrap">
      <div class="card card-pad" style="width: 400px; max-width: 100%">
        <div class="tabs" style="width: 100%">
          <button class="tab grow" :class="{ active: tab === 'login' }" @click="tab = 'login'">登录</button>
          <button class="tab grow" :class="{ active: tab === 'register' }" @click="tab = 'register'">注册</button>
        </div>

        <form v-if="tab === 'login'" style="margin-top: 20px" @submit.prevent="submitLogin">
          <div class="col" style="gap: 14px">
            <div class="field">
              <label>用户名</label>
              <input v-model="loginForm.username" class="input" placeholder="请输入用户名" autocomplete="username" />
            </div>
            <div class="field">
              <label>密码</label>
              <input v-model="loginForm.password" class="input" type="password" placeholder="请输入密码" autocomplete="current-password" />
            </div>
            <button class="btn btn-primary btn-lg btn-block" type="submit" :disabled="loading">
              <span v-if="loading" class="spinner light"></span>
              {{ loading ? '登录中…' : '登 录' }}
            </button>
          </div>
        </form>

        <form v-else style="margin-top: 20px" @submit.prevent="submitRegister">
          <div class="col" style="gap: 13px">
            <div class="field">
              <label>用户名 <span class="muted">（3~20 位字母/数字/下划线）</span></label>
              <input v-model="registerForm.username" class="input" placeholder="例如 zhangsan" autocomplete="username" />
            </div>
            <div class="grid grid-2" style="gap: 12px">
              <div class="field">
                <label>密码</label>
                <input v-model="registerForm.password" class="input" type="password" placeholder="6~20 位" autocomplete="new-password" />
              </div>
              <div class="field">
                <label>确认密码</label>
                <input v-model="registerForm.confirm" class="input" type="password" placeholder="再次输入" autocomplete="new-password" />
              </div>
            </div>
            <div class="field">
              <label>昵称 <span class="muted">（选填）</span></label>
              <input v-model="registerForm.nickname" class="input" placeholder="不填默认同用户名" />
            </div>
            <div class="field">
              <label>邮箱 <span class="muted">（选填）</span></label>
              <input v-model="registerForm.email" class="input" placeholder="例如 student@example.com" />
            </div>
            <button class="btn btn-primary btn-lg btn-block" type="submit" :disabled="loading">
              <span v-if="loading" class="spinner light"></span>
              {{ loading ? '注册中…' : '注册并返回登录' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  height: 100%;
  display: flex;
  background: var(--bg);
}
.login-panel {
  flex: 1.05;
  padding: 46px 52px;
  background: var(--gradient);
  display: flex;
  flex-direction: column;
  justify-content: center;
  position: relative;
  overflow: hidden;
}
.login-panel::after {
  content: '';
  position: absolute;
  width: 420px;
  height: 420px;
  right: -140px;
  bottom: -160px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.12);
}
.feature-list { display: flex; flex-direction: column; gap: 12px; margin-top: 34px; position: relative; z-index: 1; }
.feature { display: flex; align-items: center; gap: 12px; }
.feature-icon {
  width: 36px; height: 36px; border-radius: 11px; display: grid; place-items: center;
  background: rgba(255, 255, 255, 0.18); color: #fff; flex-shrink: 0;
}
.feature-title { color: #fff; font-size: 13.5px; font-weight: 650; }
.feature-desc { color: rgba(255, 255, 255, 0.72); font-size: 12px; margin-top: 1px; }
.login-form-wrap { flex: 1; display: grid; place-items: center; padding: 32px; }
@media (max-width: 880px) {
  .login-panel { display: none; }
}
</style>
