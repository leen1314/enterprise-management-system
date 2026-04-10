import { useEffect, useState } from 'react'
import { Table, Button, Space, Typography, Card, Modal, Form, Input, Select, message, Divider, Tag } from 'antd'
import { PlusOutlined, EditOutlined, SafetyCertificateOutlined } from '@ant-design/icons'
import { userApi } from '../api/user'

const { Title } = Typography

const MODULE_MAP = {
  user: '用户管理', project: '项目管理', expense: '报销管理',
  approval: '审批', system: '系统配置', report: '报表',
}

export default function AdminRoles() {
  const [roles, setRoles] = useState([])
  const [permissions, setPermissions] = useState([])
  const [permLoading, setPermLoading] = useState(false)
  const [roleForm] = Form.useForm()
  const [permForm] = Form.useForm()
  const [roleOpen, setRoleOpen] = useState(false)
  const [permOpen, setPermOpen] = useState(false)
  const [editRoleId, setEditRoleId] = useState(null)
  const [selectedRoleId, setSelectedRoleId] = useState(null)
  const [selectedPerms, setSelectedPerms] = useState([])

  const fetchRoles = async () => {
    const res = await userApi.roles()
    setRoles(res.data?.data || [])
  }

  const fetchPermissions = async () => {
    setPermLoading(true)
    try {
      const res = await userApi.permissions()
      setPermissions(res.data?.data || [])
    } finally {
      setPermLoading(false)
    }
  }

  useEffect(() => { fetchRoles() }, [])

  const handleAddRole = () => {
    setEditRoleId(null)
    roleForm.resetFields()
    setRoleOpen(true)
  }

  const handleEditRole = (record) => {
    setEditRoleId(record.id)
    roleForm.setFieldsValue({ name: record.name, code: record.code, description: record.description })
    setRoleOpen(true)
  }

  const handleRoleSubmit = async () => {
    try {
      const values = await roleForm.validateFields()
      if (editRoleId) {
        await userApi.updateRole(editRoleId, values)
        message.success('更新成功')
      } else {
        await userApi.createRole(values)
        message.success('创建成功')
      }
      setRoleOpen(false)
      fetchRoles()
    } catch (err) {
      message.error(err.response?.data?.detail || '操作失败')
    }
  }

  const handleOpenPerm = async (role) => {
    setSelectedRoleId(role.id)
    await fetchPermissions()
    // 获取角色已有权限（暂用空列表，前端通过选中状态回显）
    permForm.setFieldsValue({ role_id: role.id })
    setSelectedPerms([])
    setPermOpen(true)
  }

  const handlePermSubmit = async () => {
    try {
      await userApi.bindRolePermissions(selectedRoleId, selectedPerms)
      message.success('权限配置已保存')
      setPermOpen(false)
    } catch (err) {
      message.error(err.response?.data?.detail || '保存失败')
    }
  }

  const togglePerm = (permId) => {
    setSelectedPerms(prev =>
      prev.includes(permId) ? prev.filter(id => id !== permId) : [...prev, permId]
    )
  }

  const roleColumns = [
    { title: '角色名称', dataIndex: 'name', width: 200 },
    { title: '编码', dataIndex: 'code', width: 160 },
    { title: '描述', dataIndex: 'description', ellipsis: true },
    { title: '创建时间', dataIndex: 'created_at', width: 170, render: (v) => v ? v.slice(0, 16) : '' },
    {
      title: '操作',
      width: 180,
      render: (_, record) => (
        <Space>
          <Button type="link" size="small" icon={<SafetyCertificateOutlined />} onClick={() => handleOpenPerm(record)}>
            配置权限
          </Button>
          <Button type="link" size="small" icon={<EditOutlined />} onClick={() => handleEditRole(record)} />
        </Space>
      ),
    },
  ]

  // 按模块分组展示权限
  const permByModule = {}
  permissions.forEach(p => {
    const mod = MODULE_MAP[p.module] || p.module || '其他'
    if (!permByModule[mod]) permByModule[mod] = []
    permByModule[mod].push(p)
  })

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>角色权限</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleAddRole}>新建角色</Button>
      </div>

      <Table
        dataSource={roles}
        columns={roleColumns}
        rowKey="id"
        pagination={false}
        loading={permLoading}
      />

      {/* 角色新建/编辑 */}
      <Modal open={roleOpen} title={editRoleId ? '编辑角色' : '新建角色'} onOk={handleRoleSubmit} onCancel={() => setRoleOpen(false)}>
        <Form form={roleForm} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item name="name" label="角色名称" rules={[{ required: true, message: '请输入角色名称' }]}>
            <Input placeholder="如：部门主管" />
          </Form.Item>
          <Form.Item name="code" label="角色编码" rules={[{ required: true, message: '请输入角色编码' }]}>
            <Input placeholder="如：department_head" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input.TextArea rows={2} placeholder="角色描述（可选）" />
          </Form.Item>
        </Form>
      </Modal>

      {/* 权限配置 */}
      <Modal
        open={permOpen}
        title="配置权限"
        onOk={handlePermSubmit}
        onCancel={() => setPermOpen(false)}
        width={600}
      >
        <Form form={permForm} layout="vertical">
          <Form.Item name="role_id" label="角色ID" hidden />
        </Form>
        {Object.entries(permByModule).map(([mod, perms]) => (
          <div key={mod} style={{ marginBottom: 16 }}>
            <Divider orientation="left" style={{ margin: '12px 0', fontSize: 13 }}>{mod}</Divider>
            <Space wrap>
              {perms.map(p => (
                <Tag
                  key={p.id}
                  color={selectedPerms.includes(p.id) ? 'blue' : 'default'}
                  style={{ cursor: 'pointer', padding: '4px 8px' }}
                  onClick={() => togglePerm(p.id)}
                >
                  {p.name}
                </Tag>
              ))}
            </Space>
          </div>
        ))}
        <div style={{ color: '#888', fontSize: 12, marginTop: 8 }}>
          共 {selectedPerms.length} 项权限已选中
        </div>
      </Modal>
    </div>
  )
}
