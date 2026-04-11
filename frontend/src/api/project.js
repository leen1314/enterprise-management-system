import api from './index'

export const projectApi = {
  list: (params) => api.get('/projects', { params }),
  get: (id) => api.get(`/projects/${id}`),
  create: (data) => api.post('/projects', data),
  update: (id, data) => api.patch(`/projects/${id}`, data),
  delete: (id) => api.delete(`/projects/${id}`),
  // Milestones
  milestones: (id) => api.get(`/projects/${id}/milestones`),
  createMilestone: (id, data) => api.post(`/projects/${id}/milestones`, data),
  updateMilestone: (id, milestoneId, data) => api.patch(`/projects/${id}/milestones/${milestoneId}`, data),
  deleteMilestone: (id, milestoneId) => api.delete(`/projects/${id}/milestones/${milestoneId}`),
  // Reports
  reports: (id) => api.get(`/projects/${id}/reports`),
  createReport: (id, data) => api.post(`/projects/${id}/reports`, data),
  reportAttachments: (projectId, reportId) => api.get(`/projects/${projectId}/reports/${reportId}/attachments`),
  uploadReportAttachment: (projectId, reportId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/projects/${projectId}/reports/${reportId}/attachments`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  deleteReportAttachment: (projectId, reportId, attachmentId) => api.delete(`/projects/${projectId}/reports/${reportId}/attachments/${attachmentId}`),
  // Costs
  costs: (id) => api.get(`/projects/${id}/costs`),
  createCost: (id, data) => api.post(`/projects/${id}/costs`, data),
  updateCost: (id, costId, data) => api.patch(`/projects/${id}/costs/${costId}`, data),
  costSummary: (id) => api.get(`/projects/${id}/costs/summary`),
  // Members
  members: (id) => api.get(`/projects/${id}/members`),
  addMember: (id, userId, role) => api.post(`/projects/${id}/members`, null, { params: { user_id: userId, role } }),
  removeMember: (id, userId) => api.delete(`/projects/${id}/members/${userId}`),
}
