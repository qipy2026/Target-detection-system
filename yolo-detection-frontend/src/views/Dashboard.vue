<template>
  <div class="dashboard">
    <!-- Welcome -->
    <el-row :gutter="16" class="welcome-row">
      <el-col :span="24">
        <div class="welcome-card card">
          <div class="welcome-info">
            <div>
              <h2>欢迎回来，{{ authStore.user?.username }}</h2>
              <p class="welcome-desc">选择下方的检测方式开始使用，或查看最近的检测记录。</p>
            </div>
            <el-avatar :size="64" :icon="UserFilled" />
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- Stats -->
    <el-row :gutter="16" class="stats-row">
      <el-col :xs="12" :sm="6">
        <div class="stat-card card">
          <div class="stat-icon" style="background: rgba(64,158,255,0.1); color: #409eff">
            <el-icon :size="24"><Picture /></el-icon>
          </div>
          <div class="stat-value">{{ stats.total_detections }}</div>
          <div class="stat-label">检测总次数</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="stat-card card">
          <div class="stat-icon" style="background: rgba(103,194,58,0.1); color: #67c23a">
            <el-icon :size="24"><TrendCharts /></el-icon>
          </div>
          <div class="stat-value">{{ stats.total_targets }}</div>
          <div class="stat-label">识别目标总数</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="stat-card card">
          <div class="stat-icon" style="background: rgba(230,162,60,0.1); color: #e6a23c">
            <el-icon :size="24"><Clock /></el-icon>
          </div>
          <div class="stat-value">{{ stats.today_detections }}</div>
          <div class="stat-label">今日检测</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="stat-card card">
          <div class="stat-icon" style="background: rgba(144,147,153,0.1); color: #909399">
            <el-icon :size="24"><VideoCamera /></el-icon>
          </div>
          <div class="stat-value">{{ stats.image_detections }}</div>
          <div class="stat-label">图片检测</div>
        </div>
      </el-col>
    </el-row>

    <!-- Quick actions -->
    <el-row :gutter="16" class="actions-row">
      <el-col :span="8">
        <el-card shadow="hover" class="action-card" @click="$router.push('/detection/image')">
          <el-icon :size="40" color="#409eff"><Picture /></el-icon>
          <h3>图片检测</h3>
          <p>上传图片进行目标检测</p>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="action-card" @click="$router.push('/detection/video')">
          <el-icon :size="40" color="#67c23a"><VideoCamera /></el-icon>
          <h3>视频检测</h3>
          <p>上传视频进行逐帧检测</p>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="action-card" @click="$router.push('/detection/camera')">
          <el-icon :size="40" color="#e6a23c"><Monitor /></el-icon>
          <h3>摄像头检测</h3>
          <p>实时摄像头目标检测</p>
        </el-card>
      </el-col>
    </el-row>

    <!-- Recent history -->
    <el-card class="recent-card">
      <template #header>
        <div class="card-header">
          <span>最近检测记录</span>
          <el-button text type="primary" @click="$router.push('/history')">查看全部</el-button>
        </div>
      </template>
      <el-table :data="recentRecords" stripe v-loading="loading" size="small">
        <el-table-column prop="file_name" label="文件名" min-width="180" show-overflow-tooltip />
        <el-table-column prop="detection_type" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="typeTag(row.detection_type)" size="small">
              {{ typeLabel(row.detection_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="target_count" label="目标数" width="80" align="center" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status)" size="small">
              {{ statusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" width="170">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!recentRecords.length && !loading" description="暂无检测记录" :image-size="60" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { detectionApi } from '@/api/detection'
import { UserFilled } from '@element-plus/icons-vue'

const authStore = useAuthStore()

const loading = ref(false)
const stats = ref({
  total_detections: 0,
  total_targets: 0,
  today_detections: 0,
  image_detections: 0,
  video_detections: 0,
})
const recentRecords = ref<any[]>([])

onMounted(async () => {
  loading.value = true
  try {
    const [statsRes, historyRes] = await Promise.all([
      detectionApi.getStats(),
      detectionApi.getHistory({ page: 1 }),
    ])
    stats.value = statsRes.data
    recentRecords.value = historyRes.data.results?.slice(0, 5) || []
  } catch {
    // Handle silently
  } finally {
    loading.value = false
  }
})

function formatTime(time: string) {
  return new Date(time).toLocaleString('zh-CN')
}

function typeTag(type: string) {
  const map: Record<string, string> = { image: '', video: 'success', camera: 'warning' }
  return map[type] || 'info'
}

function typeLabel(type: string) {
  const map: Record<string, string> = { image: '图片', video: '视频', camera: '摄像头' }
  return map[type] || type
}

function statusTag(status: string) {
  const map: Record<string, string> = { completed: 'success', processing: 'warning', pending: 'info', failed: 'danger' }
  return map[status] || 'info'
}

function statusLabel(status: string) {
  const map: Record<string, string> = { completed: '已完成', processing: '处理中', pending: '等待中', failed: '失败' }
  return map[status] || status
}
</script>

<style scoped>
.welcome-row {
  margin-bottom: 16px;
}

.welcome-card {
  display: flex;
  align-items: center;
}

.welcome-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.welcome-info h2 {
  font-size: 20px;
  margin-bottom: 8px;
}

.welcome-desc {
  font-size: 14px;
  color: #909399;
}

.stats-row {
  margin-bottom: 16px;
}

.stat-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 20px 16px;
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 12px;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.actions-row {
  margin-bottom: 16px;
}

.action-card {
  cursor: pointer;
  text-align: center;
  padding: 24px 16px;
  transition: transform 0.2s;
}

.action-card:hover {
  transform: translateY(-2px);
}

.action-card h3 {
  margin: 16px 0 8px;
  font-size: 16px;
}

.action-card p {
  font-size: 13px;
  color: #909399;
  margin: 0;
}

.recent-card {
  margin-bottom: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
