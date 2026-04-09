import api from './index'

export const authApi = {
  passwordLogin: (username, password) =>
    api.post('/auth/password/login', { username, password }),

  register: (data) =>
    api.post('/auth/register', data),

  feishuLogin: (code) =>
    api.post('/auth/feishu/login', { code }),

  getMe: () =>
    api.get('/auth/me'),

  logout: () =>
    api.post('/auth/logout'),

  getFeishuOAuthUrl: () =>
    api.get('/integrations/feishu/oauth/url'),
}
