import { useEffect, useState } from 'react'
import { Table, Button, Space, Typography, Card, Modal, Form, Input, Tree, message, Popconfirm } from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { userApi } from '../api/user'

const { Title } = Typography

export default function AdminDepartments() {
  const [data, setData] = useState([])
  const [form] = Form.useForm()
  const [editId, setEditId] = useState(null)
  const [open, setOpen] = useState(false)
  const [loading, setLoading] = useState(false)

  const fetchData = async () => {
    setLoading(true)
    try {
      const res = await userApi.departments()
      setData(res.data?.data || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [])

  // 将扁平数据转成树结构
  const buildTree = (list, parentId = null) =>
    list
      .filter(n => n.parent_id === parentId)
      .map(n => ({ key: n.id, title: n.name, ...n, children: buildTree(list, n.id) }))

  const treeData = buildTree(data)

  const handleAdd = (parentId = null) => {
    setEditId(null)
    form.resetFields()
    form.setFieldsValue({ parent_id: parentId })
    setOpen(true)
  }

  const handleEdit = (record) => {
    setEditId(record.id)
    form.setFieldsValue({ name: record.name, code: record.code, parent_id: record.parent_id })
    setOpen(true)
  }

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields()
      if (editId) {
        await userApi.updateDepartment(editId, values)
        message.success('更新成功')
      } else {
        await userApi.createDepartment(values)
        message.success('创建成功')
      }
      setOpen(false)
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '操作失败')
    }
  }

  const handleDelete = async (id) => {
    try {
      await userApi.deleteDepartment(id)
      message.success('删除成功')
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '删除失败')
    }
  }

  const columns = [
    { title: '部门名称', dataIndex: 'name' },
    { title: '编码', dataIndex: 'code', width: 120 },
    {
      title: '操作',
      width: 150,
      render: (_, record) => (
        <Space>
          <Button type="link" size="small" icon={<PlusOutlined />} onClick={() => handleAdd(record.id)}>新增子部门</Button>
          <Button type="link" size="small" icon={<EditOutlined />} onClick={() => handleEdit(record)} />
          <Popconfirm title="确认删除？" onConfirm={() => handleDelete(record.id)}>
            <Button type="link" size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>部门管理</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => handleAdd(null)}>新建顶级部门</Button>
      </div>

      <Card loading={loading}>
        <Tree
          treeData={treeData}
          showLine
          defaultExpandAll
          titleRender={(node) => (
            <Space>
              <span>{node.title}</span>
              <Button type="link" size="small" icon={<EditOutlined />} onClick={() => handleEdit(node)} />
              <Popconfirm title="确认删除？" onConfirm={() => handleDelete(node.id)}>
                <Button type="link" size="small" danger icon={<DeleteOutlined />} />
              </Popconfirm>
            </Space>
          )}
        />
        {treeData.length === 0 && !loading && (
          <div style={{ textAlign: 'center', color: '#999', padding: 32 }}>
            暂无部门数据
          </div>
        )}
      </Card>

      <Modal open={open} title={editId ? '编辑部门' : '新建部门'} onOk={handleSubmit} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item name="parent_id" label="上级部门" hidden />
          <Form.Item name="name" label="部门名称" rules={[{ required: true, message: '请输入部门名称' }]}>
            <Input placeholder="请输入部门名称" />
          </Form.Item>
          <Form.Item name="code" label="部门编码">
            <Input placeholder="请输入部门编码（可选）" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
