import api from './index'

export const systemApi = {
  settings: () => api.get('/system/settings'),
  updateSettings: (data) => api.patch('/system/settings', data),
  auditLogs: (params) => api.get('/system/audit-logs', { params }),
  warnings: (params) => api.get('/system/warnings', { params }),
  resolveWarning: (id) => api.post(`/system/warnings/${id}/resolve`),
  scanWarnings: () => api.post('/system/warnings/scan'),
  notifications: (params) => api.get('/system/notifications', { params }),
  markNotificationRead: (id) => api.post(`/system/notifications/${id}/read`),
}
