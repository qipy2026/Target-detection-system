<template>
  <div
    class="upload-zone"
    @dragover.prevent="dragover = true"
    @dragleave="dragover = false"
    @drop.prevent="onDrop"
    @click="selectFile"
    :class="{ 'is-dragover': dragover, 'is-disabled': disabled }"
  >
    <el-icon :size="48" color="#c0c4cc"><UploadFilled /></el-icon>
    <p class="upload-text">{{ previewUrl ? fileName : '点击或拖拽文件到此区域' }}</p>
    <p class="upload-hint">支持 JPG/PNG/BMP 格式，最大 10MB</p>
  </div>

  <input
    ref="inputRef"
    type="file"
    :accept="accept"
    style="display: none"
    @change="onFileChange"
  />

  <!-- Preview -->
  <div v-if="previewUrl" class="preview-container">
    <img :src="previewUrl" class="preview-image" :alt="fileName" />
    <el-button size="small" type="danger" :icon="Delete" circle @click="removeFile" />
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Delete } from '@element-plus/icons-vue'

const props = withDefaults(defineProps<{
  accept?: string
  maxSize?: number
  disabled?: boolean
}>(), {
  accept: 'image/jpeg,image/png,image/bmp',
  maxSize: 10 * 1024 * 1024,
})

const emit = defineEmits<{
  fileSelected: [file: File]
  fileRemoved: []
  error: [message: string]
}>()

const inputRef = ref<HTMLInputElement | null>(null)
const dragover = ref(false)
const previewUrl = ref<string | null>(null)
const fileName = ref<string>('')

function selectFile() {
  if (!props.disabled) {
    inputRef.value?.click()
  }
}

function onDrop(event: DragEvent) {
  dragover.value = false
  const file = event.dataTransfer?.files[0]
  if (file) validateAndSet(file)
}

function onFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (file) validateAndSet(file)
  target.value = ''
}

function validateAndSet(file: File) {
  if (!props.accept.includes(file.type) && !file.name.match(/\.(jpg|jpeg|png|bmp)$/i)) {
    emit('error', '不支持的文件格式')
    return
  }

  if (file.size > props.maxSize) {
    emit('error', `文件大小不能超过 ${props.maxSize / 1024 / 1024}MB`)
    return
  }

  fileName.value = file.name

  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
  }
  previewUrl.value = URL.createObjectURL(file)

  emit('fileSelected', file)
}

function removeFile() {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
  }
  previewUrl.value = null
  fileName.value = ''
  emit('fileRemoved')
}
</script>

<style scoped>
.upload-zone {
  border: 2px dashed #dcdfe6;
  border-radius: 8px;
  padding: 32px 16px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  background: #fafafa;
}

.upload-zone:hover,
.upload-zone.is-dragover {
  border-color: #409eff;
  background: rgba(64, 158, 255, 0.05);
}

.upload-zone.is-disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.upload-text {
  font-size: 14px;
  color: #606266;
  margin-top: 12px;
}

.upload-hint {
  font-size: 12px;
  color: #909399;
  margin-top: 8px;
}

.preview-container {
  margin-top: 16px;
  position: relative;
  display: inline-block;
}

.preview-image {
  max-width: 100%;
  max-height: 300px;
  border-radius: 4px;
  border: 1px solid #ebeef5;
}

.preview-container .el-button {
  position: absolute;
  top: 8px;
  right: 8px;
}
</style>
