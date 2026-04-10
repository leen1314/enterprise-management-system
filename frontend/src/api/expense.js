import api from './index'

export const expenseApi = {
  list: (params) => api.get('/expense-claims', { params }),
  get: (id) => api.get(`/expense-claims/${id}`),
  create: (data) => api.post('/expense-claims', data),
  update: (id, data) => api.patch(`/expense-claims/${id}`, data),
  delete: (id) => api.delete(`/expense-claims/${id}`),
  submit: (id) => api.post(`/expense-claims/${id}/submit`),
  pay: (id, data) => api.post(`/expense-claims/${id}/pay`, data),
  pendingPayments: (params) => api.get('/expense-claims/payment/pending', { params }),
  // Items
  addItem: (claimId, data) => api.post(`/expense-claims/${claimId}/items`, data),
  updateItem: (claimId, itemId, data) => api.patch(`/expense-claims/${claimId}/items/${itemId}`, data),
  deleteItem: (claimId, itemId) => api.delete(`/expense-claims/${claimId}/items/${itemId}`),
  // Attachments
  attachments: (claimId) => api.get(`/expense-claims/${claimId}/attachments`),
  uploadAttachment: (claimId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/expense-claims/${claimId}/attachments`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  deleteAttachment: (claimId, attachmentId) => api.delete(`/expense-claims/${claimId}/attachments/${attachmentId}`),
}
