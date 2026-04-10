import { useEffect, useState } from 'react'
import { Table, Card, Space, Typography, Tag, Button, Select, Row, Col, Statistic, message, Popconfirm } from 'antd'
import { CheckCircleOutlined, SyncOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { systemApi } from '../api/system'

const { Title } = Typography

const TYPE_MAP = {
  overdue: '逾期预警',
  over_budget: '超支预警',
  inventory_low: '库存不足',
}
const LEVEL_MAP = {
  warning: 'warning',
  critical: 'error',
}
const LEVEL_TEXT = {
  warning: '一般',
  critical: '严重',
}

export default function WarningManage() {
  const [data, setData] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [typeFilter, setTypeFilter] = useState(null)
  const [resolvedFilter, setResolvedFilter] = useState(null)
  const [loading, setLoading] = useState(false)
  const [scanning, setScanning] = useState(false)

  const fetchData = async () => {
    setLoading(true)
    try {
      const params = { page, page_size: pageSize }
      if (typeFilter) params.warning_type = typeFilter
      if (resolvedFilter !== null) params.is_resolved = resolvedFilter
      const res = await systemApi.warnings(params)
      setData(res.data?.data || [])
      setTotal(res.data?.total || 0)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [page, pageSize, typeFilter, resolvedFilter])

  const handleResolve = async (id) => {
    try {
      await systemApi.resolveWarning(id)
      message.success('预警已处理')
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '操作失败')
    }
  }

  const handleScan = async () => {
    setScanning(true)
    try {
      const res = await systemApi.scanWarnings()
      message.success(`扫描完成，新增 ${res.data?.warnings_created || 0} 条预警`)
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '扫描失败')
    } finally {
      setScanning(false)
    }
  }

  const columns = [
    {
      title: '类型',
      dataIndex: 'warning_type',
      width: 100,
      render: (v) => <Tag color={v === 'overdue' ? 'orange' : 'red'}>{TYPE_MAP[v] || v}</Tag>,
    },
    {
      title: '级别',
      dataIndex: 'level',
      width: 80,
      render: (v) => <Tag color={LEVEL_MAP[v]}>{LEVEL_TEXT[v] || v}</Tag>,
    },
    { title: '预警内容', dataIndex: 'message', ellipsis: true },
    { title: '关联项目', dataIndex: 'project_id', width: 160, ellipsis: true },
    {
      title: '状态',
      dataIndex: 'is_resolved',
      width: 80,
      render: (v) => <Tag color={v ? 'success' : 'warning'}>{v ? '已处理' : '未处理'}</Tag>,
    },
    { title: '产生时间', dataIndex: 'created_at', width: 160, render: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm') : '-' },
    {
      title: '操作',
      width: 120,
      render: (_, record) => !record.is_resolved && (
        <Popconfirm title="确认标记为已处理？" onConfirm={() => handleResolve(record.id)}>
          <Button type="link" size="small" icon={<CheckCircleOutlined />}>处理</Button>
        </Popconfirm>
      ),
    },
  ]

  const activeWarnings = data.filter(w => !w.is_resolved)
  const criticalWarnings = activeWarnings.filter(w => w.level === 'critical')

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>预警管理</Title>
        <Button icon={<SyncOutlined />} loading={scanning} onClick={handleScan}>扫描预警</Button>
      </div>

      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}><Card size="small">
          <Statistic title="未处理预警" value={activeWarnings.length} valueStyle={{ color: activeWarnings.length > 0 ? '#ff4d4f' : undefined }} />
        </Card></Col>
        <Col span={6}><Card size="small">
          <Statistic title="严重预警" value={criticalWarnings.length} valueStyle={{ color: criticalWarnings.length > 0 ? '#ff4d4f' : undefined }} />
        </Card></Col>
        <Col span={6}><Card size="small">
          <Statistic title="已处理" value={total - activeWarnings.length} valueStyle={{ color: '#52c41a' }} />
        </Card></Col>
      </Row>

      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <Select
            placeholder="类型筛选"
            allowClear
            style={{ width: 140 }}
            onChange={setTypeFilter}
            options={Object.entries(TYPE_MAP).map(([k, v]) => ({ value: k, label: v }))}
          />
          <Select
            placeholder="状态筛选"
            allowClear
            style={{ width: 120 }}
            onChange={setResolvedFilter}
            options={[
              { value: false, label: '未处理' },
              { value: true, label: '已处理' },
            ]}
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
