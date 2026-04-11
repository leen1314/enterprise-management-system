import { useEffect, useState } from 'react'
import { Table, Card, Space, Typography, Row, Col, Statistic, Tag, Button, Select, Modal, Form, Input, InputNumber, DatePicker, message } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { projectExtApi } from '../api/projectExt'
import { projectApi } from '../api/project'

const { Title, Text } = Typography

export default function FinanceManage() {
  const [receivables, setReceivables] = useState([])
  const [payables, setPayables] = useState([])
  const [projects, setProjects] = useState([])
  const [projectFilter, setProjectFilter] = useState(null)
  const [tab, setTab] = useState('receivable')
  const [recForm] = Form.useForm()
  const [payForm] = Form.useForm()
  const [recOpen, setRecOpen] = useState(false)
  const [payOpen, setPayOpen] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    projectApi.list({ page: 1, page_size: 100 }).then((res) => {
      setProjects(res.data?.items || [])
    })
  }, [])

  const fetchData = async () => {
    setLoading(true)
    const params = projectFilter ? { project_id: projectFilter } : {}
    try {
      const [r, p] = await Promise.all([
        projectExtApi.receivables(params),
        projectExtApi.payables(params),
      ])
      setReceivables(r?.data?.items || [])
      setPayables(p?.data?.items || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [projectFilter])

  const totalReceivable = receivables.reduce((s, r) => s + parseFloat(r.amount || 0), 0)
  const receivedReceivable = receivables.reduce((s, r) => s + parseFloat(r.received_amount || 0), 0)
  const overdueReceivable = receivables.filter(r => {
    if (!r.due_date || (r.amount - (parseFloat(r.received_amount) || 0)) <= 0) return false
    return dayjs(r.due_date).isBefore(dayjs(), 'day')
  }).length

  const totalPayable = payables.reduce((s, p) => s + parseFloat(p.amount || 0), 0)
  const paidPayable = payables.reduce((s, p) => s + parseFloat(p.paid_amount || 0), 0)
  const overduePayable = payables.filter(p => {
    if (!p.due_date || (p.amount - (parseFloat(p.paid_amount) || 0)) <= 0) return false
    return dayjs(p.due_date).isBefore(dayjs(), 'day')
  }).length

  const receivableColumns = [
    { title: '项目', dataIndex: 'project_id', width: 160, ellipsis: true, render: (v) => {
      const p = projects.find(p => p.id === v)
      return p ? `${p.code} - ${p.name}` : (v || '-')
    }},
    { title: '客户名称', dataIndex: 'customer_name', width: 140 },
    { title: '发票号', dataIndex: 'invoice_no', width: 140 },
    { title: '应收金额', dataIndex: 'amount', width: 120, render: (v) => `¥${v}` },
    { title: '已收金额', dataIndex: 'received_amount', width: 120, render: (v) => `¥${v}` },
    { title: '到期日期', dataIndex: 'due_date', width: 110,
      render: (v) => {
        if (!v) return '-'
        const isOverdue = dayjs(v).isBefore(dayjs(), 'day')
        return <Text type={isOverdue ? 'danger' : undefined}>{v}</Text>
      }
    },
    { title: '状态', dataIndex: 'status', width: 90, render: (v) => {
      const m = { unpaid: '未收款', partial: '部分收款', received: '已收齐', written_off: '已核销' }
      return <Tag color={v === 'received' ? 'success' : v === 'partial' ? 'warning' : 'default'}>{m[v] || v}</Tag>
    }},
    { title: '创建时间', dataIndex: 'created_at', width: 160, render: (v) => v ? dayjs(v).format('YYYY-MM-DD') : '-' },
  ]

  const payableColumns = [
    { title: '项目', dataIndex: 'project_id', width: 160, ellipsis: true, render: (v) => {
      const p = projects.find(p => p.id === v)
      return p ? `${p.code} - ${p.name}` : (v || '-')
    }},
    { title: '供应商', dataIndex: 'supplier_name', width: 140 },
    { title: '发票号', dataIndex: 'invoice_no', width: 140 },
    { title: '应付金额', dataIndex: 'amount', width: 120, render: (v) => `¥${v}` },
    { title: '已付金额', dataIndex: 'paid_amount', width: 120, render: (v) => `¥${v}` },
    { title: '到期日期', dataIndex: 'due_date', width: 110,
      render: (v) => {
        if (!v) return '-'
        const isOverdue = dayjs(v).isBefore(dayjs(), 'day')
        return <Text type={isOverdue ? 'danger' : undefined}>{v}</Text>
      }
    },
    { title: '状态', dataIndex: 'status', width: 90, render: (v) => {
      const m = { unpaid: '未付款', partial: '部分付款', paid: '已付清' }
      return <Tag color={v === 'paid' ? 'success' : v === 'partial' ? 'warning' : 'default'}>{m[v] || v}</Tag>
    }},
    { title: '创建时间', dataIndex: 'created_at', width: 160, render: (v) => v ? dayjs(v).format('YYYY-MM-DD') : '-' },
  ]

  const handleRecSubmit = async () => {
    try {
      const values = await recForm.validateFields()
      const data = {
        ...values,
        invoice_date: values.invoice_date ? dayjs(values.invoice_date).format('YYYY-MM-DD') : undefined,
        due_date: values.due_date ? dayjs(values.due_date).format('YYYY-MM-DD') : undefined,
      }
      await projectExtApi.createReceivable(data)
      message.success('应收账款创建成功')
      setRecOpen(false)
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '创建失败')
    }
  }

  const handlePaySubmit = async () => {
    try {
      const values = await payForm.validateFields()
      const data = {
        ...values,
        invoice_date: values.invoice_date ? dayjs(values.invoice_date).format('YYYY-MM-DD') : undefined,
        due_date: values.due_date ? dayjs(values.due_date).format('YYYY-MM-DD') : undefined,
      }
      await projectExtApi.createPayable(data)
      message.success('应付账款创建成功')
      setPayOpen(false)
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '创建失败')
    }
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>账款管理</Title>
        <Space>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setRecOpen(true)}>新增应收</Button>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setPayOpen(true)}>新增应付</Button>
        </Space>
      </div>

      {/* 统计面板 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}><Card size="small">
          <Statistic title="应收账款合计" value={totalReceivable} prefix="¥" />
        </Card></Col>
        <Col span={6}><Card size="small">
          <Statistic title="已收金额" value={receivedReceivable} prefix="¥" valueStyle={{ color: '#52c41a' }} />
        </Card></Col>
        <Col span={6}><Card size="small">
          <Statistic title="逾期未收" value={overdueReceivable} valueStyle={{ color: overdueReceivable > 0 ? '#ff4d4f' : undefined }} />
        </Card></Col>
        <Col span={6}><Card size="small">
          <Statistic title="待收余额" value={totalReceivable - receivedReceivable} prefix="¥" />
        </Card></Col>
      </Row>
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}><Card size="small">
          <Statistic title="应付账款合计" value={totalPayable} prefix="¥" />
        </Card></Col>
        <Col span={6}><Card size="small">
          <Statistic title="已付金额" value={paidPayable} prefix="¥" valueStyle={{ color: '#52c41a' }} />
        </Card></Col>
        <Col span={6}><Card size="small">
          <Statistic title="逾期未付" value={overduePayable} valueStyle={{ color: overduePayable > 0 ? '#ff4d4f' : undefined }} />
        </Card></Col>
        <Col span={6}><Card size="small">
          <Statistic title="待付余额" value={totalPayable - paidPayable} prefix="¥" />
        </Card></Col>
      </Row>

      {/* 标签页切换 */}
      <Space style={{ marginBottom: 12 }}>
        <Button type={tab === 'receivable' ? 'primary' : 'default'} onClick={() => setTab('receivable')}>
          应收账款（{receivables.length}）
        </Button>
        <Button type={tab === 'payable' ? 'primary' : 'default'} onClick={() => setTab('payable')}>
          应付账款（{payables.length}）
        </Button>
      </Space>

      {tab === 'receivable' ? (
        <Table dataSource={receivables} columns={receivableColumns} rowKey="id" loading={loading} pagination={{ pageSize: 20, showSizeChanger: true, showTotal: t => `共 ${t} 条` }} />
      ) : (
        <Table dataSource={payables} columns={payableColumns} rowKey="id" loading={loading} pagination={{ pageSize: 20, showSizeChanger: true, showTotal: t => `共 ${t} 条` }} />
      )}

      {/* 新增应收 */}
      <Modal open={recOpen} title="新增应收账款" onOk={handleRecSubmit} onCancel={() => setRecOpen(false)}>
        <Form form={recForm} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item name="project_id" label="关联项目">
            <Select allowClear placeholder="请选择项目（可选）" options={projects.map((p) => ({ value: p.id, label: `${p.code} - ${p.name}` }))} />
          </Form.Item>
          <Form.Item name="customer_name" label="客户名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="invoice_no" label="发票号"><Input /></Form.Item>
          <Form.Item name="amount" label="应收金额" rules={[{ required: true }]}>
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="received_amount" label="已收金额">
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="invoice_date" label="发票日期"><DatePicker style={{ width: '100%' }} showTime={false} /></Form.Item>
          <Form.Item name="due_date" label="到期日期"><DatePicker style={{ width: '100%' }} showTime={false} /></Form.Item>
        </Form>
      </Modal>

      {/* 新增应付 */}
      <Modal open={payOpen} title="新增应付账款" onOk={handlePaySubmit} onCancel={() => setPayOpen(false)}>
        <Form form={payForm} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item name="project_id" label="关联项目">
            <Select allowClear placeholder="请选择项目（可选）" options={projects.map((p) => ({ value: p.id, label: `${p.code} - ${p.name}` }))} />
          </Form.Item>
          <Form.Item name="supplier_name" label="供应商名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="invoice_no" label="发票号"><Input /></Form.Item>
          <Form.Item name="amount" label="应付金额" rules={[{ required: true }]}>
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="paid_amount" label="已付金额">
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="invoice_date" label="发票日期"><DatePicker style={{ width: '100%' }} showTime={false} /></Form.Item>
          <Form.Item name="due_date" label="到期日期"><DatePicker style={{ width: '100%' }} showTime={false} /></Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
