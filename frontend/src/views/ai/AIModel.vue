<template>
  <div class="page-container">
    <!-- 顶部：用户画像 + 训练简报 -->
    <el-row :gutter="20" class="stat-row">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #667eea, #764ba2)">
            <el-icon :size="28"><User /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ userStore.userInfo?.nickname || userStore.userInfo?.username || '--' }}</div>
            <div class="stat-label">{{ levelLabel }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #f093fb, #f5576c)">
            <el-icon :size="28"><Aim /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ bmi || '--' }}</div>
            <div class="stat-label">BMI · {{ bmiTag }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #4facfe, #00f2fe)">
            <el-icon :size="28"><Trophy /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats?.total_sessions || 0 }}</div>
            <div class="stat-label">近期训练次数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" :style="{ background: llmEnabled ? 'linear-gradient(135deg, #43e97b, #38f9d7)' : 'linear-gradient(135deg, #fa709a, #fee140)' }">
            <el-icon :size="28"><MagicStick /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ llmEnabled ? 'DeepSeek' : '本地规则' }}</div>
            <div class="stat-label">{{ llmEnabled ? 'AI 引擎已就绪' : '回退模式（无需 KEY）' }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 主区：表单 + 结果 -->
    <el-row :gutter="20" style="margin-top: 20px">
      <!-- 左侧：偏好表单 -->
      <el-col :span="9">
        <el-card shadow="hover" class="form-card">
          <template #header>
            <div style="display: flex; align-items: center; gap: 8px">
              <el-icon :size="18" color="#409eff"><MagicStick /></el-icon>
              <span class="card-title">告诉 AI 你的训练需求</span>
            </div>
          </template>

          <el-form :model="form" label-width="90px" label-position="left">
            <el-form-item label="训练目标">
              <el-radio-group v-model="form.goal" size="default">
                <el-radio-button v-for="g in GOALS" :key="g" :value="g">{{ g }}</el-radio-button>
              </el-radio-group>
            </el-form-item>

            <el-form-item label="计划周期">
              <el-radio-group v-model="form.weeks">
                <el-radio-button :value="2">2 周</el-radio-button>
                <el-radio-button :value="4">4 周</el-radio-button>
                <el-radio-button :value="8">8 周</el-radio-button>
                <el-radio-button :value="12">12 周</el-radio-button>
              </el-radio-group>
            </el-form-item>

            <el-form-item label="每周训练">
              <el-radio-group v-model="form.days_per_week">
                <el-radio-button v-for="d in [2, 3, 4, 5, 6]" :key="d" :value="d">{{ d }} 天</el-radio-button>
              </el-radio-group>
            </el-form-item>

            <el-form-item label="重点部位">
              <el-checkbox-group v-model="form.focus_areas">
                <el-checkbox v-for="f in FOCUS_AREAS" :key="f" :value="f" :label="f" border style="margin-bottom: 6px" />
              </el-checkbox-group>
            </el-form-item>

            <el-form-item label="额外说明">
              <el-input
                v-model="form.extra_requirements"
                type="textarea"
                :rows="3"
                placeholder="例如：膝关节有旧伤要避免下蹲过深 / 想要居家无器械方案 等"
              />
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                size="large"
                :loading="loading"
                style="width: 100%; height: 48px; font-size: 16px; font-weight: 600"
                @click="handleGenerate"
              >
                <el-icon style="margin-right: 6px"><MagicStick /></el-icon>
                {{ loading ? '正在生成中…' : '生成 AI 健身计划' }}
              </el-button>
            </el-form-item>

            <div class="hint-line">
              <el-icon><InfoFilled /></el-icon>
              <span>AI 会综合你的身体数据 + 近30天训练记录智能定制</span>
            </div>
          </el-form>
        </el-card>
      </el-col>

      <!-- 右侧：AI 计划结果 -->
      <el-col :span="15">
        <el-card shadow="hover" class="result-card" v-loading="loading" element-loading-text="AI 教练正在为你设计计划...">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <div style="display: flex; align-items: center; gap: 10px">
                <span class="card-title">{{ plan ? plan.name : 'AI 推荐结果' }}</span>
                <el-tag v-if="plan" :type="plan.source === 'deepseek' ? 'success' : 'info'" size="small">
                  {{ plan.source === 'deepseek' ? 'DeepSeek 智能生成' : '本地规则回退' }}
                </el-tag>
              </div>
              <el-button
                v-if="plan"
                type="success"
                @click="handleSavePlan"
                :loading="saving"
              >
                <el-icon style="margin-right: 4px"><Check /></el-icon>
                保存为我的训练计划
              </el-button>
            </div>
          </template>

          <div v-if="!plan && !loading" class="empty-result">
            <el-icon :size="64" color="#c0c4cc"><MagicStick /></el-icon>
            <p>填写左侧需求，点击「生成 AI 健身计划」</p>
            <p class="empty-hint">DeepSeek 将根据你的身体数据和训练历史为你定制</p>
          </div>

          <div v-if="plan" class="plan-content">
            <!-- 计划简介 -->
            <el-alert
              :title="plan.description"
              type="success"
              :closable="false"
              show-icon
              style="margin-bottom: 20px"
            />

            <!-- 周训练安排 -->
            <div class="section-title">
              <el-icon color="#409eff"><Calendar /></el-icon>
              <span>每周训练安排（{{ plan.items.length }} 项）</span>
            </div>
            <el-table :data="plan.items" stripe border size="small" style="width: 100%">
              <el-table-column prop="day_of_week" label="星期" width="80" align="center">
                <template #default="{ row }">周{{ DAY_LABELS[row.day_of_week - 1] }}</template>
              </el-table-column>
              <el-table-column prop="action_type" label="动作" width="100">
                <template #default="{ row }">
                  <el-tag :type="actionTagType(row.action_type)" size="small">
                    {{ ACTION_LABELS[row.action_type] }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="组数 × 次数" width="130" align="center">
                <template #default="{ row }">
                  <span style="font-weight: 600">
                    {{ row.target_sets }} × {{ row.action_type === 'plank' ? row.target_duration + 's' : row.target_reps }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="rest_seconds" label="休息" width="90" align="center">
                <template #default="{ row }">{{ row.rest_seconds }} 秒</template>
              </el-table-column>
              <el-table-column prop="notes" label="动作要点" show-overflow-tooltip />
            </el-table>

            <!-- 每周展望 -->
            <div v-if="plan.weekly_overview?.length" class="section-title" style="margin-top: 20px">
              <el-icon color="#67c23a"><DataLine /></el-icon>
              <span>{{ plan.weekly_overview.length }} 周渐进路线</span>
            </div>
            <el-timeline v-if="plan.weekly_overview?.length" style="margin-top: 8px; padding-left: 4px">
              <el-timeline-item
                v-for="(w, i) in plan.weekly_overview"
                :key="i"
                :timestamp="`第 ${i + 1} 周`"
                placement="top"
                :type="['primary', 'success', 'warning', 'danger'][i % 4]"
                size="normal"
              >
                {{ w }}
              </el-timeline-item>
            </el-timeline>

            <!-- 渐进策略 -->
            <div v-if="plan.progression" class="info-box info-box-blue" style="margin-top: 20px">
              <div class="info-title"><el-icon><TrendCharts /></el-icon> 渐进负荷策略</div>
              <div>{{ plan.progression }}</div>
            </div>

            <!-- 注意事项 -->
            <div v-if="plan.cautions?.length" class="info-box info-box-orange" style="margin-top: 12px">
              <div class="info-title"><el-icon><WarningFilled /></el-icon> 注意事项</div>
              <ul class="caution-list">
                <li v-for="(c, i) in plan.cautions" :key="i">{{ c }}</li>
              </ul>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 底部：背后的 ST-GCN 模型介绍（可折叠） -->
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="24">
        <el-collapse v-model="modelInfoOpen">
          <el-collapse-item name="model_info">
            <template #title>
              <span style="font-weight: 600; color: #606266">
                <el-icon style="vertical-align: -3px; margin-right: 4px"><Cpu /></el-icon>
                关于支撑识别的 ST-GCN 时序分类模型（点击展开技术细节）
              </span>
            </template>
            <el-row :gutter="20">
              <el-col :span="12">
                <el-descriptions title="模型概览" :column="1" border size="small">
                  <el-descriptions-item label="模型架构">{{ modelInfo?.model_name || 'ST-GCN' }}</el-descriptions-item>
                  <el-descriptions-item label="任务">{{ modelInfo?.task || '动作类型分类' }}</el-descriptions-item>
                  <el-descriptions-item label="模型大小">{{ modelInfo?.model_size_mb || '--' }} MB</el-descriptions-item>
                  <el-descriptions-item label="验证准确率">{{ modelInfo?.training?.best_val_accuracy || '--' }}%</el-descriptions-item>
                  <el-descriptions-item label="训练样本">{{ modelInfo?.training?.total_samples || '--' }}</el-descriptions-item>
                  <el-descriptions-item label="运行状态">
                    <el-tag :type="modelInfo?.available ? 'success' : 'warning'" size="small">
                      {{ modelInfo?.available ? '已加载' : '未加载' }}
                    </el-tag>
                  </el-descriptions-item>
                </el-descriptions>
              </el-col>
              <el-col :span="12">
                <div class="pipeline-mini">
                  <div class="pipeline-mini-title">推理流水线</div>
                  <div class="pipeline-step-mini">摄像头 → MediaPipe 33 关键点 → 64 帧滑动窗口 → ST-GCN 分类 → 规则引擎评分 → 反馈生成</div>
                </div>
                <el-table v-if="optimizationData?.benchmark" :data="optimizationData.benchmark" size="small" style="margin-top: 12px">
                  <el-table-column prop="name" label="模型版本" width="140" />
                  <el-table-column prop="size_mb" label="大小 MB" width="80" align="center" />
                  <el-table-column prop="accuracy" label="准确率%" width="90" align="center" />
                  <el-table-column prop="median_ms" label="延迟ms" width="80" align="center" />
                </el-table>
              </el-col>
            </el-row>
          </el-collapse-item>
        </el-collapse>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { aiModelApi, planApi, trainingApi } from '@/api'
import { useUserStore } from '@/stores/user'
import {
  User, Aim, Trophy, MagicStick, Check, Calendar, DataLine,
  TrendCharts, WarningFilled, Cpu, InfoFilled,
} from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()

const GOALS = ['塑形', '增肌', '减脂', '康复', '体能']
const FOCUS_AREAS = ['腿臀', '胸肩', '核心', '全身']
const DAY_LABELS = ['一', '二', '三', '四', '五', '六', '日']
const ACTION_LABELS: Record<string, string> = {
  squat: '深蹲', pushup: '俯卧撑', plank: '平板支撑', lunge: '弓步蹲',
}

interface PlanItem {
  day_of_week: number
  action_type: string
  target_sets: number
  target_reps: number
  target_duration: number
  rest_seconds: number
  notes: string
}
interface AIPlan {
  name: string
  description: string
  start_date: string
  end_date: string
  items: PlanItem[]
  weekly_overview: string[]
  progression: string
  cautions: string[]
  source: string
}

const form = reactive({
  goal: '塑形',
  weeks: 4,
  days_per_week: 3,
  focus_areas: ['全身'] as string[],
  extra_requirements: '',
})

const plan = ref<AIPlan | null>(null)
const loading = ref(false)
const saving = ref(false)
const llmEnabled = ref(false)
const stats = ref<any>(null)
const modelInfo = ref<any>(null)
const optimizationData = ref<any>(null)
const modelInfoOpen = ref<string[]>([])

const bmi = computed(() => {
  const u = userStore.userInfo
  if (!u?.height || !u?.weight) return null
  return Math.round((u.weight / Math.pow(u.height / 100, 2)) * 10) / 10
})
const bmiTag = computed(() => {
  if (!bmi.value) return '--'
  if (bmi.value < 18.5) return '偏瘦'
  if (bmi.value < 24) return '正常'
  if (bmi.value < 28) return '超重'
  return '肥胖'
})
const levelLabel = computed(() => {
  const m: Record<string, string> = { beginner: '新手', intermediate: '进阶', advanced: '高阶' }
  return m[userStore.userInfo?.level || 'beginner']
})

function actionTagType(t: string) {
  const m: Record<string, string> = { squat: '', pushup: 'success', plank: 'warning', lunge: 'danger' }
  return m[t] || ''
}

async function handleGenerate() {
  loading.value = true
  try {
    const res: any = await aiModelApi.recommendPlan({
      goal: form.goal,
      weeks: form.weeks,
      days_per_week: form.days_per_week,
      focus_areas: form.focus_areas.length ? form.focus_areas : undefined,
      extra_requirements: form.extra_requirements || undefined,
    })
    plan.value = res
    ElMessage.success(res.source === 'deepseek' ? 'DeepSeek 已为你生成专属计划' : '已生成本地规则计划')
  } catch (e: any) {
    console.error(e)
    ElMessage.error(e?.response?.data?.detail || 'AI 生成失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function handleSavePlan() {
  if (!plan.value) return
  try {
    await ElMessageBox.confirm(
      `将「${plan.value.name}」保存到训练计划库？`,
      '保存确认',
      { confirmButtonText: '保存', cancelButtonText: '取消', type: 'info' }
    )
  } catch {
    return
  }
  saving.value = true
  try {
    await planApi.createPlan({
      name: plan.value.name,
      description: plan.value.description,
      start_date: plan.value.start_date,
      end_date: plan.value.end_date,
      items: plan.value.items,
    })
    ElMessage.success('已保存到训练计划，正在跳转…')
    setTimeout(() => router.push('/plans'), 800)
  } catch (e) {
    console.error(e)
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  if (!userStore.userInfo) {
    await userStore.fetchProfile().catch(() => {})
  }
  try {
    const [statusRes, statsRes, infoRes, optRes]: any[] = await Promise.allSettled([
      aiModelApi.recommendStatus(),
      trainingApi.getStats(),
      aiModelApi.getInfo(),
      aiModelApi.getOptimization(),
    ]).then(arr => arr.map((r: any) => r.status === 'fulfilled' ? r.value : null))
    if (statusRes) llmEnabled.value = !!statusRes.llm_enabled
    if (statsRes) stats.value = statsRes
    if (infoRes) modelInfo.value = infoRes
    if (optRes) optimizationData.value = optRes
  } catch (e) {
    console.warn('部分数据加载失败', e)
  }
})
</script>

<style scoped lang="scss">
.stat-row { margin-bottom: 0; }
.stat-card { padding: 0; }
.stat-card :deep(.el-card__body) { display: flex; align-items: center; gap: 16px; padding: 18px; width: 100%; }
.stat-icon { width: 52px; height: 52px; border-radius: 12px; display: flex; align-items: center; justify-content: center; color: #fff; flex-shrink: 0; }
.stat-info { flex: 1; min-width: 0; }
.stat-value { font-size: 20px; font-weight: 700; color: #303133; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.stat-label { font-size: 12px; color: #909399; margin-top: 4px; }

.card-title { font-size: 16px; font-weight: 600; color: #303133; }

.form-card { height: 100%; }
.form-card :deep(.el-form-item) { margin-bottom: 18px; }
.form-card :deep(.el-radio-button__inner) { padding: 8px 14px; }
.hint-line { display: flex; align-items: center; gap: 6px; color: #909399; font-size: 12px; padding: 8px 0; }

.result-card { min-height: 600px; }
.empty-result {
  height: 500px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  color: #909399;
  p { margin: 0; font-size: 14px; }
  .empty-hint { font-size: 12px; color: #c0c4cc; }
}

.plan-content {
  .section-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 15px;
    font-weight: 600;
    color: #303133;
    margin-bottom: 12px;
  }
}

.info-box {
  padding: 12px 16px;
  border-radius: 8px;
  border-left: 4px solid;
  font-size: 13px;
  line-height: 1.7;
  color: #606266;
}
.info-box-blue { background: #ecf5ff; border-color: #409eff; }
.info-box-orange { background: #fdf6ec; border-color: #e6a23c; }
.info-title { font-weight: 600; color: #303133; margin-bottom: 6px; display: flex; align-items: center; gap: 6px; }
.caution-list { margin: 0; padding-left: 20px; }
.caution-list li { margin-bottom: 4px; }

.pipeline-mini { padding: 12px; background: #f9f9fb; border-radius: 8px; }
.pipeline-mini-title { font-size: 13px; font-weight: 600; color: #303133; margin-bottom: 8px; }
.pipeline-step-mini { font-size: 12px; color: #606266; line-height: 1.7; }
</style>
