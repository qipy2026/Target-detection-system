<template>
  <div class="history-page">
    <div class="page-header">
      <h2>检测历史</h2>
      <p class="page-desc">查看和管理您的所有检测记录</p>
    </div>

    <!-- Filters -->
    <div class="filter-bar card">
      <el-radio-group v-model="filterType" @change="loadData">
        <el-radio-button value="">全部</el-radio-button>
        <el-radio-button value="image">图片</el-radio-button>
        <el-radio-button value="video">视频</el-radio-button>
        <el-radio-button value="camera">摄像头</el-radio-button>
      </el-radio-group>

      <div class="filter-actions">
        <el-input
          v-model="searchQuery"
          placeholder="搜索文件名"
          clearable
          :prefix-icon="Search"
          style="width: 200px"
          @clear="loadData"
          @keyup.enter="loadData"
        />
        <el-button
          v-if="selectedIds.length > 0"
          type="danger"
          :icon="Delete"
          @click="batchDelete"
        >
          删除 ({{ selectedIds.length }})
        </el-button>
      </div>
    </div>

    <!-- Table -->
    <div class="card" v-loading="loading">
      <el-table
        :data="records"
        stripe
        @selection-change="onSelectionChange"
        @row-click="showDetail"
        style="width: 100%; cursor: pointer"
      >
        <el-table-column type="selection" width="50" />
        <el-table-column prop="file_name" label="文件名" min-width="200" show-overflow-tooltip />
        <el-table-column prop="detection_type" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="typeTag(row.detection_type)" size="small">
              {{ typeLabel(row.detection_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="target_count" label="目标数" width="80" align="center" />
        <el-table-column prop="model_name" label="模型" width="100">
          <template #default="{ row }">
            <code style="font-size: 12px">{{ row.model_name }}</code>
          </template>
        </el-table-column>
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
        <el-table-column label="操作" width="80" fixed="right">
          <template #default="{ row }">
            <el-button
              type="danger"
              size="small"
              :icon="Delete"
              circle
              @click.stop="deleteRecord(row.id)"
            />
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!records.length && !loading" description="暂无检测记录" :image-size="80" />

      <!-- Pagination -->
      <div v-if="total > pageSize" class="pagination-wrap">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next, total"
          @current-change="loadData"
        />
      </div>
    </div>

    <!-- Detail drawer -->
    <el-drawer
      v-model="drawerVisible"
      :title="detailRecord?.file_name || '检测详情'"
      size="500px"
    >
      <template v-if="detailRecord">
        <div class="detail-section">
          <h4>基本信息</h4>
          <el-descriptions :column="2" size="small" border>
            <el-descriptions-item label="类型">{{ typeLabel(detailRecord.detection_type) }}</el-descriptions-item>
            <el-descriptions-item label="模型">{{ detailRecord.model_name }}</el-descriptions-item>
            <el-descriptions-item label="置信度">{{ detailRecord.confidence_threshold }}</el-descriptions-item>
            <el-descriptions-item label="IoU">{{ detailRecord.iou_threshold }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="statusTag(detailRecord.status)" size="small">
                {{ statusLabel(detailRecord.status) }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="时间">{{ formatTime(detailRecord.created_at) }}</el-descriptions-item>
          </el-descriptions>
        </div>

        <div v-if="detailRecord.annotated_image" class="detail-section">
          <h4>标注图</h4>
          <img
            :src="detailRecord.annotated_image"
            style="max-width: 100%; border-radius: 4px; border: 1px solid #ebeef5"
            alt="annotated"
          />
        </div>

        <div v-if="detailRecord.ai_summary" class="detail-section">
          <h4>AI 总结</h4>
          <div class="ai-summary-box">
            <p>{{ detailRecord.ai_summary }}</p>
          </div>
        </div>

        <div v-if="detailRecord.result_json && detailRecord.detection_type === 'image'" class="detail-section">
          <h4>检测结果 ({{ detailRecord.target_count }} 个目标)</h4>
          <el-table :data="detailRecord.result_json" size="small" stripe max-height="300">
            <el-table-column prop="label" label="类别" width="100" />
            <el-table-column prop="confidence" label="置信度" width="100">
              <template #default="{ row }">
                {{ (row.confidence * 100).toFixed(1) }}%
              </template>
            </el-table-column>
            <el-table-column label="坐标" min-width="150">
              <template #default="{ row }">
                <code style="font-size: 11px">{{ row.bbox?.join(', ') }}</code>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </template>

      <template v-if="detailRecord && detailRecord.detection_type === 'video' && detailRecord.result_json">
        <div class="detail-section">
          <h4>视频检测统计</h4>
          <p>总帧数: {{ detailRecord.result_json.length }}</p>
        </div>
      </template>

      <template #footer>
        <el-button @click="drawerVisible = false">关闭</el-button>
        <el-button
          v-if="detailRecord?.id"
          type="danger"
          @click="deleteRecord(detailRecord!.id); drawerVisible = false"
        >
          <el-icon><Delete /></el-icon> 删除
        </el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Delete } from '@element-plus/icons-vue'
import { detectionApi } from '@/api/detection'
import type { DetectionHistoryItem } from '@/stores/detection'

const filterType = ref('')
const searchQuery = ref('')
const loading = ref(false)
const records = ref<DetectionHistoryItem[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = 12
const selectedIds = ref<number[]>([])

const drawerVisible = ref(false)
const detailRecord = ref<any>(null)

onMounted(() => loadData())

async function loadData() {
  loading.value = true
  try {
    const res = await detectionApi.getHistory({
      page: currentPage.value,
      type: filterType.value || undefined,
      search: searchQuery.value || undefined,
    })
    records.value = res.data.results || []
    total.value = res.data.count || 0
  } catch {
    records.value = []
  } finally {
    loading.value = false
  }
}

function onSelectionChange(selection: any[]) {
  selectedIds.value = selection.map((s: any) => s.id)
}

function showDetail(row: any) {
  detailRecord.value = row
  drawerVisible.value = true
}

async function deleteRecord(id: number) {
  try {
    await ElMessageBox.confirm('确定删除该记录吗？相关文件也将被移除。', '确认删除', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
    await detectionApi.deleteHistory(id)
    ElMessage.success('删除成功')
    loadData()
  } catch {
    // Cancelled
  }
}

async function batchDelete() {
  try {
    await ElMessageBox.confirm(
      `确定删除选中的 ${selectedIds.value.length} 条记录吗？`,
      '确认批量删除',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
    await detectionApi.batchDeleteHistory(selectedIds.value)
    ElMessage.success('批量删除成功')
    selectedIds.value = []
    loadData()
  } catch {
    // Cancelled
  }
}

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
  const map: Record<string, string> = {
    completed: 'success', processing: 'warning', pending: 'info', failed: 'danger',
  }
  return map[status] || 'info'
}

function statusLabel(status: string) {
  const map: Record<string, string> = {
    completed: '已完成', processing: '处理中', pending: '等待中', failed: '失败',
  }
  return map[status] || status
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

.filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding: 16px 20px;
}

.filter-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: center;
}

.detail-section {
  margin-bottom: 24px;
}

.detail-section h4 {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 12px;
  color: #303133;
}

.ai-summary-box {
  background: #f0f9ff;
  border-left: 4px solid #409eff;
  padding: 12px 16px;
  border-radius: 4px;
  line-height: 1.8;
  font-size: 14px;
}
</style>
