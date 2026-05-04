<template>
  <el-container class="main-layout">
    <el-aside :width="isCollapse ? '64px' : '220px'" class="sidebar">
      <div class="logo" @click="$router.push('/dashboard')">
        <span class="logo-icon">💪</span>
        <span v-if="!isCollapse" class="logo-text">智能健身指导</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapse"
        router
        background-color="#1a1a2e"
        text-color="#a0a0b0"
        active-text-color="#409eff"
      >
        <el-menu-item index="/dashboard">
          <el-icon><DataAnalysis /></el-icon>
          <template #title>数据概览</template>
        </el-menu-item>
        <el-menu-item index="/analysis">
          <el-icon><Camera /></el-icon>
          <template #title>实时分析</template>
        </el-menu-item>
        <el-menu-item index="/training">
          <el-icon><List /></el-icon>
          <template #title>训练记录</template>
        </el-menu-item>
        <el-menu-item index="/plans">
          <el-icon><Calendar /></el-icon>
          <template #title>训练计划</template>
        </el-menu-item>
        <el-menu-item index="/ai-model">
          <el-icon><MagicStick /></el-icon>
          <template #title>AI 健身计划</template>
        </el-menu-item>
        <el-menu-item index="/profile">
          <el-icon><User /></el-icon>
          <template #title>个人中心</template>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="isCollapse = !isCollapse">
            <Fold v-if="!isCollapse" />
            <Expand v-else />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item>{{ currentTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <span class="welcome">{{ userStore.userInfo?.nickname || '用户' }}</span>
          <el-dropdown>
            <el-avatar :size="36" :src="userStore.userInfo?.avatar || undefined">
              {{ (userStore.userInfo?.nickname || 'U')[0] }}
            </el-avatar>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="$router.push('/profile')">个人中心</el-dropdown-item>
                <el-dropdown-item divided @click="userStore.logout()">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import {
  DataAnalysis, Camera, List, Calendar, User, MagicStick,
  Fold, Expand,
} from '@element-plus/icons-vue'

const route = useRoute()
const userStore = useUserStore()
const isCollapse = ref(false)

const titleMap: Record<string, string> = {
  '/dashboard': '数据概览',
  '/analysis': '实时分析',
  '/training': '训练记录',
  '/plans': '训练计划',
  '/plans/create': '创建计划',
  '/ai-model': 'AI 健身计划',
  '/profile': '个人中心',
}

const activeMenu = computed(() => route.path)
const currentTitle = computed(() => titleMap[route.path] || '')

onMounted(() => {
  if (!userStore.userInfo) {
    userStore.fetchProfile()
  }
})
</script>

<style scoped lang="scss">
.main-layout {
  height: 100vh;
}

.sidebar {
  background-color: #1a1a2e;
  transition: width 0.3s;
  overflow: hidden;

  .logo {
    height: 60px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    cursor: pointer;
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);

    .logo-icon {
      font-size: 24px;
    }

    .logo-text {
      color: #fff;
      font-size: 16px;
      font-weight: 600;
      white-space: nowrap;
    }
  }

  :deep(.el-menu) {
    border-right: none;
  }
}

.header {
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
  padding: 0 20px;

  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;

    .collapse-btn {
      font-size: 20px;
      cursor: pointer;
      color: #606266;
    }
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: 12px;

    .welcome {
      color: #606266;
      font-size: 14px;
    }
  }
}

.main-content {
  background: #f0f2f5;
  overflow-y: auto;
}
</style>
