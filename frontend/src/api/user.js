import api from './index'

export const userApi = {
  list: (params) => api.get('/users', { params }),
  get: (id) => api.get(`/users/${id}`),
  create: (data) => api.post('/users', data),
  update: (id, data) => api.patch(`/users/${id}`, data),
  updateStatus: (id, status) => api.patch(`/users/${id}/status`, { status }),
  departments: () => api.get('/departments/tree'),
  createDepartment: (data) => api.post('/departments', data),
  updateDepartment: (id, data) => api.patch(`/departments/${id}`, data),
  deleteDepartment: (id) => api.delete(`/departments/${id}`),
  roles: () => api.get('/roles'),
  createRole: (data) => api.post('/roles', data),
  updateRole: (id, data) => api.patch(`/roles/${id}`, data),
  permissions: () => api.get('/permissions'),
  bindRolePermissions: (id, permissionIds) => api.put(`/roles/${id}/permissions`, { permission_ids: permissionIds }),
  bindUserRoles: (id, roleIds) => api.put(`/users/${id}/roles`, { role_ids: roleIds }),
}
