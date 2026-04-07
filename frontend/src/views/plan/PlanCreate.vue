<template>
  <div class="page-container">
    <el-card shadow="hover">
      <template #header>
        <span class="card-title">创建训练计划</span>
      </template>

      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" style="max-width: 700px">
        <el-form-item label="计划名称" prop="name">
          <el-input v-model="form.name" placeholder="例如：新手四周入门计划" />
        </el-form-item>
        <el-form-item label="计划描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="简要描述计划目标" />
        </el-form-item>
        <el-form-item label="时间范围" prop="dateRange">
          <el-date-picker
            v-model="form.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>

        <el-divider>训练安排</el-divider>

        <div v-for="(item, idx) in form.items" :key="idx" class="plan-item-row">
          <el-row :gutter="12" align="middle">
            <el-col :span="4">
              <el-select v-model="item.day_of_week" placeholder="星期">
                <el-option v-for="d in 7" :key="d" :label="'周' + dayLabels[d-1]" :value="d" />
              </el-select>
            </el-col>
            <el-col :span="5">
              <el-select v-model="item.action_type" placeholder="动作">
                <el-option label="深蹲" value="squat" />
                <el-option label="俯卧撑" value="pushup" />
                <el-option label="平板支撑" value="plank" />
                <el-option label="弓步蹲" value="lunge" />
              </el-select>
            </el-col>
            <el-col :span="4">
              <el-input-number v-model="item.target_sets" :min="1" :max="20" controls-position="right" placeholder="组数" />
            </el-col>
            <el-col :span="4">
              <el-input-number v-model="item.target_reps" :min="1" :max="100" controls-position="right" placeholder="次数" />
            </el-col>
            <el-col :span="4">
              <el-input-number v-model="item.rest_seconds" :min="10" :max="300" :step="10" controls-position="right" placeholder="休息(秒)" />
            </el-col>
            <el-col :span="3">
              <el-button type="danger" text @click="removeItem(idx)">删除</el-button>
            </el-col>
          </el-row>
        </div>

        <el-button type="primary" text @click="addItem" style="margin-top: 8px">+ 添加训练项</el-button>

        <el-form-item style="margin-top: 24px">
          <el-button type="primary" :loading="loading" @click="handleSubmit">创建计划</el-button>
          <el-button @click="$router.back()">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { planApi } from '@/api'
import { ElMessage, type FormInstance } from 'element-plus'

const router = useRouter()
const formRef = ref<FormInstance>()
const loading = ref(false)
const dayLabels = ['一', '二', '三', '四', '五', '六', '日']

interface PlanItem {
  day_of_week: number
  action_type: string
  target_sets: number
  target_reps: number
  target_duration: number
  rest_seconds: number
}

const form = reactive({
  name: '',
  description: '',
  dateRange: [] as string[],
  items: [
    { day_of_week: 1, action_type: 'squat', target_sets: 3, target_reps: 12, target_duration: 0, rest_seconds: 60 },
  ] as PlanItem[],
})

const rules = {
  name: [{ required: true, message: '请输入计划名称', trigger: 'blur' }],
  dateRange: [{ required: true, message: '请选择时间范围', trigger: 'change' }],
}

function addItem() {
  form.items.push({
    day_of_week: 1,
    action_type: 'squat',
    target_sets: 3,
    target_reps: 12,
    target_duration: 0,
    rest_seconds: 60,
  })
}

function removeItem(idx: number) {
  form.items.splice(idx, 1)
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  if (!form.items.length) {
    ElMessage.warning('请至少添加一项训练')
    return
  }
  loading.value = true
  try {
    await planApi.createPlan({
      name: form.name,
      description: form.description,
      start_date: form.dateRange[0],
      end_date: form.dateRange[1],
      items: form.items,
    })
    ElMessage.success('创建成功')
    router.push('/plans')
  } catch {
    ElMessage.error('创建失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.card-title { font-size: 18px; font-weight: 600; }

.plan-item-row {
  padding: 8px 0;
  border-bottom: 1px solid #f5f5f5;

  .el-select, .el-input-number {
    width: 100%;
  }
}
</style>
