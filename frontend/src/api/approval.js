import api from './index'

export const approvalApi = {
  todoTasks: (params) => api.get('/approval/tasks/todo', { params }),
  approve: (taskId, comment) => api.post(`/approval/tasks/${taskId}/approve`, { comment }),
  reject: (taskId, comment) => api.post(`/approval/tasks/${taskId}/reject`, { comment }),
  return: (taskId, comment) => api.post(`/approval/tasks/${taskId}/return`, { comment }),
  history: (claimId) => api.get(`/approval/claims/${claimId}/history`),
  // Templates
  templates: () => api.get('/approval/templates'),
  createTemplate: (data) => api.post('/approval/templates', data),
  updateTemplate: (id, data) => api.patch(`/approval/templates/${id}`, data),
  publishTemplate: (id) => api.post(`/approval/templates/${id}/publish`),
  templateNodes: (id) => api.get(`/approval/templates/${id}/nodes`),
}
