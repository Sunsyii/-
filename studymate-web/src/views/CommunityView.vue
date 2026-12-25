<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import Icon from '../components/Icon.vue'
import ModalDialog from '../components/ModalDialog.vue'
import PagerBar from '../components/PagerBar.vue'
import { communityApi, docApi } from '../api'
import { auth } from '../store/auth'
import { toast } from '../utils/toast'
import { formatDateTime, formatFileSize } from '../utils/format'

const route = useRoute()
const typeFilter = ref('all')
const posts = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 8
const loading = ref(false)
const busyKey = ref('')

const detailOpen = ref(false)
const detailPost = ref(null)
const detailLoading = ref(false)
const newComment = ref('')
const commentSaving = ref(false)
const aiBusy = ref(false)
const highlightCommentId = ref(null)

const composerOpen = ref(false)
const composerType = ref('question')
const composerSaving = ref(false)
const composerForm = reactive({ title: '', content: '', docId: '' })
const myReadyDocs = ref([])
const myDocsLoading = ref(false)

const deleteOpen = ref(false)
const deleteTarget = ref(null)
const deleteBusy = ref(false)

const reportOpen = ref(false)
const reportTarget = ref(null)
const reportSaving = ref(false)
const reportForm = reactive({ reason: '', detail: '' })
const REPORT_REASONS = ['垃圾广告 / 灌水', '人身攻击 / 不友善', '不实或误导信息', '侵权 / 隐私', '违法违规', '其他']

const isAdmin = computed(() => auth.user?.role === 'ADMIN')
const currentUserId = computed(() => auth.user?.userId)
const composerTitle = computed(() => composerType.value === 'question' ? '提出一个问题' : '分享个人资料')

const emptyTitle = computed(() => {
  if (typeFilter.value === 'question') return '还没有同学提问'
  if (typeFilter.value === 'resource') return '还没有资料分享'
  return '社区还没有帖子'
})
const emptyHint = computed(() => {
  if (typeFilter.value === 'question') return '点击「提出一个问题」，让同学和 AI 一起帮你解答。'
  if (typeFilter.value === 'resource') return '点击「分享资料」，把你个人资料库中解析完成的资料分享给同学下载。'
  return '可以提出你的第一个学习问题，也可以分享一份个人资料，让社区开始热闹起来。'
})

function trimText(value) {
  return String(value || '').trim()
}

async function loadPosts(silent = false) {
  if (!silent) loading.value = true
  try {
    const data = await communityApi.posts({ type: typeFilter.value, page: page.value, pageSize })
    posts.value = data?.records || []
    total.value = data?.total || 0
  } catch {
    if (!silent) posts.value = []
  } finally {
    if (!silent) loading.value = false
  }
}

async function changeType(value) {
  if (typeFilter.value === value) return
  typeFilter.value = value
  page.value = 1
  await loadPosts()
}

function changePage(next) {
  page.value = next
  loadPosts()
}

async function openDetail(postOrId) {
  const postId = typeof postOrId === 'object' ? postOrId?.postId : Number(postOrId)
  if (!postId) return
  detailOpen.value = true
  detailLoading.value = true
  if (typeof postOrId === 'object' && postOrId) detailPost.value = postOrId
  newComment.value = ''
  try {
    detailPost.value = await communityApi.detail(postId)
  } catch {
    detailOpen.value = false
    detailPost.value = null
  } finally {
    detailLoading.value = false
  }
}

async function refreshAfterMutation(postId) {
  if (detailOpen.value && detailPost.value?.postId === postId) {
    try { detailPost.value = await communityApi.detail(postId) } catch { /* 统一提示 */ }
  }
  await loadPosts(true)
}

function patchPost(postId, patch) {
  for (const post of posts.value) {
    if (post.postId === postId) Object.assign(post, patch)
  }
  if (detailPost.value?.postId === postId) Object.assign(detailPost.value, patch)
}

async function toggleLike(post) {
  const key = `post-like-${post.postId}`
  if (busyKey.value === key) return
  busyKey.value = key
  try {
    const data = await communityApi.togglePostLike(post.postId)
    patchPost(post.postId, { liked: data.liked, likeCount: data.likeCount })
  } catch {
    /* 统一提示 */
  } finally {
    busyKey.value = ''
  }
}

async function toggleCommentLike(comment) {
  if (comment.commentType === 'ai') return
  const key = `comment-like-${comment.commentId}`
  if (busyKey.value === key) return
  busyKey.value = key
  try {
    const data = await communityApi.toggleCommentLike(comment.commentId)
    comment.liked = data.liked
    comment.likeCount = data.likeCount
  } catch {
    /* 统一提示 */
  } finally {
    busyKey.value = ''
  }
}

async function submitComment() {
  if (!detailPost.value || commentSaving.value) return
  const text = trimText(newComment.value)
  if (!text) {
    toast.info('请先写下你的回答或评论')
    return
  }
  commentSaving.value = true
  try {
    await communityApi.addComment(detailPost.value.postId, { content: text })
    newComment.value = ''
    toast.success('已发布')
    await refreshAfterMutation(detailPost.value.postId)
  } catch {
    /* 统一提示 */
  } finally {
    commentSaving.value = false
  }
}

async function askAi() {
  if (!detailPost.value || aiBusy.value) return
  const postId = detailPost.value.postId
  aiBusy.value = true
  try {
    await communityApi.aiAnswer(postId)
    toast.success('AI 已生成回答')
    await refreshAfterMutation(postId)
  } catch {
    /* 统一提示 */
  } finally {
    aiBusy.value = false
  }
}

async function sharePost(post) {
  const url = `${window.location.origin}/community?post=${post.postId}`
  let ok = false
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(url)
      ok = true
    } catch { /* 继续尝试兼容方案 */ }
  }
  if (!ok) {
    const area = document.createElement('textarea')
    area.value = url
    area.setAttribute('readonly', '')
    area.style.position = 'fixed'
    area.style.left = '-9999px'
    document.body.appendChild(area)
    area.select()
    try { ok = document.execCommand('copy') } catch { ok = false }
    document.body.removeChild(area)
  }
  if (!ok) {
    toast.error('复制分享链接失败，请手动复制地址栏链接')
    return
  }
  try {
    const data = await communityApi.share(post.postId)
    patchPost(post.postId, { shareCount: data.shareCount })
    toast.success('分享链接已复制，可以发给同学了')
  } catch {
    /* 统一提示 */
  }
}

async function downloadResource(post) {
  const key = `download-${post.postId}`
  if (busyKey.value === key) return
  if (post.docStatus !== 'READY') {
    toast.info('该资料当前不可下载')
    return
  }
  busyKey.value = key
  try {
    const blob = await communityApi.download(post.postId)
    if (blob?.type?.includes('application/json')) {
      const text = await blob.text()
      let msg = '下载失败，请稍后重试'
      try { msg = JSON.parse(text)?.msg || msg } catch { /* 保持默认提示 */ }
      toast.error(msg)
      return
    }
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = post.docName || '学习资料'
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(url)
    patchPost(post.postId, { downloadCount: (post.downloadCount || 0) + 1 })
    toast.success('资料下载已开始')
  } catch {
    /* 统一提示 */
  } finally {
    busyKey.value = ''
  }
}

function openComposer(type) {
  composerType.value = type
  composerForm.title = ''
  composerForm.content = ''
  composerForm.docId = ''
  composerOpen.value = true
  if (type === 'resource') loadMyDocs()
}

async function loadMyDocs() {
  if (myDocsLoading.value) return
  myDocsLoading.value = true
  try {
    const data = await docApi.list({ page: 1, pageSize: 50, scope: 'personal' })
    myReadyDocs.value = (data?.records || []).filter((doc) => doc.status === 'READY')
  } catch {
    myReadyDocs.value = []
  } finally {
    myDocsLoading.value = false
  }
}

async function submitPost() {
  if (composerSaving.value) return
  const title = trimText(composerForm.title)
  const content = trimText(composerForm.content)
  if (title.length < 2 || title.length > 100) {
    toast.info('标题需为 2~100 字')
    return
  }
  if (content.length > 2000) {
    toast.info('正文最多 2000 字')
    return
  }
  if (composerType.value === 'resource' && !composerForm.docId) {
    toast.info('请选择要分享的个人资料')
    return
  }
  composerSaving.value = true
  try {
    const created = await communityApi.create({
      postType: composerType.value,
      title,
      content,
      docId: composerType.value === 'resource' ? Number(composerForm.docId) : null
    })
    composerOpen.value = false
    toast.success(composerType.value === 'question' ? '问题已发布到社区' : '资料已分享到社区')
    if (typeFilter.value !== 'all' && typeFilter.value !== composerType.value) typeFilter.value = composerType.value
    page.value = 1
    await loadPosts()
    if (created?.postId) await openDetail(created)
  } catch {
    /* 统一提示 */
  } finally {
    composerSaving.value = false
  }
}

function askDeletePost(post) {
  deleteTarget.value = { kind: 'post', id: post.postId, label: `帖子「${post.title}」`, postId: post.postId }
  deleteOpen.value = true
}

function askDeleteComment(comment) {
  deleteTarget.value = { kind: 'comment', id: comment.commentId, label: '这条评论', postId: comment.postId }
  deleteOpen.value = true
}

async function confirmDelete() {
  if (!deleteTarget.value || deleteBusy.value) return
  deleteBusy.value = true
  const target = deleteTarget.value
  try {
    if (target.kind === 'post') {
      await communityApi.remove(target.id)
      if (detailPost.value?.postId === target.id) {
        detailOpen.value = false
        detailPost.value = null
      }
      toast.success('帖子已删除')
      await loadPosts(true)
    } else {
      await communityApi.deleteComment(target.id)
      toast.success('评论已删除')
      await refreshAfterMutation(target.postId)
    }
    deleteOpen.value = false
    deleteTarget.value = null
  } catch {
    /* 统一提示 */
  } finally {
    deleteBusy.value = false
  }
}

function canDeletePost(post) {
  return isAdmin.value || post?.userId === currentUserId.value
}

function canDeleteComment(comment) {
  if (comment?.userId && comment.userId === currentUserId.value) return true
  return detailPost.value?.userId === currentUserId.value
}

function canReportPost(post) {
  return !!post && post.userId !== currentUserId.value
}

function canReportComment(comment) {
  return !!comment && comment.userId !== currentUserId.value
}

function canChangeVisibility(post) {
  return !!post && (post.userId === currentUserId.value || isAdmin.value)
}

function visibilityLabel(post) {
  if (!isAdmin.value || post?.userId === currentUserId.value) return '仅自己可见'
  return '仅发布者本人可见'
}

async function toggleVisibility(post) {
  if (!post || !canChangeVisibility(post)) return
  const next = post.visibility === 'PRIVATE' ? 'PUBLIC' : 'PRIVATE'
  try {
    await communityApi.setVisibility(post.postId, next)
    patchPost(post.postId, { visibility: next })
    toast.success(next === 'PRIVATE' ? `已设为${visibilityLabel(post)}` : '已设为所有用户可见')
  } catch {
    /* 统一提示 */
  }
}

async function focusReportedComment(commentId) {
  await nextTick()
  const element = document.getElementById(`community-comment-${commentId}`)
  if (!element) {
    toast.info('被举报的评论已不存在或已被删除')
    return
  }
  highlightCommentId.value = commentId
  await nextTick()
  element.scrollIntoView({ block: 'center', behavior: 'smooth' })
  window.setTimeout(() => {
    if (highlightCommentId.value === commentId) highlightCommentId.value = null
  }, 4500)
}

function openReportPost(post) {
  reportTarget.value = {
    targetType: 'POST',
    targetId: post.postId,
    author: post.authorName || '同学',
    excerpt: post.title || post.content || ''
  }
  reportForm.reason = ''
  reportForm.detail = ''
  reportOpen.value = true
}

function openReportComment(comment) {
  reportTarget.value = {
    targetType: 'COMMENT',
    targetId: comment.commentId,
    author: comment.authorName || '同学',
    excerpt: comment.content || ''
  }
  reportForm.reason = ''
  reportForm.detail = ''
  reportOpen.value = true
}

async function submitReport() {
  if (!reportTarget.value || reportSaving.value) return
  if (!reportForm.reason) {
    toast.info('请选择举报理由')
    return
  }
  if (reportForm.detail.length > 500) {
    toast.info('补充说明最多 500 字')
    return
  }
  reportSaving.value = true
  try {
    await communityApi.report({
      targetType: reportTarget.value.targetType,
      targetId: reportTarget.value.targetId,
      reason: reportForm.reason,
      detail: reportForm.detail.trim()
    })
    toast.success('举报已提交，等待管理员审核')
    reportOpen.value = false
    reportTarget.value = null
  } catch {
    /* 统一提示 */
  } finally {
    reportSaving.value = false
  }
}

function canAskAi() {
  const post = detailPost.value
  return post?.postType === 'question' && post?.userId === currentUserId.value && !post?.aiAnswered
}

onMounted(async () => {
  await loadPosts()
  const sharedPostId = Number(route.query.post)
  const sharedCommentId = Number(route.query.comment)
  if (Number.isFinite(sharedPostId) && sharedPostId > 0) {
    await openDetail(sharedPostId)
    if (Number.isFinite(sharedCommentId) && sharedCommentId > 0) await focusReportedComment(sharedCommentId)
  }
})
</script>

<template>
  <div class="col" style="gap: 16px">
    <div class="card card-pad community-hero">
      <div class="row" style="justify-content: flex-end; align-items: center; flex-wrap: wrap; gap: 12px">
        <div class="row" style="gap: 8px; flex-wrap: wrap">
          <button class="btn btn-primary btn-sm" @click="openComposer('question')">
            <Icon name="plus" :size="14" /> 提出一个问题
          </button>
          <button class="btn btn-sm community-resource-btn" @click="openComposer('resource')">
            <Icon name="doc" :size="14" /> 分享资料
          </button>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-head community-head">
        <h3><Icon name="chat" :size="16" /> 社区动态（{{ total }}）</h3>
        <div class="row" style="gap: 8px">
          <div class="tabs">
            <button class="tab" :class="{ active: typeFilter === 'all' }" @click="changeType('all')">全部</button>
            <button class="tab" :class="{ active: typeFilter === 'question' }" @click="changeType('question')">提问</button>
            <button class="tab" :class="{ active: typeFilter === 'resource' }" @click="changeType('resource')">资料分享</button>
          </div>
          <button class="btn btn-sm" :disabled="loading" @click="loadPosts()"><Icon name="refresh" :size="14" /> 刷新</button>
        </div>
      </div>

      <div v-if="loading && !posts.length" class="loading-block"><span class="spinner"></span> 加载社区动态…</div>
      <div v-else-if="!posts.length" class="empty" style="padding: 38px 20px">
        <div class="empty-icon"><Icon name="chat" :size="22" /></div>
        <h4>{{ emptyTitle }}</h4>
        <p>{{ emptyHint }}</p>
      </div>
      <div v-else class="post-feed">
        <article v-for="post in posts" :key="post.postId" class="post-card">
          <div class="post-top">
            <div class="post-avatar">
              <img v-if="post.authorAvatar" :src="post.authorAvatar" alt="头像" />
              <span v-else>{{ (post.authorName || '同学').slice(0, 1) }}</span>
            </div>
            <div class="grow" style="min-width: 0">
              <div class="post-author">{{ post.authorName || '同学' }}</div>
              <div class="small muted">{{ formatDateTime(post.createTime) }}</div>
            </div>
            <span class="chip" :class="post.postType === 'resource' ? 'chip-success' : 'chip-primary'">
              <Icon :name="post.postType === 'resource' ? 'doc' : 'chat'" :size="12" />
              {{ post.postType === 'resource' ? '资料分享' : '提问' }}
            </span>
            <span v-if="post.aiAnswered" class="chip ai-chip"><Icon name="sparkles" :size="12" /> AI 已回答</span>
            <span v-if="post.visibility === 'PRIVATE'" class="chip chip-muted"><Icon name="lock" :size="12" /> {{ visibilityLabel(post) }}</span>
          </div>

          <h3 class="post-title" @click="openDetail(post)">{{ post.title }}</h3>
          <p v-if="post.content" class="post-excerpt">{{ post.content }}</p>

          <div v-if="post.postType === 'resource'" class="resource-strip">
            <div class="doc-mini" :class="post.fileType">{{ String(post.fileType || 'FILE').toUpperCase() }}</div>
            <div class="grow" style="min-width: 0">
              <div class="resource-name">{{ post.docName || '资料文件' }}</div>
              <div class="small muted">资料文件 · {{ formatFileSize(post.fileSize) }} · 已下载 {{ post.downloadCount || 0 }} 次</div>
            </div>
            <button class="btn btn-sm btn-primary" :disabled="post.docStatus !== 'READY' || busyKey === `download-${post.postId}`" @click="downloadResource(post)">
              <Icon name="download" :size="14" /> {{ busyKey === `download-${post.postId}` ? '下载中…' : '下载' }}
            </button>
          </div>

          <div class="post-actions">
            <button class="post-action" :class="{ on: post.liked }" :disabled="busyKey === `post-like-${post.postId}`" @click="toggleLike(post)">
              <Icon name="thumbUp" :size="14" /> {{ post.liked ? '已赞' : '点赞' }} {{ post.likeCount || 0 }}
            </button>
            <button class="post-action" @click="openDetail(post)">
              <Icon name="chat" :size="14" /> {{ post.postType === 'question' ? '回答' : '评论' }} {{ post.commentCount || 0 }}
            </button>
            <button class="post-action" @click="sharePost(post)">
              <Icon name="share" :size="14" /> 分享 {{ post.shareCount || 0 }}
            </button>
            <button v-if="canReportPost(post)" class="post-action subtle" @click="openReportPost(post)">
              <Icon name="alert" :size="14" /> 举报
            </button>
            <span class="grow"></span>
            <button class="post-action subtle" @click="openDetail(post)">查看详情 <Icon name="right" :size="13" /></button>
          </div>
        </article>
      </div>

      <PagerBar v-if="total > pageSize" :page="page" :page-size="pageSize" :total="total" @update:page="changePage" />
    </div>

    <!-- 帖子详情 -->
    <ModalDialog v-model:open="detailOpen" title="帖子详情" width="790px">
      <div v-if="detailPost" class="col" style="gap: 13px">
        <div class="post-top">
          <div class="post-avatar">
            <img v-if="detailPost.authorAvatar" :src="detailPost.authorAvatar" alt="头像" />
            <span v-else>{{ (detailPost.authorName || '同学').slice(0, 1) }}</span>
          </div>
          <div class="grow" style="min-width: 0">
            <div class="post-author">{{ detailPost.authorName || '同学' }}</div>
            <div class="small muted">{{ formatDateTime(detailPost.createTime) }}</div>
          </div>
          <span class="chip" :class="detailPost.postType === 'resource' ? 'chip-success' : 'chip-primary'">
            {{ detailPost.postType === 'resource' ? '资料分享' : '提问' }}
          </span>
          <span v-if="detailPost.aiAnswered" class="chip ai-chip"><Icon name="sparkles" :size="12" /> AI 已回答</span>
          <span v-if="detailPost.visibility === 'PRIVATE'" class="chip chip-muted"><Icon name="lock" :size="12" /> {{ visibilityLabel(detailPost) }}</span>
        </div>

        <h2 class="detail-title">{{ detailPost.title }}</h2>
        <div v-if="detailPost.content" class="detail-content">{{ detailPost.content }}</div>

        <div v-if="detailPost.postType === 'resource'" class="resource-strip detail-resource">
          <div class="doc-mini" :class="detailPost.fileType">{{ String(detailPost.fileType || 'FILE').toUpperCase() }}</div>
          <div class="grow" style="min-width: 0">
            <div class="resource-name">{{ detailPost.docName || '资料文件' }}</div>
            <div class="small muted">资料文件 · {{ formatFileSize(detailPost.fileSize) }} · 已下载 {{ detailPost.downloadCount || 0 }} 次</div>
          </div>
          <button class="btn btn-sm btn-primary" :disabled="detailPost.docStatus !== 'READY' || busyKey === `download-${detailPost.postId}`" @click="downloadResource(detailPost)">
            <Icon name="download" :size="14" /> {{ busyKey === `download-${detailPost.postId}` ? '下载中…' : '下载文件' }}
          </button>
        </div>

        <div class="detail-actions">
          <button class="post-action" :class="{ on: detailPost.liked }" :disabled="busyKey === `post-like-${detailPost.postId}`" @click="toggleLike(detailPost)">
            <Icon name="thumbUp" :size="14" /> {{ detailPost.liked ? '已赞' : '点赞' }} {{ detailPost.likeCount || 0 }}
          </button>
          <button class="post-action" @click="sharePost(detailPost)"><Icon name="share" :size="14" /> 分享 {{ detailPost.shareCount || 0 }}</button>
          <button v-if="canReportPost(detailPost)" class="post-action subtle" @click="openReportPost(detailPost)"><Icon name="alert" :size="14" /> 举报帖子</button>
          <button v-if="canChangeVisibility(detailPost)" class="post-action subtle" @click="toggleVisibility(detailPost)">
            <Icon :name="detailPost.visibility === 'PRIVATE' ? 'eye' : 'lock'" :size="14" />
            {{ detailPost.visibility === 'PRIVATE' ? '设为所有用户可见' : `设为${visibilityLabel(detailPost)}` }}
          </button>
          <button v-if="canDeletePost(detailPost)" class="post-action danger" @click="askDeletePost(detailPost)"><Icon name="trash" :size="14" /> 删除帖子</button>
          <span class="grow"></span>
          <button v-if="canAskAi()" class="btn btn-sm btn-primary ai-answer-btn" :disabled="aiBusy" @click="askAi">
            <Icon name="sparkles" :size="14" /> {{ aiBusy ? 'AI 思考中…' : '请 AI 回答' }}
          </button>
          <span v-if="detailPost.postType === 'question' && detailPost.userId === currentUserId && detailPost.aiAnswered" class="small muted">你可以删除 AI 回答后重新选择</span>
          <span v-if="detailPost.postType === 'question' && detailPost.userId !== currentUserId" class="small muted">AI 回答由提问者本人选择</span>
        </div>

        <div v-if="detailPost.postType === 'question' && detailLoading" class="loading-block"><span class="spinner"></span> 加载回答…</div>

        <div class="comment-section">
          <div class="comment-head">
            <b>{{ detailPost.postType === 'question' ? '回答' : '评论' }}（{{ detailPost.comments?.length || 0 }}）</b>
            <span class="small muted">友善交流，互相帮助</span>
          </div>
          <div v-if="!detailPost.comments?.length" class="comment-empty">
            {{ detailPost.postType === 'question' ? '还没有人回答，来写下你的思路吧。' : '还没有评论，来说点什么吧。' }}
          </div>
          <div
            v-for="comment in detailPost.comments || []"
            :id="`community-comment-${comment.commentId}`"
            :key="comment.commentId"
            class="comment-item"
            :class="{ ai: comment.commentType === 'ai', 'comment-highlight': highlightCommentId === comment.commentId }"
          >
            <div class="comment-avatar" :class="{ ai: comment.commentType === 'ai' }">
              <Icon v-if="comment.commentType === 'ai'" name="sparkles" :size="16" />
              <img v-else-if="comment.authorAvatar" :src="comment.authorAvatar" alt="头像" />
              <span v-else>{{ (comment.authorName || '同学').slice(0, 1) }}</span>
            </div>
            <div class="grow" style="min-width: 0">
              <div class="comment-author-row">
                <b>{{ comment.authorName || '同学' }}</b>
                <span v-if="comment.commentType === 'ai'" class="chip ai-chip">AI 回答</span>
                <span v-if="comment.aiModel" class="small muted">{{ comment.aiModel }}</span>
                <span class="small muted">{{ formatDateTime(comment.createTime) }}</span>
              </div>
              <div class="comment-content">{{ comment.content }}</div>
              <div class="comment-actions">
                <button v-if="comment.commentType !== 'ai'" class="mini-action" :class="{ on: comment.liked }" :disabled="busyKey === `comment-like-${comment.commentId}`" @click="toggleCommentLike(comment)">
                  <Icon name="thumbUp" :size="12" /> {{ comment.liked ? '已赞' : '点赞' }} {{ comment.likeCount || 0 }}
                </button>
                <span v-else class="small muted">这是提问者选择的 AI 回答，不接受点赞</span>
                <button v-if="canDeleteComment(comment)" class="mini-action danger" @click="askDeleteComment(comment)"><Icon name="trash" :size="12" /> 删除</button>
                <button v-if="canReportComment(comment)" class="mini-action" @click="openReportComment(comment)"><Icon name="alert" :size="12" /> 举报</button>
              </div>
            </div>
          </div>

          <div class="comment-compose">
            <textarea v-model="newComment" class="textarea" rows="3" maxlength="1000" :placeholder="detailPost.postType === 'question' ? '写下你的回答，帮助这位同学…' : '写下你的评论…'"></textarea>
            <div class="row" style="justify-content: flex-end; margin-top: 8px">
              <button class="btn btn-primary btn-sm" :disabled="commentSaving || !newComment.trim()" @click="submitComment">
                {{ commentSaving ? '发布中…' : (detailPost.postType === 'question' ? '发布回答' : '发布评论') }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </ModalDialog>

    <!-- 发布问题 / 分享资料 -->
    <ModalDialog v-model:open="composerOpen" :title="composerTitle" width="620px">
      <div class="col" style="gap: 12px">
        <label class="field">
          <span>{{ composerType === 'question' ? '问题标题' : '分享标题' }}</span>
          <input v-model="composerForm.title" class="input" maxlength="100" :placeholder="composerType === 'question' ? '用一句话说清你的问题（2~100 字）' : '给这份资料起一个容易搜索的标题'" />
        </label>
        <label class="field">
          <span>{{ composerType === 'question' ? '补充描述（可选）' : '资料简介（可选）' }}</span>
          <textarea v-model="composerForm.content" class="textarea" rows="5" maxlength="2000" :placeholder="composerType === 'question' ? '可以说明你的理解、卡住的地方、相关课程或希望得到的解答方向。' : '可以说明这份资料适合复习什么、包含哪些章节，方便其他同学判断是否需要下载。'"></textarea>
          <span class="small muted">{{ composerForm.content.length }} / 2000</span>
        </label>
        <template v-if="composerType === 'resource'">
          <label class="field">
            <span>选择个人资料（仅显示自己已解析完成的个人资料）</span>
            <select v-model="composerForm.docId" class="select">
              <option value="">{{ myDocsLoading ? '加载个人资料中…' : (myReadyDocs.length ? '请选择要分享的资料' : '暂无可分享的个人资料') }}</option>
              <option v-for="doc in myReadyDocs" :key="doc.docId" :value="String(doc.docId)">{{ doc.fileName }}（{{ doc.course || '未分类' }} · {{ formatFileSize(doc.fileSize) }}）</option>
            </select>
          </label>
          <div class="answer-box" style="margin: 0">
            <div class="small" style="line-height: 1.7">分享的是你个人资料库中的原始文件，其他同学可以在社区中下载。默认数据库（共享资料库）由管理员维护，不在个人资料分享范围；资料被分享后请保持原文件可用。</div>
          </div>
        </template>
      </div>
      <template #footer>
        <button class="btn" @click="composerOpen = false">取消</button>
        <button class="btn btn-primary" :disabled="composerSaving" @click="submitPost">{{ composerSaving ? '提交中…' : (composerType === 'question' ? '发布问题' : '发布分享') }}</button>
      </template>
    </ModalDialog>

    <!-- 删除确认 -->
    <ModalDialog v-model:open="deleteOpen" title="删除确认" width="440px">
      <p style="line-height: 1.8">确定删除{{ deleteTarget?.label }}吗？删除后不可恢复{{ deleteTarget?.kind === 'post' ? '，帖子下的回答、评论和点赞也会一并删除' : '' }}。</p>
      <template #footer>
        <button class="btn" @click="deleteOpen = false">取消</button>
        <button class="btn btn-danger" :disabled="deleteBusy" @click="confirmDelete">{{ deleteBusy ? '删除中…' : '确认删除' }}</button>
      </template>
    </ModalDialog>

    <ModalDialog v-model:open="reportOpen" title="举报内容" width="520px">
      <div v-if="reportTarget" class="col" style="gap: 12px">
        <div class="answer-box" style="margin: 0">
          <div class="label">{{ reportTarget.targetType === 'POST' ? '被举报帖子' : '被举报评论' }} · {{ reportTarget.author }}</div>
          <div class="text" style="white-space: pre-wrap">{{ reportTarget.excerpt || '—' }}</div>
        </div>
        <label class="field">
          <span>举报理由</span>
          <select v-model="reportForm.reason" class="select">
            <option value="">请选择举报理由</option>
            <option v-for="reason in REPORT_REASONS" :key="reason" :value="reason">{{ reason }}</option>
          </select>
        </label>
        <label class="field">
          <span>补充说明（可选）</span>
          <textarea v-model="reportForm.detail" class="textarea" rows="3" maxlength="500" placeholder="可以说明具体问题，便于管理员核实"></textarea>
        </label>
        <div class="small muted">举报会提交给管理员审核；请如实描述，不要重复提交。</div>
      </div>
      <template #footer>
        <button class="btn" @click="reportOpen = false">取消</button>
        <button class="btn btn-primary" :disabled="reportSaving" @click="submitReport">{{ reportSaving ? '提交中…' : '提交举报' }}</button>
      </template>
    </ModalDialog>
  </div>
</template>

<style scoped>
.eyebrow { display: inline-flex; align-items: center; gap: 6px; color: var(--primary-600); font-size: 11.5px; font-weight: 750; letter-spacing: .06em; }
.community-hero { background: linear-gradient(135deg, #ffffff 0%, #f8f8ff 60%, #f4f6ff 100%); }
.community-resource-btn { border-color: #b8e4d1; color: #14724b; background: #f4fbf7; }
.community-resource-btn:hover { border-color: #87d2b2; background: #eaf8f1; }
.community-head { flex-wrap: wrap; gap: 10px; }
.post-feed { display: flex; flex-direction: column; }
.post-card { padding: 15px 18px; border-bottom: 1px solid var(--line); }
.post-card:last-child { border-bottom: 0; }
.post-top { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
.post-avatar, .comment-avatar { width: 34px; height: 34px; flex-shrink: 0; border-radius: 11px; overflow: hidden; display: grid; place-items: center; background: #eceefb; color: var(--primary-600); font-weight: 700; font-size: 13px; }
.post-avatar img, .comment-avatar img { width: 100%; height: 100%; object-fit: cover; }
.comment-avatar { width: 29px; height: 29px; border-radius: 9px; font-size: 12px; }
.comment-avatar.ai { background: #eef4ff; color: #3972ba; }
.post-author { font-size: 13px; font-weight: 700; color: var(--text-1); }
.post-title { margin: 10px 0 6px; font-size: 16px; line-height: 1.55; color: var(--text-1); cursor: pointer; }
.post-title:hover { color: var(--primary-600); }
.post-excerpt { color: var(--text-2); font-size: 13px; line-height: 1.75; white-space: pre-wrap; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.resource-strip { display: flex; align-items: center; gap: 10px; padding: 10px 12px; margin-top: 10px; border: 1px solid #dcefe7; border-radius: 12px; background: #f6fbf8; }
.doc-mini { width: 38px; height: 38px; flex-shrink: 0; border-radius: 9px; display: grid; place-items: center; background: #eaf2ff; color: #356dbe; font-size: 9.5px; font-weight: 800; }
.doc-mini.pdf { background: #fff0ef; color: #c24e43; }
.doc-mini.docx { background: #eaf2ff; color: #356dbe; }
.resource-name { font-size: 13px; font-weight: 650; color: var(--text-1); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.post-actions, .detail-actions { display: flex; align-items: center; flex-wrap: wrap; gap: 7px; margin-top: 11px; padding-top: 10px; border-top: 1px dashed #e9eaf4; }
.post-action { display: inline-flex; align-items: center; gap: 4px; padding: 5px 10px; border: 1px solid var(--line); border-radius: 999px; background: #fff; color: var(--text-2); font-size: 11.8px; cursor: pointer; }
.post-action:hover { border-color: #b7bdf5; color: var(--primary-600); background: #f7f7ff; }
.post-action.on { border-color: #9aa5f7; background: #eef2ff; color: var(--primary-600); font-weight: 700; }
.post-action.subtle { border-color: transparent; color: var(--text-3); }
.post-action.danger, .mini-action.danger { color: var(--danger); }
.post-action:disabled, .mini-action:disabled { opacity: .65; cursor: default; }
.ai-chip { background: #eef4ff; color: #3370ba; border-color: #d8e6fb; }
.ai-answer-btn { background: linear-gradient(135deg, #4f46e5, #7c6ff3); color: #fff; }
.detail-title { margin: 3px 0 0; font-size: 20px; line-height: 1.55; }
.detail-content { font-size: 13.6px; line-height: 1.85; color: var(--text-2); white-space: pre-wrap; word-break: break-word; }
.detail-resource { margin-top: 0; }
.comment-section { border-top: 1px solid var(--line); padding-top: 13px; }
.comment-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 7px; font-size: 13.5px; }
.comment-empty { padding: 15px 0; color: var(--text-3); font-size: 12.5px; }
.comment-item { display: flex; align-items: flex-start; gap: 9px; padding: 10px 0; border-bottom: 1px dashed #ececf4; }
.comment-item.ai { background: #f8faff; margin: 4px -8px; padding: 11px 8px; border-radius: 10px; border-bottom-color: transparent; }
.comment-highlight { margin-left: -8px; margin-right: -8px; padding-left: 8px; padding-right: 8px; border-radius: 10px; background: #fff7dc; box-shadow: 0 0 0 2px #f1cb62 inset; transition: background .2s ease; }
.comment-author-row { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; font-size: 12.3px; color: var(--text-2); }
.comment-content { margin-top: 5px; white-space: pre-wrap; word-break: break-word; font-size: 13px; line-height: 1.8; color: var(--text-2); }
.comment-actions { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; margin-top: 5px; }
.mini-action { display: inline-flex; align-items: center; gap: 3px; border: 1px solid var(--line); background: #fff; border-radius: 999px; padding: 3px 9px; color: var(--text-2); font-size: 11.5px; cursor: pointer; }
.mini-action.on { border-color: #9aa5f7; background: #eef2ff; color: var(--primary-600); font-weight: 700; }
.mini-action.danger { border-color: transparent; background: transparent; }
.comment-compose { margin-top: 12px; }
@media (max-width: 760px) { .post-card { padding: 13px 12px; } .post-title { font-size: 15px; } .resource-strip { align-items: flex-start; flex-wrap: wrap; } .detail-title { font-size: 18px; } }
</style>
