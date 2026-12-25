<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import { favoriteApi, userApi } from '../api'
import { auth, updateUser } from '../store/auth'
import { toast } from '../utils/toast'
import { formatDateTime } from '../utils/format'

const profile = ref(null)
const loading = ref(false)
const editing = ref(false)
const saving = ref(false)

const fileInput = ref(null)
const uploading = ref(false)
const removingAvatar = ref(false)
const AVATAR_LIMIT = 2 * 1024 * 1024
const AVATAR_TYPES = ['image/png', 'image/jpeg', 'image/webp', 'image/gif']

const form = reactive({ nickname: '', email: '', major: '', grade: '', avatar: '' })
const pwd = reactive({ oldPassword: '', newPassword: '', confirm: '' })
const pwdSaving = ref(false)
const router = useRouter()
const favorites = ref([])
const favoritesLoading = ref(false)

const initial = computed(() => String(profile.value?.nickname || profile.value?.username || '同').slice(0, 1))

function pickAvatar() {
  if (uploading.value) return
  fileInput.value?.click()
}

async function onAvatarPicked(event) {
  const file = event.target.files && event.target.files[0]
  event.target.value = '' // 允许重复选同一个文件
  if (!file) return
  if (!AVATAR_TYPES.includes(file.type)) {
    toast.error('只支持 JPG / PNG / WebP / GIF 图片')
    return
  }
  if (file.size > AVATAR_LIMIT) {
    toast.error('图片不能超过 2MB')
    return
  }
  uploading.value = true
  try {
    const data = await userApi.uploadAvatar(file)
    profile.value = data
    form.avatar = data.avatar || ''
    updateUser({ avatar: data.avatar })
    toast.success('头像已更新')
  } catch {
    /* 已统一提示 */
  } finally {
    uploading.value = false
  }
}

async function removeAvatar() {
  if (!profile.value) return
  removingAvatar.value = true
  try {
    const data = await userApi.updateProfile({
      nickname: profile.value.nickname,
      email: profile.value.email,
      major: profile.value.major,
      grade: profile.value.grade,
      avatar: ''
    })
    profile.value = data
    form.avatar = ''
    updateUser({ avatar: '' })
    toast.success('头像已移除')
  } catch {
    /* 已统一提示 */
  } finally {
    removingAvatar.value = false
  }
}

async function load() {
  loading.value = true
  try {
    const data = await userApi.profile()
    profile.value = data
    form.nickname = data.nickname || ''
    form.email = data.email || ''
    form.major = data.major || ''
    form.grade = data.grade || ''
    form.avatar = data.avatar || ''
  } finally {
    loading.value = false
  }
}

async function loadFavorites() {
  favoritesLoading.value = true
  try {
    favorites.value = await favoriteApi.list()
  } catch {
    favorites.value = []
  } finally {
    favoritesLoading.value = false
  }
}

async function removeFavorite(item) {
  try {
    await favoriteApi.remove(item.docId)
    favorites.value = favorites.value.filter((fav) => fav.docId !== item.docId)
    toast.info('已取消收藏')
  } catch {
    /* 已统一提示 */
  }
}

function askFavorite(item) {
  router.push({ name: 'chat', query: { docs: String(item.docId) } })
}

function startEdit() {
  if (profile.value) {
    form.nickname = profile.value.nickname || ''
    form.email = profile.value.email || ''
    form.major = profile.value.major || ''
    form.grade = profile.value.grade || ''
    form.avatar = profile.value.avatar || ''
  }
  editing.value = true
}

async function save() {
  if (form.nickname && form.nickname.length > 20) {
    toast.error('昵称不能超过 20 个字符')
    return
  }
  if (form.email && !/^\S+@\S+\.\S+$/.test(form.email)) {
    toast.error('邮箱格式不正确')
    return
  }
  saving.value = true
  try {
    const data = await userApi.updateProfile({
      nickname: form.nickname,
      email: form.email,
      major: form.major,
      grade: form.grade,
      avatar: form.avatar
    })
    profile.value = data
    updateUser({ nickname: data.nickname, avatar: data.avatar })
    editing.value = false
    toast.success('个人信息已更新')
  } catch {
    /* 已统一提示 */
  } finally {
    saving.value = false
  }
}

async function changePassword() {
  if (!pwd.oldPassword || !pwd.newPassword) {
    toast.error('请填写原密码和新密码')
    return
  }
  if (!/^.{6,20}$/.test(pwd.newPassword)) {
    toast.error('新密码需为 6~20 位')
    return
  }
  if (pwd.newPassword !== pwd.confirm) {
    toast.error('两次输入的新密码不一致')
    return
  }
  pwdSaving.value = true
  try {
    await userApi.changePassword({ oldPassword: pwd.oldPassword, newPassword: pwd.newPassword })
    pwd.oldPassword = ''
    pwd.newPassword = ''
    pwd.confirm = ''
    toast.success('密码修改成功')
  } catch {
    /* 已统一提示 */
  } finally {
    pwdSaving.value = false
  }
}

onMounted(() => {
  load()
  loadFavorites()
})
</script>

<template>
  <div class="page-narrow">
    <div class="grid grid-2" style="align-items: start">
      <div class="card">
        <div class="card-head">
          <h3><Icon name="user" :size="16" /> 个人资料</h3>
          <button v-if="!editing" class="btn btn-sm" @click="startEdit"><Icon name="edit" :size="14" /> 编辑</button>
        </div>
        <div class="card-body">
          <div v-if="loading" class="loading-block"><span class="spinner"></span> 加载中…</div>
          <template v-else-if="profile">
            <div class="row" style="gap: 16px; margin-bottom: 18px; align-items: center">
              <div class="avatar-box">
                <div class="avatar avatar-lg">
                  <img v-if="profile.avatar" :src="profile.avatar" alt="头像" @error="profile.avatar = ''" />
                  <template v-else>{{ initial }}</template>
                  <div v-if="uploading" class="avatar-mask"><span class="spinner light"></span></div>
                </div>
                <button class="avatar-cam" type="button" :disabled="uploading" title="上传/更换头像" @click="pickAvatar">
                  <Icon name="upload" :size="13" />
                </button>
              </div>
              <div style="min-width: 0">
                <div style="font-size: 17px; font-weight: 700">{{ profile.nickname || profile.username }}</div>
                <div class="small muted" style="margin-top: 3px">
                  @{{ profile.username }} · 注册于 {{ formatDateTime(profile.createTime) }}
                </div>
                <div class="row" style="gap: 8px; margin-top: 8px; flex-wrap: wrap">
                  <button class="btn btn-sm" type="button" :disabled="uploading" @click="pickAvatar">
                    <Icon name="upload" :size="13" />
                    {{ profile.avatar ? '更换头像' : '上传头像' }}
                  </button>
                  <button
                    v-if="profile.avatar"
                    class="btn btn-sm btn-ghost"
                    type="button"
                    :disabled="uploading || removingAvatar"
                    @click="removeAvatar"
                  >
                    {{ removingAvatar ? '移除中…' : '移除' }}
                  </button>
                  <span class="small muted">JPG / PNG / WebP / GIF，≤ 2MB</span>
                </div>
              </div>
              <input
                ref="fileInput"
                class="hidden-file"
                type="file"
                accept="image/png,image/jpeg,image/webp,image/gif"
                @change="onAvatarPicked"
              />
            </div>

            <template v-if="!editing">
              <div class="info-row"><span class="k">昵称</span><span class="v">{{ profile.nickname || '—' }}</span></div>
              <div class="info-row"><span class="k">邮箱</span><span class="v">{{ profile.email || '—' }}</span></div>
              <div class="info-row"><span class="k">专业</span><span class="v">{{ profile.major || '—' }}</span></div>
              <div class="info-row"><span class="k">年级</span><span class="v">{{ profile.grade || '—' }}</span></div>
            </template>

            <form v-else @submit.prevent="save">
              <div class="col" style="gap: 13px">
                <div class="field">
                  <label>昵称</label>
                  <input v-model="form.nickname" class="input" placeholder="1~20 位" />
                </div>
                <div class="field">
                  <label>邮箱</label>
                  <input v-model="form.email" class="input" placeholder="student@example.com" />
                </div>
                <div class="grid grid-2" style="gap: 12px">
                  <div class="field">
                    <label>专业</label>
                    <input v-model="form.major" class="input" placeholder="软件工程" />
                  </div>
                  <div class="field">
                    <label>年级</label>
                    <input v-model="form.grade" class="input" placeholder="2023 级" />
                  </div>
                </div>
                <div class="field">
                  <label>头像 <span class="muted">（点击上方头像或按钮上传图片）</span></label>
                  <div class="row" style="gap: 10px">
                    <button class="btn btn-sm" type="button" :disabled="uploading" @click="pickAvatar">
                      <Icon name="upload" :size="13" /> 选择图片
                    </button>
                    <span class="small muted">JPG / PNG / WebP / GIF，≤ 2MB</span>
                  </div>
                </div>
                <div class="row" style="justify-content: flex-end">
                  <button class="btn" type="button" @click="editing = false">取消</button>
                  <button class="btn btn-primary" type="submit" :disabled="saving">
                    <span v-if="saving" class="spinner light"></span>
                    {{ saving ? '保存中…' : '保存修改' }}
                  </button>
                </div>
              </div>
            </form>
          </template>
        </div>
      </div>

      <div class="col" style="gap: 16px">
        <div class="card">
          <div class="card-head"><h3><Icon name="lock" :size="16" /> 修改密码</h3></div>
          <div class="card-body">
            <form @submit.prevent="changePassword">
              <div class="col" style="gap: 13px">
                <div class="field">
                  <label>原密码</label>
                  <input v-model="pwd.oldPassword" class="input" type="password" placeholder="请输入原密码" autocomplete="current-password" />
                </div>
                <div class="field">
                  <label>新密码 <span class="muted">（6~20 位，不能与原密码相同）</span></label>
                  <input v-model="pwd.newPassword" class="input" type="password" placeholder="请输入新密码" autocomplete="new-password" />
                </div>
                <div class="field">
                  <label>确认新密码</label>
                  <input v-model="pwd.confirm" class="input" type="password" placeholder="再次输入新密码" autocomplete="new-password" />
                </div>
                <button class="btn btn-primary" type="submit" :disabled="pwdSaving">
                  <span v-if="pwdSaving" class="spinner light"></span>
                  {{ pwdSaving ? '提交中…' : '确认修改' }}
                </button>
              </div>
            </form>
          </div>
        </div>

        <div class="card">
          <div class="card-head"><h3><Icon name="info" :size="16" /> 关于系统</h3></div>
          <div class="card-body small" style="color: var(--text-2); line-height: 2">
            <div><b>智学伴 StudyMate</b> · 基于检索增强生成（RAG）的学习辅助系统</div>
            <div>核心能力：统一智能问答 · 资料库 · 学习工具 · 学习社区 · 学习分析</div>
            <div>学习闭环：资料增强问答 → 引用溯源 → 出题 / 总结 / 建议 → 掌握反馈 → 学情分析</div>
            <div>支持个人资料与默认资料库、引用核验、学习记录导出与提问 / 回答复制。</div>
          </div>
        </div>
      </div>
    </div>

    <div class="card" style="margin-top: 16px">
      <div class="card-head">
        <h3><Icon name="star" :size="16" /> 我的资料收藏 <span class="chip chip-muted">{{ favorites.length }}</span></h3>
        <button class="btn btn-sm" :disabled="favoritesLoading" @click="loadFavorites"><Icon name="refresh" :size="13" /> 刷新</button>
      </div>
      <div v-if="favoritesLoading && !favorites.length" class="loading-block"><span class="spinner"></span> 加载收藏…</div>
      <div v-else-if="!favorites.length" class="empty" style="padding: 28px 16px">
        <div class="empty-icon"><Icon name="star" :size="22" /></div>
        <p>还没有收藏资料。在「我的资料库」点击卡片上的星标，常用教材就会出现在这里，方便一键发起资料增强问答。</p>
      </div>
      <div v-else class="fav-list">
        <div v-for="item in favorites" :key="item.docId" class="fav-row">
          <div class="fav-icon"><Icon name="doc" :size="17" /></div>
          <div class="grow" style="min-width: 0">
            <div class="fav-name">{{ item.fileName }}</div>
            <div class="small muted" style="margin-top: 3px">{{ item.course || '未分类课程' }} · {{ item.chapter || '未设置章节' }} · v{{ item.version || '1.0' }} · 收藏于 {{ formatDateTime(item.createTime) }}</div>
          </div>
          <button class="btn btn-sm btn-primary" @click="askFavorite(item)"><Icon name="chat" :size="13" /> 基于它提问</button>
          <button class="btn btn-sm btn-danger" @click="removeFavorite(item)"><Icon name="trash" :size="13" /></button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.avatar-box {
  position: relative;
  flex: none;
}
.avatar-lg {
  width: 64px;
  height: 64px;
  font-size: 24px;
  border-radius: 18px;
}
.avatar-mask {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(31, 35, 51, 0.45);
  border-radius: inherit;
}
.avatar-cam {
  position: absolute;
  right: -6px;
  bottom: -6px;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 2px solid var(--surface);
  background: var(--primary);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  padding: 0;
  transition: transform 0.15s ease;
}
.avatar-cam:hover { transform: scale(1.08); }
.avatar-cam:disabled { opacity: 0.6; cursor: default; }
.hidden-file { display: none; }
.info-row {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px dashed var(--line);
  font-size: 13.5px;
}
.info-row:last-child { border-bottom: none; }
.info-row .k { width: 76px; color: var(--text-3); flex-shrink: 0; }
.info-row .v { color: var(--text); font-weight: 500; }
.fav-list { display: flex; flex-direction: column; }
.fav-row { display: flex; align-items: center; gap: 10px; padding: 12px 16px; border-bottom: 1px solid var(--line); }
.fav-row:last-child { border-bottom: 0; }
.fav-icon { width: 34px; height: 34px; border-radius: 10px; background: #eef2ff; color: var(--primary-600); display: flex; align-items: center; justify-content: center; flex: none; }
.fav-name { font-size: 13px; font-weight: 650; color: var(--text-2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
