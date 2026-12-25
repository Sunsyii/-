<script setup>
import Icon from './Icon.vue'

defineProps({
  icon: { type: String, default: 'inbox' },
  title: { type: String, default: '暂无数据' },
  hint: { type: String, default: '' }
})
</script>

<template>
  <div class="empty">
    <div class="empty-icon"><Icon :name="icon" :size="26" /></div>
    <h4>{{ title }}</h4>
    <p v-if="hint">{{ hint }}</p>
    <slot />
  </div>
</template>
