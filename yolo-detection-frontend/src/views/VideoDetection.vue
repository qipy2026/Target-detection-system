<template>
  <div class="video-detection">
    <div class="page-header">
      <h2>视频目标检测</h2>
      <p class="page-desc">上传视频文件，系统将通过 Celery 异步任务进行逐帧检测</p>
    </div>

    <el-row :gutter="24">
      <el-col :xs="24" :md="8">
        <div class="control-panel card">
          <h3 class="section-title">上传视频</h3>

          <div
            class="upload-zone"
            @dragover.prevent="dragover = true"
            @dragleave="dragover = false"
            @drop.prevent="onDrop"
            @click="selectFile"
            :class="{ 'is-dragover': dragover }"
          >
            <el-icon :size="48" color="#c0c4cc"><VideoCamera /></el-icon>
            <p class="upload-text">{{ selectedFile ? selectedFile.name : '点击或拖拽视频文件到此区域' }}</p>
            <p class="upload-hint">支持 MP4/AVI/MOV 格式，最大 500MB</p>
          </div>

          <input ref="inputRef" type="file" accept="video/mp4,video/avi,video/quicktime" style="display: none" @change="onFileChange" />

          <div v-if="selectedFile" class="file-info">
            <el-tag type="primary">已选择: {{ selectedFile.name }}</el-tag>
          </div>

          <el-divider />

          <h3 class="section-title">检测参数</h3>
          <el-form label-position="top" size="small">
            <el-form-item label="检测模型">
              <el-select v-model="modelName" style="width: 100%">
                <el-option v-for="m in models" :key="m.name" :label="m.name" :value="m.name" />
              </el-select>
            </el-form-item>
            <el-form-item label="置信度阈值">
              <div class="slider-with-value">
                <el-slider v-model="confidence" :min="0" :max="1" :step="0.05" />
                <span class="slider-value">{{ confidence.toFixed(2) }}</span>
              </div>
            </el-form-item>
            <el-form-item label="IoU 阈值">
              <div class="slider-with-value">
                <el-slider v-model="iou" :min="0" :max="1" :step="0.05" />
                <span class="slider-value">{{ iou.toFixed(2) }}</span>
              </div>
            </el-form-item>
          </el-form>

          <el-button
            type="primary"
            size="large"
            :icon="VideoPlay"
            :loading="submitting"
            :disabled="!selectedFile"
            class="submit-btn"
            @click="submitVideo"
          >
            {{ submitting ? '提交中...' : '提交检测' }}
          </el-button>
        </div>
      </el-col>

      <el-col :xs="24" :md="16">
        <div class="result-area">
          <!-- Task submitted -->
          <div v-if="taskSubmitted" class="card task-card">
            <el-result
              icon="success"
              title="任务已提交"
              :sub-title="`任务 ID: ${detectionId}`"
            >
              <template #extra>
                <p class="task-hint">视频正在后台处理中，请稍后在「检测历史」中查看结果。</p>
                <el-button type="primary" @click="$router.push('/history')">
                  前往检测历史
                </el-button>
              </template>
            </el-result>
          </div>

          <!-- Placeholder -->
          <div v-else class="card placeholder-card">
            <el-empty description="上传视频并提交检测任务" :image-size="100" />
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { VideoPlay } from '@element-plus/icons-vue'
import { modelApi } from '@/api/models'
import { detectionApi } from '@/api/detection'
import type { ModelInfo } from '@/api/models'

const models = ref<ModelInfo[]>([])
const inputRef = ref<HTMLInputElement | null>(null)
const dragover = ref(false)
const selectedFile = ref<File | null>(null)
const modelName = ref('yolov11n')
const confidence = ref(0.5)
const iou = ref(0.45)
const submitting = ref(false)

const taskSubmitted = ref(false)
const detectionId = ref<number | null>(null)

onMounted(async () => {
  try {
    const res = await modelApi.getModels()
    models.value = res.data.models
  } catch { /* Use defaults */ }
})

function selectFile() {
  inputRef.value?.click()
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
  const ext = file.name.split('.').pop()?.toLowerCase()
  if (!ext || !['mp4', 'avi', 'mov', 'mkv'].includes(ext)) {
    ElMessage.error('不支持的文件格式')
    return
  }
  if (file.size > 500 * 1024 * 1024) {
    ElMessage.error('视频大小不能超过 500MB')
    return
  }
  selectedFile.value = file
  taskSubmitted.value = false
}

async function submitVideo() {
  if (!selectedFile.value) return

  submitting.value = true
  try {
    const res = await detectionApi.detectVideo(selectedFile.value, {
      model: modelName.value,
      conf: confidence.value,
      iou: iou.value,
    })

    detectionId.value = res.data.detection_id
    taskSubmitted.value = true
    ElMessage.success('视频检测任务已提交')
  } catch {
    ElMessage.error('提交失败，请重试')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  font-size: 20px;
  margin-bottom: 8px;
}

.page-desc {
  font-size: 14px;
  color: #909399;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 16px;
}

.control-panel {
  position: sticky;
  top: 24px;
}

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

.file-info {
  margin-top: 12px;
}

.slider-with-value {
  display: flex;
  align-items: center;
  gap: 12px;
}

.slider-with-value .el-slider {
  flex: 1;
}

.slider-value {
  min-width: 40px;
  text-align: right;
  font-size: 14px;
  font-weight: 600;
  color: #409eff;
}

.submit-btn {
  width: 100%;
  margin-top: 16px;
}

.result-area {
  min-height: 400px;
}

.task-card {
  min-height: 300px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.task-hint {
  font-size: 14px;
  color: #909399;
  margin-bottom: 16px;
}

.placeholder-card {
  min-height: 400px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
