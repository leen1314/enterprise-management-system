import axios from 'axios'
import { message } from 'antd'

const API_BASE = '/api/v1'

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
})

// 请求拦截器：注入 Token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器：统一错误处理 + Token 刷新
api.interceptors.response.use(
  (response) => response.data,
  async (error) => {
    if (error.response) {
      const { status, data } = error.response
      if (status === 401) {
        // 尝试刷新 Token
        const refreshToken = localStorage.getItem('refresh_token')
        if (refreshToken) {
          try {
            const resp = await axios.post(`${API_BASE}/auth/refresh`, { refresh_token: refreshToken })
            if (resp.code === 0) {
              localStorage.setItem('access_token', resp.data.access_token)
              // 重试原请求
              error.config.headers.Authorization = `Bearer ${resp.data.access_token}`
              return api(error.config)
            }
          } catch {
            localStorage.removeItem('access_token')
            localStorage.removeItem('refresh_token')
            window.location.href = '/login'
          }
        } else {
          window.location.href = '/login'
        }
      } else {
        // 处理错误信息
        let errMsg = '请求失败'
        if (data?.detail) {
          if (Array.isArray(data.detail)) {
            errMsg = data.detail.map(e => e.msg || JSON.stringify(e)).join(', ')
          } else if (typeof data.detail === 'object') {
            errMsg = JSON.stringify(data.detail)
          } else {
            errMsg = data.detail
          }
        } else if (data?.message) {
          errMsg = data.message
        }
        message.error(errMsg)
        // 替换 error 中的 detail 为字符串，防止页面 catch 块再次渲染对象
        error.response.data = { ...data, detail: errMsg }
      }
    } else {
      message.error('网络错误')
      error.response = { data: { detail: '网络错误' } }
    }
    return Promise.reject(error)
  }
)

export default api
