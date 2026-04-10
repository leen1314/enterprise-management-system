import { useEffect, useState } from 'react'
import { Table, Button, Space, Tag, Typography, Input, Select, Card, Modal, message, Form, DatePicker } from 'antd'
import { PlusOutlined, EyeOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import dayjs from 'dayjs'
import { projectApi } from '../api/project'

const { Title } = Typography
const { Search } = Input

const STATUS_MAP = {
  not_started: { color: 'default', text: '未启动' },
  in_progress: { color: 'processing', text: '进行中' },
  completed: { color: 'success', text: '已完成' },
  accepted: { color: 'success', text: '已验收' },
  suspended: { color: 'warning', text: '已暂停' },
}

const PROJECT_TYPE_OPTIONS = [
  { value: '新建', label: '新建' },
  { value: '改造', label: '改造' },
  { value: '运维', label: '运维' },
  { value: '拆除', label: '拆除' },
]

export default function ProjectList() {
  const [data, setData] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [loading, setLoading] = useState(false)
  const [statusFilter, setStatusFilter] = useState(null)
  const [typeFilter, setTypeFilter] = useState(null)
  const [createModalVisible, setCreateModalVisible] = useState(false)
  const [createLoading, setCreateLoading] = useState(false)
  const [form] = Form.useForm()
  const navigate = useNavigate()

  const fetchData = async () => {
    setLoading(true)
    try {
      const res = await projectApi.list({ page, page_size: pageSize, status_filter: statusFilter, project_type: typeFilter })
      setData(res.items || [])
      setTotal(res.total || 0)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [page, pageSize, statusFilter, typeFilter])

  const handleCreate = async (values) => {
    setCreateLoading(true)
    try {
      await projectApi.create(values)
      message.success('项目创建成功')
      setCreateModalVisible(false)
      form.resetFields()
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '创建失败')
    } finally {
      setCreateLoading(false)
    }
  }

  const columns = [
    { title: '项目编号', dataIndex: 'code', width: 140 },
    { title: '项目名称', dataIndex: 'name', ellipsis: true },
    { title: '项目类型', dataIndex: 'project_type', width: 120 },
    {
      title: '状态',
      dataIndex: 'status',
      width: 100,
      render: (s) => {
        const st = STATUS_MAP[s] || { color: 'default', text: s }
        return <Tag color={st.color}>{st.text}</Tag>
      },
    },
    { title: '预算', dataIndex: 'budget_amount', width: 120, render: (v) => `¥${v || 0}` },
    { title: '负责人ID', dataIndex: 'owner_user_id', width: 200, ellipsis: true },
    {
      title: '操作',
      width: 100,
      render: (_, record) => (
        <Button
          type="link"
          icon={<EyeOutlined />}
          onClick={() => navigate(`/projects/${record.id}`)}
        >
          详情
        </Button>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>项目管理</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateModalVisible(true)}>新建项目</Button>
      </div>

      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <Select
            placeholder="状态筛选"
            allowClear
            style={{ width: 140 }}
            onChange={setStatusFilter}
            options={Object.entries(STATUS_MAP).map(([k, v]) => ({ value: k, label: v.text }))}
          />
          <Select
            placeholder="项目类型筛选"
            allowClear
            style={{ width: 140 }}
            onChange={setTypeFilter}
            options={PROJECT_TYPE_OPTIONS}
          />
        </Space>
      </Card>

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

      <Modal
        title="新建项目"
        open={createModalVisible}
        onCancel={() => { setCreateModalVisible(false); form.resetFields() }}
        footer={null}
        width={560}
      >
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="code" label="项目编号" rules={[{ required: true, message: '请输入项目编号' }]}>
            <Input placeholder="如：PRJ-20260409-0001" />
          </Form.Item>
          <Form.Item name="name" label="项目名称" rules={[{ required: true, message: '请输入项目名称' }]}>
            <Input placeholder="请输入项目名称" />
          </Form.Item>
          <Form.Item name="project_type" label="项目类型" rules={[{ required: true, message: '请选择项目类型' }]}>
            <Select placeholder="请选择项目类型" options={PROJECT_TYPE_OPTIONS} />
          </Form.Item>
          <Form.Item name="owner_user_id" label="负责人ID" rules={[{ required: true, message: '请输入负责人ID' }]}>
            <Input placeholder="负责人用户ID" />
          </Form.Item>
          <Form.Item name="budget_amount" label="预算金额">
            <Input type="number" placeholder="0.00" />
          </Form.Item>
          <Form.Item name="contract_amount" label="合同金额">
            <Input type="number" placeholder="0.00" />
          </Form.Item>
          <Form.Item name="location" label="项目地点">
            <Input placeholder="项目所在地点" />
          </Form.Item>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Space>
              <Button onClick={() => { setCreateModalVisible(false); form.resetFields() }}>取消</Button>
              <Button type="primary" htmlType="submit" loading={createLoading}>创建</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
