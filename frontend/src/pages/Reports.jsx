import { useEffect, useState } from 'react'
import { Card, Row, Col, Statistic, Table, Typography, Space, Button, DatePicker, Select, Tag, message } from 'antd'
import { DownloadOutlined, ProjectOutlined, FileTextOutlined, WarningOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import api from '../api'

const { Title, Text } = Typography
const { RangePicker } = DatePicker

const EXPENSE_TYPE_MAP = {
  travel: '差旅费', meal: '餐饮费', office: '办公费',
  communication: '通讯费', entertainment: '招待费', transport: '交通费', other: '其他',
}
const STATUS_MAP = {
  draft: { text: '草稿', color: 'default' },
  submitted: { text: '已提交', color: 'blue' },
  in_approval: { text: '审批中', color: 'processing' },
  returned: { text: '退回', color: 'warning' },
  rejected: { text: '拒绝', color: 'error' },
  approved_pending_payment: { text: '待打款', color: 'warning' },
  paid: { text: '已打款', color: 'success' },
  cancelled: { text: '已作废', color: 'default' },
}

export default function Reports() {
  const [expenseSummary, setExpenseSummary] = useState(null)
  const [projectSummary, setProjectSummary] = useState(null)
  const [expensesByType, setExpensesByType] = useState([])
  const [expensesByStatus, setExpensesByStatus] = useState([])
  const [loading, setLoading] = useState(true)

  const fetchReports = async () => {
    setLoading(true)
    try {
      const [exp, proj] = await Promise.all([
        api.get('/reports/expenses/summary'),
        api.get('/reports/projects/progress'),
      ])
      setExpenseSummary(exp?.data?.data || exp?.data || {})
      setProjectSummary(proj?.data?.data || proj?.data || {})
    } finally {
      setLoading(false)
    }
  }

  const fetchExpenseDimension = async () => {
    try {
      const res = await api.get('/reports/expenses/by-dimension')
      const d = res?.data?.data || res?.data || {}
      setExpensesByType(d.by_type || [])
      setExpensesByStatus(d.by_status || [])
    } catch {}
  }

  useEffect(() => { fetchReports(); fetchExpenseDimension() }, [])

  const handleExport = async (reportCode) => {
    try {
      const resp = await fetch(`/api/v1/reports/${reportCode}/export`, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('access_token')}`,
        },
      })
      if (!resp.ok) throw new Error('导出失败')
      const blob = await resp.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${reportCode}_export.xlsx`
      a.click()
      URL.revokeObjectURL(url)
      message.success('导出成功')
    } catch {
      message.error('导出失败')
    }
  }

  const expenseByTypeColumns = [
    { title: '费用类型', dataIndex: 'expense_type', render: (v) => EXPENSE_TYPE_MAP[v] || v },
    { title: '总金额', dataIndex: 'total_amount', render: (v) => `¥${parseFloat(v || 0).toFixed(2)}` },
    { title: '单据数', dataIndex: 'count' },
  ]

  const expenseByStatusColumns = [
    { title: '状态', dataIndex: 'status', render: (v) => {
      const s = STATUS_MAP[v] || { text: v, color: 'default' }
      return <Tag color={s.color}>{s.text}</Tag>
    }},
    { title: '单据数', dataIndex: 'count' },
  ]

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>报表中心</Title>
      </div>

      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}><Card size="small" loading={loading}>
          <Statistic title="项目总数" value={projectSummary?.total_projects || 0} prefix={<ProjectOutlined />} />
        </Card></Col>
        <Col span={6}><Card size="small" loading={loading}>
          <Statistic title="进行中" value={projectSummary?.in_progress_projects || 0} valueStyle={{ color: '#1890ff' }} />
        </Card></Col>
        <Col span={6}><Card size="small" loading={loading}>
          <Statistic title="报销总金额" value={parseFloat(expenseSummary?.total_amount || 0).toFixed(2)} prefix="¥" />
        </Card></Col>
        <Col span={6}><Card size="small" loading={loading}>
          <Statistic title="待处理" value={expenseSummary?.pending_count || 0} valueStyle={{ color: '#faad14' }} />
        </Card></Col>
      </Row>

      {/* 项目进度 */}
      <Card
        title="项目进度汇总"
        extra={<Button icon={<DownloadOutlined />} onClick={() => handleExport('projects')}>导出 Excel</Button>}
        style={{ marginBottom: 16 }}
      >
        <Row gutter={16}>
          <Col span={4}><Statistic title="总项目数" value={projectSummary?.total_projects || 0} /> </Col>
          <Col span={4}><Statistic title="未启动" value={projectSummary?.not_started_projects || 0} /> </Col>
          <Col span={4}><Statistic title="进行中" value={projectSummary?.in_progress_projects || 0} valueStyle={{ color: '#1890ff' }} /> </Col>
          <Col span={4}><Statistic title="已完成" value={projectSummary?.completed_projects || 0} valueStyle={{ color: '#52c41a' }} /> </Col>
          <Col span={4}><Statistic title="逾期项目" value={projectSummary?.overdue_projects || 0} valueStyle={{ color: '#ff4d4f' }} /> </Col>
        </Row>
      </Card>

      {/* 报销统计 */}
      <Card
        title="报销统计"
        extra={<Button icon={<DownloadOutlined />} onClick={() => handleExport('expenses')}>导出 Excel</Button>}
        style={{ marginBottom: 16 }}
      >
        <Row gutter={16} style={{ marginBottom: 16 }}>
          <Col span={6}><Statistic title="报销单总数" value={expenseSummary?.total_claims || 0} /></Col>
          <Col span={6}><Statistic title="报销总金额" value={parseFloat(expenseSummary?.total_amount || 0).toFixed(2)} prefix="¥" /></Col>
          <Col span={6}><Statistic title="待处理" value={expenseSummary?.pending_count || 0} valueStyle={{ color: '#faad14' }} /></Col>
          <Col span={6}><Statistic title="已打款" value={expenseSummary?.paid_count || 0} valueStyle={{ color: '#52c41a' }} /></Col>
        </Row>

        <Row gutter={24}>
          <Col span={12}>
            <Text strong style={{ marginBottom: 8, display: 'block' }}>按类型</Text>
            <Table dataSource={expensesByType} columns={expenseByTypeColumns} rowKey="expense_type" pagination={false} size="small" />
          </Col>
          <Col span={12}>
            <Text strong style={{ marginBottom: 8, display: 'block' }}>按状态</Text>
            <Table dataSource={expensesByStatus} columns={expenseByStatusColumns} rowKey="status" pagination={false} size="small" />
          </Col>
        </Row>
      </Card>
    </div>
  )
}
