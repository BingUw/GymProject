<template>
  <div class="page-container">
    <!-- 模型状态概览 -->
    <el-row :gutter="20" class="stat-row">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #667eea, #764ba2)">
            <el-icon :size="28"><Cpu /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">ST-GCN</div>
            <div class="stat-label">模型架构</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #f093fb, #f5576c)">
            <el-icon :size="28"><TrendCharts /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ modelInfo?.training?.best_val_accuracy || '--' }}%</div>
            <div class="stat-label">验证准确率</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #4facfe, #00f2fe)">
            <el-icon :size="28"><Document /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ modelInfo?.model_size_mb || '--' }} MB</div>
            <div class="stat-label">模型大小</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" :style="{ background: modelInfo?.available ? 'linear-gradient(135deg, #43e97b, #38f9d7)' : 'linear-gradient(135deg, #fa709a, #fee140)' }">
            <el-icon :size="28"><CircleCheckFilled v-if="modelInfo?.available" /><WarningFilled v-else /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ modelInfo?.available ? '已加载' : '未加载' }}</div>
            <div class="stat-label">运行状态</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <!-- 训练系统 -->
      <el-col :span="14">
        <el-card shadow="hover">
          <template #header>
            <span class="card-title">训练系统</span>
          </template>

          <!-- 训练曲线图 -->
          <div ref="trainingChartRef" style="height: 320px; margin-bottom: 20px"></div>

          <!-- 训练配置 -->
          <el-descriptions title="训练配置" :column="2" border size="small">
            <el-descriptions-item label="数据集">{{ modelInfo?.training?.dataset }}</el-descriptions-item>
            <el-descriptions-item label="训练设备">{{ modelInfo?.training?.device }}</el-descriptions-item>
            <el-descriptions-item label="训练样本">{{ modelInfo?.training?.total_samples }}（原始{{ modelInfo?.training?.original_videos }}视频 × 数据增强）</el-descriptions-item>
            <el-descriptions-item label="数据增强">{{ modelInfo?.training?.augmentation }}</el-descriptions-item>
            <el-descriptions-item label="训练轮次">{{ modelInfo?.training?.epochs }} epochs</el-descriptions-item>
            <el-descriptions-item label="批次大小">{{ modelInfo?.training?.batch_size }}</el-descriptions-item>
            <el-descriptions-item label="优化器">{{ modelInfo?.training?.optimizer }}</el-descriptions-item>
            <el-descriptions-item label="学习率调度">{{ modelInfo?.training?.scheduler }}</el-descriptions-item>
            <el-descriptions-item label="损失函数">{{ modelInfo?.training?.loss }}</el-descriptions-item>
            <el-descriptions-item label="数据划分">{{ modelInfo?.training?.split }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <!-- 模型架构 -->
      <el-col :span="10">
        <el-card shadow="hover">
          <template #header>
            <span class="card-title">模型架构</span>
          </template>

          <div class="arch-info">
            <div class="arch-title">{{ modelInfo?.model_name }}</div>
            <el-tag type="success" style="margin-bottom: 16px">{{ modelInfo?.task }}</el-tag>

            <el-descriptions :column="1" border size="small" style="margin-bottom: 16px">
              <el-descriptions-item label="输入维度">{{ modelInfo?.input_shape }}</el-descriptions-item>
              <el-descriptions-item label="输入说明">{{ modelInfo?.input_desc }}</el-descriptions-item>
              <el-descriptions-item label="骨骼图">{{ modelInfo?.architecture?.graph }}</el-descriptions-item>
              <el-descriptions-item label="时序卷积核">{{ modelInfo?.architecture?.temporal_kernel }}</el-descriptions-item>
              <el-descriptions-item label="参数量">{{ modelInfo?.architecture?.total_params }}</el-descriptions-item>
              <el-descriptions-item label="输出层">{{ modelInfo?.architecture?.final_layers }}</el-descriptions-item>
            </el-descriptions>

            <!-- 网络层可视化 -->
            <div class="layer-flow">
              <div class="layer-title">网络层结构</div>
              <div class="layer-blocks">
                <div class="layer-block input-block">
                  <span>Input</span>
                  <small>(3, 64, 33)</small>
                </div>
                <el-icon class="layer-arrow"><ArrowRight /></el-icon>
                <div v-for="(block, idx) in modelInfo?.architecture?.blocks" :key="idx" class="layer-block-wrapper">
                  <div class="layer-block" :class="{ 'stride-block': block.stride > 1 }">
                    <span>STGCNBlock</span>
                    <small>{{ block.channels }}</small>
                    <small v-if="block.stride > 1" class="stride-tag">stride={{ block.stride }}</small>
                  </div>
                  <el-icon class="layer-arrow" v-if="idx < modelInfo.architecture.blocks.length - 1"><ArrowRight /></el-icon>
                </div>
                <el-icon class="layer-arrow"><ArrowRight /></el-icon>
                <div class="layer-block output-block">
                  <span>Output</span>
                  <small>{{ modelInfo?.classes?.join(' / ') }}</small>
                </div>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 预处理流程 -->
        <el-card shadow="hover" style="margin-top: 20px">
          <template #header>
            <span class="card-title">数据预处理</span>
          </template>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="关键点检测">{{ modelInfo?.preprocessing?.keypoint_extractor }}</el-descriptions-item>
            <el-descriptions-item label="每帧关键点">{{ modelInfo?.preprocessing?.keypoints_per_frame }} 个</el-descriptions-item>
            <el-descriptions-item label="使用通道">{{ modelInfo?.preprocessing?.channels_used }}</el-descriptions-item>
            <el-descriptions-item label="序列长度">{{ modelInfo?.preprocessing?.sequence_length }} 帧</el-descriptions-item>
            <el-descriptions-item label="填充策略">{{ modelInfo?.preprocessing?.padding }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>

    <!-- 推理系统 -->
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span class="card-title">推理系统</span>
              <el-tag :type="modelInfo?.available ? 'success' : 'danger'">
                {{ modelInfo?.available ? 'ONNX Runtime 就绪' : '模型未加载' }}
              </el-tag>
            </div>
          </template>

          <el-row :gutter="20">
            <el-col :span="12">
              <div class="inference-pipeline">
                <div class="pipeline-title">推理流水线</div>
                <div class="pipeline-steps">
                  <div class="pipeline-step">
                    <div class="step-num">1</div>
                    <div class="step-content">
                      <div class="step-name">摄像头采集</div>
                      <div class="step-desc">实时视频帧输入</div>
                    </div>
                  </div>
                  <div class="pipeline-step">
                    <div class="step-num">2</div>
                    <div class="step-content">
                      <div class="step-name">MediaPipe 姿态检测</div>
                      <div class="step-desc">提取 33 个人体关键点 (x, y, visibility)</div>
                    </div>
                  </div>
                  <div class="pipeline-step">
                    <div class="step-num">3</div>
                    <div class="step-content">
                      <div class="step-name">64 帧滑动窗口</div>
                      <div class="step-desc">累积关键点序列，每 16 帧触发一次推理</div>
                    </div>
                  </div>
                  <div class="pipeline-step highlight">
                    <div class="step-num">4</div>
                    <div class="step-content">
                      <div class="step-name">ST-GCN 动作分类</div>
                      <div class="step-desc">ONNX Runtime 推理 → 输出 squat / pushup 概率</div>
                    </div>
                  </div>
                  <div class="pipeline-step">
                    <div class="step-num">5</div>
                    <div class="step-content">
                      <div class="step-name">规则引擎评估</div>
                      <div class="step-desc">根据识别的动作类型，评估关节角度和体态标准度</div>
                    </div>
                  </div>
                  <div class="pipeline-step">
                    <div class="step-num">6</div>
                    <div class="step-content">
                      <div class="step-name">反馈生成</div>
                      <div class="step-desc">输出评分、建议、语音提示</div>
                    </div>
                  </div>
                </div>
              </div>
            </el-col>
            <el-col :span="12">
              <div class="model-comparison">
                <div class="pipeline-title">识别模式对比</div>
                <el-table :data="modeComparison" stripe style="width: 100%">
                  <el-table-column prop="feature" label="特性" width="160" />
                  <el-table-column prop="stgcn" label="ST-GCN 模型">
                    <template #default="{ row }">
                      <span :style="{ color: row.stgcnColor || '' }">{{ row.stgcn }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column prop="rule" label="规则引擎">
                    <template #default="{ row }">
                      <span :style="{ color: row.ruleColor || '' }">{{ row.rule }}</span>
                    </template>
                  </el-table-column>
                </el-table>

                <div style="margin-top: 20px">
                  <el-button type="primary" @click="$router.push('/analysis')">
                    前往实时分析体验
                  </el-button>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>
    </el-row>

    <!-- 性能优化对比 -->
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span class="card-title">性能优化：模型量化对比</span>
              <el-tag type="info">面向移动端/边缘设备部署</el-tag>
            </div>
          </template>

          <el-row :gutter="20">
            <el-col :span="14">
              <!-- 性能对比表格 -->
              <el-table :data="optimizationData?.benchmark || []" stripe border style="width: 100%">
                <el-table-column prop="name" label="模型版本" width="160">
                  <template #default="{ row }">
                    <span style="font-weight: 600">{{ row.name }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="size_mb" label="大小 (MB)" width="110" align="center">
                  <template #default="{ row }">
                    <span>{{ row.size_mb }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="size_reduction" label="体积缩减" width="100" align="center">
                  <template #default="{ row }">
                    <el-tag v-if="row.size_reduction !== '—'" type="success" size="small">{{ row.size_reduction }}</el-tag>
                    <span v-else>—</span>
                  </template>
                </el-table-column>
                <el-table-column prop="accuracy" label="准确率 (%)" width="110" align="center">
                  <template #default="{ row }">
                    <span :style="{ color: row.accuracy >= 99 ? '#67c23a' : '' , fontWeight: '600' }">{{ row.accuracy }}%</span>
                  </template>
                </el-table-column>
                <el-table-column prop="accuracy_diff" label="精度变化" width="100" align="center">
                  <template #default="{ row }">
                    <el-tag v-if="row.accuracy_diff !== '—'" :type="row.accuracy_diff.startsWith('+') ? 'success' : 'info'" size="small">{{ row.accuracy_diff }}</el-tag>
                    <span v-else>—</span>
                  </template>
                </el-table-column>
                <el-table-column prop="median_ms" label="延迟 (ms)" width="100" align="center" />
                <el-table-column prop="fps" label="FPS" width="80" align="center" />
              </el-table>

              <!-- 量化说明 -->
              <div class="optimization-desc" style="margin-top: 16px">
                <el-descriptions :column="2" border size="small">
                  <el-descriptions-item label="量化工具">ONNX Runtime INT8 Quantization</el-descriptions-item>
                  <el-descriptions-item label="目标平台">移动端 / 边缘设备</el-descriptions-item>
                  <el-descriptions-item label="校准样本">{{ optimizationData?.optimization_summary?.calibration_samples }} 个</el-descriptions-item>
                  <el-descriptions-item label="测试样本">{{ optimizationData?.optimization_summary?.test_samples }} 个</el-descriptions-item>
                  <el-descriptions-item label="最大体积缩减">{{ optimizationData?.optimization_summary?.max_size_reduction }}</el-descriptions-item>
                  <el-descriptions-item label="精度是否保持">
                    <el-tag type="success" size="small">{{ optimizationData?.optimization_summary?.accuracy_preserved ? '是' : '否' }}</el-tag>
                  </el-descriptions-item>
                </el-descriptions>
              </div>
            </el-col>

            <el-col :span="10">
              <!-- 模型大小对比柱状图 -->
              <div ref="sizeChartRef" style="height: 240px"></div>
              <!-- 准确率对比柱状图 -->
              <div ref="accChartRef" style="height: 240px"></div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { aiModelApi } from '@/api'
import * as echarts from 'echarts'
import {
  Cpu, TrendCharts, Document, CircleCheckFilled, WarningFilled, ArrowRight
} from '@element-plus/icons-vue'

const modelInfo = ref<any>(null)
const trainingHistory = ref<any>(null)
const optimizationData = ref<any>(null)
const trainingChartRef = ref<HTMLElement>()
const sizeChartRef = ref<HTMLElement>()
const accChartRef = ref<HTMLElement>()

const modeComparison = [
  { feature: '支持动作', stgcn: '深蹲、俯卧撑', rule: '全部 4 种', stgcnColor: '', ruleColor: '#67c23a' },
  { feature: '动作识别', stgcn: '自动识别', rule: '手动选择', stgcnColor: '#67c23a', ruleColor: '' },
  { feature: '识别依据', stgcn: '64帧骨骼时序特征', rule: '单帧关节角度阈值', stgcnColor: '', ruleColor: '' },
  { feature: '准确率', stgcn: '99.07%', rule: '基于专家规则', stgcnColor: '#67c23a', ruleColor: '' },
  { feature: '推理方式', stgcn: 'ONNX Runtime', rule: 'Python 规则计算', stgcnColor: '', ruleColor: '' },
  { feature: '适用场景', stgcn: '自动识别动作类型', rule: '精确评估动作质量', stgcnColor: '', ruleColor: '' },
]

onMounted(async () => {
  try {
    const [infoRes, historyRes, optRes]: any[] = await Promise.all([
      aiModelApi.getInfo(),
      aiModelApi.getTrainingHistory(),
      aiModelApi.getOptimization(),
    ])
    modelInfo.value = infoRes
    trainingHistory.value = historyRes
    optimizationData.value = optRes
    await nextTick()
    renderTrainingChart()
    renderOptimizationCharts()
  } catch (e) {
    console.error('Failed to load AI model info', e)
  }
})

function renderTrainingChart() {
  if (!trainingChartRef.value || !trainingHistory.value) return
  const chart = echarts.init(trainingChartRef.value)
  const history = trainingHistory.value.history

  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['训练准确率', '验证准确率', '损失值'], top: 0 },
    grid: { left: 50, right: 50, bottom: 30, top: 40 },
    xAxis: { type: 'category', data: history.map((h: any) => `E${h.epoch}`), name: 'Epoch' },
    yAxis: [
      { type: 'value', name: '准确率(%)', min: 80, max: 100, position: 'left' },
      { type: 'value', name: 'Loss', min: 0, max: 0.4, position: 'right' },
    ],
    series: [
      {
        name: '训练准确率', type: 'line', data: history.map((h: any) => h.train_acc),
        smooth: true, lineStyle: { width: 2 }, itemStyle: { color: '#409eff' },
      },
      {
        name: '验证准确率', type: 'line', data: history.map((h: any) => h.val_acc),
        smooth: true, lineStyle: { width: 2 }, itemStyle: { color: '#67c23a' },
      },
      {
        name: '损失值', type: 'line', yAxisIndex: 1, data: history.map((h: any) => h.loss),
        smooth: true, lineStyle: { width: 2, type: 'dashed' }, itemStyle: { color: '#f56c6c' },
      },
    ],
  })

  window.addEventListener('resize', () => chart.resize())
}

function renderOptimizationCharts() {
  if (!optimizationData.value) return
  const bm = optimizationData.value.benchmark
  const names = bm.map((b: any) => b.name)
  const colors = ['#409eff', '#67c23a', '#e6a23c']

  if (sizeChartRef.value) {
    const sizeChart = echarts.init(sizeChartRef.value)
    sizeChart.setOption({
      title: { text: '模型大小对比', textStyle: { fontSize: 14 }, left: 'center' },
      tooltip: { trigger: 'axis', formatter: '{b}: {c} MB' },
      grid: { left: 50, right: 20, bottom: 30, top: 40 },
      xAxis: { type: 'category', data: names, axisLabel: { fontSize: 11 } },
      yAxis: { type: 'value', name: 'MB', max: 5 },
      series: [{
        type: 'bar', barWidth: '50%',
        data: bm.map((b: any, i: number) => ({ value: b.size_mb, itemStyle: { color: colors[i] } })),
        label: { show: true, position: 'top', formatter: '{c} MB', fontSize: 11 },
      }],
    })
    window.addEventListener('resize', () => sizeChart.resize())
  }

  if (accChartRef.value) {
    const accChart = echarts.init(accChartRef.value)
    accChart.setOption({
      title: { text: '准确率对比', textStyle: { fontSize: 14 }, left: 'center' },
      tooltip: { trigger: 'axis', formatter: '{b}: {c}%' },
      grid: { left: 50, right: 20, bottom: 30, top: 40 },
      xAxis: { type: 'category', data: names, axisLabel: { fontSize: 11 } },
      yAxis: { type: 'value', name: '%', min: 97, max: 100 },
      series: [{
        type: 'bar', barWidth: '50%',
        data: bm.map((b: any, i: number) => ({ value: b.accuracy, itemStyle: { color: colors[i] } })),
        label: { show: true, position: 'top', formatter: '{c}%', fontSize: 11 },
      }],
    })
    window.addEventListener('resize', () => accChart.resize())
  }
}
</script>

<style scoped>
.stat-row { margin-bottom: 0; }
.stat-card { display: flex; align-items: center; padding: 0; }
.stat-card :deep(.el-card__body) { display: flex; align-items: center; gap: 16px; padding: 20px; width: 100%; }
.stat-icon { width: 56px; height: 56px; border-radius: 12px; display: flex; align-items: center; justify-content: center; color: #fff; flex-shrink: 0; }
.stat-info { flex: 1; }
.stat-value { font-size: 22px; font-weight: 700; color: #303133; }
.stat-label { font-size: 13px; color: #909399; margin-top: 4px; }
.card-title { font-size: 16px; font-weight: 600; color: #303133; }

.arch-info { }
.arch-title { font-size: 18px; font-weight: 700; color: #303133; margin-bottom: 8px; }

.layer-flow { margin-top: 20px; }
.layer-title, .pipeline-title { font-size: 15px; font-weight: 600; color: #303133; margin-bottom: 12px; }
.layer-blocks { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; }
.layer-block-wrapper { display: flex; align-items: center; gap: 4px; }
.layer-block { background: #ecf5ff; border: 1px solid #d9ecff; border-radius: 8px; padding: 8px 12px; text-align: center; display: flex; flex-direction: column; gap: 2px; }
.layer-block span { font-size: 12px; font-weight: 600; color: #409eff; }
.layer-block small { font-size: 10px; color: #909399; }
.layer-block.stride-block { border-color: #f56c6c; background: #fef0f0; }
.layer-block.stride-block span { color: #f56c6c; }
.stride-tag { color: #f56c6c !important; font-weight: 600 !important; }
.layer-block.input-block { background: #f0f9eb; border-color: #e1f3d8; }
.layer-block.input-block span { color: #67c23a; }
.layer-block.output-block { background: #fdf6ec; border-color: #faecd8; }
.layer-block.output-block span { color: #e6a23c; }
.layer-arrow { color: #c0c4cc; font-size: 14px; }

.pipeline-steps { display: flex; flex-direction: column; gap: 12px; }
.pipeline-step { display: flex; align-items: flex-start; gap: 12px; padding: 10px 14px; background: #f9f9fb; border-radius: 8px; border-left: 3px solid #dcdfe6; transition: all 0.2s; }
.pipeline-step.highlight { background: #ecf5ff; border-left-color: #409eff; }
.step-num { width: 28px; height: 28px; border-radius: 50%; background: #409eff; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 700; flex-shrink: 0; }
.pipeline-step.highlight .step-num { background: #e6a23c; }
.step-name { font-size: 14px; font-weight: 600; color: #303133; }
.step-desc { font-size: 12px; color: #909399; margin-top: 2px; }
</style>
