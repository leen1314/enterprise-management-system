import { useEffect, useState } from 'react'
import { Table, Card, Typography, Space, Tag, Button, Modal, Form, Input, Select, message, Divider, Popconfirm } from 'antd'
import { PlusOutlined, EyeOutlined } from '@ant-design/icons'
import { approvalApi } from '../api/approval'
import { userApi } from '../api/user'

const { Title } = Typography

const LEVEL_MAP = {
  '0-499': { label: '0～499元', color: 'green' },
  '500-1999': { label: '500～1999元', color: 'orange' },
  '2000+': { label: '2000元以上', color: 'red' },
}

const NODE_TYPE_MAP = {
  role: '角色审批',
  single: '指定人',
  and: '会签',
  or: '或签',
}

const STATUS_MAP = {
  draft: { text: '草稿', color: 'default' },
  published: { text: '已发布', color: 'success' },
}

export default function AdminApprovalTemplates() {
  const [templates, setTemplates] = useState([])
  const [roles, setRoles] = useState([])
  const [detailOpen, setDetailOpen] = useState(false)
  const [selectedTemplate, setSelectedTemplate] = useState(null)
  const [nodes, setNodes] = useState([])
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()

  const fetchTemplates = async () => {
    setLoading(true)
    try {
      const res = await approvalApi.templates()
      setTemplates(res.data?.data || [])
    } finally {
      setLoading(false)
    }
  }

  const fetchRoles = async () => {
    const res = await userApi.roles()
    setRoles(res.data?.data || [])
  }

  useEffect(() => { fetchTemplates() }, [])

  const handleViewDetail = async (template) => {
    setSelectedTemplate(template)
    await fetchRoles()
    try {
      const res = await approvalApi.templateNodes(template.id)
      setNodes(res.data?.data || [])
    } catch {
      setNodes([])
    }
    setDetailOpen(true)
  }

  const getLevelTag = (template) => {
    const min = parseFloat(template.min_amount || 0)
    const max = parseFloat(template.max_amount || 999999999)
    if (min === 0 && max < 500) return <Tag color="green">0～{max}元</Tag>
    if (min >= 500 && max < 2000) return <Tag color="orange">{min}~{max}元</Tag>
    return <Tag color="red">{min}元以上</Tag>
  }

  const columns = [
    { title: '模板名称', dataIndex: 'name', width: 200 },
    { title: '编码', dataIndex: 'code', width: 160 },
    { title: '金额范围', width: 150, render: (_, r) => getLevelTag(r) },
    { title: '版本', dataIndex: 'version', width: 70, render: (v) => `v${v}` },
    { title: '状态', dataIndex: 'is_active', width: 90, render: (v) => {
      const s = v ? { text: '已启用', color: 'success' } : { text: '未启用', color: 'default' }
      return <Tag color={s.color}>{s.text}</Tag>
    }},
    { title: '描述', dataIndex: 'description', ellipsis: true },
    { title: '操作', width: 120, render: (_, record) => (
      <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => handleViewDetail(record)}>查看节点</Button>
    )},
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>审批模板</Title>
        <Space>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => {
            fetchRoles()
            form.resetFields()
            setSelectedTemplate(null)
            setNodes([])
            setDetailOpen(true)
          }}>
            新建模板
          </Button>
        </Space>
      </div>

      <Card>
        <Table
          dataSource={templates}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={false}
        />
      </Card>

      {/* 模板详情 / 新建弹窗 */}
      <Modal
        open={detailOpen}
        title={selectedTemplate ? `审批模板：${selectedTemplate.name}` : '新建审批模板'}
        onCancel={() => setDetailOpen(false)}
        footer={null}
        width={600}
      >
        {selectedTemplate ? (
          <>
            <Descriptions column={2} size="small" style={{ marginBottom: 16 }}>
              <Descriptions.Item label="模板名称">{selectedTemplate.name}</Descriptions.Item>
              <Descriptions.Item label="编码">{selectedTemplate.code}</Descriptions.Item>
              <Descriptions.Item label="金额范围">{getLevelTag(selectedTemplate)}</Descriptions.Item>
              <Descriptions.Item label="版本">v{selectedTemplate.version}</Descriptions.Item>
              <Descriptions.Item label="状态">{selectedTemplate.is_active ? '已启用' : '未启用'}</Descriptions.Item>
            </Descriptions>
            <Divider orientation="left" style={{ margin: '12px 0', fontSize: 13 }}>审批节点</Divider>
            {nodes.length === 0 ? (
              <div style={{ color: '#999', textAlign: 'center', padding: 16 }}>暂无节点数据</div>
            ) : (
              <Table
                dataSource={nodes}
                rowKey="id"
                pagination={false}
                size="small"
                columns={[
                  { title: '节点序号', dataIndex: 'node_no', width: 90 },
                  { title: '类型', dataIndex: 'node_type', width: 100, render: (v) => NODE_TYPE_MAP[v] || v },
                  {
                    title: '审批角色',
                    dataIndex: 'approver_role_id',
                    render: (v) => {
                      const role = roles.find(r => r.id === v)
                      return role ? <Tag color="blue">{role.name}</Tag> : v || '-'
                    }
                  },
                  { title: '排序', dataIndex: 'sort_no', width: 70 },
                ]}
              />
            )}
          </>
        ) : (
          <Form form={form} layout="vertical" style={{ marginTop: 16 }}>
            <Form.Item name="name" label="模板名称" rules={[{ required: true, message: '请输入模板名称' }]}>
              <Input placeholder="如：报销审批-500至1999元" />
            </Form.Item>
            <Form.Item name="code" label="模板编码" rules={[{ required: true, message: '请输入模板编码' }]}>
              <Input placeholder="如：expense_level_2" />
            </Form.Item>
            <Form.Item name="description" label="描述">
              <Input.TextArea rows={2} placeholder="模板描述（可选）" />
            </Form.Item>
            <Form.Item name="min_amount" label="最小金额" rules={[{ required: true }]}>
              <Input type="number" placeholder="0" />
            </Form.Item>
            <Form.Item name="max_amount" label="最大金额" rules={[{ required: true }]}>
              <Input type="number" placeholder="499.99" />
            </Form.Item>
            <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
              <Space>
                <Button onClick={() => setDetailOpen(false)}>取消</Button>
                <Button type="primary" onClick={() => {
                  form.validateFields().then(async (values) => {
                    try {
                      await approvalApi.createTemplate({
                        ...values,
                        min_amount: parseFloat(values.min_amount),
                        max_amount: parseFloat(values.max_amount),
                        nodes: [],
                      })
                      message.success('模板创建成功')
                      setDetailOpen(false)
                      fetchTemplates()
                    } catch (err) {
                      message.error(err.response?.data?.detail || '创建失败')
                    }
                  })
                }}>创建</Button>
              </Space>
            </Form.Item>
          </Form>
        )}
      </Modal>
    </div>
  )
}
