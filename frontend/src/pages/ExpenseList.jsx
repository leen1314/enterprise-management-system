import { useEffect, useState } from 'react'
import { Table, Button, Space, Tag, Typography, Card, Modal, message, Select, Form, Input, DatePicker, InputNumber } from 'antd'
import { PlusOutlined, EyeOutlined, EditOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { expenseApi } from '../api/expense'
import dayjs from 'dayjs'

const { Title } = Typography

const STATUS_MAP = {
  draft: { color: 'default', text: '草稿' },
  in_approval: { color: 'processing', text: '审批中' },
  approved_pending_payment: { color: 'warning', text: '待打款' },
  paid: { color: 'success', text: '已打款' },
  rejected: { color: 'error', text: '已拒绝' },
  returned: { color: 'warning', text: '已退回' },
  cancelled: { color: 'default', text: '已作废' },
}

const EXPENSE_TYPES = [
  { value: 'travel', label: '差旅费' },
  { value: 'meal', label: '餐饮费' },
  { value: 'office', label: '办公费' },
  { value: 'communication', label: '通讯费' },
  { value: 'entertainment', label: '招待费' },
  { value: 'transport', label: '交通费' },
  { value: 'other', label: '其他' },
]

export default function ExpenseList() {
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
      const res = await expenseApi.list({ page, page_size: pageSize, status_filter: statusFilter })
      setData(res.data?.data?.items || [])
      setTotal(res.data?.data?.total || 0)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [page, pageSize, statusFilter])

  const columns = [
    { title: '单号', dataIndex: 'claim_no', width: 180 },
    { title: '费用类型', dataIndex: 'expense_type', width: 100,
      render: (v) => EXPENSE_TYPES.find((t) => t.value === v)?.label || v
    },
    { title: '金额', dataIndex: 'total_amount', width: 120, render: (v) => `¥${v}` },
    {
      title: '状态',
      dataIndex: 'status',
      width: 110,
      render: (s) => {
        const st = STATUS_MAP[s] || { color: 'default', text: s }
        return <Tag color={st.color}>{st.text}</Tag>
      },
    },
    { title: '事由', dataIndex: 'reason', ellipsis: true },
    { title: '申请时间', dataIndex: 'created_at', width: 170, render: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm') : '' },
    {
      title: '操作',
      width: 150,
      render: (_, record) => (
        <Space>
          <Button type="link" icon={<EyeOutlined />} onClick={() => navigate(`/expense-claims/${record.id}`)}>
            详情
          </Button>
          {(record.status === 'draft' || record.status === 'returned') && (
            <Button type="link" icon={<EditOutlined />} onClick={() => navigate(`/expense-claims/${record.id}/edit`)}>
              编辑
            </Button>
          )}
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>报销管理</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate('/expense-claims/new')}>
          新建报销
        </Button>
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
