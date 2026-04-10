import { useState, useEffect } from 'react'
import { Form, Input, Button, Card, message, Space, Typography, Divider } from 'antd'
import { UserOutlined, LockOutlined } from '@ant-design/icons'
import { useNavigate, useSearchParams, Link } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { authApi } from '../api/auth'

const { Title } = Typography

export default function Login() {
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  // 飞书 OAuth 回调：URL 中带有 token 或 error
  useEffect(() => {
    const accessToken = searchParams.get('access_token')
    const refreshToken = searchParams.get('refresh_token')
    const error = searchParams.get('error')
    if (error) {
      message.error('飞书登录失败: ' + (searchParams.get('error_description') || error))
      return
    }
    if (accessToken && refreshToken) {
      localStorage.setItem('access_token', accessToken)
      localStorage.setItem('refresh_token', refreshToken)
      message.success('飞书登录成功')
      navigate('/dashboard')
    }
  }, [])

  const onFinish = async (values) => {
    setLoading(true)
    try {
      await login(values)
      message.success('登录成功')
      navigate('/dashboard')
    } catch (err) {
      message.error(err.response?.data?.detail || '登录失败')
    } finally {
      setLoading(false)
    }
  }

  const handleFeishuLogin = async () => {
    try {
      const res = await authApi.getFeishuOAuthUrl()
      window.location.href = res.data.data.url
    } catch {
      message.error('获取飞书登录链接失败')
    }
  }

  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh', background: '#f0f2f5' }}>
      <Card style={{ width: 400 }}>
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <div style={{ textAlign: 'center' }}>
            <Title level={3}>企业综合管理系统</Title>
            <Title level={5} type="secondary">Enterprise Management System</Title>
          </div>
          <Form
            name="login"
            onFinish={onFinish}
            autoComplete="off"
            layout="vertical"
          >
            <Form.Item
              name="username"
              rules={[{ required: true, message: '请输入用户名' }]}
            >
              <Input prefix={<UserOutlined />} placeholder="用户名" size="large" />
            </Form.Item>
            <Form.Item
              name="password"
              rules={[{ required: true, message: '请输入密码' }]}
            >
              <Input.Password prefix={<LockOutlined />} placeholder="密码" size="large" />
            </Form.Item>
            <Form.Item>
              <Button type="primary" htmlType="submit" loading={loading} block size="large">
                账号密码登录
              </Button>
            </Form.Item>
            <Divider plain style={{ margin: '8px 0' }}>其他登录方式</Divider>
            <Button block size="large" onClick={handleFeishuLogin}>
              飞书扫码登录
            </Button>
            <div style={{ textAlign: 'center', marginTop: 16 }}>
              还没有账号？<Link to="/register">立即注册</Link>
            </div>
          </Form>
        </Space>
      </Card>
    </div>
  )
}
