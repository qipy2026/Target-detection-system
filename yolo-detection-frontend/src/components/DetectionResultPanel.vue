<template>
  <div class="result-panel card">
    <div class="panel-header">
      <h3 class="panel-title">
        <el-icon><List /></el-icon>
        检测结果
      </h3>
      <span class="target-count">共 {{ detections.length }} 个目标</span>
    </div>

    <div v-if="detections.length === 0" class="empty-result">
      <el-empty description="暂无检测结果" :image-size="60" />
    </div>

    <el-table
      v-else
      :data="detections"
      stripe
      size="small"
      max-height="400"
      style="width: 100%"
    >
      <el-table-column prop="label" label="类别" width="120">
        <template #default="{ row }">
          <el-tag :color="getColor(row.label)" style="color: #fff; border: none">
            {{ row.label }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="confidence" label="置信度" width="120">
        <template #default="{ row }">
          <span :class="{ 'low-confidence': row.confidence < 0.5 }">
            {{ (row.confidence * 100).toFixed(1) }}%
          </span>
        </template>
      </el-table-column>
      <el-table-column label="位置">
        <template #default="{ row }">
          <code class="bbox-coords">
            ({{ row.bbox[0].toFixed(0) }}, {{ row.bbox[1].toFixed(0) }}) -
            ({{ row.bbox[2].toFixed(0) }}, {{ row.bbox[3].toFixed(0) }})
          </code>
        </template>
      </el-table-column>
    </el-table>

    <div v-if="detections.length > 0" class="panel-actions">
      <el-button size="small" @click="copyResult">
        <el-icon><CopyDocument /></el-icon> 复制结果
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { List, CopyDocument } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

interface Detection {
  label: string
  confidence: number
  bbox: [number, number, number, number]
}

const props = defineProps<{
  detections: Detection[]
}>()

const CLASS_COLORS: Record<string, string> = {
  person: '#FF3838',
  default: '#00C8A0',
}

function getColor(label: string): string {
  return CLASS_COLORS[label.toLowerCase()] || CLASS_COLORS.default
}

function copyResult() {
  const text = JSON.stringify(props.detections, null, 2)
  navigator.clipboard.writeText(text).then(() => {
    ElMessage.success('已复制到剪贴板')
  }).catch(() => {
    ElMessage.error('复制失败')
  })
}
</script>

<style scoped>
.result-panel {
  margin-top: 16px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.panel-title {
  font-size: 16px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
}

.target-count {
  font-size: 14px;
  color: #409eff;
  font-weight: 600;
}

.low-confidence {
  color: #e6a23c;
}

.bbox-coords {
  font-size: 12px;
  font-family: 'Menlo', 'Consolas', monospace;
  color: #606266;
}

.empty-result {
  padding: 20px 0;
}

.panel-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}
</style>
