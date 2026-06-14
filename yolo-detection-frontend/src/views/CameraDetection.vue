<template>
  <div class="camera-detection">
    <div class="page-header">
      <h2>摄像头实时检测</h2>
      <p class="page-desc">通过浏览器调用摄像头，实时进行目标检测</p>
    </div>

    <el-row :gutter="24">
      <el-col :xs="24" :md="16">
        <div class="camera-container card">
          <!-- Camera view -->
          <div v-if="cameraActive" class="camera-view">
            <video ref="videoRef" autoplay playsinline muted />
            <canvas ref="overlayRef" class="detection-overlay" />
            <div v-if="!wsConnected" class="connection-status disconnected">
              未连接服务器
            </div>
          </div>

          <!-- Camera off -->
          <div v-else class="camera-off">
            <el-icon :size="64" color="#c0c4cc"><Monitor /></el-icon>
            <p class="off-text">摄像头已关闭</p>
            <el-button type="primary" size="large" @click="startCamera">
              <el-icon><VideoCamera /></el-icon> 开启摄像头
            </el-button>
          </div>

          <!-- Controls -->
          <div v-if="cameraActive" class="camera-controls">
            <el-button
              :type="isCapturing ? 'danger' : 'primary'"
              @click="isCapturing ? stopCapture() : startCapture()"
            >
              <el-icon>
                <VideoPause v-if="isCapturing" />
                <VideoPlay v-else />
              </el-icon>
              {{ isCapturing ? '暂停检测' : '开始检测' }}
            </el-button>
            <el-button @click="stopCamera" type="info">
              <el-icon><SwitchButton /></el-icon> 关闭摄像头
            </el-button>
            <span class="target-badge" v-if="currentCount > 0">
              当前: {{ currentCount }} 个目标
            </span>
          </div>
        </div>

        <!-- AI Alert -->
        <el-alert
          v-if="alertMessage"
          :title="alertMessage"
          type="warning"
          show-icon
          :closable="true"
          @close="alertMessage = ''"
          class="alert-bar"
        />
      </el-col>

      <el-col :xs="24" :md="8">
        <!-- Settings -->
        <div class="card settings-panel">
          <h3 class="section-title">参数设置</h3>
          <el-form label-position="top" size="small">
            <el-form-item label="检测模型">
              <el-select v-model="modelName" style="width: 100%" @change="updateConfig">
                <el-option v-for="m in models" :key="m.name" :label="m.name" :value="m.name" />
              </el-select>
            </el-form-item>
            <el-form-item label="置信度阈值">
              <div class="slider-with-value">
                <el-slider v-model="confidence" :min="0" :max="1" :step="0.05" @change="updateConfig" />
                <span class="slider-value">{{ confidence.toFixed(2) }}</span>
              </div>
            </el-form-item>
          </el-form>
        </div>

        <!-- Real-time detections -->
        <div class="card detections-panel" v-if="currentDetections.length > 0">
          <h3 class="section-title">
            实时检测目标
            <span class="count-badge">{{ currentCount }}</span>
          </h3>
          <div class="detection-list">
            <div
              v-for="(det, idx) in currentDetections"
              :key="idx"
              class="detection-item"
            >
              <span class="det-label" :style="{ background: getColor(det.label) }">
                {{ det.label }}
              </span>
              <span class="det-conf">
                {{ (det.confidence * 100).toFixed(0) }}%
              </span>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { modelApi } from '@/api/models'
import { useWebSocket } from '@/composables/useWebSocket'
import type { ModelInfo } from '@/api/models'

const CLASS_COLORS: Record<string, string> = {
  person: '#FF3838',
  default: '#00C8A0',
}

const models = ref<ModelInfo[]>([])
const videoRef = ref<HTMLVideoElement | null>(null)
const overlayRef = ref<HTMLCanvasElement | null>(null)
const modelName = ref('yolov11n')
const confidence = ref(0.5)
const cameraActive = ref(false)
const isCapturing = ref(false)
const currentDetections = ref<any[]>([])
const currentCount = ref(0)
const alertMessage = ref('')

let mediaStream: MediaStream | null = null
let captureInterval: number | null = null

const { isConnected: wsConnected, connect, sendFrame, sendConfig, disconnect } = useWebSocket()

onMounted(async () => {
  try {
    const res = await modelApi.getModels()
    models.value = res.data.models
  } catch { /* Use defaults */ }
  connect()
})

onUnmounted(() => {
  stopCamera()
  disconnect()
})

function getColor(label: string): string {
  return CLASS_COLORS[label.toLowerCase()] || CLASS_COLORS.default
}

async function startCamera() {
  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 640 }, height: { ideal: 480 } },
      audio: false,
    })

    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream
    }

    cameraActive.value = true
    startCapture()
  } catch (err) {
    ElMessage.error('无法访问摄像头，请检查权限设置')
  }
}

function stopCamera() {
  stopCapture()

  if (mediaStream) {
    mediaStream.getTracks().forEach(track => track.stop())
    mediaStream = null
  }

  if (videoRef.value) {
    videoRef.value.srcObject = null
  }

  cameraActive.value = false
  currentDetections.value = []
  currentCount.value = 0
}

function startCapture() {
  if (captureInterval) return

  isCapturing.value = true
  captureInterval = window.setInterval(captureFrame, 300)
}

function stopCapture() {
  if (captureInterval) {
    clearInterval(captureInterval)
    captureInterval = null
  }
  isCapturing.value = false
}

function captureFrame() {
  const video = videoRef.value
  const overlay = overlayRef.value

  if (!video || !overlay || video.readyState < 2) return

  const canvas = document.createElement('canvas')
  canvas.width = video.videoWidth
  canvas.height = video.videoHeight
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  ctx.drawImage(video, 0, 0)
  const frameData = canvas.toDataURL('image/jpeg', 0.6)

  sendFrame(frameData, modelName.value, confidence.value)

  // Update overlay size
  overlay.width = video.videoWidth
  overlay.height = video.videoHeight
}

function updateConfig() {
  if (isCapturing.value) {
    sendConfig(modelName.value, confidence.value)
  }
}

// Poll for WebSocket results
let resultPoll: number | null = null

onMounted(() => {
  resultPoll = window.setInterval(() => {
    const ws = useWebSocket()
    if (ws.lastResult.value?.detections) {
      const data = ws.lastResult.value
      currentDetections.value = data.detections || []
      currentCount.value = data.count || 0
      drawOverlay(data.detections || [])
    }
  }, 100)
})

onUnmounted(() => {
  if (resultPoll) clearInterval(resultPoll)
})

function drawOverlay(detections: any[]) {
  const canvas = overlayRef.value
  const video = videoRef.value
  if (!canvas || !video) return

  const ctx = canvas.getContext('2d')
  if (!ctx) return

  ctx.clearRect(0, 0, canvas.width, canvas.height)

  for (const det of detections) {
    const [x1, y1, x2, y2] = det.bbox
    const color = getColor(det.label)

    ctx.strokeStyle = color
    ctx.lineWidth = 2
    ctx.strokeRect(x1, y1, x2 - x1, y2 - y1)

    const label = `${det.label} ${(det.confidence * 100).toFixed(0)}%`
    ctx.font = '12px sans-serif'
    const textWidth = ctx.measureText(label).width

    ctx.fillStyle = color
    ctx.fillRect(x1, Math.max(y1 - 18, 0), textWidth + 12, 18)

    ctx.fillStyle = '#fff'
    ctx.fillText(label, x1 + 6, Math.max(y1 - 4, 14))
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
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.camera-container {
  padding: 0;
  overflow: hidden;
}

.camera-view {
  position: relative;
  background: #000;
  min-height: 360px;
}

.camera-view video {
  width: 100%;
  display: block;
}

.detection-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.connection-status {
  position: absolute;
  bottom: 16px;
  right: 16px;
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 12px;
  color: #fff;
}

.connection-status.disconnected {
  background: #f56c6c;
}

.camera-off {
  min-height: 360px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  background: #fafafa;
}

.off-text {
  font-size: 16px;
  color: #909399;
}

.camera-controls {
  padding: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  border-top: 1px solid #ebeef5;
}

.target-badge {
  margin-left: auto;
  padding: 4px 12px;
  background: #409eff;
  color: #fff;
  border-radius: 12px;
  font-size: 13px;
  font-weight: 600;
}

.alert-bar {
  margin-top: 16px;
}

.settings-panel {
  margin-bottom: 16px;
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

.count-badge {
  background: #409eff;
  color: #fff;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
}

.detection-list {
  max-height: 300px;
  overflow-y: auto;
}

.detection-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}

.det-label {
  padding: 2px 8px;
  border-radius: 4px;
  color: #fff;
  font-size: 12px;
  font-weight: 600;
}

.det-conf {
  font-size: 13px;
  color: #606266;
  font-weight: 600;
}
</style>
