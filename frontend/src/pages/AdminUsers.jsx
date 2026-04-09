import { useEffect, useState } from 'react'
import { Table, Button, Space, Tag, Typography, Card, Modal, Form, Input, Select, message, Switch } from 'antd'
import { PlusOutlined, EditOutlined } from '@ant-design/icons'
import { userApi } from '../api/user'

const { Title } = Typography

const STATUS_OPTIONS = [
  { value: 'active', label: '正常' },
  { value: 'disabled', label: '禁用' },
]

export default function AdminUsers() {
  const [data, setData] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()
  const [editId, setEditId] = useState(null)
  const [open, setOpen] = useState(false)

  const fetchData = async () => {
    setLoading(true)
    try {
      const res = await userApi.list({ page, page_size: pageSize })
      setData(res.data?.data?.items || [])
      setTotal(res.data?.data?.total || 0)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [page, pageSize])

  const handleEdit = (record) => {
    setEditId(record.id)
    form.setFieldsValue({
      username: record.username,
      real_name: record.real_name,
      email: record.email,
      phone: record.phone,
      title: record.title,
      department_id: record.department_id,
    })
    setOpen(true)
  }

  const handleSubmit = async () => {
    try {
      await form.validateFields()
      const values = form.getFieldsValue()
      if (editId) {
        await userApi.update(editId, values)
        message.success('更新成功')
      } else {
        await userApi.create(values)
        message.success('创建成功')
      }
      setOpen(false)
      form.resetFields()
      setEditId(null)
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '操作失败')
    }
  }

  const handleToggleStatus = async (id, checked) => {
    try {
      await userApi.updateStatus(id, checked ? 'active' : 'disabled')
      message.success('状态更新成功')
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '更新失败')
    }
  }

  const columns = [
    { title: '用户名', dataIndex: 'username', width: 150 },
    { title: '姓名', dataIndex: 'real_name', width: 120 },
    { title: '邮箱', dataIndex: 'email', ellipsis: true },
    { title: '手机', dataIndex: 'phone', width: 150 },
    { title: '岗位', dataIndex: 'title', width: 120 },
    {
      title: '状态',
      dataIndex: 'status',
      width: 100,
      render: (s, record) => (
        <Switch
          checkedChildren="正常"
          unCheckedChildren="禁用"
          checked={s === 'active'}
          onChange={(checked) => handleToggleStatus(record.id, checked)}
        />
      ),
    },
    { title: '创建时间', dataIndex: 'created_at', width: 170, render: (v) => v ? v.slice(0, 16) : '' },
    {
      title: '操作',
      width: 100,
      render: (_, record) => (
        <Button type="link" icon={<EditOutlined />} onClick={() => handleEdit(record)} />
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>用户管理</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => { setEditId(null); form.resetFields(); setOpen(true) }}>
          新建用户
        </Button>
      </div>

      <Table
        dataSource={data}
        columns={columns}
        rowKey="id"
        loading={loading}
        pagination={{
          current: page,
          pageSize,
          total,
          showSizeChanger: true,
          showTotal: (t) => `共 ${t} 条`,
          onChange: (p, ps) => { setPage(p); setPageSize(ps) },
        }}
      />

      <Modal open={open} title={editId ? '编辑用户' : '新建用户'} onOk={handleSubmit} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical" style={{ marginTop: 16 }}>
          {!editId && <Form.Item name="username" label="用户名" rules={[{ required: true }]}><Input /></Form.Item>}
          {!editId && <Form.Item name="password" label="密码"><Input.Password /></Form.Item>}
          <Form.Item name="real_name" label="姓名" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="email" label="邮箱"><Input /></Form.Item>
          <Form.Item name="phone" label="手机"><Input /></Form.Item>
          <Form.Item name="title" label="岗位"><Input /></Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
