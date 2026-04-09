import api from './index'

export const reportApi = {
  projectProgress: () => api.get('/reports/projects/progress'),
  projectCostAnalysis: () => api.get('/reports/projects/cost-analysis'),
  expensesByDimension: (params) => api.get('/reports/expenses/by-dimension', { params }),
  expensesSummary: (params) => api.get('/reports/expenses/summary', { params }),
  dashboardOverview: () => api.get('/dashboard/projects/overview'),
  dashboardWarnings: () => api.get('/dashboard/projects/warnings'),
}
