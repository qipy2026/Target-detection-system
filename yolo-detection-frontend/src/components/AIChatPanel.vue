<template>
  <div class="ai-panel card">
    <div class="ai-header">
      <el-icon :size="20" color="#409eff"><MagicStick /></el-icon>
      <span>AI 智能分析</span>
    </div>

    <!-- Summary mode -->
    <div v-if="mode === 'summary'" class="ai-summary">
      <div v-if="summaryLoading" class="ai-loading">
        <el-icon class="is-loading" :size="20"><Loading /></el-icon>
        <span>AI 正在分析检测结果...</span>
      </div>
      <div v-else-if="summary" class="summary-content">
        <p>{{ summary }}</p>
        <div class="summary-actions">
          <el-tooltip content="重新生成" placement="top">
            <el-button :icon="Refresh" circle size="small" @click="$emit('generateSummary')" />
          </el-tooltip>
          <el-tooltip content="复制" placement="top">
            <el-button :icon="CopyDocument" circle size="small" @click="copyText(summary)" />
          </el-tooltip>
        </div>
      </div>
      <div v-else class="ai-placeholder">
        <p>点击下方按钮，AI 将为您总结检测结果</p>
        <el-button type="primary" :icon="MagicStick" @click="$emit('generateSummary')" round>
          生成 AI 总结
        </el-button>
      </div>
    </div>

    <!-- QA mode -->
    <div v-else-if="mode === 'qa'" class="ai-qa">
      <div class="qa-messages" ref="messagesRef">
        <div v-for="(msg, idx) in messages" :key="idx"
          :class="['message', msg.role === 'user' ? 'message-user' : 'message-ai']">
          <div class="message-content">{{ msg.content }}</div>
        </div>
        <div v-if="qaLoading" class="message message-ai">
          <div class="message-content thinking">
            <el-icon class="is-loading"><Loading /></el-icon>
            思考中...
          </div>
        </div>
      </div>
      <div class="qa-input">
        <el-input
          v-model="question"
          placeholder="输入您的问题..."
          size="large"
          @keyup.enter="sendQuestion"
          :disabled="qaLoading"
        >
          <template #append>
            <el-button @click="sendQuestion" :disabled="!question.trim() || qaLoading">
              <el-icon><Promotion /></el-icon>
            </el-button>
          </template>
        </el-input>
      </div>
      <div class="qa-hint">
        <p class="hint-text">例如："上周检测到多少次车辆？" "找出所有包含 person 的图片"</p>
      </div>
    </div>

    <!-- Report mode -->
    <div v-else-if="mode === 'report'" class="ai-report">
      <div class="report-form">
        <el-form :model="reportForm" label-width="80px" size="small">
          <el-form-item label="开始日期">
            <el-date-picker v-model="reportForm.startDate" type="date" placeholder="选择日期" />
          </el-form-item>
          <el-form-item label="结束日期">
            <el-date-picker v-model="reportForm.endDate" type="date" placeholder="选择日期" />
          </el-form-item>
          <el-form-item label="检测类型">
            <el-select v-model="reportForm.type" placeholder="全部" clearable>
              <el-option label="全部" value="" />
              <el-option label="图片" value="image" />
              <el-option label="视频" value="video" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :icon="Document" @click="generateReport" :loading="reportLoading">
              生成报告
            </el-button>
          </el-form-item>
        </el-form>
      </div>
      <div v-if="reportContent" class="report-content">
        <div class="report-text" v-html="renderedReport"></div>
        <div class="report-actions">
          <el-button size="small" :icon="CopyDocument" @click="copyText(reportContent)">复制</el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import {
  MagicStick, Loading, Refresh, CopyDocument,
  Promotion, Document
} from '@element-plus/icons-vue'
import { llmApi } from '@/api/llm'

const props = defineProps<{
  mode: 'summary' | 'qa' | 'report'
  detectionId?: number | null
}>()

const emit = defineEmits<{
  generateSummary: []
}>()

// Summary
const summary = ref('')
const summaryLoading = ref(false)
const summaryTaskId = ref<string | null>(null)

// QA
const question = ref('')
const messages = ref<Array<{ role: string; content: string }>>([])
const qaLoading = ref(false)
const messagesRef = ref<HTMLElement | null>(null)

// Report
const reportForm = ref({
  startDate: null as Date | null,
  endDate: null as Date | null,
  type: '',
})
const reportLoading = ref(false)
const reportContent = ref('')

// Summary generation
watch(() => props.detectionId, () => {
  summary.value = ''
})

async function generateSummary() {
  if (!props.detectionId) {
    ElMessage.warning('请先完成检测')
    return
  }

  summaryLoading.value = true
  try {
    const res = await llmApi.generateSummary(props.detectionId)
    summaryTaskId.value = res.data.task_id
    pollTaskResult(res.data.task_id, 'summary')
  } catch {
    summaryLoading.value = false
  }
}

async function pollTaskResult(taskId: string, type: string) {
  const maxAttempts = 30
  for (let i = 0; i < maxAttempts; i++) {
    await new Promise(r => setTimeout(r, 2000))
    try {
      const res = await llmApi.getTaskResult(taskId)
      if (res.data.status === 'SUCCESS') {
        if (type === 'summary') {
          summary.value = res.data.result?.summary || res.data.result || ''
          summaryLoading.value = false
        } else if (type === 'qa') {
          const answer = res.data.result?.answer || ''
          messages.value.push({ role: 'assistant', content: answer })
          qaLoading.value = false
        } else if (type === 'report') {
          reportContent.value = res.data.result?.report || ''
          reportLoading.value = false
        }
        return
      } else if (res.data.status === 'FAILURE') {
        ElMessage.error('AI 服务处理失败，请稍后重试')
        summaryLoading.value = false
        qaLoading.value = false
        reportLoading.value = false
        return
      }
    } catch {
      // Continue polling
    }
  }
  ElMessage.warning('AI 处理超时，请稍后查看')
  summaryLoading.value = false
  qaLoading.value = false
  reportLoading.value = false
}

// QA
async function sendQuestion() {
  if (!question.value.trim() || qaLoading.value) return

  const q = question.value
  question.value = ''

  messages.value.push({ role: 'user', content: q })
  qaLoading.value = true

  try {
    const res = await llmApi.askQuestion(q)
    pollTaskResult(res.data.task_id, 'qa')
  } catch {
    qaLoading.value = false
  }

  nextTick(() => {
    messagesRef.value?.scrollTo({ top: messagesRef.value.scrollHeight, behavior: 'smooth' })
  })
}

// Report
async function generateReport() {
  reportLoading.value = true
  try {
    const params: any = {}
    if (reportForm.value.startDate) params.start_date = formatDate(reportForm.value.startDate)
    if (reportForm.value.endDate) params.end_date = formatDate(reportForm.value.endDate)
    if (reportForm.value.type) params.type = reportForm.value.type

    const res = await llmApi.generateReport(params)
    pollTaskResult(res.data.task_id, 'report')
  } catch {
    reportLoading.value = false
  }
}

// Utils
function formatDate(date: Date): string {
  return date.toISOString().split('T')[0]
}

const renderedReport = computed(() => {
  if (!reportContent.value) return ''
  return marked(reportContent.value) as string
})

function copyText(text: string) {
  navigator.clipboard.writeText(text).then(() => {
    ElMessage.success('已复制到剪贴板')
  })
}

defineExpose({ generateSummary })
</script>

<style scoped>
.ai-panel {
  margin-top: 16px;
  border-left: 4px solid #409eff;
}

.ai-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 16px;
}

.ai-loading {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #909399;
  padding: 20px 0;
}

.ai-placeholder {
  text-align: center;
  padding: 20px 0;
  color: #909399;
}

.summary-content {
  position: relative;
  line-height: 1.8;
  color: #303133;
}

.summary-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.qa-messages {
  max-height: 300px;
  overflow-y: auto;
  padding: 12px;
  background: #fafafa;
  border-radius: 6px;
  margin-bottom: 12px;
}

.message {
  margin-bottom: 12px;
  display: flex;
}

.message-user {
  justify-content: flex-end;
}

.message-ai {
  justify-content: flex-start;
}

.message-content {
  max-width: 80%;
  padding: 10px 14px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.6;
}

.message-user .message-content {
  background: #409eff;
  color: #fff;
  border-bottom-right-radius: 4px;
}

.message-ai .message-content {
  background: #f4f4f5;
  color: #303133;
  border-bottom-left-radius: 4px;
}

.thinking {
  display: flex;
  align-items: center;
  gap: 6px;
}

.qa-input {
  margin-bottom: 8px;
}

.qa-hint {
  margin-top: 8px;
}

.hint-text {
  font-size: 12px;
  color: #c0c4cc;
}

.report-form {
  margin-bottom: 16px;
}

.report-content {
  border-top: 1px solid #ebeef5;
  padding-top: 16px;
}

.report-text {
  line-height: 1.8;
  font-size: 14px;
}

.report-text :deep(h1),
.report-text :deep(h2),
.report-text :deep(h3) {
  margin: 16px 0 8px;
}

.report-text :deep(p) {
  margin: 8px 0;
}

.report-text :deep(ul),
.report-text :deep(ol) {
  padding-left: 24px;
}

.report-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}
</style>
