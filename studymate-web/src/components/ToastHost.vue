<script setup>
import Icon from './Icon.vue'
import { dismissToast, toasts } from '../utils/toast'

const ICON_NAME = { success: 'check', error: 'alert', info: 'info' }
</script>

<template>
  <teleport to="body">
    <div class="toast-wrap">
      <transition-group name="toast">
        <div
          v-for="item in toasts"
          :key="item.id"
          class="toast"
          :class="item.type"
          role="status"
          @click="dismissToast(item.id)"
        >
          <span class="toast-icon" :style="{ color: item.type === 'error' ? 'var(--danger)' : item.type === 'success' ? 'var(--success)' : 'var(--info)' }">
            <Icon :name="ICON_NAME[item.type] || 'info'" :size="18" />
          </span>
          <span>{{ item.message }}</span>
        </div>
      </transition-group>
    </div>
  </teleport>
</template>
