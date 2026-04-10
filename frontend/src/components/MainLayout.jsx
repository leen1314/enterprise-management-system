import { Layout, Menu, Avatar, Dropdown, Space, Badge, Typography } from 'antd'
import { useNavigate, useLocation, Outlet } from 'react-router-dom'
import {
  DashboardOutlined,
  ProjectOutlined,
  FileTextOutlined,
  CheckSquareOutlined,
  SettingOutlined,
  UserOutlined,
  TeamOutlined,
  SafetyOutlined,
  BellOutlined,
  LogoutOutlined,
} from '@ant-design/icons'
import { useAuth } from '../hooks/useAuth'
import { systemApi } from '../api/system'
import { useEffect, useState } from 'react'

const { Header, Sider, Content } = Layout
const { Text } = Typography

export default function MainLayout() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, logout, isAdmin } = useAuth()
  const [notifCount, setNotifCount] = useState(0)

  useEffect(() => {
    if (user) {
      systemApi.notifications({ is_read: false, page_size: 100 }).then((res) => {
        setNotifCount(res.data?.total || 0)
      }).catch(() => {})
    }
  }, [user])

  const menuItems = [
    { key: '/dashboard', icon: <DashboardOutlined />, label: '总览看板' },
    { key: '/projects', icon: <ProjectOutlined />, label: '项目管理' },
    { key: '/expense-claims', icon: <FileTextOutlined />, label: '报销管理' },
    { key: '/approval', icon: <CheckSquareOutlined />, label: '待我审批' },
    { key: '/finance/manage', icon: <FileTextOutlined />, label: '账款管理' },
    { key: '/reports', icon: <FileTextOutlined />, label: '报表中心' },
    ...(isAdmin ? [
      { key: '/admin/users', icon: <UserOutlined />, label: '用户管理' },
      { key: '/admin/departments', icon: <TeamOutlined />, label: '部门管理' },
      { key: '/admin/roles', icon: <SafetyOutlined />, label: '角色权限' },
      { key: '/admin/approval-templates', icon: <SafetyOutlined />, label: '审批模板' },
      { key: '/system/warnings', icon: <BellOutlined />, label: '预警管理' },
    ] : []),
  ]

  const userMenuItems = [
    { key: 'logout', icon: <LogoutOutlined />, label: '退出登录', danger: true },
  ]

  const handleMenuClick = ({ key }) => {
    if (key === 'logout') {
      logout()
      navigate('/login')
    }
  }

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider theme="light" width={220} style={{ borderRight: '1px solid #f0f0f0' }}>
        <div style={{ padding: '16px', fontSize: 16, fontWeight: 600, textAlign: 'center', borderBottom: '1px solid #f0f0f0' }}>
          企业管理系统
        </div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ border: 'none', marginTop: 8 }}
        />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', padding: '0 24px', display: 'flex', alignItems: 'center', justifyContent: 'flex-end', borderBottom: '1px solid #f0f0f0' }}>
          <Space size={16}>
            <Badge count={notifCount} size="small">
              <BellOutlined style={{ fontSize: 18, cursor: 'pointer' }} onClick={() => navigate('/notifications')} />
            </Badge>
            <Dropdown menu={{ items: userMenuItems, onClick: handleMenuClick }} placement="bottomRight">
              <Space style={{ cursor: 'pointer' }}>
                <Avatar icon={<UserOutlined />} />
                <Text>{user?.real_name || user?.username || '用户'}</Text>
              </Space>
            </Dropdown>
          </Space>
        </Header>
        <Content style={{ padding: 24, overflow: 'auto' }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}
