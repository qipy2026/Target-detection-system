<template>
  <div class="detection-canvas-container" ref="containerRef">
    <img
      :src="imageUrl"
      :style="{ maxWidth: '100%', display: 'block' }"
      @load="onImageLoad"
      ref="imageRef"
      :alt="alt"
    />
    <canvas ref="canvasRef" class="detection-overlay" />
    <div v-if="!detections?.length && loaded" class="no-detection">
      <el-empty description="未检测到目标" :image-size="80" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, nextTick } from 'vue'

interface Detection {
  label: string
  confidence: number
  bbox: [number, number, number, number]
}

const props = defineProps<{
  imageUrl: string
  detections?: Detection[]
  alt?: string
}>()

const emit = defineEmits<{
  loaded: []
}>()

const CLASS_COLORS: Record<string, string> = {
  person: '#FF3838',
  car: '#FF9D97',
  truck: '#FF9D97',
  bus: '#FF9D97',
  bicycle: '#FF9D97',
  motorcycle: '#FF9D97',
  dog: '#FFD701',
  cat: '#FFD701',
  bird: '#FFD701',
  default: '#00C8A0',
}

const containerRef = ref<HTMLElement | null>(null)
const imageRef = ref<HTMLImageElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const loaded = ref(false)

function getColor(label: string): string {
  return CLASS_COLORS[label.toLowerCase()] || CLASS_COLORS.default
}

function drawDetections() {
  const canvas = canvasRef.value
  const img = imageRef.value

  if (!canvas || !img || !props.detections?.length) return

  const rect = img.getBoundingClientRect()
  const scaleX = rect.width / img.naturalWidth
  const scaleY = rect.height / img.naturalHeight

  canvas.width = rect.width
  canvas.height = rect.height

  const ctx = canvas.getContext('2d')
  if (!ctx) return

  ctx.clearRect(0, 0, canvas.width, canvas.height)

  for (const det of props.detections) {
    const [x1, y1, x2, y2] = det.bbox
    const color = getColor(det.label)

    // Draw bounding box
    ctx.strokeStyle = color
    ctx.lineWidth = 2
    ctx.strokeRect(x1 * scaleX, y1 * scaleY, (x2 - x1) * scaleX, (y2 - y1) * scaleY)

    // Draw label background
    const label = `${det.label} ${(det.confidence * 100).toFixed(0)}%`
    ctx.font = '12px sans-serif'
    const textWidth = ctx.measureText(label).width
    const textHeight = 18
    const labelY = Math.max(y1 * scaleY - textHeight, 0)

    ctx.fillStyle = color
    ctx.fillRect(x1 * scaleX, labelY, textWidth + 12, textHeight)

    // Draw label text
    ctx.fillStyle = '#fff'
    ctx.fillText(label, x1 * scaleX + 6, labelY + 14)
  }
}

function onImageLoad() {
  loaded.value = true
  nextTick(() => drawDetections())
  emit('loaded')
}

watch(() => props.detections, () => {
  nextTick(() => drawDetections())
}, { deep: true })

watch(() => props.imageUrl, () => {
  loaded.value = false
})
</script>

<style scoped>
.detection-canvas-container {
  position: relative;
  display: inline-block;
  max-width: 100%;
  background: #f0f2f5;
  border-radius: 6px;
  overflow: hidden;
}

.detection-overlay {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
}

.no-detection {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
}
</style>
