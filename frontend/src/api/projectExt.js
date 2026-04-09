import api from './index'

export const projectExtApi = {
  // 项目阶段
  phases: (projectId) => api.get(`/project-ext/projects/${projectId}/phases`),
  createPhase: (projectId, data) => api.post(`/project-ext/projects/${projectId}/phases`, data),
  updatePhase: (phaseId, data) => api.patch(`/project-ext/phases/${phaseId}`, data),
  deletePhase: (phaseId) => api.delete(`/project-ext/phases/${phaseId}`),
  // 供应商
  suppliers: (params) => api.get(`/project-ext/suppliers`, { params }),
  createSupplier: (data) => api.post(`/project-ext/suppliers`, data),
  updateSupplier: (id, data) => api.patch(`/project-ext/suppliers/${id}`, data),
  // 材料分类
  categories: () => api.get(`/project-ext/material-categories`),
  createCategory: (data) => api.post(`/project-ext/material-categories`, data),
  // 材料
  materials: (params) => api.get(`/project-ext/materials`, { params }),
  createMaterial: (data) => api.post(`/project-ext/materials`, data),
  updateMaterial: (id, data) => api.patch(`/project-ext/materials/${id}`, data),
  // 材料采购申请
  materialRequests: (params) => api.get(`/project-ext/material-requests`, { params }),
  createMaterialRequest: (data) => api.post(`/project-ext/material-requests`, data),
  submitMaterialRequest: (id) => api.post(`/project-ext/material-requests/${id}/submit`),
  // 采购单
  purchaseOrders: (params) => api.get(`/project-ext/purchase-orders`, { params }),
  createPurchaseOrder: (data) => api.post(`/project-ext/purchase-orders`, data),
  updatePurchaseOrder: (id, data) => api.patch(`/project-ext/purchase-orders/${id}`, data),
  confirmPurchaseOrder: (id) => api.post(`/project-ext/purchase-orders/${id}/confirm`),
  // 入库
  stocks: (params) => api.get(`/project-ext/material-stocks`, { params }),
  createStock: (data) => api.post(`/project-ext/material-stocks`, data),
  // 应收应付
  receivables: (params) => api.get(`/project-ext/project-receivables`, { params }),
  createReceivable: (data) => api.post(`/project-ext/project-receivables`, data),
  updateReceivable: (id, data) => api.patch(`/project-ext/project-receivables/${id}`, data),
  payables: (params) => api.get(`/project-ext/project-payables`, { params }),
  createPayable: (data) => api.post(`/project-ext/project-payables`, data),
  updatePayable: (id, data) => api.patch(`/project-ext/project-payables/${id}`, data),
}
