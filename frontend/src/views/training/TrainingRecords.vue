<template>
  <div class="page-container">
    <el-card shadow="hover">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center">
          <span class="card-title">训练记录</span>
          <div style="display: flex; gap: 12px">
            <el-select v-model="filterAction" placeholder="筛选动作" clearable style="width: 140px">
              <el-option label="深蹲" value="squat" />
              <el-option label="俯卧撑" value="pushup" />
              <el-option label="平板支撑" value="plank" />
              <el-option label="弓步蹲" value="lunge" />
            </el-select>
            <el-button type="primary" @click="$router.push('/analysis')">开始训练</el-button>
          </div>
        </div>
      </template>

      <el-table :data="records" stripe v-loading="loading" style="width: 100%">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="action_type" label="动作" width="120">
          <template #default="{ row }">
            <el-tag :type="actionTagType(row.action_type)">{{ actionLabel(row.action_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="scene" label="场景" width="100">
          <template #default="{ row }">{{ sceneLabel(row.scene) }}</template>
        </el-table-column>
        <el-table-column prop="duration" label="时长" width="100">
          <template #default="{ row }">{{ formatDuration(row.duration) }}</template>
        </el-table-column>
        <el-table-column prop="rep_count" label="次数" width="80" />
        <el-table-column prop="overall_score" label="评分" width="150">
          <template #default="{ row }">
            <el-progress
              :percentage="row.overall_score"
              :color="scoreColor(row.overall_score)"
              :stroke-width="10"
            />
          </template>
        </el-table-column>
        <el-table-column prop="feedback_summary" label="反馈摘要" show-overflow-tooltip />
        <el-table-column prop="created_at" label="时间" width="180">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
      </el-table>

      <div style="display: flex; justify-content: center; margin-top: 20px">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          @current-change="fetchRecords"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { trainingApi } from '@/api'

const records = ref<any[]>([])
const loading = ref(false)
const filterAction = ref('')
const currentPage = ref(1)
const pageSize = 20
const total = ref(0)

const ACTION_LABELS: Record<string, string> = {
  squat: '深蹲', pushup: '俯卧撑', plank: '平板支撑', lunge: '弓步蹲',
}
const SCENE_LABELS: Record<string, string> = {
  gym: '健身房', home: '居家', outdoor: '户外',
}

function actionLabel(type: string) { return ACTION_LABELS[type] || type }
function sceneLabel(type: string) { return SCENE_LABELS[type] || type }
function actionTagType(type: string) {
  const map: Record<string, string> = { squat: '', pushup: 'success', plank: 'warning', lunge: 'danger' }
  return map[type] || ''
}
function scoreColor(score: number) {
  if (score >= 80) return '#67c23a'
  if (score >= 60) return '#e6a23c'
  return '#f56c6c'
}
function formatDuration(seconds: number) {
  if (seconds < 60) return `${seconds}秒`
  return `${Math.floor(seconds / 60)}分${seconds % 60}秒`
}
function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleString('zh-CN')
}

async function fetchRecords() {
  loading.value = true
  try {
    const res = await trainingApi.getRecords({
      action_type: filterAction.value || undefined,
      page: currentPage.value,
      page_size: pageSize,
    })
    records.value = res as any
  } catch {
    // API not connected
  } finally {
    loading.value = false
  }
}

watch(filterAction, () => {
  currentPage.value = 1
  fetchRecords()
})

onMounted(fetchRecords)
</script>

<style scoped>
.card-title { font-size: 18px; font-weight: 600; }
</style>
