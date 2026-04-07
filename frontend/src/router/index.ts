import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/auth/Login.vue'),
      meta: { requiresAuth: false },
    },
    {
      path: '/register',
      name: 'Register',
      component: () => import('@/views/auth/Register.vue'),
      meta: { requiresAuth: false },
    },
    {
      path: '/',
      component: () => import('@/layouts/MainLayout.vue'),
      meta: { requiresAuth: true },
      children: [
        {
          path: '',
          redirect: '/dashboard',
        },
        {
          path: 'dashboard',
          name: 'Dashboard',
          component: () => import('@/views/dashboard/Dashboard.vue'),
        },
        {
          path: 'training',
          name: 'Training',
          component: () => import('@/views/training/TrainingRecords.vue'),
        },
        {
          path: 'analysis',
          name: 'Analysis',
          component: () => import('@/views/analysis/RealtimeAnalysis.vue'),
        },
        {
          path: 'plans',
          name: 'Plans',
          component: () => import('@/views/plan/PlanList.vue'),
        },
        {
          path: 'plans/create',
          name: 'PlanCreate',
          component: () => import('@/views/plan/PlanCreate.vue'),
        },
        {
          path: 'ai-model',
          name: 'AIModel',
          component: () => import('@/views/ai/AIModel.vue'),
        },
        {
          path: 'profile',
          name: 'Profile',
          component: () => import('@/views/auth/Profile.vue'),
        },
      ],
    },
  ],
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.meta.requiresAuth !== false && !token) {
    next('/login')
  } else {
    next()
  }
})

export default router
