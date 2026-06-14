<template>
  <div class="profile-page">
    <div class="page-header">
      <h2>个人中心</h2>
      <p class="page-desc">管理您的个人信息和检测偏好</p>
    </div>

    <el-row :gutter="24">
      <!-- Profile info -->
      <el-col :span="8">
        <div class="card profile-card">
          <div class="avatar-section">
            <el-avatar :size="80" :icon="UserFilled" :src="user?.profile?.avatar || undefined" />
            <h3>{{ user?.username }}</h3>
            <p class="email-text">{{ user?.email }}</p>
          </div>
          <el-divider />
          <div class="info-items">
            <div class="info-item">
              <span class="label">注册时间</span>
              <span class="value">--</span>
            </div>
            <div class="info-item">
              <span class="label">检测总次数</span>
              <span class="value">{{ stats.total_detections }}</span>
            </div>
            <div class="info-item">
              <span class="label">识别目标总数</span>
              <span class="value">{{ stats.total_targets }}</span>
            </div>
          </div>
        </div>

        <!-- AI Access -->
        <div class="card ai-access-card">
          <h3 class="section-title">
            <el-icon :size="18" color="#409eff"><MagicStick /></el-icon>
            AI 功能
          </h3>
          <div class="ai-features">
            <div class="ai-tab" :class="{ active: activeTab === 'qa' }" @click="activeTab = 'qa'">
              <el-icon><ChatLineSquare /></el-icon>
              <span>AI 问答</span>
            </div>
            <div class="ai-tab" :class="{ active: activeTab === 'report' }" @click="activeTab = 'report'">
              <el-icon><Document /></el-icon>
              <span>生成报告</span>
            </div>
          </div>

          <AIChatPanel v-if="activeTab === 'qa'" mode="qa" />
          <AIChatPanel v-if="activeTab === 'report'" mode="report" />
        </div>
      </el-col>

      <!-- Settings form -->
      <el-col :span="16">
        <div class="card settings-card">
          <h3 class="section-title">偏好设置</h3>
          <el-form
            ref="formRef"
            :model="form"
            :rules="rules"
            label-position="top"
            size="large"
            style="max-width: 500px"
          >
            <el-form-item label="默认检测模型">
              <el-select v-model="form.default_model" style="width: 100%">
                <el-option v-for="m in models" :key="m.name" :label="m.name" :value="m.name" />
              </el-select>
            </el-form-item>
            <el-form-item label="默认置信度阈值">
              <div class="slider-with-value">
                <el-slider v-model="form.default_confidence" :min="0" :max="1" :step="0.05" />
                <span class="slider-value">{{ form.default_confidence.toFixed(2) }}</span>
              </div>
            </el-form-item>
            <el-form-item label="默认 IoU 阈值">
              <div class="slider-with-value">
                <el-slider v-model="form.default_iou" :min="0" :max="1" :step="0.05" />
                <span class="slider-value">{{ form.default_iou.toFixed(2) }}</span>
              </div>
            </el-form-item>
            <el-form-item label="个人简介">
              <el-input
                v-model="form.bio"
                type="textarea"
                :rows="3"
                placeholder="介绍一下自己..."
                maxlength="200"
                show-word-limit
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="saveProfile" :loading="saving">
                保存设置
              </el-button>
            </el-form-item>
          </el-form>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { UserFilled, MagicStick, ChatLineSquare, Document } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { authApi } from '@/api/auth'
import { modelApi } from '@/api/models'
import { detectionApi } from '@/api/detection'
import AIChatPanel from '@/components/AIChatPanel.vue'
import type { ModelInfo } from '@/api/models'
import type { FormInstance, FormRules } from 'element-plus'

const authStore = useAuthStore()
const formRef = ref<FormInstance>()
const saving = ref(false)
const models = ref<ModelInfo[]>([])
const activeTab = ref('qa')

const user = authStore.user

const stats = ref({
  total_detections: 0,
  total_targets: 0,
})

const form = reactive({
  default_model: user?.profile?.default_model || 'yolov11n',
  default_confidence: user?.profile?.default_confidence || 0.5,
  default_iou: user?.profile?.default_iou || 0.45,
  bio: user?.profile?.bio || '',
})

const rules: FormRules = {}

onMounted(async () => {
  try {
    const [modelsRes, statsRes] = await Promise.all([
      modelApi.getModels(),
      detectionApi.getStats(),
    ])
    models.value = modelsRes.data.models
    stats.value = statsRes.data
  } catch {
    // Use defaults
  }

  // Load profile
  try {
    const res = await authApi.getProfile()
    if (res.data) {
      form.default_model = res.data.default_model || form.default_model
      form.default_confidence = res.data.default_confidence ?? form.default_confidence
      form.default_iou = res.data.default_iou ?? form.default_iou
      form.bio = res.data.bio || ''
    }
  } catch { /* Use defaults */ }
})

async function saveProfile() {
  saving.value = true
  try {
    await authApi.updateProfile({
      default_model: form.default_model,
      default_confidence: form.default_confidence,
      default_iou: form.default_iou,
      bio: form.bio,
    })
    ElMessage.success('设置已保存')
  } catch {
    ElMessage.error('保存失败，请重试')
  } finally {
    saving.value = false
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
  margin-bottom: 20px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.profile-card {
  text-align: center;
  margin-bottom: 16px;
}

.avatar-section {
  padding: 20px 0;
}

.avatar-section h3 {
  margin-top: 12px;
  font-size: 18px;
}

.email-text {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
}

.info-items {
  padding: 0 16px;
}

.info-item {
  display: flex;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
  font-size: 14px;
}

.info-item .label {
  color: #909399;
}

.info-item .value {
  font-weight: 600;
}

.ai-access-card {
  margin-bottom: 16px;
}

.ai-features {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}

.ai-tab {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px;
  border-radius: 8px;
  cursor: pointer;
  background: #f5f7fa;
  color: #606266;
  transition: all 0.2s;
  font-size: 14px;
}

.ai-tab.active {
  background: #ecf5ff;
  color: #409eff;
  font-weight: 600;
}

.ai-tab:hover {
  background: #ecf5ff;
}

.settings-card {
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
</style>
