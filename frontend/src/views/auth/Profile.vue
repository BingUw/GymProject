<template>
  <div class="page-container">
    <el-card shadow="hover">
      <template #header>
        <span class="card-title">个人信息</span>
      </template>
      <el-form
        ref="formRef"
        :model="form"
        label-width="80px"
        style="max-width: 500px"
        v-loading="loading"
      >
        <el-form-item label="用户名">
          <el-input :value="userStore.userInfo?.username" disabled />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input :value="userStore.userInfo?.email" disabled />
        </el-form-item>
        <el-form-item label="昵称">
          <el-input v-model="form.nickname" />
        </el-form-item>
        <el-form-item label="等级">
          <el-select v-model="form.level">
            <el-option label="健身新手" value="beginner" />
            <el-option label="普通爱好者" value="intermediate" />
            <el-option label="有经验者" value="advanced" />
          </el-select>
        </el-form-item>
        <el-form-item label="身高(cm)">
          <el-input-number v-model="form.height" :min="100" :max="250" />
        </el-form-item>
        <el-form-item label="体重(kg)">
          <el-input-number v-model="form.weight" :min="30" :max="200" :precision="1" />
        </el-form-item>
        <el-form-item label="年龄">
          <el-input-number v-model="form.age" :min="10" :max="100" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSave">保存修改</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import { userApi } from '@/api'
import { ElMessage } from 'element-plus'

const userStore = useUserStore()
const loading = ref(false)

const form = reactive({
  nickname: '',
  level: 'beginner',
  height: null as number | null,
  weight: null as number | null,
  age: null as number | null,
})

onMounted(() => {
  if (userStore.userInfo) {
    form.nickname = userStore.userInfo.nickname
    form.level = userStore.userInfo.level
    form.height = userStore.userInfo.height
    form.weight = userStore.userInfo.weight
    form.age = userStore.userInfo.age
  }
})

async function handleSave() {
  loading.value = true
  try {
    await userApi.updateProfile(form)
    await userStore.fetchProfile()
    ElMessage.success('保存成功')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.card-title { font-size: 18px; font-weight: 600; }
</style>
