import { useEffect, useState } from 'react'
import { Table, Button, Space, Tag, Typography, Input, Select, Card, Modal, message } from 'antd'
import { PlusOutlined, EyeOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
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

export default function ProjectList() {
  const [data, setData] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [loading, setLoading] = useState(false)
  const [statusFilter, setStatusFilter] = useState(null)
  const navigate = useNavigate()

  const fetchData = async () => {
    setLoading(true)
    try {
      const res = await projectApi.list({ page, page_size: pageSize, status_filter: statusFilter })
      setData(res.items || [])
      setTotal(res.total || 0)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [page, pageSize, statusFilter])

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
    </div>
  )
}
