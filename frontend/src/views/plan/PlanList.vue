<template>
  <div class="page-container">
    <el-card shadow="hover">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center">
          <span class="card-title">训练计划</span>
          <el-button type="primary" @click="$router.push('/plans/create')">创建计划</el-button>
        </div>
      </template>

      <div v-if="!plans.length && !loading" class="empty-state">
        <el-empty description="暂无训练计划">
          <el-button type="primary" @click="$router.push('/plans/create')">创建第一个计划</el-button>
        </el-empty>
      </div>

      <div v-loading="loading" class="plans-grid">
        <el-card
          v-for="plan in plans"
          :key="plan.id"
          shadow="hover"
          class="plan-card"
        >
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <div>
                <h3>{{ plan.name }}</h3>
                <span class="plan-date">{{ plan.start_date }} ~ {{ plan.end_date }}</span>
              </div>
              <el-tag :type="plan.is_active ? 'success' : 'info'">
                {{ plan.is_active ? '进行中' : '已结束' }}
              </el-tag>
            </div>
          </template>

          <p v-if="plan.description" class="plan-desc">{{ plan.description }}</p>

          <div class="plan-items">
            <div v-for="item in plan.items" :key="item.id" class="plan-item">
              <div class="item-info">
                <el-tag size="small" :type="actionTagType(item.action_type)">
                  {{ actionLabel(item.action_type) }}
                </el-tag>
                <span>周{{ dayLabel(item.day_of_week) }}</span>
                <span v-if="item.target_duration">{{ item.target_duration }}秒</span>
                <span v-else>{{ item.target_sets }}组 × {{ item.target_reps }}次</span>
              </div>
              <el-checkbox
                :model-value="item.is_completed"
                @change="handleComplete(plan.id, item.id)"
                :disabled="item.is_completed"
              >
                {{ item.is_completed ? '已完成' : '完成' }}
              </el-checkbox>
            </div>
          </div>

          <template #footer>
            <el-popconfirm title="确定删除此计划?" @confirm="handleDelete(plan.id)">
              <template #reference>
                <el-button type="danger" text size="small">删除计划</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-card>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { planApi } from '@/api'
import { ElMessage } from 'element-plus'

const plans = ref<any[]>([])
const loading = ref(false)

const ACTION_LABELS: Record<string, string> = {
  squat: '深蹲', pushup: '俯卧撑', plank: '平板支撑', lunge: '弓步蹲',
}
const DAY_LABELS = ['一', '二', '三', '四', '五', '六', '日']

function actionLabel(type: string) { return ACTION_LABELS[type] || type }
function dayLabel(d: number) { return DAY_LABELS[d - 1] || d }
function actionTagType(type: string) {
  const map: Record<string, string> = { squat: '', pushup: 'success', plank: 'warning', lunge: 'danger' }
  return map[type] || ''
}

async function fetchPlans() {
  loading.value = true
  try {
    plans.value = (await planApi.getPlans()) as any
  } catch {
    // API not connected
  } finally {
    loading.value = false
  }
}

async function handleComplete(planId: number, itemId: number) {
  try {
    await planApi.completePlanItem(planId, itemId)
    ElMessage.success('已完成')
    fetchPlans()
  } catch {
    ElMessage.error('操作失败')
  }
}

async function handleDelete(planId: number) {
  try {
    await planApi.deletePlan(planId)
    ElMessage.success('已删除')
    fetchPlans()
  } catch {
    ElMessage.error('删除失败')
  }
}

onMounted(fetchPlans)
</script>

<style scoped lang="scss">
.card-title { font-size: 18px; font-weight: 600; }

.plans-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
  gap: 20px;
}

.plan-card {
  h3 { font-size: 16px; margin: 0; }
  .plan-date { font-size: 12px; color: #909399; }
  .plan-desc { color: #606266; font-size: 14px; margin-bottom: 12px; }

  .plan-items {
    .plan-item {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 8px 0;
      border-bottom: 1px solid #f5f5f5;

      .item-info {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 13px;
        color: #606266;
      }
    }
  }
}

.empty-state {
  padding: 60px 0;
}
</style>
