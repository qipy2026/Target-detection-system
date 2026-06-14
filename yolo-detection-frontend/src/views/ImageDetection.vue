<template>
  <div class="image-detection">
    <div class="page-header">
      <h2>图片目标检测</h2>
      <p class="page-desc">上传图片，使用 YOLO 模型进行目标检测，并利用 AI 分析检测结果</p>
    </div>

    <el-row :gutter="24">
      <!-- Left: Control panel -->
      <el-col :xs="24" :md="8">
        <div class="control-panel card">
          <h3 class="section-title">上传图片</h3>
          <ImageUploader
            :disabled="detecting"
            accept="image/jpeg,image/png,image/bmp"
            @file-selected="onFileSelected"
            @file-removed="onFileRemoved"
            @error="onUploadError"
          />

          <el-divider />

          <h3 class="section-title">检测参数</h3>
          <el-form label-position="top" size="small">
            <el-form-item label="检测模型">
              <el-select v-model="modelName" style="width: 100%" :disabled="detecting">
                <el-option
                  v-for="m in models"
                  :key="m.name"
                  :label="m.name"
                  :value="m.name"
                />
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
            :icon="Search"
            :loading="detecting"
            :disabled="!selectedFile"
            class="detect-btn"
            @click="startDetection"
          >
            {{ detecting ? '检测中...' : '开始检测' }}
          </el-button>
        </div>
      </el-col>

      <!-- Right: Results -->
      <el-col :xs="24" :md="16">
        <div class="result-area">
          <!-- Detection canvas -->
          <div v-if="resultImageUrl" class="card result-card">
            <h3 class="section-title">检测结果</h3>
            <DetectionCanvas
              :image-url="resultImageUrl"
              :detections="detections"
            />
          </div>
          <div v-else class="card placeholder-card">
            <el-empty description="上传图片并点击「开始检测」" :image-size="100" />
          </div>

          <!-- Detection result table -->
          <DetectionResultPanel
            v-if="detections.length > 0"
            :detections="detections"
          />

          <!-- AI Summary -->
          <AIChatPanel
            v-if="historyId"
            mode="summary"
            :detection-id="historyId"
            ref="aiPanelRef"
          />
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { modelApi } from '@/api/models'
import { detectionApi } from '@/api/detection'
import { useAuthStore } from '@/stores/auth'
import type { ModelInfo } from '@/api/models'
import ImageUploader from '@/components/ImageUploader.vue'
import DetectionCanvas from '@/components/DetectionCanvas.vue'
import DetectionResultPanel from '@/components/DetectionResultPanel.vue'
import AIChatPanel from '@/components/AIChatPanel.vue'

const authStore = useAuthStore()

const models = ref<ModelInfo[]>([])
const selectedFile = ref<File | null>(null)
const modelName = ref('yolov11n')
const confidence = ref(0.5)
const iou = ref(0.45)
const detecting = ref(false)

const resultImageUrl = ref('')
const detections = ref<any[]>([])
const historyId = ref<number | null>(null)
const aiPanelRef = ref<any>(null)

onMounted(async () => {
  try {
    const res = await modelApi.getModels()
    models.value = res.data.models
    if (authStore.user?.profile.default_model) {
      modelName.value = authStore.user.profile.default_model
    }
    if (authStore.user?.profile.default_confidence) {
      confidence.value = authStore.user.profile.default_confidence
    }
    if (authStore.user?.profile.default_iou) {
      iou.value = authStore.user.profile.default_iou
    }
  } catch {
    // Use defaults
  }
})

function onFileSelected(file: File) {
  selectedFile.value = file
  resultImageUrl.value = ''
  detections.value = []
  historyId.value = null
}

function onFileRemoved() {
  selectedFile.value = null
  resultImageUrl.value = ''
  detections.value = []
  historyId.value = null
}

function onUploadError(msg: string) {
  ElMessage.error(msg)
}

async function startDetection() {
  if (!selectedFile.value) return

  detecting.value = true
  try {
    const res = await detectionApi.detectImage(selectedFile.value, {
      model: modelName.value,
      conf: confidence.value,
      iou: iou.value,
    })

    detections.value = res.data.detections
    resultImageUrl.value = res.data.annotated_url
    historyId.value = res.data.history_id

    ElMessage.success(
      `检测完成！共检测到 ${res.data.count} 个目标。`
    )

    // Auto-generate AI summary
    if (historyId.value) {
      setTimeout(() => {
        aiPanelRef.value?.generateSummary()
      }, 500)
    }
  } catch {
    ElMessage.error('检测失败，请重试')
  } finally {
    detecting.value = false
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

.detect-btn {
  width: 100%;
  margin-top: 16px;
}

.result-area {
  min-height: 400px;
}

.result-card {
  margin-bottom: 0;
}

.placeholder-card {
  min-height: 400px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
