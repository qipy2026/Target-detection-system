<template>
  <router-view />
</template>

<script setup lang="ts">
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
// Try to restore auth state from localStorage on app start
authStore.init()
</script>
