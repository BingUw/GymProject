<template>
  <div class="page-container">
    <el-row :gutter="20" class="stat-row">
      <el-col :span="6" v-for="stat in statCards" :key="stat.label">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" :style="{ background: stat.color }">
            <el-icon :size="28"><component :is="stat.icon" /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stat.value }}</div>
            <div class="stat-label">{{ stat.label }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <span class="card-title">评分趋势</span>
          </template>
          <div ref="scoreTrendRef" style="height: 350px"></div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <span class="card-title">动作分布</span>
          </template>
          <div ref="actionPieRef" style="height: 350px"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span class="card-title">最近训练</span>
              <el-button type="primary" text @click="$router.push('/training')">查看全部</el-button>
            </div>
          </template>
          <el-table :data="recentRecords" stripe style="width: 100%">
            <el-table-column prop="action_type" label="动作" width="120">
              <template #default="{ row }">
                <el-tag :type="actionTagType(row.action_type)">{{ actionLabel(row.action_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="duration" label="时长" width="100">
              <template #default="{ row }">{{ formatDuration(row.duration) }}</template>
            </el-table-column>
            <el-table-column prop="rep_count" label="次数" width="80" />
            <el-table-column prop="overall_score" label="评分" width="120">
              <template #default="{ row }">
                <el-progress :percentage="row.overall_score" :color="scoreColor(row.overall_score)" :stroke-width="8" />
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="日期" width="180">
              <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
            </el-table-column>
            <el-table-column prop="feedback_summary" label="反馈" show-overflow-tooltip />
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, markRaw } from 'vue'
import { trainingApi } from '@/api'
import * as echarts from 'echarts'
import { Timer, Trophy, Aim, DataLine } from '@element-plus/icons-vue'

const stats = ref<any>(null)
const recentRecords = ref<any[]>([])
const scoreTrendRef = ref<HTMLElement>()
const actionPieRef = ref<HTMLElement>()

const ACTION_LABELS: Record<string, string> = {
  squat: '深蹲', pushup: '俯卧撑', plank: '平板支撑', lunge: '弓步蹲',
}

const statCards = computed(() => [
  { label: '训练次数', value: stats.value?.total_sessions || 0, icon: markRaw(Trophy), color: '#409eff' },
  { label: '总训练时长', value: formatDuration(stats.value?.total_duration || 0), icon: markRaw(Timer), color: '#67c23a' },
  { label: '平均评分', value: stats.value?.avg_score || 0, icon: markRaw(Aim), color: '#e6a23c' },
  { label: '动作种类', value: Object.keys(stats.value?.action_distribution || {}).length, icon: markRaw(DataLine), color: '#f56c6c' },
])

function actionLabel(type: string) { return ACTION_LABELS[type] || type }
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

function initScoreTrend() {
  if (!scoreTrendRef.value || !stats.value?.score_trend?.length) return
  const chart = echarts.init(scoreTrendRef.value)
  const trend = stats.value.score_trend
  chart.setOption({
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: trend.map((t: any) => t.date), axisLabel: { rotate: 30 } },
    yAxis: { type: 'value', min: 0, max: 100, name: '评分' },
    series: [{
      data: trend.map((t: any) => t.score),
      type: 'line',
      smooth: true,
      areaStyle: { color: 'rgba(64, 158, 255, 0.15)' },
      lineStyle: { color: '#409eff', width: 3 },
      itemStyle: { color: '#409eff' },
    }],
    grid: { left: 50, right: 20, bottom: 60, top: 30 },
  })
  window.addEventListener('resize', () => chart.resize())
}

function initActionPie() {
  if (!actionPieRef.value || !stats.value?.action_distribution) return
  const chart = echarts.init(actionPieRef.value)
  const dist = stats.value.action_distribution
  const data = Object.entries(dist).map(([key, val]) => ({
    name: ACTION_LABELS[key] || key,
    value: val,
  }))
  chart.setOption({
    tooltip: { trigger: 'item' },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      data,
      label: { formatter: '{b}: {c}次' },
      emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.2)' } },
    }],
  })
  window.addEventListener('resize', () => chart.resize())
}

onMounted(async () => {
  try {
    const [statsRes, recordsRes] = await Promise.all([
      trainingApi.getStats(),
      trainingApi.getRecords({ page: 1, page_size: 5 }),
    ])
    stats.value = statsRes
    recentRecords.value = recordsRes as any
    initScoreTrend()
    initActionPie()
  } catch {
    // API not connected yet
  }
})
</script>

<style scoped lang="scss">
.stat-row {
  .stat-card {
    :deep(.el-card__body) {
      display: flex;
      align-items: center;
      gap: 16px;
      padding: 20px;
    }
  }
  .stat-icon {
    width: 56px;
    height: 56px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
    flex-shrink: 0;
  }
  .stat-value {
    font-size: 28px;
    font-weight: 700;
    color: #303133;
  }
  .stat-label {
    font-size: 13px;
    color: #909399;
    margin-top: 2px;
  }
}
.card-title {
  font-size: 16px;
  font-weight: 600;
}
</style>
