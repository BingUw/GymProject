<template>
  <div class="page-container">
    <el-row :gutter="20">
      <!-- 视频区域 -->
      <el-col :span="16">
        <el-card shadow="hover" class="video-card">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span class="card-title">实时体态分析</span>
              <div style="display: flex; gap: 12px; align-items: center">
                <el-select v-model="recognitionMode" style="width: 160px" :disabled="isAnalyzing" @change="onModeChange">
                  <el-option label="AI自动识别" value="auto">
                    <el-icon style="margin-right:4px"><Cpu /></el-icon> AI自动识别
                  </el-option>
                  <el-option label="规则引擎-深蹲" value="squat" />
                  <el-option label="规则引擎-俯卧撑" value="pushup" />
                  <el-option label="规则引擎-平板支撑" value="plank" />
                  <el-option label="规则引擎-弓步蹲" value="lunge" />
                </el-select>
                <el-tag v-if="recognizedAction && recognitionMode === 'auto'" type="success" size="small">
                  识别: {{ recognizedAction === 'squat' ? '深蹲' : '俯卧撑' }}
                  <span v-if="recognizedConfidence">({{ (recognizedConfidence * 100).toFixed(0) }}%)</span>
                </el-tag>
                <el-button
                  :type="isAnalyzing ? 'danger' : 'primary'"
                  @click="toggleAnalysis"
                >
                  {{ isAnalyzing ? '停止分析' : '开始分析' }}
                </el-button>
              </div>
            </div>
          </template>

          <div class="video-container">
            <video ref="videoRef" autoplay playsinline muted class="video-feed" />
            <canvas ref="canvasRef" class="skeleton-overlay" />
            <div v-if="!isCameraReady" class="video-placeholder">
              <el-icon :size="64"><Camera /></el-icon>
              <p>点击"开始分析"启动摄像头</p>
            </div>
            <!-- 实时角度标注 -->
            <div v-if="currentAngles" class="angle-overlay">
              <div class="angle-item" v-for="(val, key) in displayAngles" :key="key">
                {{ key }}: {{ val }}°
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 反馈面板 -->
      <el-col :span="8">
        <el-card shadow="hover" class="feedback-card">
          <template #header>
            <span class="card-title">实时反馈</span>
          </template>

          <!-- 评分仪表盘 -->
          <div class="score-gauge">
            <el-progress
              type="dashboard"
              :percentage="currentScore"
              :color="scoreColors"
              :width="160"
              :stroke-width="12"
            >
              <template #default="{ percentage }">
                <div class="score-text">
                  <span class="score-num">{{ percentage }}</span>
                  <span class="score-label">动作评分</span>
                </div>
              </template>
            </el-progress>
          </div>

          <!-- 问题列表 -->
          <div class="issues-section" v-if="currentIssues.length">
            <h4>检测到的问题</h4>
            <el-alert
              v-for="(issue, idx) in currentIssues"
              :key="idx"
              :title="issue"
              type="warning"
              :closable="false"
              show-icon
              style="margin-bottom: 8px"
            />
          </div>

          <!-- 建议 -->
          <div class="suggestions-section" v-if="currentSuggestions.length">
            <h4>改进建议</h4>
            <div v-for="(sug, idx) in currentSuggestions" :key="idx" class="suggestion-item">
              {{ sug }}
            </div>
          </div>

          <!-- 语音提示开关 -->
          <div class="voice-toggle">
            <el-switch v-model="voiceEnabled" active-text="语音提示" />
          </div>
        </el-card>

        <!-- 训练统计 -->
        <el-card shadow="hover" style="margin-top: 20px">
          <template #header>
            <span class="card-title">本次训练</span>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="识别模式">
              <el-tag :type="recognitionMode === 'auto' ? 'warning' : 'info'" size="small">
                {{ recognitionMode === 'auto' ? 'AI 自动识别' : '规则引擎' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="当前动作">
              <span style="font-weight: 600">{{ actionLabel }}</span>
              <el-tag v-if="recognitionMode === 'auto' && recognizedConfidence > 0" type="success" size="small" style="margin-left: 8px">
                {{ (recognizedConfidence * 100).toFixed(0) }}%
              </el-tag>
              <el-tag v-if="recognitionMode === 'auto' && !recognizedAction && isAnalyzing" type="info" size="small" style="margin-left: 8px">
                识别中...
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="时长">{{ sessionDuration }}</el-descriptions-item>
            <el-descriptions-item label="完成次数">
              <span style="font-weight: 600; color: #409eff">{{ repCount }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="帧数">{{ frameCount }}</el-descriptions-item>
            <el-descriptions-item label="平均评分">{{ avgScore }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Camera, Cpu } from '@element-plus/icons-vue'
import { analysisApi, aiModelApi, trainingApi } from '@/api'

const ACTION_LABELS: Record<string, string> = {
  squat: '深蹲', pushup: '俯卧撑', plank: '平板支撑', lunge: '弓步蹲',
}
const ANGLE_LABELS: Record<string, string> = {
  left_knee: '左膝', right_knee: '右膝', left_hip: '左髋', right_hip: '右髋',
  spine_angle: '脊柱',
}

const videoRef = ref<HTMLVideoElement>()
const canvasRef = ref<HTMLCanvasElement>()
const actionType = ref('squat')
const recognitionMode = ref('auto')
const recognizedAction = ref('')
const recognizedConfidence = ref(0)
const isAnalyzing = ref(false)
const isCameraReady = ref(false)
const voiceEnabled = ref(true)
const keypointsBuffer = ref<any[]>([])
const STGCN_SEQ_LEN = 64
const STGCN_INFER_INTERVAL = 16
let stgcnPending = false
const currentScore = ref(0)
const currentIssues = ref<string[]>([])
const currentSuggestions = ref<string[]>([])
const currentAngles = ref<Record<string, number> | null>(null)
const frameCount = ref(0)
const scoreHistory = ref<number[]>([])
const startTime = ref(0)
let animationId: number | null = null
let stream: MediaStream | null = null
let lastSpeakTime = 0

const repCount = ref(0)
const allIssues = ref<Map<string, number>>(new Map())
const detailScoresAcc = ref<Record<string, number[]>>({})
type RepPhase = 'up' | 'down'
const repState = ref<{ phase: RepPhase; lastAngle: number }>({ phase: 'up', lastAngle: 180 })
const REP_THRESHOLDS: Record<string, { angleKey: string; downAt: number; upAt: number }> = {
  squat: { angleKey: 'left_knee', downAt: 110, upAt: 160 },
  pushup: { angleKey: 'left_elbow', downAt: 100, upAt: 150 },
  lunge: { angleKey: 'left_knee', downAt: 110, upAt: 160 },
  plank: { angleKey: 'left_hip', downAt: 0, upAt: 0 },
}

function onModeChange(mode: string) {
  if (mode !== 'auto') {
    actionType.value = mode
    recognizedAction.value = ''
    recognizedConfidence.value = 0
  }
}
const actionLabel = computed(() => {
  if (recognitionMode.value === 'auto' && recognizedAction.value) {
    return ACTION_LABELS[recognizedAction.value] || recognizedAction.value
  }
  return ACTION_LABELS[actionType.value] || actionType.value
})
const avgScore = computed(() => {
  if (!scoreHistory.value.length) return '0'
  return (scoreHistory.value.reduce((a, b) => a + b, 0) / scoreHistory.value.length).toFixed(1)
})
const sessionDuration = computed(() => {
  if (!startTime.value) return '0秒'
  const secs = Math.floor((Date.now() - startTime.value) / 1000)
  if (secs < 60) return `${secs}秒`
  return `${Math.floor(secs / 60)}分${secs % 60}秒`
})
const displayAngles = computed(() => {
  if (!currentAngles.value) return {}
  const result: Record<string, number> = {}
  for (const [key, val] of Object.entries(currentAngles.value)) {
    if (ANGLE_LABELS[key]) {
      result[ANGLE_LABELS[key]] = val
    }
  }
  return result
})

const scoreColors = [
  { color: '#f56c6c', percentage: 40 },
  { color: '#e6a23c', percentage: 70 },
  { color: '#67c23a', percentage: 100 },
]

async function toggleAnalysis() {
  if (isAnalyzing.value) {
    stopAnalysis()
  } else {
    await startAnalysis()
  }
}

async function startAnalysis() {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480, facingMode: 'user' },
    })
    if (videoRef.value) {
      videoRef.value.srcObject = stream
      await videoRef.value.play()
    }
    isCameraReady.value = true
    isAnalyzing.value = true
    startTime.value = Date.now()
    frameCount.value = 0
    scoreHistory.value = []
    repCount.value = 0
    allIssues.value = new Map()
    detailScoresAcc.value = {}
    repState.value = { phase: 'up', lastAngle: 180 }
    analyzeLoop()
  } catch (err) {
    console.error('Failed to access camera:', err)
    ElMessage.error('无法访问摄像头，请检查浏览器权限')
  }
}

function stopAnalysis() {
  const wasAnalyzing = isAnalyzing.value
  const sessionFrames = frameCount.value
  isAnalyzing.value = false
  if (animationId) {
    cancelAnimationFrame(animationId)
    animationId = null
  }
  if (stream) {
    stream.getTracks().forEach((t) => t.stop())
    stream = null
  }
  isCameraReady.value = false
  keypointsBuffer.value = []
  stgcnPending = false

  if (wasAnalyzing && sessionFrames >= 5) {
    saveTrainingRecord()
  }
}

async function saveTrainingRecord() {
  const duration = Math.max(1, Math.floor((Date.now() - startTime.value) / 1000))
  const avg = scoreHistory.value.length
    ? scoreHistory.value.reduce((a, b) => a + b, 0) / scoreHistory.value.length
    : 0
  const finalAction = recognitionMode.value === 'auto' && recognizedAction.value
    ? recognizedAction.value
    : actionType.value
  const topIssues = Array.from(allIssues.value.entries())
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map(([msg, n]) => `${msg}(${n}次)`)
  const summary = topIssues.length
    ? `主要问题: ${topIssues.join('; ')}`
    : `${ACTION_LABELS[finalAction] || finalAction} 动作整体规范`
  const detail: Record<string, number> = {}
  for (const [k, arr] of Object.entries(detailScoresAcc.value)) {
    if (arr.length) {
      detail[k] = Math.round((arr.reduce((a, b) => a + b, 0) / arr.length) * 10) / 10
    }
  }

  try {
    await trainingApi.createRecord({
      action_type: finalAction,
      scene: 'home',
      duration,
      rep_count: repCount.value,
      overall_score: Math.round(avg * 10) / 10,
      feedback_summary: summary,
      detail_scores: detail,
    })
    ElMessage.success(`训练记录已保存（${duration}秒 / ${repCount.value}次 / 评分${Math.round(avg)}）`)
  } catch (e) {
    console.warn('保存训练记录失败:', e)
  }
}

function updateRepCount(angles: Record<string, number>) {
  const cfg = REP_THRESHOLDS[recognitionMode.value === 'auto' ? (recognizedAction.value || actionType.value) : actionType.value]
  if (!cfg || cfg.downAt === 0) return
  const a = angles[cfg.angleKey]
  if (typeof a !== 'number') return
  if (repState.value.phase === 'up' && a < cfg.downAt) {
    repState.value.phase = 'down'
  } else if (repState.value.phase === 'down' && a > cfg.upAt) {
    repState.value.phase = 'up'
    repCount.value += 1
  }
  repState.value.lastAngle = a
}

function analyzeLoop() {
  if (!isAnalyzing.value) return

  captureAndAnalyze()
  animationId = requestAnimationFrame(() => {
    setTimeout(analyzeLoop, 200)
  })
}

async function captureAndAnalyze() {
  if (!videoRef.value || !canvasRef.value) return

  const canvas = canvasRef.value
  const video = videoRef.value
  canvas.width = video.videoWidth || 640
  canvas.height = video.videoHeight || 480
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  ctx.drawImage(video, 0, 0)
  const dataUrl = canvas.toDataURL('image/jpeg', 0.7)
  const base64 = dataUrl.split(',')[1]

  try {
    const requestAction = recognitionMode.value === 'auto' ? 'auto' : actionType.value
    const result: any = await analysisApi.analyzeFrame({
      action_type: requestAction,
      image: base64,
    })

    if (result.detected) {
      if (recognitionMode.value === 'auto' && result.keypoints) {
        keypointsBuffer.value.push(result.keypoints)
        if (keypointsBuffer.value.length > STGCN_SEQ_LEN) {
          keypointsBuffer.value = keypointsBuffer.value.slice(-STGCN_SEQ_LEN)
        }
        if (
          keypointsBuffer.value.length >= STGCN_SEQ_LEN
          && keypointsBuffer.value.length % STGCN_INFER_INTERVAL === 0
          && !stgcnPending
        ) {
          triggerSTGCN()
        }
      }
      if (result.action_type && result.action_type !== 'auto') {
        recognizedAction.value = result.action_type
      }
      currentScore.value = Math.round(result.score)
      currentIssues.value = result.issues || []
      currentSuggestions.value = result.suggestions || []
      currentAngles.value = result.angles || null
      scoreHistory.value.push(result.score)
      frameCount.value++

      for (const issue of result.issues || []) {
        allIssues.value.set(issue, (allIssues.value.get(issue) || 0) + 1)
      }
      if (result.angles) {
        for (const [k, v] of Object.entries(result.angles as Record<string, number>)) {
          if (!detailScoresAcc.value[k]) detailScoresAcc.value[k] = []
          detailScoresAcc.value[k].push(v as number)
        }
        updateRepCount(result.angles as Record<string, number>)
      }

      drawSkeleton(ctx, result.keypoints, canvas.width, canvas.height)

      if (voiceEnabled.value && result.voice_prompt && Date.now() - lastSpeakTime > 3000) {
        speak(result.voice_prompt)
        lastSpeakTime = Date.now()
      }
    }
  } catch {
    // API not connected
  }
}

async function triggerSTGCN() {
  if (stgcnPending || keypointsBuffer.value.length < STGCN_SEQ_LEN) return
  stgcnPending = true
  try {
    const seq = keypointsBuffer.value.slice(-STGCN_SEQ_LEN)
    const res: any = await aiModelApi.predict({ keypoints_sequence: seq })
    if (res.success && res.result) {
      recognizedAction.value = res.result.action
      recognizedConfidence.value = res.result.confidence || 0
      actionType.value = res.result.action
    }
  } catch (e) {
    console.error('ST-GCN predict error', e)
  } finally {
    stgcnPending = false
  }
}

function drawSkeleton(ctx: CanvasRenderingContext2D, keypoints: number[][], w: number, h: number) {
  if (!keypoints?.length) return
  ctx.clearRect(0, 0, w, h)

  const connections = [
    [11, 13], [13, 15], [12, 14], [14, 16],
    [11, 12], [11, 23], [12, 24], [23, 24],
    [23, 25], [25, 27], [24, 26], [26, 28],
  ]

  ctx.strokeStyle = '#00ff00'
  ctx.lineWidth = 3
  for (const [i, j] of connections) {
    if (keypoints[i] && keypoints[j]) {
      ctx.beginPath()
      ctx.moveTo(keypoints[i][0] * w, keypoints[i][1] * h)
      ctx.lineTo(keypoints[j][0] * w, keypoints[j][1] * h)
      ctx.stroke()
    }
  }

  ctx.fillStyle = '#ff0000'
  for (const kp of keypoints) {
    if (kp) {
      ctx.beginPath()
      ctx.arc(kp[0] * w, kp[1] * h, 4, 0, Math.PI * 2)
      ctx.fill()
    }
  }
}

function speak(text: string) {
  if ('speechSynthesis' in window) {
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = 'zh-CN'
    utterance.rate = 1.2
    window.speechSynthesis.speak(utterance)
  }
}

onUnmounted(stopAnalysis)
</script>

<style scoped lang="scss">
.card-title { font-size: 16px; font-weight: 600; }

.video-card {
  .video-container {
    position: relative;
    background: #000;
    border-radius: 8px;
    overflow: hidden;
    aspect-ratio: 4 / 3;
  }

  .video-feed {
    width: 100%;
    height: 100%;
    object-fit: cover;
    transform: scaleX(-1);
  }

  .skeleton-overlay {
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    transform: scaleX(-1);
  }

  .video-placeholder {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    color: #606266;
    background: #1a1a2e;

    p { margin-top: 12px; color: #909399; }
  }

  .angle-overlay {
    position: absolute;
    top: 12px;
    left: 12px;
    display: flex;
    flex-direction: column;
    gap: 4px;

    .angle-item {
      background: rgba(0, 0, 0, 0.7);
      color: #00ff00;
      padding: 4px 10px;
      border-radius: 4px;
      font-size: 13px;
      font-family: monospace;
    }
  }
}

.feedback-card {
  .score-gauge {
    display: flex;
    justify-content: center;
    margin-bottom: 20px;
  }
  .score-text {
    display: flex;
    flex-direction: column;
    align-items: center;
    .score-num { font-size: 32px; font-weight: 700; color: #303133; }
    .score-label { font-size: 12px; color: #909399; }
  }
  .issues-section, .suggestions-section {
    margin-top: 16px;
    h4 { margin-bottom: 8px; color: #303133; font-size: 14px; }
  }
  .suggestion-item {
    padding: 6px 0;
    font-size: 13px;
    color: #606266;
    border-bottom: 1px solid #f0f0f0;
  }
  .voice-toggle {
    margin-top: 20px;
    padding-top: 16px;
    border-top: 1px solid #f0f0f0;
  }
}
</style>
