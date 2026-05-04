import request from './request'

export const authApi = {
  login: (data: { username: string; password: string }) =>
    request.post('/auth/login', data),
  register: (data: { username: string; email: string; password: string; nickname?: string }) =>
    request.post('/auth/register', data),
}

export const userApi = {
  getProfile: () => request.get('/users/me'),
  updateProfile: (data: any) => request.put('/users/me', data),
}

export const trainingApi = {
  getRecords: (params?: { action_type?: string; page?: number; page_size?: number }) =>
    request.get('/training/records', { params }),
  getRecord: (id: number) => request.get(`/training/records/${id}`),
  createRecord: (data: any) => request.post('/training/records', data),
  getStats: () => request.get('/training/stats'),
  uploadVideo: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return request.post('/training/upload-video', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

export const planApi = {
  getPlans: () => request.get('/plans/'),
  getPlan: (id: number) => request.get(`/plans/${id}`),
  createPlan: (data: any) => request.post('/plans/', data),
  deletePlan: (id: number) => request.delete(`/plans/${id}`),
  completePlanItem: (planId: number, itemId: number) =>
    request.patch(`/plans/${planId}/items/${itemId}/complete`),
}

export const analysisApi = {
  analyzeFrame: (data: { action_type: string; image: string }) =>
    request.post('/analysis/analyze-frame', data),
}

export const aiModelApi = {
  getInfo: () => request.get('/ai/info'),
  getTrainingHistory: () => request.get('/ai/training-history'),
  getOptimization: () => request.get('/ai/optimization'),
  predict: (data: any) => request.post('/ai/predict', data),
  recommendStatus: () => request.get('/ai/recommend-status'),
  recommendPlan: (data: {
    goal: string
    weeks: number
    days_per_week: number
    focus_areas?: string[]
    extra_requirements?: string
  }) => request.post('/ai/recommend-plan', data),
}
